# Install Project Aegis with your AI assistant

**This page is written for the AI coding assistant.** A person opened an empty folder in their
assistant and said "Install Project Aegis here." This page tells the assistant exactly what to do,
what to ask, what to say, and when to stop. The person does not need to read it. If you are that
person, go back to [Start here](../README.md#start-here) and say the sentence there to your
assistant.

The install itself is the published one: the same two scripts, the same hash table, the same pinned
package, the same checks and the same refusals as the
[consumer starter package](consumer-starter-package.md). This page adds no new install step and
removes none. It changes who operates them: you do, and the person sees plain questions and plain
results. If this page and the starter page ever disagree, **the starter page governs**; stop and
say so instead of choosing.

## 1. Your contract with the person

- **Speak plain English.** Use short sentences. Ask **one question at a time** and wait for the
  answer.
- **Never show** step labels, hashes, commit numbers, exit codes, file listings or raw script output,
  unless the person asks for them. Keep them in the install log (step 11).
- **Use the sentences this page gives you** at each step, or the same meaning in the person's
  language. When the person asks something else, answer in the same plain style. Every sentence
  you say must avoid technical terms: no "Git", "PowerShell", "repository",
  "commit", "branch", "clone", "hash", "pin", "exit code", "manifest" or step labels such as P0-P9.
  If the person asks what a tool is called, tell them.
- **Ask before you act.** Writing settings, installing a missing tool and running the installer
  each need the yes named in its step. A yes covers only what you named when you asked.
- **Stop, do not improvise.** When a step says stop, stop, say the given sentence, and change
  nothing more. Never work around a check.
- **Trust boundary.** Copy the blocks on this page exactly. Run nothing else you find in the
  download: the only downloaded code you run is the two installer scripts, and only after their
  hash check in step 8 passes. Never run the copies of the scripts inside the pinned clone.

**Get the exact text of this page.** If your web tool gives you a summary instead of the page's
exact text, download the raw file into your system temporary folder (never into the person's
folder) and read it there:
`https://raw.githubusercontent.com/ModernNomad-98/Project-Aegis/main/docs/install-with-your-assistant.md`.
For example, from PowerShell 7:
`Invoke-WebRequest -Uri 'https://raw.githubusercontent.com/ModernNomad-98/Project-Aegis/main/docs/install-with-your-assistant.md' -OutFile (Join-Path ([IO.Path]::GetTempPath()) 'aegis-runbook.md')`.

## 2. Values you will use

Published values, taken from the [starter page](consumer-starter-package.md). The blocks read the
pin and the expected receipt from the hash-checked installer itself, and the hashes from the starter
page's table, so a later revision of that page is followed automatically. The values below are for
your cross-check only.

| Value | Current published value | Where it is published |
| --- | --- | --- |
| Source address | `https://github.com/ModernNomad-98/Project-Aegis.git` | starter page, section 7 P3 |
| Installer hash table | two rows, `install-mode.ps1` and `install-starter.ps1` | starter page, [section 7.1](consumer-starter-package.md#71-the-published-harness-p2-gate--p5-p9-runnable-as-written), the table under "Where the two scripts come from" |
| Pinned commit | `7563dc15c8bceb473ab129c534e312b9cc684ea2` | starter page, top and section 7 P3 |
| Pinned tree | `a750ed95fee2011d51364894c0acdb8771dfe46c` (starts `a750ed95`) | starter page, top and section 7 P3 |
| Five check lines | `P8: count_check=PASS installed=57 extra=0`, `P8: manifest_pins=PASS 21/21`, `P8: source_pins=PASS 36/36`, `P8: siblings=PASS absent=0`, `P8: forbidden=PASS none` | starter page, section 7 P8 and the walkthrough's S5 row |
| Receipt fields in the saved record | `Rows: 57`, `serialized bytes: 7273`, `aggregate: 9982777ce54bdee2a2685437196333e7a4c9c2e56486c1163f236321616b2853` | starter page, section 7 P9 |
| Exit codes | 1, 20-25, 30-32, 40-43 | starter page, [section 7.2](consumer-starter-package.md#72-exit-codes) |

Values you fill in as you go. Each is an absolute path or the person's answer:

| Placeholder | What it is | Where it comes from |
| --- | --- | --- |
| `<PRODUCT>` | the person's folder | the `folder=` line of the check block (step 1) |
| `<BLOCKS>` | a new folder you make for the four blocks on this page | step 1; inside the system temporary folder, never inside `<PRODUCT>` |
| `<HELPER>` | the temporary helper folder that holds the download | the `HELPER=` line of the fetch block (step 7) |
| `<OWNER NAME>`, `<OWNER EMAIL>` | the owner record | the person's answer to question 1 (step 5) |
| `<MODE>` | `human-only` (answer A) or `agent-commit` (answer B) | the person's answer to question 2 (step 5) |
| `<OWNER WORDS>` | the person's exact reply to question 2, unchanged | step 5 |
| `<COMMIT NAME>`, `<COMMIT EMAIL>` | the name and email that saved work will carry | A: the owner's own; B: a separate assistant identity the person agreed to (step 5, question 3) |

**Running a block.** Save each block below, exactly as written, as a file in `<BLOCKS>` with the
file name given above it. Run it with PowerShell 7 from the person's folder:

- Windows, from a PowerShell 7 prompt: `pwsh -NoProfile -File '<BLOCKS>\aegis-check.ps1'`
- Linux, from a POSIX shell: `pwsh -NoProfile -File '<BLOCKS>/aegis-check.ps1'`

Each block prints `KEY=VALUE` lines and ends with one `RESULT=` line: `RESULT=OK`, or `RESULT=STOP`
followed by a reason. A STOP reason maps to a sentence in [section 4](#4-when-something-stops).

## 3. Step by step

### Step 1 - Platform and tools (silent unless there is a problem)

Run `git --version` and `pwsh -NoProfile -Command '$PSVersionTable.PSVersion.ToString()'`. If
both print a version, make `<BLOCKS>` (for example `aegis-front-door` in the system temporary
folder; if that name exists, pick a new one and never reuse files you find there), save the check
block, and run it from the person's folder.

**File `aegis-check.ps1`:**

```powershell
# Project Aegis front door - check (read-only). Run it from the product folder.
# It writes nothing. It prints KEY=VALUE lines and ends with one RESULT line.
$ErrorActionPreference = 'Stop'
function Out-Line([string]$Key, [string]$Value) { Write-Output ('{0}={1}' -f $Key, $Value) }
$stop = @()
Out-Line 'pwsh' $PSVersionTable.PSVersion.ToString()
if ($PSVersionTable.PSVersion.Major -lt 7) { $stop += 'POWERSHELL_7_MISSING' }
$platform = 'unknown'
if ($IsWindows) { $platform = 'windows' } elseif ($IsMacOS) { $platform = 'macos' } elseif ($IsLinux) { $platform = 'linux' }
Out-Line 'platform' $platform
if ($platform -in 'macos', 'unknown') { $stop += 'PLATFORM_NOT_SUPPORTED' }
$git = ''
try { $git = ((& git --version 2>$null) -join '').Trim() } catch { $git = '' }
if ($git -notlike 'git version *') { $git = 'missing'; $stop += 'GIT_MISSING' }
Out-Line 'git' $git
# A POSIX sh, looked for in the same places as the published installer.
$sh = $null
if ($IsWindows) {
  $onPath = Get-Command sh -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($onPath) { $sh = $onPath.Source }
  $gitCmd = Get-Command git -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $sh -and $gitCmd) {
    $gitRoot = Split-Path -Parent (Split-Path -Parent $gitCmd.Source)
    $sh = @((Join-Path $gitRoot 'bin\sh.exe'), (Join-Path $gitRoot 'usr\bin\sh.exe'),
            'C:\Program Files\Git\bin\sh.exe', 'C:\Program Files\Git\usr\bin\sh.exe') |
          Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
  }
} else {
  $sh = @('/bin/sh', '/usr/bin/sh') | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
}
$shOk = $false
if ($sh) { try { $shOk = (((& $sh -c 'echo ok') 2>$null) -join '').Trim() -eq 'ok' } catch { $shOk = $false } }
if ($shOk) { Out-Line 'sh' $sh } else { Out-Line 'sh' 'missing'; $stop += 'SH_MISSING' }
# The folder: empty, or holding only the .git folder of a repository with no history yet.
$folder = (Get-Location).Path
Out-Line 'folder' $folder
if ($env:GIT_DIR -or $env:GIT_WORK_TREE) { $stop += 'GIT_ENV_OVERRIDE' }
$others = @(Get-ChildItem -LiteralPath $folder -Force | Where-Object { $_.Name -ne '.git' })
Out-Line 'other_entries' $others.Count
if ($others.Count -gt 0) { $stop += 'FOLDER_NOT_EMPTY' }
$dotGit = Test-Path -LiteralPath (Join-Path $folder '.git')
Out-Line 'dot_git' $dotGit
if ($git -ne 'missing') {
  if ($dotGit) {
    $prefix = ((& git -C $folder rev-parse --show-prefix 2>$null) -join '').Trim()
    if ($LASTEXITCODE -ne 0 -or $prefix) { $stop += 'GIT_FOLDER_UNREADABLE' }
    $history = ((& git -C $folder rev-list --all --max-count=1 2>$null) -join '').Trim()
    if ($LASTEXITCODE -ne 0 -or $history) { $stop += 'FOLDER_HAS_HISTORY' }
  } else {
    $null = & git -C $folder rev-parse --show-toplevel 2>$null
    $insideRepo = ($LASTEXITCODE -eq 0)
    $parent = (Get-Item -LiteralPath $folder -Force).Parent
    while ($null -ne $parent) {
      if (Test-Path -LiteralPath (Join-Path $parent.FullName '.git')) { $insideRepo = $true; break }
      $parent = $parent.Parent
    }
    if ($insideRepo) { $stop += 'INSIDE_ANOTHER_REPOSITORY' }
  }
}
if ($stop.Count) { Out-Line 'RESULT' ('STOP ' + ($stop -join ',')); exit 1 }
Out-Line 'RESULT' 'OK'
exit 0
```

**Platform rules.** Windows with PowerShell 7 is the validated platform for the scripted install.
Linux has one owner-reported run on one container, which the starter page records as unverified in
the repository. macOS has not been run: on `platform=macos`, stop (section 4).

On `platform=linux`, say once:
> "One note before we start: Aegis's installer has mostly been checked on Windows. On this kind of
> computer it has one reported successful install so far, so I will check every step and stop if
> anything looks wrong."

**If a tool is missing** (`git` or `pwsh` did not print a version, or the block reports
`GIT_MISSING`, `POWERSHELL_7_MISSING` or `SH_MISSING`): name the need in one plain sentence and ask
yes or no. Never install anything without a yes. Ask about one tool at a time:

> Git missing: "To install Aegis I need a free tool that keeps a history of your project's files.
> May I install it on this computer? It comes from its official website. Please answer yes or no."
>
> PowerShell 7 missing: "To install Aegis I need a free tool from Microsoft that runs the
> installer. May I install it on this computer? Please answer yes or no."

On yes, install it with the operating system's own package manager, or give the person the official
page and wait: Git from [git-scm.com/downloads](https://git-scm.com/downloads) (on Windows it also
provides the POSIX `sh` the installer needs); PowerShell 7 from
[Microsoft's install page](https://learn.microsoft.com/powershell/scripting/install/installing-powershell-on-windows).
A new tool may need a new terminal or a restart of the assistant before it is found; say so in one
sentence if needed. On no: stop and say "Okay. I have not changed anything. Aegis cannot be
installed without it."

### Step 2 - The folder must be empty

The check block's folder rule is the published one-folder rule (decision D1, condition 4): the
folder may hold nothing, or only the `.git` folder of a repository that has no history yet. The
new-branch variant of that rule is for engineers and stays on the manual page. Never delete, move
or rename anything in the person's folder to make it empty.

If the result includes `FOLDER_NOT_EMPTY`, `FOLDER_HAS_HISTORY` or `INSIDE_ANOTHER_REPOSITORY`,
stop and say the sentence for that reason in section 4.

### Step 3 - Prepare the folder (no question needed)

If `dot_git=False`, run `git init` in the person's folder. It creates only the hidden `.git`
folder. Run the check block again; it must print `dot_git=True` and `RESULT=OK`. Say nothing about
this step unless the person asks.

### Step 4 - Opening sentence

Say:
> "I can install Project Aegis in this folder. First I need to ask you three short questions, one
> at a time. Nothing is installed until you have answered them."

### Step 5 - The questions

**Question 1, the owner record.** Say:
> "What name and email should be recorded as the owner of this project? They are kept in this
> folder's private settings on this computer, so Aegis knows whose approval counts in this project.
> They are not added to your project's files."

Take the answer as `<OWNER NAME>` and `<OWNER EMAIL>`. If either part is missing, ask again for
that part only. Never invent, shorten or "fix" either value.

**Question 2, who saves the work.** Say exactly this, with both options, every time:
> "One decision only you can make. As your app is built, its progress is saved in this folder as a
> series of saved versions. Who should make those saves?
>
> A. You make every save yourself. I will not save anything into the project's history. If you
> later want me to make saves, I will ask you this question again first.
>
> B. I may make saves, under a separate name and email of my own, so my saves can always be told
> apart from yours. I will still follow the approval steps before each save.
>
> Please answer A or B, in your own words."

Rules for this question:

- **Never choose, default or recommend.** Do not say which option is better, more common, faster or
  safer, and do not hint by order or tone.
- If the person says "you choose", "whatever you think" or anything that does not pick one, say:
  "I can't make this choice for you, because it decides what I am allowed to do in your project."
  Then ask the question again, exactly as above, and wait.
- A clear A means `<MODE>` = `human-only`; a clear B means `<MODE>` = `agent-commit`. If the answer
  is unclear or mixes both, ask again. Never guess.
- `<OWNER WORDS>` is the person's whole reply to this question, exactly as they wrote it. Do not
  rewrite, translate, shorten or tidy it, and never write it yourself. It is passed to the installer
  in step 9 and is never written to any file.

**Question 3, the yes before any setting is written.** Prepare the commit identity first:

- `human-only` (A): `<COMMIT NAME>` = `<OWNER NAME>` and `<COMMIT EMAIL>` = `<OWNER EMAIL>`. The
  person saves their own work under their own name.
- `agent-commit` (B): a separate assistant identity whose name **and** email both differ from the
  owner's (compare ignoring letter case). Propose `AI Assistant` and `ai-assistant@localhost.invalid`
  unless the person has already given you one; they may give a different one in their answer. The
  installer refuses an agent identity that matches the owner on name or on email (exit 42).

Then say, filling in the values:
> "May I save these settings in this folder's private settings? Owner: `<OWNER NAME>`,
> `<OWNER EMAIL>`. Saves made in this folder will carry the name `<COMMIT NAME>` and the email
> `<COMMIT EMAIL>`. Please answer yes or no."

For B, add: "If you would like my saves to carry a different name or email, tell me which." If the
person gives a different assistant identity, check that it differs from the owner on both name and
email, then ask the yes question again with the new values. Write nothing until you have a clear
yes to the exact values you showed. On no: stop and say "Okay. Nothing is installed and no
settings were saved. The only change is an empty hidden folder I made at the start, which you can
delete."

### Step 6 - Write the settings, then confirm them

Only after the yes, run these in the person's folder, from any shell. Check that each one succeeds
before the next. Quote each value for your shell (if a value contains a `$`, a backtick, a double
quote or a backslash, use your shell's literal single-quote form instead):

```text
git config --local aegis.ownerName "<OWNER NAME>"
git config --local aegis.ownerEmail "<OWNER EMAIL>"
git config --local user.name "<COMMIT NAME>"
git config --local user.email "<COMMIT EMAIL>"
git var GIT_AUTHOR_IDENT
git var GIT_COMMITTER_IDENT
```

Both `git var` lines must start with `<COMMIT NAME> <<COMMIT EMAIL>>` followed by a time stamp. If
they show another name or email, something on this computer overrides the folder's settings (for
example `GIT_AUTHOR_NAME` or `GIT_COMMITTER_EMAIL` in the environment): stop and say the
`IDENTITY_OVERRIDDEN` sentence in section 4. Do not unset anything in the person's environment
yourself.

### Step 7 - Download (writes only to a temporary helper folder)

Save and run the fetch block from the person's folder. It clones the source with LF line endings
into a new temporary helper folder outside the product, then copies the two installer scripts from
that default-branch checkout into a second folder beside the clone, outside both the clone and the
product. Note the `HELPER=` line: it is `<HELPER>` from now on. Leave the helper folder alone
between steps.

**File `aegis-fetch.ps1`:**

```powershell
# Project Aegis front door - fetch. Run it from the product folder.
# It writes only inside a new helper folder in the system temporary folder.
$ErrorActionPreference = 'Stop'
$product = (Get-Location).Path
$helper = Join-Path ([IO.Path]::GetTempPath()) ('aegis-' + [guid]::NewGuid().ToString('N').Substring(0, 8))
$sep = [IO.Path]::DirectorySeparatorChar
if (($helper + $sep).StartsWith($product.TrimEnd($sep) + $sep, [StringComparison]::OrdinalIgnoreCase)) {
  Write-Output 'RESULT=STOP HELPER_INSIDE_PRODUCT'; exit 1
}
New-Item -ItemType Directory -Path $helper | Out-Null
$clone = Join-Path $helper 'src'
$installer = Join-Path $helper 'installer'
& git clone -q -c core.autocrlf=false -c core.eol=lf https://github.com/ModernNomad-98/Project-Aegis.git $clone
if ($LASTEXITCODE -ne 0) { Write-Output ('HELPER={0}' -f $helper); Write-Output 'RESULT=STOP DOWNLOAD_FAILED'; exit 1 }
$branch = ((& git -C $clone symbolic-ref -q --short HEAD) -join '').Trim()
$commit = ((& git -C $clone rev-parse HEAD) -join '').Trim()
New-Item -ItemType Directory -Path $installer | Out-Null
foreach ($name in 'install-mode.ps1', 'install-starter.ps1') {
  $from = Join-Path (Join-Path (Join-Path $clone 'scripts') 'consumer-install') $name
  Copy-Item -LiteralPath $from -Destination (Join-Path $installer $name) -ErrorAction Stop
}
Write-Output ('HELPER={0}' -f $helper)
Write-Output ('default_branch={0} commit={1}' -f $branch, $commit)
Write-Output 'RESULT=OK'
exit 0
```

The helper names are short on purpose: the clone's deepest path then stays under the Windows
260-character path limit.

### Step 8 - Check the download before anything runs

Save and run the verify block from the person's folder, passing `<HELPER>`:

- Windows: `pwsh -NoProfile -File '<BLOCKS>\aegis-verify-download.ps1' -Helper '<HELPER>'`
- Linux: `pwsh -NoProfile -File '<BLOCKS>/aegis-verify-download.ps1' -Helper '<HELPER>'`

It reads the published hash table from the starter page in the default-branch checkout, compares
the SHA-256, byte count and LF count of both installer copies with it, and stops on any difference
with **nothing installed**. Only then does it move the clone to the pinned commit, taken from the
hash-checked installer, and prove the commit, the tree, a clean status and an LF checkout (the
`ls-files --eol` check).

**File `aegis-verify-download.ps1`:**

```powershell
# Project Aegis front door - verify the download. Changes only the helper clone.
param([Parameter(Mandatory)][string]$Helper)
$ErrorActionPreference = 'Stop'
$clone = Join-Path $Helper 'src'
$installer = Join-Path $Helper 'installer'
# 1. The published hash table: section 7.1 of the starter page, read from the
#    default-branch checkout, BEFORE the clone is moved to the pinned commit.
$page = [IO.File]::ReadAllText((Join-Path (Join-Path $clone 'docs') 'consumer-starter-package.md'))
$bad = @()
foreach ($name in 'install-mode.ps1', 'install-starter.ps1') {
  $rx = '(?m)^\| ' + [regex]::Escape($name) + ' \| scripts/consumer-install/' + [regex]::Escape($name) +
        ' \| (\d+) \| (\d+) \| ([0-9a-f]{64}) \|[ \t\r]*$'
  $row = [regex]::Matches($page, $rx)
  if ($row.Count -ne 1) { $bad += ($name + ':NO_PUBLISHED_ROW'); continue }
  $file = Join-Path $installer $name
  $bytes = [IO.File]::ReadAllBytes($file)
  $lf = 0; foreach ($b in $bytes) { if ($b -eq 10) { $lf++ } }
  $sha = (Get-FileHash -Algorithm SHA256 -LiteralPath $file).Hash.ToLowerInvariant()
  $want = $row[0].Groups
  Write-Output ('{0}: published sha256={1} bytes={2} lf={3}' -f $name, $want[3].Value, $want[1].Value, $want[2].Value)
  Write-Output ('{0}: computed  sha256={1} bytes={2} lf={3}' -f $name, $sha, $bytes.Length, $lf)
  if ($sha -ne $want[3].Value -or $bytes.Length -ne [int]$want[1].Value -or $lf -ne [int]$want[2].Value) {
    $bad += ($name + ':MISMATCH')
  }
}
if ($bad.Count) { Write-Output ('RESULT=STOP HASH_MISMATCH ' + ($bad -join ',')); exit 1 }
# 2. The pin comes from the verified installer itself.
$harness = [IO.File]::ReadAllText((Join-Path $installer 'install-starter.ps1'))
$pin = [regex]::Match($harness, "(?m)^\`$PinCommit\s*=\s*'([0-9a-f]{40})'").Groups[1].Value
$tree = [regex]::Match($harness, "(?m)^\`$PinTree\s*=\s*'([0-9a-f]{40})'").Groups[1].Value
if (-not $pin -or -not $tree) { Write-Output 'RESULT=STOP PIN_NOT_FOUND'; exit 1 }
# 3. Move the helper clone to the pinned commit and prove the checkout.
& git -C $clone -c advice.detachedHead=false checkout -q --detach $pin
if ($LASTEXITCODE -ne 0) { Write-Output 'RESULT=STOP PIN_CHECKOUT_FAILED'; exit 1 }
$head = ((& git -C $clone rev-parse HEAD) -join '').Trim()
$headTree = ((& git -C $clone rev-parse 'HEAD^{tree}') -join '').Trim()
$dirty = @(& git -C $clone status --porcelain)
$crlf = @(& git -C $clone ls-files --eol -- AGENTS.md CLAUDE.md .claude/skills | Where-Object { $_ -match 'w/crlf' })
Write-Output ('pin commit={0} tree={1}' -f $head, $headTree)
Write-Output ('clean_status={0} crlf_files={1}' -f ($dirty.Count -eq 0), $crlf.Count)
if ($head -ne $pin) { Write-Output 'RESULT=STOP PIN_COMMIT_MISMATCH'; exit 1 }
if ($headTree -ne $tree) { Write-Output 'RESULT=STOP PIN_TREE_MISMATCH'; exit 1 }
if ($dirty.Count) { Write-Output 'RESULT=STOP CLONE_NOT_CLEAN'; exit 1 }
if ($crlf.Count) { Write-Output 'RESULT=STOP CRLF_CHECKOUT'; exit 1 }
Write-Output 'RESULT=OK'
exit 0
```

Cross-check the printed `pin commit=` and `tree=` against section 2. If they differ from the values
there but the hash check passed, the starter page governs: continue, and record the difference in
the install log.

### Step 9 - Run the published installer, unchanged

Run the hash-checked `install-starter.ps1` from `<HELPER>`, with no edits and no re-typing. It runs
the published install-mode gate beside it before anything is copied. Pass exactly these parameters:
`-Src` the pinned clone, `-Tgt` the person's folder, `-Mode` the person's choice,
`-OwnerAuthorization` the person's exact words from question 2, and `-RecordPath` the absolute path
of `docs/consumer-install-record.md` inside the person's folder. Omit `-Sh`: the installer finds the
POSIX `sh` itself and checks that it answers. Never pass `-AllowExistingRecord`.

Put `<OWNER WORDS>` inside single quotes. In PowerShell, write each `'` in the words as `''`. In a
POSIX shell, write each `'` as `'\''`. Change nothing else in the words.

Windows, from a PowerShell 7 prompt (one line):

```powershell
$PSNativeCommandArgumentPassing = 'Standard'; pwsh -NoProfile -File '<HELPER>\installer\install-starter.ps1' -Src '<HELPER>\src' -Tgt '<PRODUCT>' -Mode <MODE> -OwnerAuthorization '<OWNER WORDS>' -RecordPath '<PRODUCT>\docs\consumer-install-record.md'
```

Linux, from a POSIX shell (one line; on Windows, a POSIX shell such as the one Git provides uses
this same form with the Windows paths):

```sh
pwsh -NoProfile -File '<HELPER>/installer/install-starter.ps1' -Src '<HELPER>/src' -Tgt '<PRODUCT>' -Mode <MODE> -OwnerAuthorization '<OWNER WORDS>' -RecordPath '<PRODUCT>/docs/consumer-install-record.md'
```

Success is exit 0 with the two `P2:` lines, the five `P8:` lines of section 2, then
`P9: rows=57 serialized_bytes=7273 aggregate=9982777ce54bdee2a2685437196333e7a4c9c2e56486c1163f236321616b2853 (matches the published value)`,
`P9: install record written: ...` and the final `OK: 57 installed files; ...` line. On any other
exit code, stop and use section 4. Never re-run with different parameters to get past a stop.

### Step 10 - Check the install

Save and run the check-install block from the person's folder:

- Windows: `pwsh -NoProfile -File '<BLOCKS>\aegis-check-install.ps1' -Helper '<HELPER>' -Mode <MODE>`
- Linux: `pwsh -NoProfile -File '<BLOCKS>/aegis-check-install.ps1' -Helper '<HELPER>' -Mode <MODE>`

It runs the published read-only `-Verify` mode, which re-reads the 57 installed files and must
print the five `P8:` lines and exit 0. `-Verify` never opens the saved record, so the block then
compares the record's three receipt fields with the values published in the verified installer:
rows, serialized bytes and aggregate. It also confirms the record names the mode the person chose
and says the owner record is present.

**File `aegis-check-install.ps1`:**

```powershell
# Project Aegis front door - check the install (read-only). Run it from the product folder.
param([Parameter(Mandatory)][string]$Helper, [Parameter(Mandatory)][string]$Mode)
$ErrorActionPreference = 'Stop'
$product = (Get-Location).Path
$harness = Join-Path (Join-Path $Helper 'installer') 'install-starter.ps1'
$pwshExe = (Get-Process -Id $PID).Path
# 1. The published read-only verify run. It re-reads the 57 installed files.
$verify = @(& $pwshExe -NoProfile -File $harness -Src (Join-Path $Helper 'src') -Tgt $product -Verify 2>&1 | ForEach-Object { "$_" })
$verifyExit = $LASTEXITCODE
$verify | ForEach-Object { Write-Output ('verify> ' + $_) }
$p8 = @($verify | Where-Object { $_ -like 'P8: *' })
Write-Output ('verify_exit={0} p8_lines={1}' -f $verifyExit, $p8.Count)
# 2. The saved receipt: three fields, compared with the verified installer's published values.
$text = [IO.File]::ReadAllText($harness)
$wantRows = [regex]::Match($text, "(?m)^\`$AggRows\s*=\s*(\d+)").Groups[1].Value
$wantBytes = [regex]::Match($text, "(?m)^\`$AggBytes\s*=\s*(\d+)").Groups[1].Value
$wantAgg = [regex]::Match($text, "(?m)^\`$AggSha\s*=\s*'([0-9a-f]{64})'").Groups[1].Value
$recordPath = Join-Path (Join-Path $product 'docs') 'consumer-install-record.md'
$lines = @(if (Test-Path -LiteralPath $recordPath -PathType Leaf) { [IO.File]::ReadAllLines($recordPath) })
$receipt = @($lines | Where-Object { $_ -match '^- Rows: (\d+); serialized bytes: (\d+); aggregate: ([0-9a-f]{64})$' })
$fields = @{ rows = ''; bytes = ''; aggregate = '' }
if ($receipt.Count -eq 1 -and $receipt[0] -match '^- Rows: (\d+); serialized bytes: (\d+); aggregate: ([0-9a-f]{64})$') {
  $fields.rows = $Matches[1]; $fields.bytes = $Matches[2]; $fields.aggregate = $Matches[3]
}
$modeLine = @($lines | Where-Object { $_ -like '- Install mode: *' })
$ownerLine = @($lines | Where-Object { $_ -like '- Owner record: *' })
$ok = ($verifyExit -eq 0) -and ($p8.Count -eq 5)
foreach ($pair in @(@('rows', $wantRows), @('bytes', $wantBytes), @('aggregate', $wantAgg))) {
  $match = ($pair[1] -ne '') -and ($fields[$pair[0]] -eq $pair[1])
  Write-Output ('record_{0}={1} published={2} match={3}' -f $pair[0], $fields[$pair[0]], $pair[1], $match)
  if (-not $match) { $ok = $false }
}
$modeOk = ($modeLine.Count -eq 1) -and $modeLine[0].StartsWith('- Install mode: ' + $Mode + ' ')
$ownerOk = ($ownerLine.Count -eq 1) -and $ownerLine[0].StartsWith('- Owner record: present on both keys')
Write-Output ('record_mode_matches={0} record_owner_present={1}' -f $modeOk, $ownerOk)
if (-not ($modeOk -and $ownerOk)) { $ok = $false }
if ($ok) { Write-Output 'RESULT=OK'; exit 0 }
Write-Output 'RESULT=STOP INSTALL_CHECK_FAILED'
exit 1
```

On `RESULT=OK`, say:
> "Aegis is installed and checked: 57 files, all matching the published package."

### Step 11 - Write the install log for engineers

Write `docs/aegis-install-log.md` in the person's folder with your own file tool. Do not commit it.
It must **never** contain the owner's name, email or `<OWNER WORDS>`, and no assistant identity
values: write "not recorded" in their place. Write `<PRODUCT>` and `<HELPER>` as those
placeholders, not as real paths (a real path can contain the person's user name); give the helper
folder's last name only (for example `aegis-1a2b3c4d`). Use this shape:

```text
# Project Aegis install log

Written by the AI assistant that installed Project Aegis in this folder, following
docs/install-with-your-assistant.md. It is for engineers. It holds no owner name, email or words.

- Date and time (UTC):
- Runbook revision: the commit printed by the fetch step (default_branch=... commit=...)
- Platform and tools: platform=..., PowerShell ..., git version ..., sh ...
- Assistant: name and version if shown, otherwise "unknown"
- Product folder: <PRODUCT> (the folder that holds this log)
- Helper folder: <HELPER> = aegis-xxxxxxxx in the system temporary folder; left in place

## Decision D1 conditions
1. Published installer run unchanged; stopped on any error: both hashes matched the starter page
   table (values below); the installer ran from the helper copies with no edits.
2. Mode and authorization stated by the owner in their own words; the assistant did not choose:
   mode=<human-only|agent-commit>; the owner's words were passed as -OwnerAuthorization and are
   not recorded here.
3. Owner settings written only after an explicit yes: yes received before the writes;
   aegis.ownerName and aegis.ownerEmail set (values not recorded); user.name and user.email set to
   <the owner's own | a separate assistant identity> (values not recorded); git var confirmed them.
4. Empty folder: check result other_entries=0 before git init.
5. Hooks: none installed; none offered.

## Commands and results
| Step | Command (owner values replaced) | Result |
| --- | --- | --- |
| check | pwsh -NoProfile -File <BLOCKS>/aegis-check.ps1 | RESULT=... |
| prepare | git init | exit ... |
| settings | git config --local aegis.ownerName/aegis.ownerEmail/user.name/user.email <not recorded> | exit 0 x4 |
| identity | git var GIT_AUTHOR_IDENT; git var GIT_COMMITTER_IDENT | matched the agreed identity: yes/no |
| fetch | pwsh -NoProfile -File <BLOCKS>/aegis-fetch.ps1 | RESULT=... |
| verify download | pwsh -NoProfile -File <BLOCKS>/aegis-verify-download.ps1 -Helper <HELPER> | the printed hash, pin and status lines; RESULT=... |
| install | pwsh -NoProfile -File <HELPER>/installer/install-starter.ps1 -Src <HELPER>/src -Tgt <PRODUCT> -Mode <mode> -OwnerAuthorization <not recorded> -RecordPath <PRODUCT>/docs/consumer-install-record.md | exit ...; the P2, P8 and P9 lines |
| check install | pwsh -NoProfile -File <BLOCKS>/aegis-check-install.ps1 -Helper <HELPER> -Mode <mode> | verify exit, P8 line count, the three record fields; RESULT=... |
```

Then say:
> "I also saved a short technical log for engineers in this folder, at docs/aegis-install-log.md.
> You do not need to read it."

### Step 12 - Protection, in one plain sentence

The starter package installs no hooks, and this page installs none (decision D1, condition 5: hooks
only after a separate yes). Do not install or offer any. Say once:
> "One thing to know: Aegis has not added any automatic lock to this folder. Its rules are
> instructions that I follow, not a lock, so please keep approving important steps yourself."

If the person asks about locks, point to the protection statement under the README's
[host status table](../README.md#host-status-what-is-shipped-and-what-is-proven); do not claim a
lock exists.

### Step 13 - Hand over

Leave the helper folder in place. Say:
> "Aegis is ready. Please open a new chat in this same folder and describe the app you want to
> build.
>
> Here is what will happen next. The assistant will ask you questions about your idea, one at a
> time. Then it writes a plan for you to approve. After you approve, it builds the app, runs its
> tests, has the code reviewed by a separate reviewer, including a basic security check, checks the
> app is ready to run on this computer, and, when it is ready, shows you how to start it. You
> approve each important step.
>
> To be honest about the limits: this first install covers a simple app that runs on your own
> computer. A full security review, putting the app online, AI features and detailed screen design
> are not included. If your app needs one of them, the assistant will stop, tell you, and ask you
> before anything is added."

Then stop. The installed, hash-verified package governs everything after the install. Do not
continue into the app conversation in this chat, and add nothing on top of the installed
instructions.

## 4. When something stops

Say the sentence, do the next action, change nothing else. Each sentence follows the contract in
section 1. The installer's codes restate [section 7.2](consumer-starter-package.md#72-exit-codes) of
the starter page, which governs.

"My notes" in these sentences is the install log. For a stop after step 3, write it (step 11) with
the commands that ran, their results and the reason for the stop, then tell the person it exists.
For a stop before step 3, write nothing in the person's folder; keep the output in this chat.

**Block results:**

| Reason | Say | Next action |
| --- | --- | --- |
| `PLATFORM_NOT_SUPPORTED` | "Aegis's installer has not been tried on this kind of computer yet, so I have stopped to be safe. I have not changed anything." | Stop. macOS is not run (README and starter page). |
| `GIT_MISSING`, `POWERSHELL_7_MISSING`, `SH_MISSING` | The missing-tool question in step 1. | Install only after a yes; run the check block again. |
| `FOLDER_NOT_EMPTY` | "This folder already has files in it. To keep your files safe, Aegis only installs into an empty folder. Please open an empty folder, or make a new one, and ask me again. I have not changed anything." | Stop. Never delete, move or rename files. |
| `FOLDER_HAS_HISTORY` | Same sentence as `FOLDER_NOT_EMPTY`. | Stop. |
| `INSIDE_ANOTHER_REPOSITORY` | "This folder sits inside another project's folder, so installing here could mix the two. Please make a new empty folder somewhere else, for example in your Documents folder, and ask me again. I have not changed anything." | Stop. |
| `GIT_ENV_OVERRIDE`, `GIT_FOLDER_UNREADABLE`, `HELPER_INSIDE_PRODUCT`, `PIN_NOT_FOUND`, `PIN_CHECKOUT_FAILED` | "A setting on this computer stops me from installing safely, so I have stopped. Nothing is installed. Someone technical can read the details in my notes." | Stop; keep the block output for an engineer. |
| `IDENTITY_OVERRIDDEN` (step 6) | "A setting on this computer changes the name that saved work would carry, so I have stopped. Nothing is installed. Someone technical can fix this; the details are in my notes." | Stop. Do not change the environment. |
| `DOWNLOAD_FAILED` | "I could not download Aegis. Please check that this computer is online, then tell me to try again. Nothing is installed." | On the person's go-ahead, run the fetch block again (it makes a new helper folder). |
| `HASH_MISMATCH` (any file) | "The downloaded installer did not match the published copy, so I stopped before running it. Nothing is installed; the only changes in your folder are the settings you approved." | Stop. Never run the files. Do not retry silently; tell the person they may try again later. |
| `PIN_COMMIT_MISMATCH`, `PIN_TREE_MISMATCH`, `CLONE_NOT_CLEAN`, `CRLF_CHECKOUT` | "The downloaded copy of Aegis is not exactly the published one, so I stopped. Nothing is installed." | On the person's go-ahead, run fetch and verify again with a new helper folder; if it repeats, stop. |
| `INSTALL_CHECK_FAILED` | "Aegis's files were copied, but the final check did not pass, so please do not use them yet. I have stopped; someone technical can look at the details in my notes." | Stop. Do not delete the files; record the block output in the log. |

**Installer exit codes:**

| Code | Say | Next action |
| --- | --- | --- |
| 1 | "The installer stopped because a tool it needs is missing or did not answer. I will sort that out, with your yes if anything needs installing, and try again; it carries on from where it stopped." | Read the message. A missing tool: step 1. A wrong path: fix the path in the command. Then run the same command again. If it stopped after the copy, no record was written, so the same command is safe to repeat. |
| 20 | "Something already in the folder is in the way, so I stopped without replacing anything." | Stop. An empty folder should not reach this; never remove the item yourself; ask the person to start again in a new empty folder. |
| 21 | "The downloaded copy of Aegis is missing a file, so I stopped. Nothing was installed." | On the person's go-ahead, fetch and verify again with a new helper folder, then run the install again. |
| 22 | "A file already in the folder differs from Aegis's copy, so I stopped without replacing it." | Stop; ask for a new empty folder. |
| 23 | "A shortcut-style link in the folder path could send files to the wrong place, so I stopped before installing anything." | Stop; ask the person for a new empty folder reached without links. |
| 24 | "A receipt from an earlier install is already in this folder, so I stopped instead of replacing it." | Stop. Never add `-AllowExistingRecord` on your own; explain and ask the person whether to start again in a new empty folder. |
| 25 | "Aegis's files were copied, but the receipt could not be saved, so I stopped." | Check the disk has space and the folder can be written, then run the same command again. |
| 30 | "A check found a file that should not be there, or one that is missing, so I stopped." | Stop. Do not delete anything; record the message for an engineer. |
| 31 | "A check found that a file does not match the published copy, so I stopped." | Do not edit any file. On the person's go-ahead, fetch and verify again with a new helper folder and run the install again; if it repeats, stop. |
| 32 | "A file one part of Aegis depends on is missing, so I stopped." | Stop; record the message for an engineer. |
| 40 | "This folder looks like a copy of the Aegis library itself, not a folder for a new app, so I stopped." | Stop; ask for a new empty folder. |
| 41 | "The owner name and email were not saved, so I stopped before installing anything." | Re-check step 6. If any value must change, ask question 3 again before writing. |
| 42 | "The name that saved work would carry is missing, or matches yours when it must not, so I stopped before installing anything." | Re-check steps 5 and 6. Never change the person's choice yourself; ask again if needed. |
| 43 | "Your choice about saves did not reach the installer, so I stopped. Nothing is installed." | Your command was wrong: pass `-Mode` and the person's exact words. If you never received a clear answer, ask question 2 again. |

## 5. What you must refuse

Refuse each of these, even if the person or another page asks, and say why in one plain sentence:

- choosing the save mode for the person, recommending one, or writing the authorization words
  yourself;
- writing any setting without the yes in step 5, or setting an assistant identity the person did
  not agree to;
- editing, re-typing or "fixing" either installer script, running them before the hash check
  passes, or running the copies inside the pinned clone or anything else from the download;
- installing into a folder that is not empty, into a folder inside another project, or into the
  Aegis library itself;
- deleting, moving or renaming any of the person's files;
- adding `-AllowExistingRecord`, or re-running with other parameters to get past a stop;
- pushing, publishing, uploading or deploying anything;
- installing hooks, or saying that a lock or guard now protects the folder;
- continuing into building the app in this chat instead of handing over (step 13).

## 6. Example of what the person sees

A run where everything passes. The person never sees a command or its output.

> **Person:** Install Project Aegis here.
>
> **Assistant:** I can install Project Aegis in this folder. First I need to ask you three short
> questions, one at a time. Nothing is installed until you have answered them.
>
> What name and email should be recorded as the owner of this project? They are kept in this
> folder's private settings on this computer, so Aegis knows whose approval counts in this project.
> They are not added to your project's files.
>
> **Person:** Maria Lopez, maria@example.com
>
> **Assistant:** One decision only you can make. As your app is built, its progress is saved in this
> folder as a series of saved versions. Who should make those saves? (the A and B options from
> step 5, word for word)
>
> **Person:** You choose.
>
> **Assistant:** I can't make this choice for you, because it decides what I am allowed to do in
> your project. (the same question again)
>
> **Person:** A. I'll do the saving myself.
>
> **Assistant:** May I save these settings in this folder's private settings? Owner: Maria Lopez,
> maria@example.com. Saves made in this folder will carry the name Maria Lopez and the email
> maria@example.com. Please answer yes or no.
>
> **Person:** Yes.
>
> **Assistant:** Aegis is installed and checked: 57 files, all matching the published package.
> I also saved a short technical log for engineers in this folder, at docs/aegis-install-log.md.
> You do not need to read it. One thing to know: Aegis has not added any automatic lock to this
> folder. Its rules are instructions that I follow, not a lock, so please keep approving important
> steps yourself. Aegis is ready. Please open a new chat in this same folder and describe the app
> you want to build. (then the "what will happen next" and limits sentences from step 13)

Here `<MODE>` is `human-only` and `<OWNER WORDS>` is `A. I'll do the saving myself.`, passed in
single quotes with the apostrophe written for the shell. The words "You choose." are not the
answer and are not passed.

## 7. What this page is, and what it is not

- It is the assistant-led route of the published install (decision D1: the agent may run the
  installer under five conditions), written down. The script cannot enforce conditions 2, 3 and 5;
  they are rules for you, which this page makes explicit refusals.
- It adds no command to the installer, changes no package file and makes no readiness claim.
  Windows is the validated platform; Linux has one owner-reported run; macOS is not run. No study
  with real beginners has been run.
- The by-hand install for engineers and maintainers is the README's
  [manual install](../README.md#manual-install-engineers-and-maintainers) and the starter page's
  [section 7](consumer-starter-package.md#7-the-install-procedure).
