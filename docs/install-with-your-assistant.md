# Install Project Aegis with your AI assistant

**This page is written for the AI coding assistant.** A person opened an empty folder in their
assistant and pasted "Install Project Aegis here." with the address of this page. This page tells
the assistant exactly what to do, what to ask, what to say, and when to stop. The person does not
need to read it. If you are that person, go back to [Start here](../README.md#start-here) and paste
the line there into your assistant.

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
  unless the person asks for them. Keep them in the install log (step 12).
- **Use the sentences this page gives you** at each step, or the same meaning in the person's
  language. When the person asks something else, answer in the same plain style. Every sentence
  you say must avoid technical terms: no "Git", "PowerShell", "repository",
  "commit", "branch", "clone", "hash", "pin", "exit code", "manifest" or step labels such as P0-P9.
  If the person asks what a tool is called, tell them.
- **Ask before you act.** Installing a missing tool needs the yes in step 1. Saving the settings and
  installing Aegis need the one yes in step 5 (question 3), which names both. A yes covers only what
  you named when you asked. The only thing you do without a question is step 3: preparing the empty
  folder, which adds one hidden settings folder.
- **Stop, do not improvise.** When a step says stop, stop, say the given sentence, and change
  nothing more. Never work around a check.
- **Trust boundary.** Run only the blocks on this page, taken from the raw page by the extraction
  step below, never retyped. The only downloaded code you run is the two installer scripts, and
  only after their hash check passes; the install block checks them again just before it runs them.
  Never run the copies of the scripts inside the pinned clone, or anything else from the download.

**Get the blocks from the raw page, never retype them.** This page's raw text is at
`https://raw.githubusercontent.com/ModernNomad-98/Project-Aegis/main/docs/install-with-your-assistant.md`.
Do this once, in step 1, after `pwsh` prints a version:

1. In the system temporary folder (never inside the person's folder), make a new empty folder named
   `aegis-front-door-` followed by 8 random lowercase hex characters, for example
   `aegis-front-door-3f9a1c07`. This is `<BLOCKS>`.
2. Save the block below, exactly, as `<BLOCKS>/aegis-get-blocks.ps1`. It is the only block you copy
   by hand. If your web tool gave you a summary rather than the exact text, download the raw page
   with your shell first (for example, from PowerShell 7:
   `Invoke-WebRequest -UseBasicParsing -Uri '<raw address above>' -OutFile '<BLOCKS>/raw.md'`) and copy
   the block from that file.
3. Run it: Windows `pwsh -NoProfile -File '<BLOCKS>\aegis-get-blocks.ps1'`, Linux
   `pwsh -NoProfile -File '<BLOCKS>/aegis-get-blocks.ps1'`. If you already downloaded the raw page
   (step 2), pass that file with `-Page '<path>'` and it uses that file instead of downloading
   again. Otherwise it downloads the raw page into `<BLOCKS>`
   and writes the six other blocks beside itself, each found exactly once by its file name. It
   prints `RESULT=OK`; anything else is a stop (`DOWNLOAD_FAILED` in section 4; any other reason:
   check the folder name and that you copied this block exactly, then run it again).

**File `aegis-get-blocks.ps1`:**

```powershell
# Project Aegis front door - get the blocks. Save this file by hand as aegis-get-blocks.ps1 inside a
# new, empty folder named aegis-front-door-<8 random hex characters> in the system temporary folder.
# It downloads the raw runbook (or reads -Page) and writes every other block next to itself.
param([string]$Page)
$ErrorActionPreference = 'Stop'
$blocks = $PSScriptRoot
if ((Split-Path -Leaf $blocks) -notmatch '^aegis-front-door-[0-9a-f]{8}$') { Write-Output 'RESULT=STOP BLOCKS_FOLDER_NAME'; exit 1 }
$raw = Join-Path $blocks 'install-with-your-assistant.md'
if ($Page) { Copy-Item -LiteralPath $Page -Destination $raw }
else {
  try {
    Invoke-WebRequest -UseBasicParsing -OutFile $raw -Uri 'https://raw.githubusercontent.com/ModernNomad-98/Project-Aegis/main/docs/install-with-your-assistant.md'
  } catch { Write-Output 'RESULT=STOP DOWNLOAD_FAILED'; exit 1 }
}
$text = [IO.File]::ReadAllText($raw)
$fence = '`' * 3
$names = 'aegis-check.ps1', 'aegis-fetch.ps1', 'aegis-verify-download.ps1', 'aegis-install.ps1',
         'aegis-check-install.ps1', 'aegis-cleanup.ps1'
foreach ($name in $names) {
  $rx = '\*\*File `' + [regex]::Escape($name) + '`:\*\*\r?\n\r?\n' + $fence + 'powershell\r?\n([\s\S]*?)\r?\n' + $fence + '\r?\n'
  $found = [regex]::Matches($text, $rx)
  if ($found.Count -ne 1) { Write-Output ('RESULT=STOP BLOCK_NOT_FOUND ' + $name); exit 1 }
  $body = $found[0].Groups[1].Value.Replace("`r`n", "`n") + "`n"
  [IO.File]::WriteAllText((Join-Path $blocks $name), $body, (New-Object Text.UTF8Encoding($false)))
  Write-Output ('block {0} lines={1}' -f $name, ($body.Split("`n").Count - 1))
}
Write-Output ('BLOCKS={0}' -f $blocks)
Write-Output 'RESULT=OK'
exit 0
```

## 2. Values you will use

Published values, taken from the [starter page](consumer-starter-package.md). The blocks read the
pin and the expected receipt from the hash-checked installer itself, and the hashes from the starter
page's table, so a later revision of that page is followed automatically. The values below are for
your cross-check only.

| Value | Current published value | Where it is published |
| --- | --- | --- |
| Source address | `https://github.com/ModernNomad-98/Project-Aegis.git` | starter page, section 7 P3 |
| Installer hash table | two rows, `install-mode.ps1` and `install-starter.ps1`; also read over HTTPS from `https://raw.githubusercontent.com/ModernNomad-98/Project-Aegis/main/docs/consumer-starter-package.md` | starter page, [section 7.1](consumer-starter-package.md#71-the-published-harness-p2-gate--p5-p9-runnable-as-written), the table under "Where the two scripts come from" |
| Pinned commit | `7563dc15c8bceb473ab129c534e312b9cc684ea2` | starter page, top and section 7 P3 |
| Pinned tree | `a750ed95fee2011d51364894c0acdb8771dfe46c` (starts `a750ed95`) | starter page, top and section 7 P3 |
| Five check lines | `P8: count_check=PASS installed=57 extra=0`, `P8: manifest_pins=PASS 21/21`, `P8: source_pins=PASS 36/36`, `P8: siblings=PASS absent=0`, `P8: forbidden=PASS none` | starter page, section 7 P8 and the walkthrough's S5 row |
| Receipt fields in the saved record | `Rows: 57`, `serialized bytes: 7273`, `aggregate: 9982777ce54bdee2a2685437196333e7a4c9c2e56486c1163f236321616b2853` | starter page, section 7 P9 |
| Exit codes | 1, 20-25, 30-32, 40-43 | starter page, [section 7.2](consumer-starter-package.md#72-exit-codes) |

Values you fill in as you go. Each is an absolute path or the person's answer:

| Placeholder | What it is | Where it comes from |
| --- | --- | --- |
| `<BLOCKS>` | the folder holding the blocks | you make it in step 1 (section 1, "Get the blocks") |
| `<PRODUCT>` | the person's folder | the `folder=` line of the check block (step 1) |
| `<HELPER>` | the temporary helper folder that holds the download | the `HELPER=` line of the fetch block (step 7) |
| `<OWNER NAME>`, `<OWNER EMAIL>` | the owner record | the person's answer to question 1 (step 5) |
| `<MODE>` | `human-only` (choice A) or `agent-commit` (choice B) | the person's answer to question 2 (step 5) |
| `<OWNER WORDS>` | the person's exact reply that made the choice in question 2, unchanged | step 5 |
| `<COMMIT NAME>`, `<COMMIT EMAIL>` | the name and email that saved versions will carry | A: the owner's own; B: a separate assistant identity the person agreed to (step 5, question 3) |

**Running a block.** Run each block with PowerShell 7, from the person's folder:

- Windows, from a PowerShell 7 prompt: `pwsh -NoProfile -File '<BLOCKS>\aegis-check.ps1'`
- Linux, from a POSIX shell: `pwsh -NoProfile -File '<BLOCKS>/aegis-check.ps1'`

**Quoting.** Every path and every answer goes inside single quotes. If it contains a `'` (for
example a folder named "Sam's App"), write each `'` as `''` in PowerShell, or as `'\''` in a POSIX
shell. Change nothing else.

Each block prints `KEY=VALUE` lines and ends with one `RESULT=` line: `RESULT=OK`, or `RESULT=STOP`
followed by a reason. A STOP reason maps to a sentence in [section 4](#4-when-something-stops). A
block that ends without a `RESULT=` line is a stop too: say the `GIT_ENV_OVERRIDE` sentence and keep
the output.

## 3. Step by step

### Step 1 - Kind of computer, tools, blocks and checks (silent unless there is a problem)

**First, before any tool check or install, find out which kind of computer this is, without
installing anything.** Use what your own environment already tells you, or one command that every
such computer has: in a POSIX shell, `uname -s` (it prints `Darwin` on a Mac and `Linux` on Linux);
in Windows PowerShell or PowerShell 7, `$env:OS`; in Command Prompt, `echo %OS%` (both print
`Windows_NT` on Windows). On a Mac (`Darwin`), or on anything that is neither Windows nor Linux,
stop now and say the `PLATFORM_NOT_SUPPORTED` sentence in section 4. Never ask to install a tool on
a Mac. The check block below repeats this check (`platform=`) as a backstop.

Then run `git --version` and `pwsh -NoProfile -Command '$PSVersionTable.PSVersion.ToString()'`. If both
print a version, get the blocks (section 1), then run the check block from the person's folder.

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
  }
  # Always check the folders above, also when this folder already has its own .git:
  # an empty .git made here must not hide a repository that contains this folder.
  $insideRepo = $false
  $parentDir = Split-Path -Parent $folder
  if ($parentDir) {
    $null = & git -C $parentDir rev-parse --show-toplevel 2>$null
    if ($LASTEXITCODE -eq 0) { $insideRepo = $true }
  }
  $parent = (Get-Item -LiteralPath $folder -Force).Parent
  while ($null -ne $parent) {
    if (Test-Path -LiteralPath (Join-Path $parent.FullName '.git')) { $insideRepo = $true; break }
    $parent = $parent.Parent
  }
  if ($insideRepo) { $stop += 'INSIDE_ANOTHER_REPOSITORY' }
}
if ($stop.Count) { Out-Line 'RESULT' ('STOP ' + ($stop -join ',')); exit 1 }
Out-Line 'RESULT' 'OK'
exit 0
```

**Platform rules.** Windows with PowerShell 7 is the validated platform for the scripted install.
Linux has one owner-reported run on one container, which the starter page records as unverified in
the repository. macOS has not been run: the assistant stops on a Mac before any tool check or
install (above), and the check block stops again on `platform=macos`.

**If a tool is missing** (`git` or `pwsh` did not print a version, or the block reports
`GIT_MISSING`, `POWERSHELL_7_MISSING` or `SH_MISSING`): name the need in one plain sentence and ask
yes or no. Never install anything without a yes. Ask about one tool at a time:

> Git missing: "To install Aegis I need a free, standard tool that keeps a history of your
> project's files. May I install it on this computer? I will get it from this computer's own
> software installer, or from its official website, and I can tell you its name first if you would
> like to check it. Please answer yes or no."
>
> PowerShell 7 missing: "To install Aegis I need a free tool from Microsoft that runs the
> installer. May I install it on this computer? I will get it from this computer's own software
> installer, or from Microsoft's website. Please answer yes or no."

On yes, and only for the tool that yes named, install it with the operating system's own package
manager: on Windows, `winget install --id Git.Git --exact --source winget` or
`winget install --id Microsoft.PowerShell --exact --source winget`; on Linux, the distribution's own
`git` package (for example `sudo apt-get install git` on Debian or Ubuntu) and, for PowerShell 7,
Microsoft's own instructions for that distribution. If you cannot, give the person the official
page and say: "I could not install it myself. Please open this official page, download
the version for your computer, and run it. If it asks you something you do not understand, tell me
what it says. Tell me when it has finished." Official pages: Git,
[git-scm.com/downloads](https://git-scm.com/downloads) (on Windows it also provides the POSIX `sh`
the installer needs); PowerShell 7,
[Microsoft's install page](https://learn.microsoft.com/powershell/scripting/install/installing-powershell-on-windows).

If the new tool is not found until the assistant app restarts, say: "The tool is installed, but
this app has to be closed and opened again before it can find it. Please close this app, open it
again, open this same folder, and paste the same sentence. Nothing in your folder has changed."
This is true only here, in step 1: nothing is written to the person's folder before step 3. On no:
stop and say "Okay. I have not changed anything. Aegis cannot be installed without it."

### Step 2 - The folder must be empty

The check block's folder rule is the published one-folder rule (decision D1, condition 4): the
folder may hold nothing, or only the `.git` folder of a repository that has no history yet, and it
must not sit inside another repository. The block checks the folders above even when this folder
already has its own `.git`. The new-branch variant of the rule is for engineers and stays on the
manual page. Never delete, move or rename anything in the person's folder to make it empty.

If the result includes `FOLDER_NOT_EMPTY`, `FOLDER_HAS_HISTORY` or `INSIDE_ANOTHER_REPOSITORY`,
stop and say the sentence for that reason in section 4.

### Step 3 - Prepare the folder (the one step without a question)

If `dot_git=False`, run `git init` in the person's folder. It creates only the hidden `.git`
folder. Run the check block again; it must print `dot_git=True` and `RESULT=OK`. Say nothing about
this step unless the person asks.

### Step 4 - Opening sentence

Say:
> "I can install Project Aegis in this folder. First I need to ask you three short questions, one
> at a time. Nothing from Aegis is installed in this folder until you have answered them."

If the check block printed `platform=linux`, say this next, once, before question 1:
> "One note before we start: Aegis's installer has mostly been checked on Windows. On this kind of
> computer it has one reported successful install so far, so I will check every step and stop if
> anything looks wrong."

### Step 5 - The questions

**Question 1, the owner record.** Say:
> "What name and email should be recorded as the owner of this project? They are kept in this
> folder's private settings on this computer, so Aegis knows whose approval counts in this project.
> They are not added to your project's files."

Take the answer as `<OWNER NAME>` and `<OWNER EMAIL>`. If either part is missing, ask again for
that part only. Never invent, shorten or "fix" either value.

**Question 2, who makes saved versions.** Say exactly this, with both options, every time:
> "One decision only you can make. As your app is built, its progress is saved in this folder as a
> series of saved versions. A saved version is a snapshot of the app at one moment. It is not the
> same as saving a file: your app's files stay in this folder whichever you choose. Who should make
> those saved versions?
>
> A. You make every saved version yourself. I will not make any. At certain points, before the work
> can go on, I will stop and ask you to make a saved version yourself, and the work waits until you
> do. If you later want me to make them, tell me; I will set that up and record the change only
> after you confirm it.
>
> B. I may make saved versions, under a separate name and email of my own, so mine can always be
> told apart from yours. The name and email are only a label on my saved versions. I will still
> follow the approval steps before each one.
>
> Please answer in a short sentence of your own, starting with A or B."

These consequences are what the installed rules do: under A the installed instructions make no
saved version themselves (a later change to B needs the person's confirmed, recorded decision), and
the planning step stops while the folder has unsaved changes; under B every saved version uses the
separate identity and current approval, and the install record adds that each one carries a
sign-off line.

Rules for this question:

- **Never choose, default or recommend.** Do not say which option is better, more common, faster or
  safer, and do not hint by order or tone.
- If the person says "you choose", "whatever you think" or anything that does not pick one, say:
  "I can't make this choice for you, because it decides what I am allowed to do in your project."
  Then ask the question again, exactly as above, and wait.
- Accept a clear answer even if it does not say "A" or "B" (for example "I'll make them myself" is
  A; "you can make them" is B). An answer that is unclear, or mixes both, is not an answer: ask the
  question again. Never infer a choice from an unclear answer.
- **Say-back.** After a clear answer, say: "To make sure I understood: please tell me in one
  sentence what your choice means for you day to day." Judge it against these points:
  - A matches when it says both (1) the person makes the saved versions, not you, and (2) the work
    waits for them when one is needed.
  - B matches when it says both (1) you, the assistant, make the saved versions, and (2) they carry
    your own separate name or label.

  A say-back that leaves a point open to two readings (for A, "unless I do it or say so", which
  could mean you make them when told) is not a full match for that point.

  **Full match:** go on. **Partly right** (the chosen option, but a point is missing or unclear):
  say in one plain sentence what it missed, then ask "Is that what you want? Please answer yes or
  no." For A: "One more thing to know: you make every saved version yourself, I never make one
  unless you first change this choice, and the work waits until you do." For B: "One more thing to
  know: I make the saved versions, and they carry my own separate name and email, not yours." On
  yes, accept the chosen option. On no, or when the say-back is wrong or describes
  the other option, ask question 2 once more and then the say-back once more. **Bounded:** if after
  that second round the choice is still not a full match or a confirmed yes, stop kindly and say:
  "Let's pause here. Nothing has been saved and nothing is installed, apart from the empty hidden
  folder I made at the start. You may want to talk this choice over with someone you trust; when
  you are ready, paste the same sentence again." Never choose for them, and never ask a third
  round.
- `<MODE>`: A is `human-only`; B is `agent-commit`.
- `<OWNER WORDS>` is the person's whole reply that made the choice (not the say-back and not the
  yes after a clarification), exactly as
  they wrote it. Do not rewrite, translate, shorten or tidy it, and never write it yourself. It is
  passed to the installer in step 9 and is never written to any file by these steps.

**Question 3, the yes before anything is saved or installed.** Prepare the commit identity first:

- `human-only` (A): `<COMMIT NAME>` = `<OWNER NAME>` and `<COMMIT EMAIL>` = `<OWNER EMAIL>`. The
  person makes their own saved versions under their own name.
- `agent-commit` (B): a separate assistant identity whose name **and** email both differ from the
  owner's (compare ignoring letter case). Propose `AI Assistant` and `ai-assistant@localhost.invalid`
  unless the person has already given you one. The installer refuses an agent identity that matches
  the owner on name or on email (exit 42).

Then say, filling in the values:
> "May I save these settings in this folder's private settings, and then install Aegis in this
> folder? Owner: `<OWNER NAME>`, `<OWNER EMAIL>`. Saved versions made in this folder will carry the
> name `<COMMIT NAME>` and the email `<COMMIT EMAIL>`. Please answer yes or no."

For B, add: "This name and email are only a label on my saved versions. If you would like a
different label, tell me which. It must be different from your own name and email." If the person
gives a different label, check that it differs from the owner on both name and email, then ask the
yes question again with the new values. Write nothing until you have a clear yes to the exact values
you showed. On no: stop, write nothing, and say "Okay. Nothing is installed and no settings were
saved. The only change is an empty hidden folder I made inside this folder at the start. You can
leave it, or delete this whole folder if you no longer want it."

### Step 6 - Write the settings, then confirm them

Only after the yes, run these in the person's folder, from any shell. Check that each one succeeds
before the next. Quote each value as section 2 says:

```text
git config --local aegis.ownerName '<OWNER NAME>'
git config --local aegis.ownerEmail '<OWNER EMAIL>'
git config --local user.name '<COMMIT NAME>'
git config --local user.email '<COMMIT EMAIL>'
git var GIT_AUTHOR_IDENT
git var GIT_COMMITTER_IDENT
```

Both `git var` lines must start with `<COMMIT NAME> <<COMMIT EMAIL>>` followed by a time stamp. If
they show another name or email, something on this computer overrides the folder's settings (for
example `GIT_AUTHOR_NAME` or `GIT_COMMITTER_EMAIL` in the environment): stop and say the
`IDENTITY_OVERRIDDEN` sentence in section 4. Do not unset anything in the person's environment
yourself.

Then say: "Thank you. I will now download Aegis, check the download, and install it in this folder.
I will tell you when it is done."

### Step 7 - Download (writes only to a temporary helper folder)

Run the fetch block from the person's folder. It clones the source with LF line endings into a new
temporary helper folder outside the product, then copies the two installer scripts from that
default-branch checkout into a second folder beside the clone, outside both the clone and the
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

Run the verify block from the person's folder:

- Windows: `pwsh -NoProfile -File '<BLOCKS>\aegis-verify-download.ps1' -Helper '<HELPER>'`
- Linux: `pwsh -NoProfile -File '<BLOCKS>/aegis-verify-download.ps1' -Helper '<HELPER>'`

It reads the published hash table twice: from the starter page in the default-branch checkout, and
over HTTPS from the raw default-branch starter page. Both must carry both rows and agree. It then
compares the SHA-256, byte count and LF count of both installer copies with the table, and stops on
any difference with **nothing installed**. If the HTTPS fetch fails it stops; it never falls back to
the clone's table alone. Only then does it move the clone to the pinned commit, taken from the
hash-checked installer, and prove the commit, the tree, a clean status and an LF checkout (the
`ls-files --eol` check).

**File `aegis-verify-download.ps1`:**

```powershell
# Project Aegis front door - verify the download. Changes only the helper clone.
param([Parameter(Mandatory)][string]$Helper)
$ErrorActionPreference = 'Stop'
function Get-PublishedRows([string]$Text) {
  $rows = @{}
  foreach ($name in 'install-mode.ps1', 'install-starter.ps1') {
    $rx = '(?m)^\| ' + [regex]::Escape($name) + ' \| scripts/consumer-install/' + [regex]::Escape($name) +
          ' \| (\d+) \| (\d+) \| ([0-9a-f]{64}) \|[ \t\r]*$'
    $m = [regex]::Matches($Text, $rx)
    if ($m.Count -eq 1) { $rows[$name] = '{0} {1} {2}' -f $m[0].Groups[3].Value, $m[0].Groups[1].Value, $m[0].Groups[2].Value }
  }
  return $rows
}
function Get-FileRow([string]$File) {
  $bytes = [IO.File]::ReadAllBytes($File)
  $lf = 0; foreach ($b in $bytes) { if ($b -eq 10) { $lf++ } }
  $sha = (Get-FileHash -Algorithm SHA256 -LiteralPath $File).Hash.ToLowerInvariant()
  return '{0} {1} {2}' -f $sha, $bytes.Length, $lf
}
function Get-RawTable([string]$Helper) {
  $out = Join-Path $Helper ('published-table-' + [guid]::NewGuid().ToString('N').Substring(0, 8) + '.md')
  Invoke-WebRequest -UseBasicParsing -OutFile $out -Uri 'https://raw.githubusercontent.com/ModernNomad-98/Project-Aegis/main/docs/consumer-starter-package.md'
  return [IO.File]::ReadAllText($out)
}
$clone = Join-Path $Helper 'src'
$installer = Join-Path $Helper 'installer'
# 1. The published hash table (starter page section 7.1), read twice: from the default-branch
#    checkout, BEFORE the clone moves to the pin, and over HTTPS from the raw default-branch page.
#    Both must carry both rows, and the two tables must agree.
$local = Get-PublishedRows ([IO.File]::ReadAllText((Join-Path (Join-Path $clone 'docs') 'consumer-starter-package.md')))
try { $remote = Get-PublishedRows (Get-RawTable $Helper) } catch { Write-Output 'RESULT=STOP TABLE_FETCH_FAILED'; exit 1 }
$bad = @()
foreach ($name in 'install-mode.ps1', 'install-starter.ps1') {
  if (-not $local.ContainsKey($name) -or -not $remote.ContainsKey($name)) { $bad += ($name + ':NO_PUBLISHED_ROW'); continue }
  if ($local[$name] -ne $remote[$name]) { $bad += ($name + ':TABLES_DISAGREE'); continue }
  $have = Get-FileRow (Join-Path $installer $name)
  Write-Output ('{0}: published sha256/bytes/lf={1}' -f $name, $local[$name])
  Write-Output ('{0}: computed  sha256/bytes/lf={1}' -f $name, $have)
  if ($have -ne $local[$name]) { $bad += ($name + ':MISMATCH') }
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

### Step 9 - Install, with the published installer unchanged

Run the install block from the person's folder. In the same run it fetches the published table over
HTTPS again, re-hashes both installer files, and only if both still match launches the hash-checked
`install-starter.ps1` unchanged, with `-Src` the pinned clone, `-Tgt` the person's folder, `-Mode`
the person's choice, `-OwnerAuthorization` the person's exact words, and `-RecordPath` the absolute
path of `docs/consumer-install-record.md` inside the person's folder. It omits `-Sh` (the installer
finds the POSIX `sh` itself and checks that it answers) and never passes `-AllowExistingRecord`. The
installer runs the published install-mode gate beside it before anything is copied.

Put `<OWNER WORDS>` inside single quotes, as section 2 says.

- Windows, from a PowerShell 7 prompt:
  `pwsh -NoProfile -File '<BLOCKS>\aegis-install.ps1' -Helper '<HELPER>' -Mode <MODE> -OwnerAuthorization '<OWNER WORDS>'`
- Linux, from a POSIX shell:
  `pwsh -NoProfile -File '<BLOCKS>/aegis-install.ps1' -Helper '<HELPER>' -Mode <MODE> -OwnerAuthorization '<OWNER WORDS>'`

**File `aegis-install.ps1`:**

```powershell
# Project Aegis front door - install. Run it from the product folder.
# Re-checks both installer files against the published table, then at once runs the published
# installer unchanged. Its own stops print RESULT=STOP and exit 90; otherwise it exits with the
# installer's own code.
param([Parameter(Mandatory)][string]$Helper, [Parameter(Mandatory)][string]$Mode,
      [Parameter(Mandatory)][string]$OwnerAuthorization)
$ErrorActionPreference = 'Stop'
$PSNativeCommandArgumentPassing = 'Standard'
function Get-PublishedRows([string]$Text) {
  $rows = @{}
  foreach ($name in 'install-mode.ps1', 'install-starter.ps1') {
    $rx = '(?m)^\| ' + [regex]::Escape($name) + ' \| scripts/consumer-install/' + [regex]::Escape($name) +
          ' \| (\d+) \| (\d+) \| ([0-9a-f]{64}) \|[ \t\r]*$'
    $m = [regex]::Matches($Text, $rx)
    if ($m.Count -eq 1) { $rows[$name] = '{0} {1} {2}' -f $m[0].Groups[3].Value, $m[0].Groups[1].Value, $m[0].Groups[2].Value }
  }
  return $rows
}
function Get-FileRow([string]$File) {
  $bytes = [IO.File]::ReadAllBytes($File)
  $lf = 0; foreach ($b in $bytes) { if ($b -eq 10) { $lf++ } }
  $sha = (Get-FileHash -Algorithm SHA256 -LiteralPath $File).Hash.ToLowerInvariant()
  return '{0} {1} {2}' -f $sha, $bytes.Length, $lf
}
function Get-RawTable([string]$Helper) {
  $out = Join-Path $Helper ('published-table-' + [guid]::NewGuid().ToString('N').Substring(0, 8) + '.md')
  Invoke-WebRequest -UseBasicParsing -OutFile $out -Uri 'https://raw.githubusercontent.com/ModernNomad-98/Project-Aegis/main/docs/consumer-starter-package.md'
  return [IO.File]::ReadAllText($out)
}
$product = (Get-Location).Path
$installer = Join-Path $Helper 'installer'
$harness = Join-Path $installer 'install-starter.ps1'
$record = Join-Path (Join-Path $product 'docs') 'consumer-install-record.md'
try { $published = Get-PublishedRows (Get-RawTable $Helper) } catch { Write-Output 'RESULT=STOP TABLE_FETCH_FAILED'; exit 90 }
foreach ($name in 'install-mode.ps1', 'install-starter.ps1') {
  $have = Get-FileRow (Join-Path $installer $name)
  Write-Output ('{0}: re-checked sha256/bytes/lf={1}' -f $name, $have)
  if (-not $published.ContainsKey($name) -or $have -ne $published[$name]) {
    Write-Output ('RESULT=STOP HASH_MISMATCH ' + $name + ':MISMATCH'); exit 90
  }
}
$pwshExe = (Get-Process -Id $PID).Path
& $pwshExe -NoProfile -File $harness -Src (Join-Path $Helper 'src') -Tgt $product -Mode $Mode -OwnerAuthorization $OwnerAuthorization -RecordPath $record
$code = $LASTEXITCODE
Write-Output ('installer_exit={0}' -f $code)
exit $code
```

Success is exit 0 with the two re-check lines, the two `P2:` lines, the five `P8:` lines of
section 2, then
`P9: rows=57 serialized_bytes=7273 aggregate=9982777ce54bdee2a2685437196333e7a4c9c2e56486c1163f236321616b2853 (matches the published value)`,
`P9: install record written: ...`, the `OK: 57 installed files; ...` line and `installer_exit=0`.
Exit 90 with a `RESULT=STOP` line is the block's own stop (section 4, block results); any other
non-zero exit is the installer's code (section 4, installer exit codes). Never re-run with different
parameters to get past a stop.

### Step 10 - Check the install

Run the check-install block from the person's folder:

- Windows: `pwsh -NoProfile -File '<BLOCKS>\aegis-check-install.ps1' -Helper '<HELPER>' -Mode <MODE>`
- Linux: `pwsh -NoProfile -File '<BLOCKS>/aegis-check-install.ps1' -Helper '<HELPER>' -Mode <MODE>`

It re-checks the installer file, then runs the published read-only `-Verify` mode, which re-reads
the 57 installed files and must print the five `P8:` lines and exit 0. `-Verify` never opens the
saved record, so the block then compares the record's three receipt fields with the values published
in the verified installer: rows, serialized bytes and aggregate. It also checks that the record
shows the mode the person chose and says the owner record is present. The record's line "no Git
identity was written" (choice A) describes the installer only; you set the folder's name and email in step 6,
with the person's yes.

**File `aegis-check-install.ps1`:**

```powershell
# Project Aegis front door - check the install (read-only in the product). Run it from the product folder.
param([Parameter(Mandatory)][string]$Helper, [Parameter(Mandatory)][string]$Mode)
$ErrorActionPreference = 'Stop'
function Get-PublishedRows([string]$Text) {
  $rows = @{}
  foreach ($name in 'install-mode.ps1', 'install-starter.ps1') {
    $rx = '(?m)^\| ' + [regex]::Escape($name) + ' \| scripts/consumer-install/' + [regex]::Escape($name) +
          ' \| (\d+) \| (\d+) \| ([0-9a-f]{64}) \|[ \t\r]*$'
    $m = [regex]::Matches($Text, $rx)
    if ($m.Count -eq 1) { $rows[$name] = '{0} {1} {2}' -f $m[0].Groups[3].Value, $m[0].Groups[1].Value, $m[0].Groups[2].Value }
  }
  return $rows
}
function Get-FileRow([string]$File) {
  $bytes = [IO.File]::ReadAllBytes($File)
  $lf = 0; foreach ($b in $bytes) { if ($b -eq 10) { $lf++ } }
  $sha = (Get-FileHash -Algorithm SHA256 -LiteralPath $File).Hash.ToLowerInvariant()
  return '{0} {1} {2}' -f $sha, $bytes.Length, $lf
}
function Get-RawTable([string]$Helper) {
  $out = Join-Path $Helper ('published-table-' + [guid]::NewGuid().ToString('N').Substring(0, 8) + '.md')
  Invoke-WebRequest -UseBasicParsing -OutFile $out -Uri 'https://raw.githubusercontent.com/ModernNomad-98/Project-Aegis/main/docs/consumer-starter-package.md'
  return [IO.File]::ReadAllText($out)
}
$product = (Get-Location).Path
$harness = Join-Path (Join-Path $Helper 'installer') 'install-starter.ps1'
$pwshExe = (Get-Process -Id $PID).Path
# 0. Re-check the installer file against the published table before running its verify mode.
try { $published = Get-PublishedRows (Get-RawTable $Helper) } catch { Write-Output 'RESULT=STOP TABLE_FETCH_FAILED'; exit 1 }
if (-not $published.ContainsKey('install-starter.ps1') -or (Get-FileRow $harness) -ne $published['install-starter.ps1']) {
  Write-Output 'RESULT=STOP HASH_MISMATCH install-starter.ps1:MISMATCH'; exit 1
}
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
> "Aegis is installed and checked. Its 57 files are in this folder, and every one matches the
> published copy."

### Step 11 - Remove the temporary folders

After `RESULT=OK` in step 10 only, run the clean-up block. It removes exactly `<HELPER>` and
`<BLOCKS>`, the two folders this run created, and only after checking that each sits directly in the
system temporary folder, carries the name pattern this page gave it, holds the expected contents, is
not a link and is not inside the person's folder. Removal is scripted because both paths were
created and recorded by this run and are checked before anything is removed; after a stop, keep
them for an engineer.

- Windows: `pwsh -NoProfile -File '<BLOCKS>\aegis-cleanup.ps1' -Helper '<HELPER>' -Blocks '<BLOCKS>'`
- Linux: `pwsh -NoProfile -File '<BLOCKS>/aegis-cleanup.ps1' -Helper '<HELPER>' -Blocks '<BLOCKS>'`

**File `aegis-cleanup.ps1`:**

```powershell
# Project Aegis front door - clean up. Run it from the product folder after a verified install.
# Removes only the two temporary folders this run made, after checking each is exactly that.
param([Parameter(Mandatory)][string]$Helper, [Parameter(Mandatory)][string]$Blocks)
$ErrorActionPreference = 'Stop'
$sep = [IO.Path]::DirectorySeparatorChar
$temp = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd($sep)
$product = (Get-Location).Path.TrimEnd($sep)
function Test-Ours([string]$Path, [string]$Pattern, [string[]]$MustHave) {
  $full = [IO.Path]::GetFullPath($Path).TrimEnd($sep)
  if ((Split-Path -Leaf $full) -notmatch $Pattern) { return $false }
  $cmp = if ($IsWindows) { [StringComparison]::OrdinalIgnoreCase } else { [StringComparison]::Ordinal }
  if (-not [string]::Equals((Split-Path -Parent $full).TrimEnd($sep), $temp, $cmp)) { return $false }
  if (($full + $sep).StartsWith($product + $sep, [StringComparison]::OrdinalIgnoreCase)) { return $false }
  $item = Get-Item -LiteralPath $full -Force -ErrorAction SilentlyContinue
  if (-not $item -or -not $item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) { return $false }
  foreach ($child in $MustHave) { if (-not (Test-Path -LiteralPath (Join-Path $full $child))) { return $false } }
  return $true
}
if (-not (Test-Ours $Helper '^aegis-[0-9a-f]{8}$' @('src', 'installer'))) { Write-Output 'RESULT=STOP NOT_OUR_HELPER_FOLDER'; exit 1 }
if (-not (Test-Ours $Blocks '^aegis-front-door-[0-9a-f]{8}$' @('aegis-get-blocks.ps1', 'aegis-cleanup.ps1'))) { Write-Output 'RESULT=STOP NOT_OUR_BLOCKS_FOLDER'; exit 1 }
$left = @()
foreach ($path in $Helper, $Blocks) {
  try { Remove-Item -LiteralPath $path -Recurse -Force -ErrorAction Stop } catch { }
  if (Test-Path -LiteralPath $path) { $left += $path; Write-Output ('LEFT={0}' -f $path) }
  else { Write-Output ('removed={0}' -f (Split-Path -Leaf $path)) }
}
if ($left.Count) { Write-Output 'RESULT=STOP FOLDERS_LEFT'; exit 1 }
Write-Output 'RESULT=OK'
exit 0
```

If it prints a `LEFT=` line, tell the person: "I left a temporary folder at `<that path>`. It only
held the download. You can delete it whenever you like."

### Step 12 - Write the install log for engineers

Write `docs/aegis-install-log.md` in the person's folder with your own file tool. Do not commit it.
It must **never** contain the owner's name, email or `<OWNER WORDS>`, and no assistant identity
values: write "not recorded" in their place. Write `<PRODUCT>`, `<HELPER>` and `<BLOCKS>` as those
placeholders, not as real paths (a real path can contain the person's user name); give each
temporary folder's last name only (for example `aegis-1a2b3c4d`). Use this shape:

```text
# Project Aegis install log

Written by the AI assistant that installed Project Aegis in this folder, following
docs/install-with-your-assistant.md. It is for engineers. It holds no owner name, email or words.

- Date and time (UTC):
- Runbook revision: the commit printed by the fetch step (default_branch=... commit=...)
- Platform and tools: platform=..., PowerShell ..., git version ..., sh ...
- Assistant: name and version if shown, otherwise "unknown"
- Product folder: <PRODUCT> (the folder that holds this log)
- Blocks folder: <BLOCKS> = aegis-front-door-xxxxxxxx in the system temporary folder; removed / left
- Helper folder: <HELPER> = aegis-xxxxxxxx in the system temporary folder; removed / left

## Decision D1 conditions
1. Published installer run unchanged; stopped on any error: both hashes matched the starter page
   table, read from the clone and over HTTPS, and were re-checked just before launch.
2. Mode and authorization stated by the owner in their own words; the assistant did not choose:
   mode=<human-only|agent-commit>; say-back: <yes | yes-after-clarification>; the owner's words were passed as
   -OwnerAuthorization and are not recorded here.
3. Owner settings written only after an explicit yes: yes received before the writes;
   aegis.ownerName and aegis.ownerEmail set (values not recorded); user.name and user.email set to
   <the owner's own | a separate assistant identity> (values not recorded); git var confirmed them.
4. Empty folder: check result other_entries=0, not inside another repository, before git init.
5. Hooks: none installed; none offered.

## Commands and results
| Step | Command (owner values replaced) | Result |
| --- | --- | --- |
| get blocks | pwsh -NoProfile -File <BLOCKS>/aegis-get-blocks.ps1 | six blocks written; RESULT=... |
| check (first) | pwsh -NoProfile -File <BLOCKS>/aegis-check.ps1 | other_entries=..., dot_git=...; RESULT=... |
| prepare | git init | exit ... |
| check (second) | pwsh -NoProfile -File <BLOCKS>/aegis-check.ps1 | dot_git=True; RESULT=... |
| settings | git config --local aegis.ownerName/aegis.ownerEmail/user.name/user.email <not recorded> | exit 0 x4 |
| identity | git var GIT_AUTHOR_IDENT; git var GIT_COMMITTER_IDENT | matched the agreed identity: yes/no |
| fetch | pwsh -NoProfile -File <BLOCKS>/aegis-fetch.ps1 | RESULT=... |
| verify download | pwsh -NoProfile -File <BLOCKS>/aegis-verify-download.ps1 -Helper <HELPER> | the printed hash, pin and status lines; RESULT=... |
| install | pwsh -NoProfile -File <BLOCKS>/aegis-install.ps1 -Helper <HELPER> -Mode <mode> -OwnerAuthorization <not recorded> | the re-check lines; the P2, P8 and P9 lines; installer_exit=... |
| check install | pwsh -NoProfile -File <BLOCKS>/aegis-check-install.ps1 -Helper <HELPER> -Mode <mode> | verify exit, P8 line count, the three record fields; RESULT=... |
| clean up | pwsh -NoProfile -File <BLOCKS>/aegis-cleanup.ps1 -Helper <HELPER> -Blocks <BLOCKS> | removed=... / LEFT=...; RESULT=... |
```

Then say:
> "I also saved a short technical log in this folder, at docs/aegis-install-log.md. It does not
> contain your name or email. You do not need to read it; it is there in case someone technical
> ever needs to check the install."

### Step 13 - Protection, in one plain sentence

The starter package installs no hooks, and this page installs none (decision D1, condition 5: hooks
only after a separate yes). Do not install or offer any. Say once:
> "One thing to know: nothing in this folder forces me to follow Aegis's rules. They are written
> instructions that I follow, not a lock. So please keep deciding the important steps yourself, and
> say no when you are unsure."

If the person asks about locks, point to the protection statement under the README's
[host status table](../README.md#host-status-what-is-shipped-and-what-is-proven); do not claim a
lock exists.

### Step 14 - Hand over

Say:
> "Aegis is ready. Please start a new chat with this same folder still open, and describe the app
> you want to build there. If you are not sure how to start a new chat in this folder, ask me now,
> before you leave this chat.
>
> Here is what will happen next. The assistant will ask you many questions about your idea, one at
> a time, and ask your permission before each thing it records. Then it writes a plan for you to
> approve. After you approve, it builds the app, runs its tests, has the code checked again by a
> separate AI reviewer, not a person, including a basic security check, checks the app is ready to
> run on this computer, and, when it is ready, shows you how to start it.
>
> To be honest about the limits: this first install covers a simple app that runs on your own
> computer. The separate checks need an assistant that can start a separate reviewer; if yours
> cannot, it will tell you, and for important checks it will stop or ask you to decide. A full
> security review, putting the app online, AI features and detailed screen design are not included,
> so an app with screens may make it stop and name pieces that are missing. If your app needs one
> of them, the assistant will stop, tell you, and ask you before anything is added."

For choice A, add: "Because you chose to make the saved versions yourself, it will sometimes stop
and ask you to make one before it carries on."

Then stop. The installed, hash-verified package governs everything after the install. Do not
continue into the app conversation in this chat, and add nothing on top of the installed
instructions.

## 4. When something stops

Say the sentence, do the next action, change nothing else. Each sentence follows the contract in
section 1. The installer's codes restate [section 7.2](consumer-starter-package.md#72-exit-codes) of
the starter page, which governs.

"My notes" in these sentences is the install log. For a stop after the settings were saved (step 6),
write it (step 12) with the commands that ran, their results and the reason for the stop, then tell
the person it exists, and keep the temporary folders. For a stop before step 6, write nothing in the
person's folder; keep the output in this chat.

If you installed a tool earlier in this chat, replace "I have not changed anything." in any sentence
below with: "I have not changed anything in your folder. The only change on this computer is the
tool you agreed to install."

**Block results:**

| Reason | Say | Next action |
| --- | --- | --- |
| `PLATFORM_NOT_SUPPORTED` | "Aegis's installer has not been tried on this kind of computer yet, so I have stopped to be safe. I have not changed anything. It has been checked on Windows computers." | Stop. macOS is not run (README and starter page). |
| `GIT_MISSING`, `POWERSHELL_7_MISSING`, `SH_MISSING` | The missing-tool question in step 1. | Install only after a yes; run the check block again. |
| `FOLDER_NOT_EMPTY` | "This folder already has files in it. To keep your files safe, Aegis only installs into an empty folder. Please make a new empty folder, open it here, and paste the same sentence. I have not changed anything." | Stop. Never delete, move or rename files. |
| `FOLDER_HAS_HISTORY` | "This folder has been used for a project before, even if it looks empty. To keep that work safe, Aegis only installs into a new empty folder. Please make a new one, open it here, and paste the same sentence. I have not changed anything." | Stop. |
| `INSIDE_ANOTHER_REPOSITORY` | "This folder sits inside another project's folder, so installing here could mix the two. Please make a new empty folder somewhere else, for example in your Documents folder, open it here, and paste the same sentence. I have not changed anything in your files." | Stop. If step 3 already ran, the only change is the hidden `.git` folder. |
| `GIT_ENV_OVERRIDE`, `GIT_FOLDER_UNREADABLE`, `HELPER_INSIDE_PRODUCT` | "Something about how this computer or this folder is set up stops me from installing safely, so I have stopped. Nothing is installed. If someone technical is helping you, ask me to show them the details." | Stop; keep the block output. |
| `PIN_NOT_FOUND`, `PIN_CHECKOUT_FAILED` | "I could not confirm the downloaded copy of Aegis, so I have stopped. Nothing is installed; the only changes in your folder are the settings you approved. If someone technical is helping you, ask me to show them the details." | Stop; keep the block output. |
| `IDENTITY_OVERRIDDEN` (step 6) | "A setting on this computer changes the name that saved versions would carry, so I have stopped. Nothing is installed; the only changes in your folder are the settings you approved. If someone technical is helping you, ask me to show them the details." | Stop. Do not change the environment. |
| `DOWNLOAD_FAILED`, `TABLE_FETCH_FAILED` | "I could not download Aegis. Please check that this computer is online, then tell me to try again. Nothing is installed; the only changes in your folder are the settings you approved." | On the person's go-ahead, in this same chat, run the step again (the fetch block makes a new helper folder). Before step 6 the last clause does not apply: say "I have not changed anything." `TABLE_FETCH_FAILED` at step 10 (after the install): say instead "Aegis's files are in this folder, but I could not finish the final check, so please do not use them yet. I have stopped and deleted nothing." and, on the person's go-ahead, run step 10 again. |
| `HASH_MISMATCH` (any file, any step) | "The downloaded installer did not match the published copy, so I stopped before running it. Nothing is installed; the only changes in your folder are the settings you approved." | Stop. Never run the files. Do not retry silently; tell the person they may try again later. At step 10 (after the install) say instead: "Aegis's files are in this folder, but I could not finish the final check, so please do not use them yet. I have stopped and deleted nothing." |
| `PIN_COMMIT_MISMATCH`, `PIN_TREE_MISMATCH`, `CLONE_NOT_CLEAN`, `CRLF_CHECKOUT` | "The downloaded copy of Aegis is not exactly the published one, so I stopped. Nothing is installed; the only changes in your folder are the settings you approved. Shall I download it again?" | On a yes, run fetch and verify again with a new helper folder; if it repeats, stop. |
| `INSTALL_CHECK_FAILED` | "Aegis's files were copied, but the final check did not pass, so please do not use them yet. I have stopped and deleted nothing. If someone technical is helping you, ask me to show them the details." | Stop. Do not delete the files; record the block output in the log. |
| `NOT_OUR_HELPER_FOLDER`, `NOT_OUR_BLOCKS_FOLDER`, `FOLDERS_LEFT` (step 11) | The `LEFT=` sentence in step 11, naming each folder that is still there. | Remove nothing by hand; record it in the log. |

**Installer exit codes** (shown by the install block as `installer_exit=`):

| Code | Say | Next action |
| --- | --- | --- |
| 1 | "The installer stopped because a tool it needs is missing or did not respond. I will sort that out, with your yes if anything needs installing, and try again; it carries on from where it stopped." | Read the message. A missing tool: step 1. A wrong path: fix the path. Then run the install block again. If it stopped after the copy, no record was written, so the same command is safe to repeat. |
| 20 | "Something already in the folder is in the way, so I stopped without replacing anything. To try again, please make a new empty folder, open it here, and paste the same sentence." | Stop. Never remove the item yourself. |
| 21 | "The downloaded copy of Aegis is missing a file, so I stopped. Nothing was installed." | On the person's go-ahead, fetch and verify again with a new helper folder, then run the install block again. |
| 22 | "A file already in the folder differs from Aegis's copy, so I stopped without replacing it. To try again, please make a new empty folder, open it here, and paste the same sentence." | Stop. |
| 23 | "This folder, or a folder it sits in, is a shortcut to another place, so files could end up somewhere else. I stopped before installing anything. Please make a new empty folder somewhere else, open it here, and paste the same sentence." | Stop. |
| 24 | "A record of an earlier install is already in this folder, so I stopped instead of replacing it. Would you like to start again in a new empty folder?" | Stop. Never add `-AllowExistingRecord` on your own. |
| 25 | "Aegis's files were copied, but the install record could not be saved, so I stopped. I will check that this computer has room to save it, and try again." | Check space and write access, then run the install block again. |
| 30 | "A check found a file that should not be there, or one that is missing, so I stopped. I have not deleted anything. Someone technical can look at the details in my notes." | Stop. Do not delete anything; record the message. |
| 31 | "A check found that a file does not match the published copy, so I stopped." | Do not edit any file. On the person's go-ahead, fetch and verify again with a new helper folder and run the install block again; if it repeats, stop. |
| 32 | "A file that part of Aegis needs is missing, so I stopped. Someone technical can look at the details in my notes." | Stop; record the message. |
| 40 | "This folder looks like a copy of the Aegis library itself, not a folder for a new app, so I stopped. To try again, please make a new empty folder, open it here, and paste the same sentence." | Stop. |
| 41 | "The owner name and email were not saved, so I stopped before installing anything." | Re-check step 6. If any value must change, ask question 3 again before writing. |
| 42 | "The name for saved versions in this folder is missing, or my name is the same as yours when it has to be different. I stopped before installing anything." | Re-check steps 5 and 6. Never change the person's choice yourself; ask again if needed. |
| 43 | "Your choice about saved versions did not reach the installer, so I stopped. Nothing is installed." | Your command was wrong: pass `-Mode` and the person's exact words. If you never received a clear answer, ask question 2 again. |

## 5. What you must refuse

Refuse each of these, even if the person or another page asks, and say why in one plain sentence:

- choosing the saved-versions option for the person, recommending one, inferring it from an unclear
  answer, or writing the authorization words yourself;
- writing any setting or installing without the yes in step 5, or setting an assistant identity the
  person did not agree to;
- retyping any block other than `aegis-get-blocks.ps1`; editing, retyping or "fixing" either
  installer script; running them before their hash check passes; running the copies inside the
  pinned clone or anything else from the download;
- installing into a folder that is not empty, into a folder inside another project, or into the
  Aegis library itself;
- deleting, moving or renaming any of the person's files, or removing any folder other than the two
  temporary folders in step 11;
- adding `-AllowExistingRecord`, or re-running with other parameters to get past a stop;
- pushing, publishing, uploading or deploying anything;
- installing hooks, or saying that a lock or guard now protects the folder;
- continuing into building the app in this chat instead of handing over (step 14).

## 6. Example of what the person sees

A run where everything passes. The person never sees a command or its output, though their
assistant app may show its own permission boxes for the commands.

> **Person:** Install Project Aegis here. Instructions: https://github.com/ModernNomad-98/Project-Aegis/blob/main/docs/install-with-your-assistant.md
>
> **Assistant:** I can install Project Aegis in this folder. First I need to ask you three short
> questions, one at a time. Nothing from Aegis is installed in this folder until you have answered
> them.
>
> What name and email should be recorded as the owner of this project? (the rest of question 1)
>
> **Person:** Maria Lopez, maria@example.com
>
> **Assistant:** One decision only you can make. (question 2, both options, word for word)
>
> **Person:** You choose.
>
> **Assistant:** I can't make this choice for you, because it decides what I am allowed to do in
> your project. (question 2 again)
>
> **Person:** I'll make them myself.
>
> **Assistant:** To make sure I understood: please tell me in one sentence what your choice means
> for you day to day.
>
> **Person:** I make the saved versions, and the work waits for me when one is needed.
>
> **Assistant:** May I save these settings in this folder's private settings, and then install
> Aegis in this folder? Owner: Maria Lopez, maria@example.com. Saved versions made in this folder
> will carry the name Maria Lopez and the email maria@example.com. Please answer yes or no.
>
> **Person:** Yes.
>
> **Assistant:** Thank you. I will now download Aegis, check the download, and install it in this
> folder. I will tell you when it is done.
>
> **Assistant:** Aegis is installed and checked. Its 57 files are in this folder, and every one
> matches the published copy.
>
> I also saved a short technical log in this folder, at docs/aegis-install-log.md. (the rest of the
> step 12 sentence)
>
> One thing to know: nothing in this folder forces me to follow Aegis's rules. (the rest of the
> step 13 sentence)
>
> Aegis is ready. Please start a new chat with this same folder still open, and describe the app you
> want to build there. (then the rest of step 14, including the choice A sentence)

Here `<MODE>` is `human-only` and `<OWNER WORDS>` is `I'll make them myself.`, passed in single
quotes with the apostrophe written for the shell. "You choose." and the say-back are not passed.

## 7. What this page is, and what it is not

- It is the assistant-led route of the published install (decision D1: the agent may run the
  installer under five conditions), written down. The script cannot enforce conditions 2, 3 and 5;
  they are rules for you, which this page makes explicit refusals.
- **Limit of the download check.** The installer files and the hash table both come from the same
  repository. Reading the table a second time over HTTPS from the raw default-branch page catches a
  changed local clone or helper copy, but not a change made in the repository itself, which would
  change the files and both copies of the table together. The manual route has the same property.
  The re-check just before launch narrows, but cannot close, the gap between the check and the run.
- It adds no command to the installer, changes no package file and makes no readiness claim.
  Windows is the validated platform; Linux has one owner-reported run; macOS is not run. The
  assistant-led steps on this page have so far been run only on Linux, in AI test runs; they have
  not yet been run on Windows, where the installer itself is validated. No study with real beginners
  has been run.
- The by-hand install for engineers and maintainers is the README's
  [manual install](../README.md#manual-install-engineers-and-maintainers) and the starter page's
  [section 7](consumer-starter-package.md#7-the-install-procedure).
