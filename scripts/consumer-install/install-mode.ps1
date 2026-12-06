param(
  [Parameter(Mandatory)][string]$Tgt,
  [string]$Mode,
  [string]$OwnerAuthorization
)
# Published P2 install-mode gate for docs/consumer-starter-package.md (v2).
# Requires PowerShell 7 and Git. It reads the two identity records and the stated
# install mode; it writes nothing, makes no commit and changes no Git configuration.
# Exit codes: 0 accepted; 1 target unusable; 41 owner record missing or incomplete;
# 42 commit identity missing/unparsable, or an agent-commit attempt under the owner
# identity; 43 install mode or owner authorization not stated or not recognised.
$ErrorActionPreference = 'Stop'

function Stop-Gate([int]$Code, [string]$Message) {
  [Console]::Error.WriteLine(('exit {0}: {1}' -f $Code, $Message))
  exit $Code
}

$Tgt = [IO.Path]::GetFullPath($Tgt).TrimEnd([IO.Path]::DirectorySeparatorChar)
if (-not (Test-Path -LiteralPath $Tgt -PathType Container)) { Stop-Gate 1 "target not found: $Tgt" }
$null = (& git -C $Tgt rev-parse --git-dir 2>$null)
if ($LASTEXITCODE -ne 0) { Stop-Gate 1 "target is not a git repository: $Tgt" }

# P2.1 - state and validate the mode and the owner's authorization FIRST. The mode
# is a decision the human states before either identity record is read; the token
# is trimmed once and every later test uses that normalized value, so a padded
# token cannot take a branch its trimmed form would not.
$modeGiven = ''
if ($null -ne $Mode) { $modeGiven = $Mode.Trim() }
$authGiven = ''
if ($null -ne $OwnerAuthorization) { $authGiven = $OwnerAuthorization.Trim() }
if ($modeGiven -cnotin @('human-only', 'agent-commit')) {
  Stop-Gate 43 ("install mode not stated or not recognised: Will an agent commit in this repository, or will you commit yourself? State exactly one of -Mode human-only (you commit yourself) or -Mode agent-commit (an agent commits), and pass the owner's words as -OwnerAuthorization. Nothing was written.")
}
if (-not $authGiven) {
  Stop-Gate 43 "owner authorization missing: pass the owner's exact words that stated the mode as -OwnerAuthorization. Nothing was written."
}

# P2.2 - the owner record is read from --local only. Its values are not printed,
# except when the effective identity is reported as matching them at exit 42.
$ownerName  = ((& git -C $Tgt config --local --get aegis.ownerName)  2>$null | Out-String).Trim()
$ownerEmail = ((& git -C $Tgt config --local --get aegis.ownerEmail) 2>$null | Out-String).Trim()
if (-not $ownerName -or -not $ownerEmail) {
  [Console]::Error.WriteLine(@'
The starter package records who owns this repository, because every approval in
docs/project-state.md names the person who authorized it. No owner record exists in
this repository's local Git configuration.

Set it for this repository only (it is never committed):
  git config --local aegis.ownerName  "Your Name"
  git config --local aegis.ownerEmail "you@example.com"

These two keys are the record the startup gate reads before your first commit.
Your user.name and user.email are a different record: they sign the commits, and the
gate refuses a commit whose identity matches the owner on either name or email.

Then run the installation again. Nothing was changed by this attempt.
'@)
  exit 41
}

# P2.3 - the effective identity is whatever git var reports, from any scope.
$authorLine    = ((& git -C $Tgt var GIT_AUTHOR_IDENT)    2>$null | Out-String).Trim()
$committerLine = ((& git -C $Tgt var GIT_COMMITTER_IDENT) 2>$null | Out-String).Trim()
$rx = '^(.*) <([^>]*)> (\d+) ([+-]\d{4})$'
$author = $null
$committer = $null
if ($authorLine -match $rx) { $author = [pscustomobject]@{ Name = $Matches[1].Trim(); Email = $Matches[2].Trim() } }
if ($committerLine -match $rx) { $committer = [pscustomobject]@{ Name = $Matches[1].Trim(); Email = $Matches[2].Trim() } }
if ($null -eq $author -or $null -eq $committer -or
    -not $author.Name -or -not $author.Email -or -not $committer.Name -or -not $committer.Email) {
  $identityHint = 'set user.name and user.email in a scope git var reads (or the GIT_AUTHOR_* and GIT_COMMITTER_* variables) and re-run'
  if ($modeGiven -ceq 'human-only') {
    Stop-Gate 42 ("commit identity missing or unparsable: git var GIT_AUTHOR_IDENT and GIT_COMMITTER_IDENT must each report 'Name <email> <epoch> <tz>'. This human-only install makes no commit and needs no agent commit, but P2 still measures the effective identity so its owner-match report is accurate; $identityHint. Nothing was written.")
  }
  Stop-Gate 42 ("commit identity missing or unparsable: git var GIT_AUTHOR_IDENT and GIT_COMMITTER_IDENT must each report 'Name <email> <epoch> <tz>'; $identityHint. Nothing was written.")
}
# The startup gate's own check is exact equality on either name or email (section 8.1).
$matchFields = @()
if ($author.Name -ceq $ownerName) { $matchFields += ('author name "{0}"' -f $author.Name) }
if ($author.Email -ceq $ownerEmail) { $matchFields += ('author email "{0}"' -f $author.Email) }
if ($committer.Name -ceq $ownerName) { $matchFields += ('committer name "{0}"' -f $committer.Name) }
if ($committer.Email -ceq $ownerEmail) { $matchFields += ('committer email "{0}"' -f $committer.Email) }
$ownerMatch = $matchFields.Count -gt 0

# P2.4 - the mode decides which identity is acceptable. A human-only install makes
# no commit; an agent-commit route keeps the unchanged non-owner requirement.
if ($ownerMatch -and ($modeGiven -ceq 'agent-commit')) {
  $matched = $matchFields -join '; '
  [Console]::Error.WriteLine(('matched={0}' -f $matched))
  [Console]::Error.WriteLine(('author={0} <{1}>' -f $author.Name, $author.Email))
  [Console]::Error.WriteLine(('committer={0} <{1}>' -f $committer.Name, $committer.Email))
  [Console]::Error.WriteLine(('Git reports this repository''s commit identity as matching the recorded owner on {0}. Will an agent commit in this repository, or will you commit yourself?' -f $matched))
  exit 42
}
if ($modeGiven -ceq 'human-only') {
  $ownerFlag = 'no'
  if ($ownerMatch) { $ownerFlag = 'yes' }
  Write-Output ('P2: mode=human-only owner_match={0} identity=not-recorded install_commit=none identity_mutation=none' -f $ownerFlag)
  Write-Output 'P2: accepted; this install makes no commit and changes no Git configuration; a later agent commit is re-gated by this same check'
  exit 0
}
Write-Output ('P2: mode=agent-commit owner_match=no identity={0} <{1}>' -f $author.Name, $author.Email)
Write-Output 'P2: accepted; every agent commit additionally needs current commit authority and a DCO Signed-off-by trailer'
exit 0
