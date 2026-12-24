param(
  [Parameter(Mandatory)][string]$Src,
  [Parameter(Mandatory)][string]$Tgt,
  [string]$Mode,
  [string]$OwnerAuthorization,
  [string]$ModeGate,
  [string]$Sh,
  [string]$RecordPath,
  [switch]$AllowExistingRecord,
  [switch]$Verify
)
# Published P2-gate + P5-P9 harness for docs/consumer-starter-package.md (v2).
# Requires PowerShell 7. Failure paths write to stderr and exit; they never use
# Write-Error, so an inherited $ErrorActionPreference = 'Stop' cannot turn a
# documented exit code into exit 1.
$ErrorActionPreference = 'Stop'
# State the native-argument mode explicitly (PowerShell 7.3+; inert at or below
# 7.2). Every native call below - the P2 child pwsh, git and sh - receives a path,
# a fixed authorization marker or a repository argument, and Standard is the
# quote-safe mode; the invocation guard stays the only control at or below 7.2.
$PSNativeCommandArgumentPassing = 'Standard'
$PinCommit = '7563dc15c8bceb473ab129c534e312b9cc684ea2'
$PinTree   = 'a750ed95fee2011d51364894c0acdb8771dfe46c'
$AggSha    = '9982777ce54bdee2a2685437196333e7a4c9c2e56486c1163f236321616b2853'
$AggRows   = 57
$AggBytes  = 7273
$GateSha   = 'fd01fce7806c74e92f0fdf877c1cb58ed7704e8f24a316cccbce91b1dd7398ea'
$GateBodySha = '36bce8638b4cbde31dbbec772c335c41fd9136004d029430cc5bf6c8112877f4'

function Stop-Step([int]$Code, [string]$Message) {
  [Console]::Error.WriteLine(('exit {0}: {1}' -f $Code, $Message))
  exit $Code
}
function Get-BytesSha256([byte[]]$Bytes) {
  $sha = [Security.Cryptography.SHA256]::Create()
  try { return ([BitConverter]::ToString($sha.ComputeHash($Bytes))).Replace('-','').ToLowerInvariant() }
  finally { $sha.Dispose() }
}

# E2 - the POSIX sh is discovered, not hard-coded. -Sh stays authoritative and is
# used exactly as given; otherwise PATH is searched, then the Git installation
# that owns git (its bin\sh.exe, then usr\bin\sh.exe), then the two standard Git
# for Windows locations on Windows, and /bin/sh then /usr/bin/sh elsewhere. The
# late P8 probe still executes the result, so a shell that is found but does not
# answer remains the documented exit 1 after the package copy.
function Resolve-Sh([string]$Requested) {
  if ($Requested) { return $Requested }
  if ($IsWindows) {
    $onPath = Get-Command sh -CommandType Application -ErrorAction SilentlyContinue |
      Select-Object -First 1
    if ($onPath) { return $onPath.Source }
    $git = Get-Command git -CommandType Application -ErrorAction SilentlyContinue |
      Select-Object -First 1
    if ($git) {
      $gitRoot = Split-Path -Parent (Split-Path -Parent $git.Source)
      foreach ($candidate in @((Join-Path $gitRoot 'bin\sh.exe'),
                               (Join-Path $gitRoot 'usr\bin\sh.exe'))) {
        if (Test-Path -LiteralPath $candidate -PathType Leaf) { return $candidate }
      }
    }
    foreach ($candidate in @('C:\Program Files\Git\bin\sh.exe',
                             'C:\Program Files\Git\usr\bin\sh.exe')) {
      if (Test-Path -LiteralPath $candidate -PathType Leaf) { return $candidate }
    }
    return $null
  }
  foreach ($candidate in @('/bin/sh', '/usr/bin/sh')) {
    if (Test-Path -LiteralPath $candidate -PathType Leaf) { return $candidate }
  }
  $onPath = Get-Command sh -CommandType Application -ErrorAction SilentlyContinue |
    Select-Object -First 1
  if ($onPath) { return $onPath.Source }
  return $null
}

$Tgt = [IO.Path]::GetFullPath($Tgt).TrimEnd([IO.Path]::DirectorySeparatorChar)
$Src = [IO.Path]::GetFullPath($Src).TrimEnd([IO.Path]::DirectorySeparatorChar)
if (-not (Test-Path -LiteralPath $Tgt -PathType Container)) { Stop-Step 1 "target not found: $Tgt" }
if (-not (Test-Path -LiteralPath $Src -PathType Container)) { Stop-Step 1 "source clone not found: $Src" }

# P1 as step 0 - the four-landmark role check runs before the mode gate and
# before any pin is read. A target carrying all four landmarks is the source
# library or a fork of it (exit 40). One to three landmarks is an ambiguous
# workspace: P1 says to ask exactly one role/location question and write
# nothing, and this harness cannot ask, so it refuses at exit 40 too, names the
# N landmarks it found and puts the one question in the message.
$landmarks = @(
  [bool]((Test-Path -LiteralPath (Join-Path $Tgt 'README.md')) -and
         (Select-String -LiteralPath (Join-Path $Tgt 'README.md') -Pattern '^# Project Aegis' -Quiet -ErrorAction SilentlyContinue)),
  (Test-Path -LiteralPath (Join-Path $Tgt 'docs/skills-catalog.md')),
  (Test-Path -LiteralPath (Join-Path $Tgt 'scripts/validate-skills.py')),
  (Test-Path -LiteralPath (Join-Path $Tgt 'artifacts/audits/skill-contract-audit-baseline.json')))
