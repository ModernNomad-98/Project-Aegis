# Manual setup: the Aegis setup preference, without an agent

**Status:** source-library documentation. This page is **manual and opt-in**. It is not package content, not an installation route, and not copied by the starter package; it is not covered by the install record or its aggregate. The `aegis-setup` skill it describes is **MANUAL-ONLY** and is not installed by the starter package (its section 4.1). This page is for a human: no agent may start it, run it, or record the opt-in for you. **MANUAL-ONLY is a policy, not an enforcement gate:** section 5 explains the host-discovery risk and the one-file copy that avoids it.

**Applies to:** the starter package at pin `7563dc15c8bceb473ab129c534e312b9cc684ea2` — the [57-file install: 21 skills, 45 skill-directory files, 2 startup files, 9 path guides and the manifest](consumer-starter-package.md#2-the-57-files-21-skills-2-startup-files-9-path-guides-and-the-manifest). The skill's saved-state writer is tested only on one Windows account, one local checkout and Windows PowerShell 5.1; this page itself has not been run end to end. Nothing on this page installs, verifies or repairs Aegis.

## 1. What this is, and what it is not

This page is a by-hand route to two things:

1. copy the one preference-only file, or the three or four allowed files of the `aegis-setup` skill, and
2. save one **Aegis-only** preference for one checkout, using the skill's own script.

It is not:

- an install, a verify or a repair - the starter package's section 7 is the install procedure;
- a helper, a provider, a model connection or a credential;
- a saved authorization - `selected` is a preference, not `verified`;
- a package file - it is a source-library `docs/` page, and copying it is not part of the install.

The saved preference itself writes only under `%LOCALAPPDATA%`; the opt-in records are documentation you write in your repository. It does not route work, grant a tool, or measure token savings.

## 2. Before you start: dependencies and checks

The page is optional. Do it only after the starter install has reached **CP6** (the install record is written and the aggregate matches). The install is complete without it. This page does not create `docs/project-state.md`, so it can be done before or after the starter's CX-FT1 exercise.

| Dependency | Why it is needed | Check | Expected |
| --- | --- | --- | --- |
| Windows | The saved-state writer refuses non-Windows (`$env:OS -ne 'Windows_NT'`) | `$env:OS` | `Windows_NT` |
| Windows PowerShell 5.1 | The writer refuses PowerShell 7 by design | `$PSVersionTable.PSEdition` and `$PSVersionTable.PSVersion` | `Desktop`, version `5.1` (major 5, minor 1 or later) |
| Product folder | The preference is keyed to this checkout; the writer refuses a drive root | `Test-Path -LiteralPath $TGT`; `(Get-Item -LiteralPath $TGT).PSIsContainer`; not the drive root | `True`; a directory below the root |
| Drive-letter path | UNC, namespace, rooted-relative and drive-relative spellings get different keys or are refused | `$TGT -match '^[A-Za-z]:[\\/](?![\\/])'` | `True` |
| No redirect on the product path | Junctions, symlinks and redirected cloud folders are refused | walk `$TGT` and its parents for `ReparsePoint`; the section 5 block also walks the destination's existing ancestors | none |
| Pinned helper clone | The files must be the pin's bytes | `git -C $SRC rev-parse HEAD` | `7563dc15c8bceb473ab129c534e312b9cc684ea2` |
| Clean clone | A modified clone can change the bytes | `git -C $SRC status --porcelain=v1 --untracked-files=no` | empty (tracked files) |
| Source files (one for the preference-only path; three required, one optional for the skill copy) | Wrong bytes produce a wrong copy | `Get-Item.Length` and `Get-FileHash` | the sizes and SHA-256 values in section 5; a missing optional self-test is a NOTE, not a STOP |
| Destination absent | The installer's rule is never overwrite; section 5 refuses any existing destination | `Test-Path $DST`; if present, stop and use section 12 | absent (even an identical copy is refreshed through section 12, never overwritten in place) |
| `%LOCALAPPDATA%` | The state path is chosen from it | `[Environment]::GetFolderPath('LocalApplicationData')` | a non-empty existing path |
| State outside the checkout | The writer refuses state inside the checkout | compare the state path with `$TGT` | state is outside |
| `-ExecutionPolicy Bypass` allowed | Host policy can block the script | run section 7; a block is reported, not repaired | the save works, or it is reported unavailable |
| Git (clone and pin verification) | The copy and save steps do not call Git, but section 2 checks the clone pin and tracked state | `Get-Command git` | a version; if Git is absent, the file hashes are the fallback |

Replace `$SRC` and `$TGT` in the block with your own paths. Run this block in the **Windows PowerShell 5.1** window you will use for the saved-state steps. It prints `OK`/`STOP` lines, does not modify tracked source files and writes no preference. If any line starts with `STOP`, fix it and run the block again; do not copy or save.

~~~powershell
$ErrorActionPreference = 'Stop'
$SRC = 'C:\aegis-install\source'
$TGT = 'C:\work\my-product'
$preferenceOnly = $false   # set to $true if you will copy only scripts\selection.ps1 (section 5.1)
$global:fail = New-Object System.Collections.ArrayList

function Show-Check([bool]$ok, [string]$name, [string]$detail) {
    if ($ok) { Write-Host ("OK   " + $name) }
    else {
        Write-Host ("STOP " + $name + " - " + $detail)
        [void]$global:fail.Add($name)
    }
}

Show-Check ($env:OS -eq 'Windows_NT') 'Windows' 'this page is Windows-only'
Show-Check (($PSVersionTable.PSEdition -eq 'Desktop') -and ($PSVersionTable.PSVersion.Major -eq 5) -and ($PSVersionTable.PSVersion.Minor -ge 1)) 'Windows PowerShell 5.1 window' ("this window is " + $PSVersionTable.PSEdition + " " + $PSVersionTable.PSVersion + "; open powershell.exe")
Show-Check ($TGT -match '^[A-Za-z]:[\\/](?![\\/])') 'drive-letter product path' ("not a drive-letter path: " + $TGT)

$tgtExists = Test-Path -LiteralPath $TGT
Show-Check $tgtExists 'product folder exists' ("not found: " + $TGT)
if ($tgtExists) {
    Show-Check ((Get-Item -LiteralPath $TGT).PSIsContainer) 'product folder is a directory' ("not a directory: " + $TGT)
    $full = [IO.Path]::GetFullPath($TGT).TrimEnd('\')
    $root = [IO.Path]::GetPathRoot($full).TrimEnd('\')
    Show-Check (-not $full.Equals($root, [StringComparison]::OrdinalIgnoreCase)) 'product folder is below the drive root' 'choose a checkout folder, not a drive root'
    $part = [IO.DirectoryInfo]([IO.Path]::GetFullPath($TGT))
    $redirect = $false
    while ($null -ne $part) {
        if (($part.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { $redirect = $true; break }
        $part = $part.Parent
    }
    Show-Check (-not $redirect) 'no redirect on the product path' 'use the physical folder, not a junction, symlink or redirected cloud folder'
}

$git = Get-Command git -ErrorAction SilentlyContinue
$srcExists = Test-Path -LiteralPath $SRC
Show-Check $srcExists 'pinned helper clone exists' ("not found: " + $SRC)
if ($srcExists -and $null -ne $git) {
    $head = & git -C $SRC rev-parse HEAD 2>$null
    Show-Check (($LASTEXITCODE -eq 0) -and ($head -eq '7563dc15c8bceb473ab129c534e312b9cc684ea2')) 'clone is at the package pin' ("HEAD is " + $head)
    $dirty = & git -C $SRC status --porcelain=v1 --untracked-files=no 2>$null
    Show-Check (($LASTEXITCODE -eq 0) -and (-not $dirty)) 'clone has no changes to tracked files' 'a modified clone can change the bytes; re-clone or restore it'
} elseif ($srcExists -and $null -eq $git) {
    Write-Host 'NOTE Git is not available; the clone pin cannot be checked. The file hashes below still verify the bytes.'
}

$files = @(
    [pscustomobject]@{ Rel='SKILL.md'; Bytes=8260; Sha='d82bbbfca59944f6eb04cd9ab2127e89c67e6a59d58902d518a6c7f5c8a84f13'; Optional=$false },
    [pscustomobject]@{ Rel='references\state-contract.md'; Bytes=2500; Sha='545eca18d37bc287ab9f7ee81b8b5406689c72125c10702f7ffad2fab9965ba7'; Optional=$false },
    [pscustomobject]@{ Rel='scripts\selection.ps1'; Bytes=10173; Sha='eae30c39d61c6bf35961326b3301b44a18ba508eb38b83bf4eb9aef5f028e174'; Optional=$false },
    [pscustomobject]@{ Rel='scripts\test-selection.ps1'; Bytes=7381; Sha='65c13b21da854acf10831782033cc43f2cfcd0e72e26ec8de117db6f1cedccd9'; Optional=$true }
)
foreach ($f in $files) {
    if ($preferenceOnly -and $f.Rel -ne 'scripts\selection.ps1') { continue }
    $p = Join-Path $SRC ('.claude\skills\aegis-setup\' + $f.Rel)
    $exists = Test-Path -LiteralPath $p -PathType Leaf
    if ((-not $exists) -and $f.Optional) {
        Write-Host ("NOTE optional source " + $f.Rel + " is absent; the three-file copy is still complete.")
    } else {
        Show-Check $exists ("source " + $f.Rel) ("missing: " + $p)
        if ($exists) {
            $len = (Get-Item -LiteralPath $p).Length
            $sha = (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()
            Show-Check ($len -eq $f.Bytes) ("size " + $f.Rel) ("expected " + $f.Bytes + ", found " + $len)
            Show-Check ($sha -eq $f.Sha) ("sha256 " + $f.Rel) ("expected " + $f.Sha + ", found " + $sha)
        }
    }
}

$local = [Environment]::GetFolderPath('LocalApplicationData')
Show-Check ((-not [string]::IsNullOrWhiteSpace($local)) -and (Test-Path -LiteralPath $local)) 'user-local application data' 'the saver cannot choose a state path'
if ($tgtExists -and (-not [string]::IsNullOrWhiteSpace($local))) {
    $state = [IO.Path]::Combine($local, 'ProjectAegis', 'setup', 'v1')
    $fullTarget = [IO.Path]::GetFullPath($TGT).TrimEnd('\')
    $fullState = [IO.Path]::GetFullPath($state).TrimEnd('\')
    $inside = $fullState.Equals($fullTarget, [StringComparison]::OrdinalIgnoreCase) -or $fullState.StartsWith($fullTarget + '\', [StringComparison]::OrdinalIgnoreCase)
    Show-Check (-not $inside) 'state is outside the checkout' 'move the product folder; the saver refuses a state path inside the checkout'
}

$DST = Join-Path $TGT '.claude\skills\aegis-setup'
$dstExists = Test-Path -LiteralPath $DST
if ($dstExists) {
    Write-Host 'STOP destination already exists: compare the hashes in section 6; use section 12 before copying. Section 5 never overwrites.'
    [void]$global:fail.Add('destination is absent')
}

if ($global:fail.Count -eq 0) {
    Write-Host ''
    Write-Host 'OK: all dependency checks passed. Continue at section 3 (opt in).'
} else {
    Write-Host ''
    Write-Host ("STOP: " + $global:fail.Count + " dependency check(s) failed. Do not copy or save. Fix them and run this block again.")
}
~~~

**What the block does not prove.** It does not prove that host policy allows `-ExecutionPolicy Bypass`, and it does not write or read a preference. Those are tested by section 7; if the host blocks the script, report the save as unavailable and do not change machine policy. The block leaves `$ErrorActionPreference = 'Stop'` in that window; reset it to `'Continue'` when you are done, or use a fresh window. For the preference-only one-file path, set `$preferenceOnly = $true` at the top: the block then checks the pin and `scripts/selection.ps1` without requiring the two skill files you will not copy.

## 3. Opt in, in your own folder

The default is **not opted in**. The starter install is complete without this page. If you do not want the preference, stop here; nothing is missing.

Before you copy anything, write your decision in **your product repository**. This is the explicit opt-in. A record written by an agent, or inferred from the fact that the files exist, is not an opt-in.

**Required: the opt-in decision. Do not create `docs/project-state.md` for this page.** Record the dated decision in your consumer authority register, `docs/consumer-authority-register.md` (create it if it does not exist), or in a decision log your repository already keeps. The decision must say that you opted in to the optional manual `aegis-setup` preference for this checkout, that the copy is outside the starter package, and that it configures no helper, provider or authority. The starter's first-task exercise (`CX-FT1`) requires `docs/project-state.md` to be absent before it runs; this optional page must not pre-empt that safety check. The consumer authority register is not one of the two files that exercise reserves ([starter page](consumer-starter-package.md#the-first-useful-task--cx-ft1-described-not-executed)); creating it does not pre-empt the exercise. If your repository already keeps `docs/project-state.md` for real product work, you may record the decision there instead; never create that file just for this page. A template:

~~~text
DECISION (date): Opted in to the optional manual aegis-setup preference.
Scope: this checkout only; outside the starter package.
Files: the one-file preference copy (scripts/selection.ps1), or the three required skill files (20,933 B), or all four (28,314 B), from pin 7563dc15.
Product HEAD: <the commit of this checkout, or no commit yet>.
Saved state: %LOCALAPPDATA%\ProjectAegis\setup\v1, Aegis-only, preference only.
No provider, helper, credential, install or authority is configured.
~~~

**Only if you want the setup conversation: the manual-only invocation record.** Before you say the phrase in section 10, add one append-only entry to `docs/consumer-authority-register.md`. The Aegis manual-only policy requires the actor identity, the exact skill name, the reason, the named trigger, the task/scope, the date, and the exact head/commit where the authorization references a code tree. The policy is installed at `.claude/skills/human-approval-boundary/references/consumer-manual-only-policy.md`; the one-page contract is in the source library at [docs/consumer-contract-manual-only.md](consumer-contract-manual-only.md). For this page, *adopted* means the policy file is present and your repository has recorded its acceptance, for example in `docs/consumer-authority-register.md`; installing the file alone is not an acceptance record. If you have not adopted that policy, do not invoke the skill at all; the file and script steps on this page are complete without it and do not invoke the skill. The opt-in decision above and this invocation record can be the same register file, but they are separate entries.

| Register field | What to write |
| --- | --- |
| Actor identity | the named human who opted in |
| Exact skill name | `aegis-setup` |
| Reason | save an Aegis-only preference for this checkout |
| Named trigger | the exact phrase `Help me set up Aegis` or `Help me change my Aegis setup` |
| Task/scope | this checkout; setup preference only |
| Date | the date of the record |
| Source pin | `7563dc15c8bceb473ab129c534e312b9cc684ea2` (the Aegis library pin this page copies from) |
| Product HEAD | the exact commit of your product repository at the time of this record, or `no commit yet` |
| Policy | cites the manual-only policy and the one-page contract |

The skill remains **MANUAL-ONLY**. If an AI assistant is reading this page, stop: the human must perform the steps and record the opt-in.

## 4. Which shell, for which job

| Job | Shell | Why |
| --- | --- | --- |
| Install the starter package (P2 gate, P5-P9; [section 7](consumer-starter-package.md#7-the-install-procedure)) | **PowerShell 7** (`pwsh`) | The install harness is a PowerShell 7 artifact; its control flow is its exit codes. This page does not replace it. |
| This page's file checks and copies | **Either** PowerShell 7 or Windows PowerShell 5.1; **recommended 5.1** | `[IO.File]::Copy`, `New-Item`, `Get-ChildItem` and `Get-FileHash` exist in both; using 5.1 avoids a window switch before the saved-state step. |
| Save, read or repair the preference | **Windows PowerShell 5.1 only** (`powershell.exe`) | `selection.ps1` throws `Saved-state commands are supported on Windows PowerShell 5.1 only.` when `$PSVersionTable.PSEdition -ne 'Desktop'` or `$env:OS -ne 'Windows_NT'` (currently `selection.ps1:163-165`; check the script if it has moved). |
| Optional self-test of the saver | **Windows PowerShell 5.1** (recommended) | `test-selection.ps1` uses synthetic temporary directories and calls `powershell` for one check. |

Section 2's dependency block is **Windows PowerShell 5.1 only**; sections 5, 5.1 and 6 run in either shell, and sections 7 and 8 need 5.1. The starter page's dependency row says "PowerShell 7 for the scripted procedure; PowerShell 5.1 for interactive inspection only". That row is about the **install harness**, not this saver. The two scripts are different: the harness needs 7; the saver needs 5.1. Do not paste the install harness into a 5.1 session (its `exit` closes the window), and do not run the saver with `pwsh -File`.

## 5. Copy the allowed files - not the folder

The source skill directory at the pin contains six files, **34,525 B** total. Copying the directory copies two eval fixtures (`evals/evals.json` and `evals/trigger-evals.json`, **6,211 B**) that the starter package never ships. Do not copy the directory. The sizes and SHA-256 values below were re-measured at pin `7563dc15c8bceb473ab129c534e312b9cc684ea2`; this table is the canonical copy for this page.

**MANUAL-ONLY is a policy, not an enforcement gate.** The skill declares `disable-model-invocation: true`, but a host that scans `.claude/skills/` can still list or auto-select a copied `SKILL.md` unless the host honors that declaration. If you only want the saved preference, use the **one-file path** in section 5.1: it copies `scripts/selection.ps1` and no `SKILL.md`, so there is no `SKILL.md` for the host to load; a host that keys discovery on the folder name is still a residual risk. If you copy the skill, check whether your host has a disable setting (for example `disable-model-invocation` or an equivalent deny list) and add `aegis-setup`; otherwise treat the discovery risk as residual and yours to accept. The three-file copy is only needed if you also want the setup conversation in section 10; the one-file copy is enough to save the preference.

| File at the pin | Bytes | SHA-256 | Copy? |
| --- | --- | --- | --- |
| `SKILL.md` | 8,260 | `d82bbbfca59944f6eb04cd9ab2127e89c67e6a59d58902d518a6c7f5c8a84f13` | **Required for the skill copy**; not needed for the one-file path |
| `references/state-contract.md` | 2,500 | `545eca18d37bc287ab9f7ee81b8b5406689c72125c10702f7ffad2fab9965ba7` | **Required for the skill copy**; not needed for the one-file path |
| `scripts/selection.ps1` | 10,173 | `eae30c39d61c6bf35961326b3301b44a18ba508eb38b83bf4eb9aef5f028e174` | **Required for both paths** |
| `scripts/test-selection.ps1` | 7,381 | `65c13b21da854acf10831782033cc43f2cfcd0e72e26ec8de117db6f1cedccd9` | Optional (self-test) |
| `evals/evals.json` | 4,367 | not copied | **Never** |
| `evals/trigger-evals.json` | 1,844 | not copied | **Never** |

- One file (preference only): **10,173 B**.
- Three required skill files: **20,933 B**.
- Three required plus the optional self-test: **28,314 B** (the four installable files).
- Six files: **34,525 B** - do not copy this set; the two evals are **6,211 B** of it.
- 20,933 + 7,381 = 28,314; 28,314 + 6,211 = 34,525.

Copy from the **pinned helper clone** (the install procedure's `$SRC`), not from an arbitrary checkout. If the clone is at another revision, the bytes may differ; stop. If the install clone is gone, re-create it with the [P3 clone step](consumer-starter-package.md#7-the-install-procedure) and check out the pin there; this page does not clone, install or repair anything.

~~~powershell
$ErrorActionPreference = 'Stop'
$SRC = 'C:\aegis-install\source'
$TGT = 'C:\work\my-product'
$SRC = (Resolve-Path -LiteralPath $SRC -ErrorAction Stop).ProviderPath
$DST = Join-Path $TGT '.claude\skills\aegis-setup'
$copySelfTest = $true   # optional; set to $false to copy only the three required skill files

$blocked = $false
$fullTgt = [IO.Path]::GetFullPath($TGT).TrimEnd('\')
$root = [IO.Path]::GetPathRoot($fullTgt).TrimEnd('\')
if (($TGT -notmatch '^[A-Za-z]:[\\/](?![\\/])') -or $fullTgt.Equals($root, [StringComparison]::OrdinalIgnoreCase)) {
    Write-Host 'STOP: product path must be an absolute drive-letter path below the drive root.'
    $blocked = $true
}
if (-not (Test-Path -LiteralPath $TGT -PathType Container)) {
    Write-Host ("STOP: product folder not found: " + $TGT)
    $blocked = $true
}

$probe = $DST
while ($probe -and (-not (Test-Path -LiteralPath $probe))) {
    $parent = Split-Path -Parent $probe
    if (-not $parent) { break }
    $probe = $parent
}
while ($probe) {
    $item = Get-Item -LiteralPath $probe -Force
    if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
        Write-Host ("STOP: destination path uses a redirect: " + $probe)
        $blocked = $true
        break
    }
    $parent = $item.Parent
    if ($null -eq $parent) { break }
    $probe = $parent.FullName
}

if ((-not $blocked) -and (Test-Path -LiteralPath $DST)) {
    Write-Host 'STOP: the destination already exists. Compare the hashes; do not overwrite. See section 12.'
    $blocked = $true
}

if (-not $blocked) {
    $files = @(
        [pscustomobject]@{ Rel='SKILL.md'; Bytes=8260 },
        [pscustomobject]@{ Rel='references\state-contract.md'; Bytes=2500 },
        [pscustomobject]@{ Rel='scripts\selection.ps1'; Bytes=10173 }
    )
    $selfTestSource = Join-Path $SRC '.claude\skills\aegis-setup\scripts\test-selection.ps1'
    if ($copySelfTest) {
        if (Test-Path -LiteralPath $selfTestSource) {
            $files += [pscustomobject]@{ Rel='scripts\test-selection.ps1'; Bytes=7381 }
        } else {
            Write-Host 'NOTE optional self-test is absent from the source; continuing with the three required files.'
        }
    }
    $missing = @($files | Where-Object {
        -not (Test-Path -LiteralPath (Join-Path $SRC ('.claude\skills\aegis-setup\' + $_.Rel)) -PathType Leaf)
    })
    if ($missing.Count -gt 0) {
        Write-Host ("STOP: required source file(s) missing: " + (($missing | ForEach-Object { $_.Rel }) -join ', '))
        $blocked = $true
    }
}
if (-not $blocked) {
    New-Item -ItemType Directory -ErrorAction Stop -Path (Join-Path $DST 'references'), (Join-Path $DST 'scripts') | Out-Null
    foreach ($f in $files) {
        $srcPath = Join-Path $SRC ('.claude\skills\aegis-setup\' + $f.Rel)
        $dstPath = Join-Path $DST $f.Rel
        [IO.File]::Copy($srcPath, $dstPath, $false)
    }
    $copied = @(Get-ChildItem -LiteralPath $DST -Recurse -File -Force)
    $bytes = ($copied | Measure-Object -Property Length -Sum).Sum
    $expectedBytes = ($files | Measure-Object -Property Bytes -Sum).Sum
    if (($copied.Count -eq $files.Count) -and ($bytes -eq $expectedBytes)) {
        Write-Host ("Copied " + $copied.Count + " files (" + $bytes + " B); count and total bytes match. Section 6 verifies hashes.")
    } else {
        Write-Host ("STOP: copied " + $copied.Count + " files (" + $bytes + " B); expected " + $files.Count + " files and " + $expectedBytes + " B. See section 6.")
    }
}
~~~

The block sets `$ErrorActionPreference = 'Stop'` and passes `-ErrorAction Stop` to `New-Item`; the copy uses `[IO.File]::Copy($src, $dst, $false)`, which throws on a missing source or an existing destination. A failed directory creation or copy therefore stops the block instead of printing success. It checks every required source and the optional self-test before it creates a directory, so a missing source does not leave a partial copy. It prints the number of files and bytes it actually copied and compares them with the set you chose. Set `$copySelfTest = $false` at the top to copy only the three required skill files (**20,933 B**); the success line then reports 3 files and 20,933 B. If a copy itself fails, the block prints no success line; the destination may contain a partial copy. Compare it with section 6, remove every file you copied, and follow section 12's verified-empty removal before you run section 5 or 5.1 again; section 5 never writes into an existing destination. The block also refuses a missing product folder, an existing destination, and a redirected destination path: it walks the destination's existing ancestors for `ReparsePoint`.

### 5.1 Preference-only: copy one file

If you only need the saved preference in sections 7 and 8, copy just the saver. This creates no `SKILL.md`; the host has no `SKILL.md` to load, though a host that keys discovery on the folder name is a residual risk.

~~~powershell
$ErrorActionPreference = 'Stop'
$SRC = 'C:\aegis-install\source'
$TGT = 'C:\work\my-product'
$SRC = (Resolve-Path -LiteralPath $SRC -ErrorAction Stop).ProviderPath
$DST = Join-Path $TGT '.claude\skills\aegis-setup'
$source = Join-Path $SRC '.claude\skills\aegis-setup\scripts\selection.ps1'
$saver = Join-Path $DST 'scripts\selection.ps1'

$blocked = $false
$fullTgt = [IO.Path]::GetFullPath($TGT).TrimEnd('\')
$root = [IO.Path]::GetPathRoot($fullTgt).TrimEnd('\')
if (($TGT -notmatch '^[A-Za-z]:[\\/](?![\\/])') -or $fullTgt.Equals($root, [StringComparison]::OrdinalIgnoreCase)) {
    Write-Host 'STOP: product path must be an absolute drive-letter path below the drive root.'
    $blocked = $true
}
$probe = $DST
while ($probe -and (-not (Test-Path -LiteralPath $probe))) {
    $parent = Split-Path -Parent $probe
    if (-not $parent) { break }
    $probe = $parent
}
while ($probe) {
    $item = Get-Item -LiteralPath $probe -Force
    if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
        Write-Host ("STOP: destination path uses a redirect: " + $probe)
        $blocked = $true
        break
    }
    $parent = $item.Parent
    if ($null -eq $parent) { break }
    $probe = $parent.FullName
}

if ((-not $blocked) -and (-not (Test-Path -LiteralPath $TGT -PathType Container))) {
    Write-Host ("STOP: product folder not found: " + $TGT)
    $blocked = $true
}
if ((-not $blocked) -and (Test-Path -LiteralPath $DST)) {
    Write-Host 'STOP: the destination already exists. Use section 12 to remove a copy you made; section 5 does not write into an existing destination.'
    $blocked = $true
}
if ((-not $blocked) -and (-not (Test-Path -LiteralPath $source -PathType Leaf))) {
    Write-Host ("STOP: source not found: " + $source)
    $blocked = $true
}
if (-not $blocked) {
    New-Item -ItemType Directory -ErrorAction Stop -Path (Join-Path $DST 'scripts') | Out-Null
    [IO.File]::Copy($source, $saver, $false)
    $bytes = (Get-Item -LiteralPath $saver).Length
    Write-Host ("Copied 1 file (" + $bytes + " B); section 6 checks its size and hash.")
}
~~~

`scripts/selection.ps1` is standalone: it reads no `SKILL.md`, `references/state-contract.md` or eval file at runtime, so the one-file copy is sufficient for sections 7 and 8. The three-file copy is for the setup conversation. This block performs the same destination-ancestor redirect walk as section 5; section 2's dependency checks are still required for the pin and product path. To add the skill conversation later, remove the one-file copy through section 12, then run the three-file block above.

The copy does **not** change the install record, its aggregate, the package row count or any exit code. It is outside the package by construction: the `.claude/skills/aegis-setup` directory is not in the installed package row set, and the page is not a package row. The installer's own verify (`-Verify`) checks the installed 57-row package, not this added directory; the copy is outside the package row set. That is a static reading of the installer's P8 package check, not a run of `-Verify`.

## 6. Check the copy

Run in either shell (5.1 recommended). This block lists the copied entries and fails on any file or directory outside the allowed set, including an eval fixture or an empty extra directory:

~~~powershell
$TGT = 'C:\work\my-product'
$DST = Join-Path $TGT '.claude\skills\aegis-setup'
if (Test-Path -LiteralPath $DST -PathType Container) {
    $DST = (Resolve-Path -LiteralPath $DST).ProviderPath.TrimEnd('\')
}
$allowed = @('SKILL.md','references\state-contract.md','scripts\selection.ps1','scripts\test-selection.ps1')
$allowedDirs = @('references','scripts')
if (-not (Test-Path -LiteralPath $DST -PathType Container)) {
    Write-Host ("STOP: destination not found: " + $DST)
} else {
    $present = @(Get-ChildItem -LiteralPath $DST -Recurse -File -Force)
    $present | Select-Object FullName, Length
    $extra = @($present | Where-Object {
        $rel = $_.FullName.Substring($DST.Length).TrimStart([char]92)
        $allowed -notcontains $rel
    })
    $extraDirs = @(Get-ChildItem -LiteralPath $DST -Recurse -Directory -Force | Where-Object {
        $rel = $_.FullName.Substring($DST.Length).TrimStart([char]92)
        $allowedDirs -notcontains $rel
    })
    $required = @('SKILL.md','references\state-contract.md','scripts\selection.ps1')
    $missingRequired = @($required | Where-Object { -not (Test-Path -LiteralPath (Join-Path $DST $_) -PathType Leaf) })
    $saverOnly = ($present.Count -eq 1) -and (@($present | Where-Object { $_.FullName -eq (Join-Path $DST 'scripts\selection.ps1') }).Count -eq 1)
    if ($extra.Count -gt 0) {
        Write-Host ("STOP: " + $extra.Count + " file(s) outside the allowed set; remove only those and follow section 12 before redoing section 5 or 5.1:")
        $extra | ForEach-Object { Write-Host ("  " + $_.FullName) }
    } elseif ($extraDirs.Count -gt 0) {
        Write-Host ("STOP: " + $extraDirs.Count + " director(y/ies) outside the allowed set; remove only those and follow section 12 before redoing section 5 or 5.1:")
        $extraDirs | ForEach-Object { Write-Host ("  " + $_.FullName) }
    } elseif ($saverOnly) {
        Write-Host ("OK: one preference-only file present (allowed-set check only); run the one-file hash check directly below before using it.")
    } elseif ($missingRequired.Count -gt 0) {
        Write-Host ("STOP: missing required file(s): " + ($missingRequired -join ', ') + ". See section 5.")
    } else {
        Write-Host ("OK: " + $present.Count + " allowed files present (allowed-set check only); run the hash check below.")
    }
}
~~~

Expected: three or four files, with the lengths 8,260; 2,500; 10,173; and, if you copied it, 7,381; or one file (`scripts/selection.ps1`, 10,173) for the preference-only path. An `evals.json` or `trigger-evals.json` file, or an unexpected directory, means the copy is not the allowed set; the block prints `STOP` and names it. To refresh, remove every file you copied (including the allowed ones) and every unexpected entry, then follow section 12 before redoing section 5 or 5.1.

If you used the preference-only one-file path, check the saver directly:

~~~powershell
$saver = 'C:\work\my-product\.claude\skills\aegis-setup\scripts\selection.ps1'
$expected = 'eae30c39d61c6bf35961326b3301b44a18ba508eb38b83bf4eb9aef5f028e174'
$actual = (Get-FileHash -LiteralPath $saver -Algorithm SHA256).Hash.ToLowerInvariant()
if ($actual -eq $expected) { Write-Host 'OK: saver hash matches the pin.' } else { Write-Host ("STOP: saver hash " + $actual + " does not match " + $expected + ".") }
~~~

If you copied the three or four skill files, compare the hashes:

~~~powershell
$DST = 'C:\work\my-product\.claude\skills\aegis-setup'
$check = @(
    [pscustomobject]@{ Path='SKILL.md'; Sha='d82bbbfca59944f6eb04cd9ab2127e89c67e6a59d58902d518a6c7f5c8a84f13'; Optional=$false },
    [pscustomobject]@{ Path='references\state-contract.md'; Sha='545eca18d37bc287ab9f7ee81b8b5406689c72125c10702f7ffad2fab9965ba7'; Optional=$false },
    [pscustomobject]@{ Path='scripts\selection.ps1'; Sha='eae30c39d61c6bf35961326b3301b44a18ba508eb38b83bf4eb9aef5f028e174'; Optional=$false },
    [pscustomobject]@{ Path='scripts\test-selection.ps1'; Sha='65c13b21da854acf10831782033cc43f2cfcd0e72e26ec8de117db6f1cedccd9'; Optional=$true }
)
$bad = 0
foreach ($c in $check) {
    $p = Join-Path $DST $c.Path
    if (Test-Path -LiteralPath $p -PathType Leaf) {
        $h = (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($h -eq $c.Sha) { Write-Host ("OK   " + $c.Path) }
        else { Write-Host ("STOP " + $c.Path + ": expected " + $c.Sha + ", found " + $h); $bad++ }
    } elseif ($c.Optional) {
        Write-Host ("OPTIONAL " + $c.Path + ": not copied")
    } else {
        Write-Host ("STOP " + $c.Path + ": missing"); $bad++
    }
}
if ($bad -eq 0) {
    Write-Host 'OK: every required file matches; the optional self-test is either matching or absent.'
} else {
    Write-Host ("STOP: " + $bad + " file(s) failed. Do not use this copy; re-copy from the pin.")
}
~~~

A missing optional `scripts/test-selection.ps1` prints `OPTIONAL`, not `STOP`; a present optional file with a wrong hash prints `STOP`. That is the three-file path: three required files match and the optional self-test is reported absent. If a required hash differs, the source was not at the pin or a file was edited; re-copy from the pin. Do not edit the bytes to match the hash.

Expected `eae30c39d61c6bf35961326b3301b44a18ba508eb38b83bf4eb9aef5f028e174`; if it differs, the source was not at the pin. A one-file copy has no `SKILL.md`, so sections 7 and 8 still work; a host that keys discovery on the folder name is a residual risk.

Optional self-test (only if you copied `scripts/test-selection.ps1`; 5.1; uses synthetic temp directories and does not touch your preference):

~~~powershell
$TGT = 'C:\work\my-product'
Set-Location -LiteralPath $TGT -ErrorAction Stop
$test = Join-Path $TGT '.claude\skills\aegis-setup\scripts\test-selection.ps1'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File $test
~~~

A pass prints one line beginning `PASS:` and ending `selection assertions`. If it fails, stop; the copy is not the pin's testable set.

## 7. Save the preference (Windows PowerShell 5.1 only)

Open **Windows PowerShell 5.1** (`powershell.exe`), not PowerShell 7 (`pwsh`). The script path is the same for the one-file preference copy and the skill copy; no `SKILL.md` is needed for sections 7 and 8. Then:

~~~powershell
Set-Location -LiteralPath 'C:\work\my-product' -ErrorAction Stop
$aegisProjectRoot = (Resolve-Path -LiteralPath .).ProviderPath
$saver = Join-Path $aegisProjectRoot '.claude\skills\aegis-setup\scripts\selection.ps1'
if ((Get-Location).ProviderPath -ne $aegisProjectRoot) { throw 'Not in the product folder.' }
powershell.exe -NoProfile -ExecutionPolicy Bypass -File $saver -Action select -ProjectRoot $aegisProjectRoot
~~~

`-ExecutionPolicy Bypass` applies only to that spawned `powershell.exe` process; it is not a machine-policy change.

**Expected output.** One JSON object. The exact property names are `Status`, `Path` and `Record`; the record fields are lowercase:

~~~json
{
  "Status": "selected",
  "Path": "C:\\Users\\<you>\\AppData\\Local\\ProjectAegis\\setup\\v1\\<64-hex-key>.json",
  "Record": {
    "schema_version": 1,
    "project_key": "<64-hex-key>",
    "choice": "aegis-only",
    "state": "selected",
    "selected_at_utc": "2026-12-09T00:00:00.000Z",
    "updated_at_utc": "2026-12-09T00:00:00.000Z",
    "setup_completed_at_utc": "2026-12-09T00:00:00.000Z",
    "evidence_version": "package-2"
  }
}
~~~

Your values and timestamps will differ. `evidence_version` is `package-2` in this writer; it is a schema value, not the 57-file package count.

**Where it is saved.** `%LOCALAPPDATA%\ProjectAegis\setup\v1\<key>.json`. The key is the lowercase SHA-256 of the uppercase normalized absolute checkout path. A moved or renamed checkout has a different key and starts unselected. The state is per Windows account and per checkout; there is no sync across computers. You may also see `<key>.lock`; the writer takes a bounded per-project lock and leaves the lock file. The lock is the open exclusive handle, not the file's existence, so a leftover lock file does not block a later run; if another writer is active, retry after it finishes.

**If it fails:** see section 11. A failed write is not completion, and a malformed prior record is not overwritten silently.

## 8. Read it back

In the same 5.1 window and folder:

~~~powershell
$TGT = 'C:\work\my-product'
Set-Location -LiteralPath $TGT -ErrorAction Stop
$aegisProjectRoot = (Resolve-Path -LiteralPath .).ProviderPath
$saver = Join-Path $aegisProjectRoot '.claude\skills\aegis-setup\scripts\selection.ps1'
if ((Get-Location).ProviderPath -ne $aegisProjectRoot) { throw 'Not in the product folder.' }
powershell.exe -NoProfile -ExecutionPolicy Bypass -File $saver -Action status -ProjectRoot $aegisProjectRoot
~~~

Expected: the same JSON with `Status: selected` and the same `selected_at_utc`. If you have not selected yet, `Status` is `unselected` and `Record` is `null`; that is the ordinary behavior, not an error.

To change the preference back to Aegis-only, run `-Action select` again. It keeps the original `selected_at_utc` when replacing a valid record and sets new `updated_at_utc` and `setup_completed_at_utc` values.

Only after an explicit human decision to repair a corrupt or unknown record, run:

~~~powershell
$TGT = 'C:\work\my-product'
Set-Location -LiteralPath $TGT -ErrorAction Stop
$aegisProjectRoot = (Resolve-Path -LiteralPath .).ProviderPath
$saver = Join-Path $aegisProjectRoot '.claude\skills\aegis-setup\scripts\selection.ps1'
if ((Get-Location).ProviderPath -ne $aegisProjectRoot) { throw 'Not in the product folder.' }
powershell.exe -NoProfile -ExecutionPolicy Bypass -File $saver -Action repair -ProjectRoot $aegisProjectRoot
~~~

Repair refuses a valid record (`Record is valid; use select.`) and refuses when no record exists (`No record needs repair.`). Do not delete a corrupt record by hand.

## 9. What is not configured

The saved preference is only a preference. It does **not**:

- install, verify or repair Aegis;
- configure a local or online helper (both remain unavailable);
- connect a provider, model or service, or request a credential;
- authorize a tool, agent, model or routing hook;
- measure or claim token savings;
- change the starter package, its install record or its aggregate.

`selected` is not `verified`. `verified` requires separate host proof and is not emitted by this writer. The four choices are reproduced below from the table in `SKILL.md`; the skill is the authority, and this copy is checked against it.

| Choice | Why consider it and benefit | Tradeoff, cost and availability |
| --- | --- | --- |
| **Aegis only** | Use the current skills with the existing assistant now; no helper setup or maintenance. | No claimed helper benefit or measured savings. No extra helper fee; existing assistant costs and its usual task-text processing still apply. **Only completable choice today.** |
| **Aegis plus a local helper** | A future decision service on this computer could keep the text it handles local. | Separate installation, machine-fit checks, testing and maintenance; hardware, electricity and time costs are unknown. The existing assistant still processes the rest of the coding workflow, so this would not make it fully offline. **Unavailable today.** |
| **Aegis plus an online helper** | A future remote decision service could avoid running that helper on this computer. | Selected task text would go to a separately reviewed destination; account/terms, credential, connection and maintenance would need review. Any extra service fee is unknown; existing assistant costs remain. **Unavailable today; do not request a credential.** |
| **Help me choose** | Get guidance if the terms or tradeoffs are unclear. | This is a conversation path, not another setup or a saved selection; it adds no helper fee. Recommend the available Aegis-only path, then ask one simple preference question. |

## 10. Optional: the setup conversation

Everything the preference does, you can do by hand on this page. The `aegis-setup` skill adds the conversation - the four choices explained, one recommendation, one question - not the capability.

If you want the conversation, and only if you have adopted the manual-only policy and recorded the manual-only invocation in section 3, say exactly:

> Help me set up Aegis

or, to change it:

> Help me change my Aegis setup

The skill is **MANUAL-ONLY**. A model must not auto-apply, preload, chain or simulate it. A copied `SKILL.md` can still be listed or selected by a host that does not enforce the declaration; section 5 explains the host disable check and the one-file alternative. If the host cannot prove the human invocation, the named trigger, the current pin or the override record (where the policy applies), the skill is not applied; if in doubt, do not run it. If you have not adopted the manual-only policy, do not invoke the skill at all. On another operating system, the conversation may show the four choices, but saved-state support is unverified/unavailable.

## 11. If something goes wrong

| What you see | What it means | What to do |
| --- | --- | --- |
| `Saved-state commands are supported on Windows PowerShell 5.1 only.` | You ran `selection.ps1` with `pwsh` (or directly in a 7 session), or not on Windows. | Run the `powershell.exe -File` command in section 7. Do not change machine policy. |
| `Project path must be an ordinary absolute local drive path.` | The path is UNC, a namespace path, rooted-relative or drive-relative. | Use a drive-letter path such as `C:\work\my-product`. |
| `Project path must name a checkout directory.` | The path is a drive root. | Choose the checkout folder below the root. |
| `Project path uses a redirect; choose its physical directory.` | The checkout or an ancestor is a junction, symlink or redirected cloud folder. | Use the physical path, or move the checkout. |
| `Project directory does not exist.` | The path is wrong or the folder was removed. | Fix the path; do not create a placeholder. |
| `State path cannot be inside the checkout.` | `%LOCALAPPDATA%` is inside your checkout (for example, the checkout is under `AppData`). | Move the product folder out of `%LOCALAPPDATA%`. |
| `State path uses a redirect.` | The state directory or an ancestor is a reparse point. | Fix the `%LOCALAPPDATA%` path; do not follow a redirect. |
| `State path must be an ordinary absolute local drive path.` | `%LOCALAPPDATA%` is a UNC or namespace path. | Use a local account profile; if the host forces a UNC path, report the save as unavailable. |
| `State path must name a directory below the drive root.` | `%LOCALAPPDATA%` resolves to a drive root. | Report the save as unavailable; do not change the profile. |
| `Selection record is invalid or unsupported; choose 'Help me change my Aegis setup' to repair it. ...` | The record is corrupt, has unknown fields or an unsupported choice. | Read section 8; use `-Action repair` only after an explicit human decision. Do not delete it by hand. |
| `Selection record path is occupied by a directory; inspect it manually before selecting again.` | A directory sits where the record file belongs. | Inspect it manually; do not delete it blindly. |
| `Selection record is a redirect; repair it manually.` | The record path is a reparse point. | Inspect it manually; do not follow it. |
| `Another setup writer is active; retry later.` | Another process holds the per-project lock. | Wait and retry; do not delete the lock file. |
| `User-local application data path is unavailable.` | Windows did not return a `%LOCALAPPDATA%` path. | Stop; report the save as unavailable. |
| A host-policy error from `-ExecutionPolicy Bypass` | Host policy blocks the script. | Report the save as unavailable; do not change machine policy. |

If the argument count or order is wrong, the script throws an error containing its usage line: `Usage: selection.ps1 -Action status|select|repair -ProjectRoot <absolute checkout path>`. Use the exact four-argument form in section 7.

The skill's own stop conditions apply: without deliberate invocation it stops before the state writer; a helper request stops at "unavailable" and offers Aegis-only; a failed save stops before any completion claim.

## 12. Refresh, or stop using it

**Refresh.** The copy is a snapshot; later starter-package re-pins do not update it. Compare the one, three or four hashes in section 6 with the pin (the optional `scripts/test-selection.ps1` is compared only if present). If every present file matches, nothing is needed. If one differs, stop and decide: the copy is a snapshot you added, so you may remove every file you copied, then remove the now-empty `scripts`, `references` and `aegis-setup` directories, and re-run section 5 or 5.1, whichever path you used. Or copy the new files to a temporary folder and compare before deciding. This page does not overwrite automatically, and section 5 refuses any existing destination; the empty-directory removal is what makes the refresh path satisfiable. If a failed copy left only allowed files, remove those files first; this page does not delete them for you.

Remove every file you copied (including the allowed ones), then check that no file remains:

~~~powershell
$TGT = 'C:\work\my-product'
$DST = Join-Path $TGT '.claude\skills\aegis-setup'
$blocked = $false
$probe = $DST
while ($probe -and (-not (Test-Path -LiteralPath $probe))) {
    $parent = Split-Path -Parent $probe
    if (-not $parent) { break }
    $probe = $parent
}
while ($probe) {
    $item = Get-Item -LiteralPath $probe -Force
    if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
        Write-Host ("STOP: destination path uses a redirect: " + $probe)
        $blocked = $true
        break
    }
    $parent = $item.Parent
    if ($null -eq $parent) { break }
    $probe = $parent.FullName
}
if ($blocked) {
    Write-Host 'STOP: removal refused because the destination path uses a redirect.'
} elseif (-not (Test-Path -LiteralPath $DST)) {
    Write-Host 'Nothing to remove: the destination does not exist.'
} elseif (-not (Test-Path -LiteralPath $DST -PathType Container)) {
    Write-Host 'STOP: a file occupies the aegis-setup path; inspect and remove it manually. This block removes only the directory copy.'
} else {
    $left = @(Get-ChildItem -LiteralPath $DST -Recurse -File -Force)
    $left | Select-Object FullName
    if ($left.Count -eq 0) {
        Remove-Item -LiteralPath (Join-Path $DST 'scripts') -ErrorAction SilentlyContinue
        Remove-Item -LiteralPath (Join-Path $DST 'references') -ErrorAction SilentlyContinue
        Remove-Item -LiteralPath $DST -ErrorAction SilentlyContinue
        if (Test-Path -LiteralPath $DST) {
            Write-Host 'STOP: a directory remains because it is not empty; inspect it and remove only the material you added.'
        } else {
            Write-Host 'Removed the empty aegis-setup directories; section 5 or 5.1 can run again.'
        }
    } else {
        Write-Host 'STOP: files remain; remove every file you copied, then run this check again.'
    }
}
~~~

`Remove-Item` here has no `-Recurse`; if a directory is not empty, it refuses. Do not add `-Recurse` or `-Force` to `Remove-Item` (the `Get-ChildItem -Force` above only reveals hidden files). If a directory refuses to be removed, inspect it and remove only the material you added.

**Stop using it.** Before you remove the copy, note the exact `<key>.json` path from section 7's output if you may want to revoke or repair the preference later: sections 7 and 8 need the script, so run them first or re-copy the script afterward. Then remove every file you copied (one, three or four files in `.claude\skills\aegis-setup`; remove no other files), and use the same empty-directory check above. The preference is outside the checkout, at `%LOCALAPPDATA%\ProjectAegis\setup\v1\<key>.json`; it is inert without the script. The script has no unselect or clear action, so the saved record remains until you remove it; to revoke the preference, remove the `<key>.json` path you noted. Before removing it, verify the path is under `%LOCALAPPDATA%\ProjectAegis\setup\v1\` and ends in a 64-character lowercase hex `.json`; if it does not, do not delete it. Do not delete a corrupt record by hand; a corrupt record needs the script, so re-copy it and use the explicit repair path in section 8. Removing the copy does not change the install, its record or its aggregate.

## 13. Limits and what is not claimed

- **One tested host.** The saved-state writer's test evidence is one Windows account, one local checkout and Windows PowerShell 5.1. Other Windows builds, other accounts, other operating systems, mapped drives, substituted drives and short-name aliases are not claimed.
- **No sync, no helper, no provider.** There is no state sync across computers, no helper installed, no provider connection, no credential and no measured token saving.
- **Preference only.** `selected` is not authority and not `verified`.
- **Not an install.** This page does not install, verify or repair Aegis; the starter package's section 7 is the install procedure, and a run that does not use this page is complete.
- **Not package content.** This page is a source-library `docs/` page. It is not one of the package rows, it is not copied by the install, and it is not covered by the install record or its aggregate.
- **Optional self-test.** `scripts/test-selection.ps1` is optional to copy. Its absence is a NOTE, not a failure; a present copy is checked by section 6, and the self-test is run only if you copied it.
- **One-file path.** The preference-only copy is `scripts/selection.ps1` only (10,173 B). It saves the preference and gives the host no `SKILL.md` to load; a host that keys discovery on the folder name is a residual risk. It does not add the setup conversation.
- **No required `docs/project-state.md` write.** This page's default opt-in record is the consumer authority register; it never creates `docs/project-state.md`, so it does not pre-empt the CX-FT1 exercise. If your repository already has that file for real product work, you may record the decision there instead (section 3).
- **Execution status.** This page itself has not been run end to end: no dry run and no unaided-human check has been recorded. That is UNRUN, not a pass. A later recorded run would be evidence; this page makes no run claim.