$landmarkCount = @($landmarks | Where-Object { $_ }).Count
if ($landmarkCount -eq 4) {
  Stop-Step 40 'STOP: this workspace carries all four Project Aegis source-package landmarks, so it is the Project Aegis source library or a fork of it, not an installation target. Install into your own product repository instead. Nothing was changed by this attempt.'
}
if ($landmarkCount -ge 1) {
  $landmarkNames = @('README.md with a # Project Aegis title', 'docs/skills-catalog.md',
                     'scripts/validate-skills.py', 'artifacts/audits/skill-contract-audit-baseline.json')
  $found = @(for ($i = 0; $i -lt $landmarkNames.Count; $i++) { if ($landmarks[$i]) { $landmarkNames[$i] } })
  Stop-Step 40 ('This workspace has {0} of the four Project Aegis source-package landmarks ({1}), so it is ambiguous whether it is (a) a copy of the Project Aegis source library or a fork of it, or (b) your own product repository. Is it (a) or (b)? Nothing has been written.' -f $landmarkCount, ($found -join '; '))
}
# Resolve sh once, early; the late P8 probe below still executes it.
$Sh = Resolve-Sh $Sh

# P2 - the install-mode gate from section P2 is the separate published block. It
# runs as a child process before any pin is read or any file is written, and this
# harness exits with the gate's own code. Verify mode skips it: a read-only check
# needs no install authority, so it also needs no -Mode or -OwnerAuthorization,
# and -RecordPath is refused because verify writes nothing.
if ($Verify) {
  if ($RecordPath) { Stop-Step 1 "verify writes no record: -RecordPath is not allowed with -Verify; nothing was written" }
  Write-Output 'VERIFY: mode gate skipped (read-only; nothing is written)'
} else {
  if (-not $ModeGate) {
    if (-not $PSScriptRoot) { Stop-Step 43 "no -ModeGate given and this script has no directory: save P2's block as install-mode.ps1 beside the harness, or pass -ModeGate" }
    $ModeGate = Join-Path $PSScriptRoot 'install-mode.ps1'
  }
  if (-not (Test-Path -LiteralPath $ModeGate -PathType Leaf)) { Stop-Step 43 "install-mode.ps1 not found at $ModeGate; save P2's block beside the harness, or pass -ModeGate" }
  # R3-2 - the gate is the authorization check, so its identity is checked before
  # it runs. Only the published P2 block is accepted: the file with its single
  # trailing LF (6,493 B / 105 LF / fd01fce7...) or the same block saved without
  # that final newline (6,492 B / 104 LF / 36bce863..., the form the repository's
  # own validator test passes). Any other bytes, including a no-op gate or a
  # doubled trailing newline, are refused at exit 1.
  try {
    $gateBytes = [IO.File]::ReadAllBytes($ModeGate)
  } catch {
    Stop-Step 1 ("-ModeGate could not be read: {0} ({1})" -f $ModeGate, $_.Exception.Message)
  }
  $gateHash = Get-BytesSha256 $gateBytes
  $gateBodyHash = $gateHash
  if ($gateBytes.Length -gt 1 -and $gateBytes[-1] -eq 10) {
    $gateBodyHash = Get-BytesSha256 ([byte[]]$gateBytes[0..($gateBytes.Length - 2)])
  }
  if ($gateHash -ne $GateSha -and $gateBodyHash -ne $GateBodySha) {
    Stop-Step 1 ("-ModeGate is not the published install-mode.ps1: {0} (sha256 {1}; expected {2} with one final LF, or {3} without it)" -f $ModeGate, $gateHash, $GateSha, $GateBodySha)
  }
  $pwshExe = (Get-Process -Id $PID).Path
  if (-not $pwshExe) { $pwshExe = Join-Path $PSHOME 'pwsh' }
  if (-not (Test-Path -LiteralPath $pwshExe)) { $pwshExe = Join-Path $PSHOME 'pwsh.exe' }
  # P2 - the gate's own check is presence-only: it trims the value, refuses a
  # blank one at exit 43, and never compares the words. The child therefore
  # receives this fixed authorization marker instead of the owner's exact words,
  # which stay on this harness's own invocation command line. A blank value
  # keeps the empty string, so the gate still refuses at exit 43.
  $GateAuthorization = ''
  if ($OwnerAuthorization -and $OwnerAuthorization.Trim()) {
    $GateAuthorization = 'owner-authorization-stated'
  }
  & $pwshExe -NoProfile -File $ModeGate -Tgt $Tgt -Mode $Mode -OwnerAuthorization $GateAuthorization
  $gateCode = $LASTEXITCODE
  if ($gateCode -ne 0) { Stop-Step $gateCode "the P2 install-mode gate refused; nothing was copied" }
  # The gate accepted this mode after trimming; use that same normalized value for
  # the install record and every later branch, never the raw argument.
  $Mode = $Mode.Trim()
}

# P4 - the 57-path package list, transcribed from section 2.3 (ordinal order).
$package = @(
  '.claude/skills/aegis-feedback-tracker/SKILL.md'
  '.claude/skills/aegis-feedback-tracker/references/accuracy-privacy-and-saving.md'
  '.claude/skills/aegis-feedback-tracker/references/tracker-file-formats.md'
  '.claude/skills/agent-startup-context-gate/SKILL.md'
  '.claude/skills/agent-startup-context-gate/references/context-source-checklist.md'
  '.claude/skills/agent-startup-context-gate/references/shared-local-resource-coordination.md'
  '.claude/skills/ai-sdlc-operating-model/SKILL.md'
  '.claude/skills/ai-sdlc-operating-model/references/stage-gate-map.md'
  '.claude/skills/architecture-designer/SKILL.md'
  '.claude/skills/architecture-designer/references/architecture-artifacts.md'
  '.claude/skills/change-classification-gate/SKILL.md'
  '.claude/skills/change-classification-gate/references/classification-matrix.md'
  '.claude/skills/code-reviewer/SKILL.md'
  '.claude/skills/code-reviewer/references/severity-rubric.md'
  '.claude/skills/domain-modeler/SKILL.md'
  '.claude/skills/domain-modeler/references/domain-artifacts.md'
  '.claude/skills/human-approval-boundary/SKILL.md'
  '.claude/skills/human-approval-boundary/references/consumer-manual-only-policy.md'
  '.claude/skills/model-routing-policy/SKILL.md'
  '.claude/skills/phased-work-handoff-designer/SKILL.md'
  '.claude/skills/phased-work-handoff-designer/references/handoff-sheet.md'
  '.claude/skills/plan-audit-reviewer/SKILL.md'
  '.claude/skills/plan-audit-reviewer/references/plan-audit-checklist.md'
  '.claude/skills/plan-of-record-author/SKILL.md'
  '.claude/skills/plan-of-record-author/references/plan-of-record-package.md'
  '.claude/skills/product-spec-writer/SKILL.md'
  '.claude/skills/product-spec-writer/references/product-spec-sheet.md'
  '.claude/skills/project-orchestrator/SKILL.md'
  '.claude/skills/project-orchestrator/references/answer-shape.md'
  '.claude/skills/project-orchestrator/references/project-state-template.md'
  '.claude/skills/project-orchestrator/references/recording-and-authority.md'
  '.claude/skills/release-readiness-reviewer/SKILL.md'
  '.claude/skills/release-readiness-reviewer/references/readiness-evidence.md'
  '.claude/skills/requirements-gathering-facilitator/SKILL.md'
  '.claude/skills/requirements-gathering-facilitator/references/elicitation-sheet.md'
  '.claude/skills/scoped-approval-register/SKILL.md'
  '.claude/skills/scoped-approval-register/references/register-format.md'
  '.claude/skills/screenshot-evidence-planner/SKILL.md'
  '.claude/skills/screenshot-evidence-planner/references/evidence-rules.md'
  '.claude/skills/skill-selection-advisor/SKILL.md'
  '.claude/skills/tech-spec-writer/SKILL.md'
  '.claude/skills/tech-spec-writer/references/tech-spec-sheet.md'
  '.claude/skills/test-plan-designer/SKILL.md'
  '.claude/skills/test-plan-designer/references/qa-scenario-extensions.md'
  '.claude/skills/test-plan-designer/references/test-plan-template.md'
  'AGENTS.md'
  'CLAUDE.md'
  'docs/paths/add-ai-safely.md'
  'docs/paths/after-launch.md'
  'docs/paths/check-your-app.md'
  'docs/paths/design-and-build-ui.md'
  'docs/paths/find-a-specialist.md'
  'docs/paths/get-audit-ready.md'
  'docs/paths/release-with-agents.md'
  'docs/paths/something-is-broken.md'
  'docs/paths/test-your-app.md'
  'tools/skills-manifest.json'
)
if ($package.Count -ne 57) { Stop-Step 31 "package list has $($package.Count) rows, expected 57" }
$skillDirs = @($package | Where-Object { $_ -like '.claude/skills/*' } |
  ForEach-Object { ($_ -split '/')[0..2] -join '/' } | Sort-Object -Unique)
if ($skillDirs.Count -ne 21) { Stop-Step 31 "package list yields $($skillDirs.Count) skill directories, expected 21" }

# P3 identity - the clone must be the pinned commit/tree and clean.
$head = (& git -C $Src rev-parse HEAD 2>$null | Out-String).Trim()
$tree = (& git -C $Src rev-parse 'HEAD^{tree}' 2>$null | Out-String).Trim()
$dirty = @(& git -C $Src status --porcelain 2>$null)
if ($head -ne $PinCommit) { Stop-Step 31 "source HEAD $head is not the pinned commit $PinCommit" }
if ($tree -ne $PinTree) { Stop-Step 31 "source tree $tree is not the pinned tree $PinTree" }
if ($dirty.Count) { Stop-Step 31 "source clone is not clean: $($dirty[0])" }

function Get-FileSha256([string]$Path) {
  $sha = [Security.Cryptography.SHA256]::Create()
  try { return ([BitConverter]::ToString($sha.ComputeHash([IO.File]::ReadAllBytes($Path)))).Replace('-','').ToLowerInvariant() }
  finally { $sha.Dispose() }
}
function Get-LfCount([byte[]]$Bytes) { return @($Bytes | Where-Object { $_ -eq 10 }).Count }
function Get-CrCount([byte[]]$Bytes) { return @($Bytes | Where-Object { $_ -eq 13 }).Count }

# Source path validation (the source half of P5a). It proves the pinned clone
# carries every package file at a regular, non-reparse path inside the clone.
# Install mode runs it before any write (exit 21); verify mode runs the same
# read-only check before P7, so a missing, hidden (assume-unchanged) or linked
# source is a documented 21 rather than a raw hashing exception in P8.
function Assert-SourcePackage([int]$Code = 21) {
  try {
    $srcPrefix = $Src + [IO.Path]::DirectorySeparatorChar
    foreach ($rel in $package) {
      if ($rel -match '(^|/)\.\.(/|$)') { Stop-Step $Code "unsafe source path $rel" }
      $srcPath = Join-Path $Src ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)
      if (-not (Test-Path -LiteralPath $srcPath -PathType Leaf)) { Stop-Step $Code "missing source file: $srcPath" }
      $segments = @(($rel -split '/') | Select-Object -SkipLast 1)
      $walk = $Src
      foreach ($seg in $segments) {
        $walk = Join-Path $walk $seg
        $parentItem = Get-Item -LiteralPath $walk -Force -ErrorAction SilentlyContinue
        if (-not $parentItem) { Stop-Step $Code "missing source directory: $walk" }
        if ($parentItem.Attributes -band [IO.FileAttributes]::ReparsePoint) { Stop-Step $Code "reparse-point source segment: $walk" }
      }
      $leafItem = Get-Item -LiteralPath $srcPath -Force -ErrorAction Stop
      if ($leafItem.Attributes -band [IO.FileAttributes]::ReparsePoint) { Stop-Step $Code "reparse-point source: $srcPath" }
      $resolved = (Resolve-Path -LiteralPath $srcPath).ProviderPath
      if (-not $resolved.StartsWith($srcPrefix, [StringComparison]::OrdinalIgnoreCase)) {
        Stop-Step $Code "source resolves outside the clone: $resolved"
      }
    }
  } catch {
    Stop-Step $Code ("source path check failed: {0}" -f $_.Exception.Message)
  }
}

# Destination containment helpers (the P5a walk). The install preflight uses them
# at exit 23 before any write; verify mode re-runs the same walk read-only at exit
# 1 before P7, so a linked target cannot be followed and hashed as if it were the
# installed tree. They read attributes only: they never follow, repair or delete
# the link.
$destChecked = @{}
# The refusal text depends on the phase: P5 runs before any write, while P9's
# record-temp re-walk runs after the 57 package files are written.
$nothingWritten = 'nothing was written'
$refusingBeforeWrite = 'refusing before any write'
function Get-DestinationAttributes([string]$Path, [int]$Code = 23) {
  try { return [IO.File]::GetAttributes($Path) }
  catch {
    $inner = $_.Exception.InnerException
    if (($inner -is [IO.FileNotFoundException]) -or ($inner -is [IO.DirectoryNotFoundException])) { return $null }
    Stop-Step $Code ("destination path cannot be inspected: {0} ({1}); {2}" -f $Path, $_.Exception.Message, $nothingWritten)
  }
}
function Assert-DestinationPath([string]$Path, [string]$Root, [int]$Code = 23) {
  $full = [IO.Path]::GetFullPath($Path)
  if ($Root) {
    $prefix = $Root.TrimEnd([IO.Path]::DirectorySeparatorChar) + [IO.Path]::DirectorySeparatorChar
    if (-not $full.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)) {
      Stop-Step $Code ("destination path leaves the target boundary: {0}; {1}" -f $full, $nothingWritten)
    }
  }
  $components = New-Object System.Collections.Generic.List[string]
  $cursor = $full
  while ($cursor) {
    $components.Insert(0, $cursor)
    $parent = [IO.Path]::GetDirectoryName($cursor)
    if (-not $parent -or $parent -eq $cursor) { break }
    $cursor = $parent
  }
  foreach ($component in $components) {
    $key = $component.ToLowerInvariant()
    if ($destChecked.ContainsKey($key)) {
      if (-not $destChecked[$key]) { break }
      continue
    }
    $attrs = Get-DestinationAttributes $component $Code
    if ($null -eq $attrs) { $destChecked[$key] = $false; break }
    $destChecked[$key] = $true
    if ($attrs -band [IO.FileAttributes]::ReparsePoint) {
      $kind = 'reparse point'
      $target = ''
      $item = Get-Item -LiteralPath $component -Force -ErrorAction SilentlyContinue
      if ($item) {
        if ($item.LinkType) { $kind = $item.LinkType }
        if ($item.Target) { $target = ' -> ' + (@($item.Target) -join ', ') }
      }
      Stop-Step $Code ("destination reparse point ({0}{1}): {2}; {3}" -f $kind, $target, $component, $refusingBeforeWrite)
    }
  }
}

# Verify mode repeats the P5a containment walk read-only, before P7. A junction,
# symbolic link or other reparse point on the target chain or any of the 57
# destination paths is refused at exit 1 (an unusable target); the message names
# the exact path and link type, and nothing is written, followed or hashed.
if ($Verify) {
  $destChecked.Clear()
  Assert-DestinationPath $Tgt $null 1
  foreach ($rel in $package) {
    Assert-DestinationPath (Join-Path $Tgt ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)) $Tgt 1
  }
  Assert-SourcePackage 21
}

# VERIFY - read-only; skips P5/P6 and continues at P7
if (-not $Verify) {
  # P5a - destination containment. A junction, symbolic link or other reparse point
  # on the way to a write can redirect it outside the target, so every component of
  # every intended destination path, the target chain and the install-record path is
  # inspected before a directory is created or a byte is written. Any reparse point
  # and any path that cannot be inspected stops the run (exit 23). The check reads
  # attributes only: it never follows, repairs or deletes the link.
  # P5 - source path validation runs before any destination check or write.
  Assert-SourcePackage 21
  # P5b - run the containment preflight before the destination is enumerated or any
  # directory is created. The target chain is walked from the volume root, so a
  # linked target root or ancestor is refused rather than followed.
  Assert-DestinationPath $Tgt $null
  foreach ($rel in $package) {
    Assert-DestinationPath (Join-Path $Tgt ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)) $Tgt
  }
  # P5b2 - after the containment/reparse preflight, so a linked target or ancestor is
  # refused at 23 before anything is followed. A regular file at a package parent
  # path (e.g. a file named tools) would stop P6 from creating that directory, so it
  # is refused at 20 before any write.
  foreach ($rel in $package) {
    $parts = $rel -split '/'
    $walk = $Tgt
    for ($i = 0; $i -lt $parts.Count - 1; $i++) {
      $walk = Join-Path $walk $parts[$i]
      if (Test-Path -LiteralPath $walk) {
        if (-not (Test-Path -LiteralPath $walk -PathType Container)) {
          Stop-Step 20 ("destination parent path exists and is not a directory: {0} (for {1}); nothing was written" -f $walk, $rel)
        }
      } else { break }
    }
  }
  $recordExistedAtPreflight = $false
  if ($RecordPath) {
    $RecordPath = [IO.Path]::GetFullPath($RecordPath)
    Assert-DestinationPath $RecordPath $null
    # P9 keeps an existing record only when it was already a regular file here.
    # A record that appears later is refused at 24, never silently skipped.
    $recordExistedAtPreflight = Test-Path -LiteralPath $RecordPath -PathType Leaf
    if ($AllowExistingRecord -and (Test-Path -LiteralPath $RecordPath) -and
        -not (Test-Path -LiteralPath $RecordPath -PathType Leaf)) {
      Stop-Step 24 ("install record path is not a regular file: {0}; -AllowExistingRecord only keeps an existing record file, nothing was written" -f $RecordPath)
    }
    # The record must not be one of the installer's own outputs: P6 would create it
    # and P9 would then treat a package file as an existing record and exit 0
    # without a receipt (the C7 outcome through a different door).
    $recordFull = $RecordPath.TrimEnd([IO.Path]::DirectorySeparatorChar)
    $recordPrefix = $recordFull + [IO.Path]::DirectorySeparatorChar
    foreach ($rel in $package) {
      $packageFull = [IO.Path]::GetFullPath((Join-Path $Tgt ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)))
      if ([string]::Equals($recordFull, $packageFull, [StringComparison]::OrdinalIgnoreCase) -or
          $packageFull.StartsWith($recordPrefix, [StringComparison]::OrdinalIgnoreCase)) {
        Stop-Step 24 ("install record path overlaps a package output: {0}; nothing was written" -f $RecordPath)
      }
      # The reverse direction: a record path nested under a package output can never
      # be written - its ancestor is a package file - so P9 would fail late at 25.
      # Refuse it here, at 24, before the copy.
      if ($recordFull.StartsWith($packageFull + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
        Stop-Step 24 ("install record path overlaps a package output (nested under {0}): {1}; nothing was written" -f $packageFull, $RecordPath)
      }
    }
  }
  # P5d - non-skill destinations are preflighted before any write. An existing guide
  # or manifest leaf must be byte-identical to the pinned source; a differing file or
  # a non-file at that path stops at 20 with zero package files written. The startup
  # files keep their own exit-22 rule just below.
  foreach ($rel in $package) {
    if ($rel -clike '.claude/skills/*') { continue }
    if ($rel -in 'AGENTS.md','CLAUDE.md') { continue }
    $dst = Join-Path $Tgt ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)
    if (Test-Path -LiteralPath $dst) {
      if (-not (Test-Path -LiteralPath $dst -PathType Leaf)) {
        Stop-Step 20 ("non-skill destination exists and is not a regular file: {0}; nothing was written" -f $rel)
      }
      $srcHash = Get-FileSha256 (Join-Path $Src ($rel -replace '/', [IO.Path]::DirectorySeparatorChar))
      if ((Get-FileSha256 $dst) -ne $srcHash) {
        Stop-Step 20 ("non-skill destination differs from the pinned source: {0}; nothing was written" -f $rel)
      }
    }
  }
  # P5c - the install record is the receipt for THIS run. An existing path at
  # -RecordPath would let P9 skip the receipt silently (the C7 footgun: exit 0 with
  # package files installed and no fresh record), so the run stops here, before the
  # first package write, unless the caller explicitly asks to resume an identical
  # install and keep the existing record.
  if ($RecordPath -and -not $AllowExistingRecord -and (Test-Path -LiteralPath $RecordPath)) {
    Stop-Step 24 "install record already exists: $RecordPath; nothing was written. Pass -AllowExistingRecord to resume an identical install and leave the existing record unchanged"
  }
  foreach ($rel in $skillDirs) {
    $dst = Join-Path $Tgt ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)
    if (-not (Test-Path -LiteralPath $dst)) { continue }
    $existing = @(Get-ChildItem -LiteralPath $dst -Recurse -Force -File -ErrorAction Stop)
    foreach ($file in $existing) {
      $candidate = $file.FullName.Substring($Tgt.Length + 1).Replace('\','/')
      if ($candidate -cnotin $package) { Stop-Step 20 "existing skill directory holds a file outside the package: $candidate" }
      $sourceHash = Get-FileSha256 (Join-Path $Src ($candidate -replace '/', [IO.Path]::DirectorySeparatorChar))
      if ((Get-FileSha256 $file.FullName) -ne $sourceHash) { Stop-Step 31 "existing installed file differs from the pinned source: $candidate" }
    }
  }
  foreach ($rel in 'AGENTS.md','CLAUDE.md') {
    $dst = Join-Path $Tgt $rel
    if (Test-Path -LiteralPath $dst) {
      if ((Get-FileSha256 $dst) -ne (Get-FileSha256 (Join-Path $Src $rel))) { Stop-Step 22 "startup file differs: $dst" }
    }
  }

  # P6 - copy by allow-list only. Existing identical files are skipped, never
  # overwritten, so a partial install resumes instead of blocking every retry.
  foreach ($rel in $package) {
    $srcPath = Join-Path $Src ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)
    $dst = Join-Path $Tgt ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)
    $parent = Split-Path -Parent $dst
    if (-not (Test-Path -LiteralPath $parent)) { New-Item -ItemType Directory -Path $parent | Out-Null }
    if (Test-Path -LiteralPath $dst) {
      if ((Get-FileSha256 $dst) -eq (Get-FileSha256 $srcPath)) { continue }
      if ($rel -cnotin 'AGENTS.md','CLAUDE.md') { Stop-Step 20 "$dst appeared after P5 and differs from the pinned source" }
      Stop-Step 22 "startup file changed during the copy: $dst"
    }
    Copy-Item -LiteralPath $srcPath -Destination $dst -ErrorAction Stop
  }
}
# P6 has completed: a later refusal must say the package copy is complete instead
# of claiming that nothing was written.
$nothingWritten = 'the package copy is complete; no record was written'
$refusingBeforeWrite = 'refusing after the package copy; no record was written'

# P7 - eval material, scoped to the 21 installed skill directories. A directory
# named evals is caught as well as the eval files. Unrelated files elsewhere in
# the target are outside the install and are neither read nor rejected.
foreach ($dir in $skillDirs) {
  $full = Join-Path $Tgt ($dir -replace '/', [IO.Path]::DirectorySeparatorChar)
  # A missing skill directory is a P8 closure finding (exit 30), not a P7 crash:
  # Get-ChildItem on an absent directory would throw first, which would turn a
  # verify run over an incomplete target into an undocumented exit 1.
  if (-not (Test-Path -LiteralPath $full -PathType Container)) { continue }
  $bad = @(Get-ChildItem -LiteralPath $full -Recurse -Force -ErrorAction Stop |
    Where-Object { $_.Name -in 'evals','evals.json','trigger-evals.json' })
  if ($bad.Count) { Stop-Step 30 "eval material present: $($bad[0].FullName)" }
}

# P8 - closure, pins, siblings, forbidden material and the independent aggregate.
$rows = New-Object System.Collections.Generic.List[object]
$missing = @($package | Where-Object {
  -not (Test-Path -LiteralPath (Join-Path $Tgt ($_ -replace '/', [IO.Path]::DirectorySeparatorChar)) -PathType Leaf)
})
if ($missing.Count) { Stop-Step 30 "missing $($missing.Count) of 57: $($missing[0])" }

$extra = @()
foreach ($dir in $skillDirs) {
  $full = Join-Path $Tgt ($dir -replace '/', [IO.Path]::DirectorySeparatorChar)
  foreach ($file in @(Get-ChildItem -LiteralPath $full -Recurse -Force -File -ErrorAction Stop)) {
    $candidate = $file.FullName.Substring($Tgt.Length + 1).Replace('\','/')
    if ($candidate -cnotin $package) { $extra += $candidate }
  }
}
if ($extra.Count) { Stop-Step 30 "file outside the package in an installed skill directory: $($extra[0])" }

$installedSkillFiles = 0
foreach ($dir in $skillDirs) {
  $full = Join-Path $Tgt ($dir -replace '/', [IO.Path]::DirectorySeparatorChar)
  $installedSkillFiles += @(Get-ChildItem -LiteralPath $full -Recurse -Force -File -ErrorAction Stop).Count
}
if ($installedSkillFiles -ne 45) { Stop-Step 30 "installed skill files: $installedSkillFiles, expected 45 (57 paths minus the 2 startup files, minus 9 guides, minus the manifest)" }

foreach ($rel in $package) {
  $dst = Join-Path $Tgt ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)
  $bytes = [IO.File]::ReadAllBytes($dst)
  if ((Get-CrCount $bytes) -ne 0) { Stop-Step 31 "CRLF bytes in $rel - the aggregate and pins are LF-based" }
  $item = Get-Item -LiteralPath $dst -Force
  $rows.Add([pscustomobject]@{
    Path = $rel; Bytes = $item.Length; LF = (Get-LfCount $bytes); SHA256 = (Get-FileSha256 $dst)
  })
}
$ordered = @($rows | Sort-Object -Property Path -CaseSensitive)
# Ordinal sort: culture-aware ordering is not acceptable for the aggregate.
$paths = [string[]]@($ordered | ForEach-Object { $_.Path })
[Array]::Sort($paths, [System.StringComparer]::Ordinal)
$sb = New-Object System.Text.StringBuilder
$byPath = @{}
foreach ($r in $ordered) { $byPath[$r.Path] = $r }
foreach ($p in $paths) {
  $r = $byPath[$p]
  [void]$sb.Append(('{0}' -f $r.Path) + [char]9 + ('{0}' -f $r.Bytes) + [char]9 + ('{0}' -f $r.LF) + [char]9 + $r.SHA256 + [char]10)
}
$serialized = [Text.Encoding]::UTF8.GetBytes($sb.ToString())
$sha = [Security.Cryptography.SHA256]::Create()
try { $aggregate = ([BitConverter]::ToString($sha.ComputeHash($serialized))).Replace('-','').ToLowerInvariant() }
finally { $sha.Dispose() }
if ($rows.Count -ne $AggRows) { Stop-Step 31 "aggregate rows: $($rows.Count), expected $AggRows" }
if ($serialized.Length -ne $AggBytes) { Stop-Step 31 "serialized bytes: $($serialized.Length), expected $AggBytes" }
if ($aggregate -ne $AggSha) { Stop-Step 31 "aggregate $aggregate does not match the published $AggSha" }

$manifestPath = Join-Path $Src 'tools/skills-manifest.json'
try {
  $manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
} catch {
  Stop-Step 31 ("manifest could not be read or parsed: {0} ({1})" -f $manifestPath, $_.Exception.Message)
}
$manifestSourceRevision = [string]$manifest.source_revision
if ($manifestSourceRevision -notmatch '^[0-9a-f]{40}$') { Stop-Step 31 "manifest source_revision '$manifestSourceRevision' is not a 40-hex commit" }
$manifestPins = 0
foreach ($rel in ($package | Where-Object { $_ -like '.claude/skills/*/SKILL.md' })) {
  $skill = ($rel -split '/')[2]
  $entry = @($manifest.skills | Where-Object { $_.name -eq $skill })
  if ($entry.Count -ne 1) { Stop-Step 31 "no unique manifest entry for $skill" }
  $dst = Join-Path $Tgt ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)
  $text = [Text.Encoding]::UTF8.GetString([IO.File]::ReadAllBytes($dst)).Replace(([string][char]13 + [char]10), [string][char]10)
  $h = [Security.Cryptography.SHA256]::Create()
  try { $actual = ([BitConverter]::ToString($h.ComputeHash([Text.Encoding]::UTF8.GetBytes($text)))).Replace('-','').ToLowerInvariant() }
  finally { $h.Dispose() }
  if ($actual -ne $entry[0].sha256) { Stop-Step 31 "manifest pin mismatch: $rel" }
  $manifestPins++
}
# The manifest names the commit the package was built from; that revision must be
# an ancestor of the install pin, because a manifest cannot name the commit that
# contains it. A non-ancestor manifest revision is a pin mismatch (exit 31).
& git -C $Src merge-base --is-ancestor $manifestSourceRevision $PinCommit 2>$null
if ($LASTEXITCODE -ne 0) {
  Stop-Step 31 "manifest source revision $manifestSourceRevision is not an ancestor of the install pin $PinCommit"
}

$sourcePins = 0
foreach ($rel in ($package | Where-Object { $_ -notlike '.claude/skills/*/SKILL.md' })) {
  $dst = Join-Path $Tgt ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)
  $srcFile = Join-Path $Src ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)
  # In verify mode a source problem is a pre-write 21; after the P6 copy it is a
  # post-copy pin failure, so install mode reports 31 and keeps 21's documented
  # "nothing written" promise.
  $sourceCode = 31
  if ($Verify) { $sourceCode = 21 }
  if (-not (Test-Path -LiteralPath $srcFile -PathType Leaf)) { Stop-Step $sourceCode "missing source file: $srcFile; $nothingWritten" }
  try { $srcHash = Get-FileSha256 $srcFile } catch { Stop-Step $sourceCode ("source file could not be read: {0} ({1}); {2}" -f $srcFile, $_.Exception.Message, $nothingWritten) }
  if ((Get-FileSha256 $dst) -ne $srcHash) { Stop-Step 31 "source pin mismatch: $rel" }
  $sourcePins++
}
if ($manifestPins -ne 21 -or $sourcePins -ne 36) { Stop-Step 31 "pin counts $manifestPins/$sourcePins, expected 21/36" }

$siblingMissing = @()
foreach ($rel in ($package | Where-Object { $_ -like '.claude/skills/*' })) {
  $dst = Join-Path $Tgt ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)
  $text = Get-Content -LiteralPath $dst -Raw
  foreach ($m in [regex]::Matches($text, '\.\./([a-z0-9-]+)/SKILL\.md')) {
    $sibling = $m.Groups[1].Value
    if (-not (Test-Path -LiteralPath (Join-Path (Join-Path $Tgt '.claude\skills') (Join-Path $sibling 'SKILL.md')) -PathType Leaf)) {
      $siblingMissing += ('{0} links {1}/SKILL.md' -f (($rel -split '/')[2]), $sibling)
    }
  }
}
if ($siblingMissing.Count) { Stop-Step 32 "missing sibling SKILL.md: $($siblingMissing -join '; ')" }

if (-not $Sh) { Stop-Step 1 "no sh at any discovered location; install Git for Windows (it ships bin\sh.exe and usr\bin\sh.exe) or make a POSIX sh available, then re-run (or pass -Sh)" }
if (-not (Test-Path -LiteralPath $Sh -PathType Leaf)) { Stop-Step 1 "no sh at $Sh; install Git for Windows or make a POSIX sh available, then re-run (or pass -Sh)" }
$shOut = (& $Sh -c 'echo ok' 2>$null | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or $shOut -ne 'ok') { Stop-Step 1 "sh did not answer: $Sh; install Git for Windows or make a POSIX sh available, then re-run (or pass -Sh)" }

Write-Output ('P8: count_check=PASS installed={0} extra=0' -f $rows.Count)
Write-Output ('P8: manifest_pins=PASS {0}/{0}' -f $manifestPins)
Write-Output ('P8: source_pins=PASS {0}/{0}' -f $sourcePins)
Write-Output 'P8: siblings=PASS absent=0'
Write-Output 'P8: forbidden=PASS none'
if ($Verify) {
  Write-Output 'VERIFY: read-only run complete; 57 files verified; nothing written'
  exit 0
}
Write-Output ('P9: rows={0} serialized_bytes={1} aggregate={2} (matches the published value)' -f $rows.Count, $serialized.Length, $aggregate)
if ($RecordPath) {
  $RecordPath = [IO.Path]::GetFullPath($RecordPath)
  # P9 must not keep or write through a reparse point that was swapped in after
  # the preflight. The leaf's attributes are read, never followed, and the switch
  # does not authorise a link.
  $recordLeaf = Get-DestinationAttributes $RecordPath 24
  if ($recordLeaf -and ($recordLeaf -band [IO.FileAttributes]::ReparsePoint)) {
    Stop-Step 23 ("install record reparse point appeared after the preflight: {0}; {1}" -f $RecordPath, $nothingWritten)
  }
  if ($AllowExistingRecord -and $recordExistedAtPreflight -and
      (Test-Path -LiteralPath $RecordPath -PathType Leaf)) {
    Write-Output "P9: install record already present, left unchanged: $RecordPath"
  } else {
    $record = New-Object System.Text.StringBuilder
    $ownerName = (& git -C $Tgt config --local --get aegis.ownerName 2>$null)
    $ownerEmail = (& git -C $Tgt config --local --get aegis.ownerEmail 2>$null)
    $ownerPresent = 'absent - the P2 gate (exit 41) stops before any copy; values never recorded'
    if ($ownerName -and $ownerEmail) { $ownerPresent = 'present on both keys (values not recorded)' }
    elseif ($ownerName -or $ownerEmail) { $ownerPresent = 'incomplete - one key missing; the P2 gate (exit 41) stops before any copy; values never recorded' }
    $branch = (& git -C $Src symbolic-ref -q --short HEAD 2>$null)
    $headState = 'detached HEAD'
    if ($branch) { $headState = 'on branch ' + $branch }
    [void]$record.AppendLine('# Consumer install record - starter package v2')
    [void]$record.AppendLine('')
    [void]$record.AppendLine('- Source: ModernNomad-98/Project-Aegis at commit ' + $head + ' (tree ' + $tree + '), ' + $headState + ', clean.')
    [void]$record.AppendLine('- Manifest source revision: ' + $manifestSourceRevision + ' (an ancestor of the install pin; a manifest cannot name the commit that contains it, so it names an earlier commit by design)')
    [void]$record.AppendLine('- Installed: ' + (Get-Date -Format 'yyyy-MM-ddTHH:mm:ssK'))
    [void]$record.AppendLine('- Tools: PowerShell ' + $PSVersionTable.PSVersion.ToString() + '; ' + ((& git --version) -join '').Trim() + '; sh ' + $Sh)
    [void]$record.AppendLine('- Owner record: ' + $ownerPresent)
    [void]$record.AppendLine('- Install mode: ' + $Mode + ' (owner-stated; the P2 gate accepted it before the copy)')
    if ($Mode -ceq 'human-only') {
      [void]$record.AppendLine('- Agent commit: none made by this install; no Git identity was written. A later agent commit is re-gated by the same check.')
    } else {
      [void]$record.AppendLine('- Agent commit: only under the accepted non-owner identity, with current authority and a DCO Signed-off-by trailer on every commit.')
    }
    [void]$record.AppendLine('- Rows: 57; serialized bytes: ' + $serialized.Length + '; aggregate: ' + $aggregate)
    [void]$record.AppendLine('- Result: P5-P8 exit 0. A later mismatch in any row is a stop, not a warning.')
    [void]$record.AppendLine('- Section 3 discloses the non-resolving source-repo citations (docs/acceptance/scenario-a-runbook.md, the two docs/skills/coverage-map.json links, and the catalog''s source-only link targets) and the startup files'' Role A governance pointers; the advisor disclosure: the source catalog is not installed, so the advisor reports it as missing and gives only a provisional (non-definitive) shortlist; it is included as the README''s shortlist door and as the pointer to the source-only catalog; links from the nine copied guides to skills outside the package follow section 4.1 install-on-demand')
    [void]$record.AppendLine('')
    [void]$record.AppendLine('| Path (consumer-relative) | Bytes | LF | SHA-256 |')
    [void]$record.AppendLine('| --- | --- | --- | --- |')
    foreach ($pth in $paths) {
      $r = $byPath[$pth]
      [void]$record.AppendLine(('| {0} | {1} | {2} | {3} |' -f $r.Path, $r.Bytes, $r.LF, $r.SHA256))
    }
    $recordDir = Split-Path -Parent $RecordPath
    $recordTemp = $null
    # Atomic record write. A unique create-new temp leaf is written in the record's
    # own directory and renamed into place only once complete, so a pre-existing
    # <record>.tmp cannot be followed or truncated and a kill during this write
    # leaves either no record or the whole record - never a partial file at
    # -RecordPath. Directory creation is inside the same failure contract: any
    # failure stops at 25 (or at 24 if a record appeared during the run).
    try {
      if (-not (Test-Path -LiteralPath $recordDir -PathType Container)) {
        New-Item -ItemType Directory -Path $recordDir -ErrorAction Stop | Out-Null
      }
      $recordTemp = Join-Path $recordDir ([IO.Path]::GetFileName($RecordPath) + '.' + [guid]::NewGuid().ToString('N') + '.tmp')
      # Re-walk from the volume root: the P5a cache may remember an ancestor that
      # did not exist then, and the record directory has since been created.
      $destChecked.Clear()
      Assert-DestinationPath $recordTemp $recordDir 25
      $recordBytes = (New-Object Text.UTF8Encoding($false)).GetBytes($record.ToString())
      $recordStream = [IO.File]::Open($recordTemp, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
      try {
        $recordStream.Write($recordBytes, 0, $recordBytes.Length)
        $recordStream.Flush($true)
      } finally { $recordStream.Dispose() }
      [IO.File]::Move($recordTemp, $RecordPath, $false)
    } catch {
      if ($recordTemp -and (Test-Path -LiteralPath $recordTemp -PathType Leaf)) { Remove-Item -LiteralPath $recordTemp -Force -ErrorAction SilentlyContinue }
      if (Test-Path -LiteralPath $RecordPath -PathType Leaf) {
        Stop-Step 24 ("install record appeared during the run: {0}; the package copy is complete but no new record was written" -f $RecordPath)
      }
      Stop-Step 25 ("install record could not be written atomically: {0} ({1}); the package copy is complete but no record was written" -f $RecordPath, $_.Exception.Message)
    }
    Write-Output "P9: install record written: $RecordPath"
  }
}
Write-Output 'OK: 57 installed files; closure, pins, siblings, eval and aggregate checks passed'
exit 0
