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
- **Ask before you act.** Installing a missing tool needs the yes in step 1. Saving the settings,
  installing Aegis and saving the short log after the install need the one yes in step 5
  (question 3), which names all three. A yes covers only what
  you named when you asked. Without a question you may run the read-only checks and create and use
  temporary folders in the computer's temporary folder (the one holding the blocks and the one
  holding the download); apart from those, the only step that changes the person's folder without a
  question is step 3, preparing the empty folder, which adds one hidden settings folder.
- **Stop, do not improvise.** When a step says stop, stop, say the given sentence, and change
  nothing more. Never work around a check.
- **Trust boundary.** Run only the blocks on this page, taken from the raw page by the extraction
  step below, never retyped. The extracted blocks you run are downloaded from the same repository
  and are **not** hash-verified. Only the two installer scripts are hash-verified: the verify block
  checks them against the starter page's published table, and the install block checks them again
  just before it runs them. Never run the copies of the scripts inside the pinned clone, or anything
  else from the download.

**Get the blocks from the raw page, never retype them.** This page's raw text is at
`https://raw.githubusercontent.com/ModernNomad-98/Project-Aegis/main/docs/install-with-your-assistant.md`.
Do this once, in step 1, after `pwsh` prints a version. The two install-time temporary folders are
the Aegis installer's own working folders and use the Aegis product prefix `aegis`; they are not
the new app's project resources (see section 7):

1. In the system temporary folder (never inside the person's folder), make a new empty folder named
   `aegis-install-` followed by 8 random lowercase hex characters, for example
   `aegis-install-3f9a1c07`. This is `<BLOCKS>`. Run everything below from the person's folder.
2. Save the block below, exactly, as `<BLOCKS>/aegis-get-blocks.ps1`. It is the only block you copy
   by hand. If your web tool gave you a summary rather than the exact text, download the raw page
   with your shell first (for example, from PowerShell 7:
   `Invoke-WebRequest -UseBasicParsing -Uri '<raw address above>' -OutFile '<BLOCKS>/raw.md'`) and copy
   the block from that file.
3. Run it from the person's folder: Windows `pwsh -NoProfile -File '<BLOCKS>\aegis-get-blocks.ps1'`,
   Linux `pwsh -NoProfile -File '<BLOCKS>/aegis-get-blocks.ps1'`. If you already downloaded the raw
   page (step 2), pass that file with `-Page '<path>'` and it uses that file instead of downloading
   again. Otherwise it downloads the raw page into `<BLOCKS>` and writes the five other blocks
   beside itself, each found exactly once by its file name. It prints `RESULT=OK`; anything else is
   a stop (`DOWNLOAD_FAILED` and `BLOCKS_FOLDER_NAME` in section 4; for any other reason, check that
   you copied this block exactly and run it again from the person's folder).

**File `aegis-get-blocks.ps1`:**

```powershell
# Project Aegis front door - get the blocks. Save this file by hand as aegis-get-blocks.ps1 inside a
# new, empty folder named aegis-install-<8 random hex characters> in the system temporary
# folder, then run it from the person's folder. It downloads the raw runbook (or reads -Page) and
# writes every other block next to itself.
param([string]$Page)
$ErrorActionPreference = 'Stop'
try {
  $blocks = $PSScriptRoot
  $product = (Get-Location).Path
  $sep = [IO.Path]::DirectorySeparatorChar
  $productFull = [IO.Path]::GetFullPath($product).TrimEnd($sep)
  $blocksFull = [IO.Path]::GetFullPath($blocks).TrimEnd($sep)
  if ((Split-Path -Leaf $blocksFull) -cnotmatch '^aegis-install-[0-9a-f]{8}$') { Write-Output 'RESULT=STOP BLOCKS_FOLDER_NAME'; exit 1 }
  $tempRoot = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd($sep)
  $cmp = if ($IsWindows) { [StringComparison]::OrdinalIgnoreCase } else { [StringComparison]::Ordinal }
  if (-not [string]::Equals((Split-Path -Parent $blocksFull).TrimEnd($sep), $tempRoot, $cmp)) { Write-Output 'RESULT=STOP BLOCKS_FOLDER_NAME'; exit 1 }
  if (($blocksFull + $sep).StartsWith($productFull + $sep, $cmp)) { Write-Output 'RESULT=STOP BLOCKS_FOLDER_NAME'; exit 1 }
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
           'aegis-check-install.ps1'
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
} catch {
  Write-Output 'RESULT=STOP BLOCK_ERROR'
  exit 1
}
```

## 2. Values you will use

The values below are a **labelled cross-check example only**, not requirements. Taken from the
[starter page](consumer-starter-package.md), they show what the current starter page publishes. The
blocks read the pin and the expected receipt from the hash-checked installer itself, and the hashes
from the starter page's table, so a later revision of that page is followed automatically. The
install block re-checks the current table; the record check in step 10 compares the saved record
with the verified installer's own values, not with the table below.

| Value | Current published value | Where it is published |
| --- | --- | --- |
| Source address | `https://github.com/ModernNomad-98/Project-Aegis.git` | starter page, section 7 P3 |
| Installer hash table | two rows, `install-mode.ps1` and `install-starter.ps1`; also read over HTTPS from `https://raw.githubusercontent.com/ModernNomad-98/Project-Aegis/main/docs/consumer-starter-package.md` | starter page, [section 7.1](consumer-starter-package.md#71-the-published-harness-p2-gate--p5-p9-runnable-as-written), the table under "Where the two scripts come from" |
| Pinned commit | `7563dc15c8bceb473ab129c534e312b9cc684ea2` | starter page, top and section 7 P3 |
| Pinned tree | `a750ed95fee2011d51364894c0acdb8771dfe46c` (starts `a750ed95`) | starter page, top and section 7 P3 |
| Five check lines | `P8: count_check=PASS installed=57 extra=0`, `P8: manifest_pins=PASS 21/21`, `P8: source_pins=PASS 36/36`, `P8: siblings=PASS absent=0`, `P8: forbidden=PASS none` | starter page, section 7 P8 and the walkthrough's S5 row |
| Receipt fields in the saved record | `Rows: 57`, `serialized bytes: 7273`, `aggregate: 9982777ce54bdee2a2685437196333e7a4c9c2e56486c1163f236321616b2853` | starter page, section 7 P9 |
| Exit codes | installer: 1, 20-25, 30-32, 40-43; the install block's own stops: 90 | starter page, [section 7.2](consumer-starter-package.md#72-exit-codes); section 4 of this page |

Values you fill in as you go. Each is an absolute path or the person's answer:

| Placeholder | What it is | Where it comes from |
| --- | --- | --- |
| `<BLOCKS>` | the folder holding the blocks; named `aegis-install-<8hex>` in the computer's temporary folder | you make it in step 1 (section 1, "Get the blocks") |
| `<PRODUCT>` | the person's folder | the `folder=` line of the check block (step 1) |
| `<HELPER>` | the temporary helper folder that holds the download; named `aegis-install-<8hex>` in the computer's temporary folder | the `HELPER=` line of the fetch block (step 7) |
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

Each block prints `KEY=VALUE` lines and ends with one `RESULT=` line on every path: `RESULT=OK`, or
`RESULT=STOP` followed by a reason. A STOP reason maps to a sentence in [section 4](#4-when-something-stops).
A block that ends without a `RESULT=` line is a stop too, and `RESULT=STOP BLOCK_ERROR` is a stop:
before the settings are saved (step 6), say the `GIT_ENV_OVERRIDE` sentence; after the settings are
saved and before the install block has run, say: "Something unexpected went wrong in this step, so
I have stopped. Nothing is installed; the only changes in your folder are the settings you
approved and the empty hidden folder I made at the start. If someone technical is helping you, ask
me to show them the details."; once the install
block has started, files may have been copied, so say: "Aegis's files may have been copied into
this folder, but the install did not finish its check, so please do not use them yet. I have
stopped and deleted nothing. If someone technical is helping you, ask me to show them the
details." Keep the output in every case.

## 3. Step by step

### Step 1 - Kind of computer, tools, blocks and checks (silent unless there is a problem)

**First, before any tool check or install, find out which kind of computer this is, without
installing anything.** Use what your own environment already tells you:

- In PowerShell 7, read `$IsWindows`, `$IsLinux` and `$IsMacOS` (do not use `$env:OS`: it is empty
  outside Windows).
- In a POSIX shell, run `uname -s`. `Darwin` means a Mac; `Linux` means Linux; `MINGW*`, `MSYS*`
  and `CYGWIN*` mean Windows (a POSIX shell such as Git Bash running on Windows); anything else is
  neither Windows nor Linux.
- In Command Prompt, `echo %OS%` prints `Windows_NT` on Windows.

On a Mac (`Darwin` or `$IsMacOS`), or on anything that is neither Windows nor Linux, stop now and
say the `PLATFORM_NOT_SUPPORTED` sentence in section 4. Never ask to install a tool on a Mac. The
check block below repeats this check (`platform=`) as a backstop.

Then run `git --version` and `pwsh -NoProfile -Command '$PSVersionTable.PSVersion.ToString()'`. If both
print a version, get the blocks (section 1), then run the check block from the person's folder. If
one is missing, follow **If a tool is missing** below first; after a tool is installed, get the
blocks (section 1) if you do not have them yet, then run the check block.

**File `aegis-check.ps1`:**

```powershell
# Project Aegis front door - check (read-only). Run it from the product folder.
# It writes nothing. It prints KEY=VALUE lines and ends with one RESULT line.
$ErrorActionPreference = 'Stop'
function Out-Line([string]$Key, [string]$Value) { Write-Output ('{0}={1}' -f $Key, $Value) }
try {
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
  if ($shOk) { Out-Line 'sh' 'present' } else { Out-Line 'sh' 'missing'; $stop += 'SH_MISSING' }
  # The folder: empty, or holding only the real .git directory of a repository with no history yet.
  $folder = (Get-Location).Path
  Out-Line 'folder' $folder
  if ($env:GIT_DIR -or $env:GIT_WORK_TREE) { $stop += 'GIT_ENV_OVERRIDE' }
  $others = @(Get-ChildItem -LiteralPath $folder -Force | Where-Object { if ($IsWindows) { $_.Name -ne '.git' } else { $_.Name -cne '.git' } })
  Out-Line 'other_entries' $others.Count
  if ($others.Count -gt 0) { $stop += 'FOLDER_NOT_EMPTY' }
  # The folder and every folder above it must be real folders, not shortcuts (installer exit 23).
  $cursor = [IO.Path]::GetFullPath($folder).TrimEnd([IO.Path]::DirectorySeparatorChar)
  while ($cursor) {
    $attrs = $null
    try { $attrs = [IO.File]::GetAttributes($cursor) } catch { $attrs = $null }
    $link = ($null -ne $attrs -and ($attrs -band [IO.FileAttributes]::ReparsePoint))
    $item = Get-Item -LiteralPath $cursor -Force -ErrorAction SilentlyContinue
    if ($item -and $item.LinkType) { $link = $true }
    if ($link) { $stop += 'FOLDER_IS_LINK'; break }
    $parentPath = [IO.Path]::GetDirectoryName($cursor)
    if (-not $parentPath -or $parentPath -eq $cursor) { break }
    $cursor = $parentPath
  }
  # .git must be a real directory (not a file, symbolic link or junction); the git directory git
  # reports must resolve inside the product folder.
  $dotGitPath = Join-Path $folder '.git'
  $dotGit = Test-Path -LiteralPath $dotGitPath
  Out-Line 'dot_git' $dotGit
  $dotGitReal = $false
  if ($dotGit) {
    $dotGitAttrs = $null
    try { $dotGitAttrs = [IO.File]::GetAttributes($dotGitPath) } catch { $dotGitAttrs = $null }
    $dotGitItem = Get-Item -LiteralPath $dotGitPath -Force -ErrorAction SilentlyContinue
    $dotGitLink = ($null -ne $dotGitAttrs -and ($dotGitAttrs -band [IO.FileAttributes]::ReparsePoint))
    if ($dotGitItem -and $dotGitItem.LinkType) { $dotGitLink = $true }
    if ($null -ne $dotGitAttrs -and ($dotGitAttrs -band [IO.FileAttributes]::Directory) -and -not $dotGitLink) { $dotGitReal = $true } else { $stop += 'DOT_GIT_NOT_REAL' }
  }
  if ($git -ne 'missing') {
    if ($dotGitReal) {
      $prefix = ((& git -C $folder rev-parse --show-prefix 2>$null) -join '').Trim()
      if ($LASTEXITCODE -ne 0 -or $prefix) { $stop += 'GIT_FOLDER_UNREADABLE' }
      $gitDirRaw = ((& git -C $folder rev-parse --git-dir 2>$null) -join '').Trim()
      $gitDirOk = $false
      if ($LASTEXITCODE -eq 0 -and $gitDirRaw) {
        if (-not [IO.Path]::IsPathRooted($gitDirRaw)) { $gitDirRaw = Join-Path $folder $gitDirRaw }
        $gitDirFull = [IO.Path]::GetFullPath($gitDirRaw).TrimEnd([IO.Path]::DirectorySeparatorChar)
        $folderFull = [IO.Path]::GetFullPath($folder).TrimEnd([IO.Path]::DirectorySeparatorChar)
        $cmp = if ($IsWindows) { [StringComparison]::OrdinalIgnoreCase } else { [StringComparison]::Ordinal }
        if ($gitDirFull.StartsWith($folderFull + [IO.Path]::DirectorySeparatorChar, $cmp)) { $gitDirOk = $true }
      }
      if (-not $gitDirOk) { $stop += 'GIT_FOLDER_UNREADABLE' }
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
} catch {
  Out-Line 'RESULT' 'STOP BLOCK_ERROR'
  exit 1
}
```

**Platform rules.** Windows with PowerShell 7 is the validated platform for the scripted install.
Linux has one owner-reported run on one container, which the starter page records as unverified in
the repository. macOS has not been run: the assistant stops on a Mac before any tool check or
install (above), and the check block stops again on `platform=macos`. The assistant-led steps on
this page have so far been run only on Linux, in AI test runs (section 7).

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

On yes, and only for the tool that yes named, install it without prompts, with the operating
system's own package manager:

- Windows, non-interactive:
  `winget install --id Git.Git --exact --source winget --accept-package-agreements --accept-source-agreements --silent`
  or
  `winget install --id Microsoft.PowerShell --exact --source winget --accept-package-agreements --accept-source-agreements --silent`.
- Linux, non-interactive: `sudo apt-get install -y git` on Debian or Ubuntu (or that distribution's
  own package manager), and for PowerShell 7 Microsoft's own instructions for that distribution.

If you cannot, give the person the official page for this computer and say: "I could not install it
myself. Please open this official page, download the version for your computer, and run it. If it
asks you something you do not understand, tell me what it says. Tell me when it has finished."
Official pages: Git, [git-scm.com/downloads](https://git-scm.com/downloads) (Windows:
[git-scm.com/download/win](https://git-scm.com/download/win); on Windows it also provides the POSIX
`sh` the installer needs); PowerShell 7 for Windows,
[Microsoft's Windows install page](https://learn.microsoft.com/powershell/scripting/install/installing-powershell-on-windows),
and for Linux,
[Microsoft's Linux install page](https://learn.microsoft.com/powershell/scripting/install/installing-powershell-on-linux).

If the block reports `SH_MISSING`, the two tools are present but the small POSIX shell the installer
needs was not found. On Windows that shell ships with Git for Windows: ask the Git missing-tool
question above (naming Git for Windows), and on a yes reinstall or install Git for Windows with the
command in this step. On Linux, install Git or a POSIX shell with the distribution's package
manager, on a yes. Then get the blocks (section 1) if you do not have them yet and run the check
block from the person's folder again. If it still reports `SH_MISSING`, stop and ask someone
technical to check where Git is installed; do not pass a shell path yourself.

After a yes and a successful install, get the blocks (section 1) if you do not have them yet, then
run the check block from the person's folder. If the new tool is not found until the assistant app
restarts, use the sentence for the state of the folder:
- On the first pass, before step 3, say: "The tool is installed, but this app has to be closed and
  opened again before it can find it. Please close this app, open it again, open this same folder,
  and paste the same sentence. Nothing in your folder has changed."
- If step 3 has already run (for example, installer exit 1 sent you back here), say the same
  sentence without its last sentence, then add: "The settings you approved and the empty hidden
  folder I made at the start are still in your folder." If the install block had already copied
  files, add: "Aegis's files that were already copied are still there, and I have not deleted
  anything."
On no: stop. Before step 3, say "Okay. I have not changed anything in your folder. Aegis cannot be
installed without it." After step 3, say "Okay. I have not added anything else to your folder.
Aegis cannot be installed without it." If the blocks already exist, add: "A temporary folder for
the instructions is in the computer's temporary folder."

### Step 2 - The folder must be empty

The check block's folder rule is the published one-folder rule (decision D1, condition 4): the
folder may hold nothing, or only the real `.git` folder of a repository that has no history yet,
and it must not sit inside another repository. `.git` must be a real folder, not a file, symbolic
link or junction, and the git folder it names must resolve inside the person's folder; the folder
and every folder above it must be real folders, not shortcuts (the installer refuses a shortcut at
exit 23). The block checks the folders above even when this folder already has its own `.git`. The
new-branch variant of the rule is for engineers and stays on the manual page. Never delete, move or
rename anything in the person's folder to make it empty.

If the result includes `FOLDER_NOT_EMPTY`, `FOLDER_HAS_HISTORY` or `INSIDE_ANOTHER_REPOSITORY`,
stop and say the sentence for that reason in section 4.

### Step 3 - Prepare the folder (the one step without a question)

If the check block printed `dot_git=False`, run `git init` in the person's folder. It creates only
the hidden `.git` folder. Run the check block again; it must print `dot_git=True` and `RESULT=OK`.
If it stopped, use section 4. Say nothing about this step unless the person asks.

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
> They are not added to your project's files. Your answer to the next question decides whether they
> also appear on the saved versions of your app."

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
> B. I may make saved versions, under a separate name and email of my own. The name and email are
> only a label on a saved version, not a separate file. If you choose this, saved versions made in
> this folder will carry my name and email by default, including any saved version you make in this
> folder yourself, unless a different name is set for it first. This means that in this folder my
> name alone will not tell my saved versions apart from yours. I will still follow the approval
> steps before each one.
>
> Please answer in a short sentence of your own, starting with A or B."

These consequences are what the installed rules do: under A the installed instructions make no
saved version themselves (a later change to B needs the person's confirmed, recorded decision), and
the planning step stops while the folder has unsaved changes; under B saved versions made in this
folder use the separate identity and current approval by default, including any the person makes in
this folder, and the install record adds that each saved version the assistant makes carries a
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
  - B matches when it says both (1) you, the assistant, make the saved versions, and (2) saved
    versions made in this folder carry your own separate name or label by default, including any
    the person makes in this folder unless a different name is set.

  A say-back that leaves a point open to two readings (for A, "unless I do it or say so", which
  could mean you make them when told) is not a full match for that point.

  **Full match:** go on. **Partly right** (the chosen option, but a point is missing or unclear):
  say in one plain sentence what it missed, then ask "Is that what you want? Please answer yes or
  no." For A: "One more thing to know: you make every saved version yourself, I never make one
  unless you first change this choice, and the work waits until you do." For B: "One more thing to
  know: I make the saved versions, and saved versions made in this folder carry my own separate
  name and email, not yours, including any you make in this folder unless a different name is set
  for it." On
  yes, accept the chosen option. On no, or when the say-back is wrong or describes
  the other option, ask question 2 once more and then the say-back once more. **Bounded:** if after
  that second round the choice is still not a full match or a confirmed yes, stop kindly and say:
  "Let's pause here. Nothing has been saved and nothing is installed; in your folder the only
  change is the empty hidden folder I made at the start, and a temporary folder for the
  instructions is in the computer's temporary folder. You may want to talk this choice over with
  someone you trust; when you are ready, paste the same sentence again." Never choose for them,
  and never ask a third round.
- `<MODE>`: A is `human-only`; B is `agent-commit`.
- `<OWNER WORDS>` is the person's whole reply that made the choice (not the say-back and not the
  yes after a clarification), exactly as
  they wrote it. Do not rewrite, translate, shorten or tidy it, and never write it yourself. It is
  passed to the installer in step 9 and is never written to any file by these steps: the published
  installer passes the fixed marker `owner-authorization-stated` to the mode gate
  (`scripts/consumer-install/install-starter.ps1:148-151`) and the install record says the owner
  values are "values not recorded" (`scripts/consumer-install/install-starter.ps1:624`).

**Question 3, the yes before anything is saved or installed.** Prepare the commit identity first:

- `human-only` (A): `<COMMIT NAME>` = `<OWNER NAME>` and `<COMMIT EMAIL>` = `<OWNER EMAIL>`. The
  person makes their own saved versions under their own name.
- `agent-commit` (B): a separate assistant identity whose name **and** email both differ from the
  owner's (compare ignoring letter case). Propose `AI Assistant` and `ai-assistant@localhost.invalid`
  unless the person has already given you one. Before you ask the question, check that the proposed
  name differs from the owner's name and the proposed email differs from the owner's email; if
  either is the same, choose a different label first. The installer refuses an agent identity that
  matches the owner on name or on email (exit 42).

Then say, filling in the values. For A, say:
> "May I save these settings in this folder's private settings, install Aegis in this folder, and
> after the install passes its checks, save a short technical log at docs/aegis-install-log.md in
> this folder? Owner: `<OWNER NAME>`, `<OWNER EMAIL>`. Saved versions made in this folder will
> carry the name `<COMMIT NAME>` and the email `<COMMIT EMAIL>`. The log will contain a few
> technical details about the install. I am instructed to leave out the owner name and email you
> gave me, the words you used to choose who makes the saved versions, the name of this folder, and
> paths that contain your home folder. Before I save it, I will run a local check on the exact log
> text; if that check does not pass, I will save no log and tell you. Please answer yes or no."

For B, say all of this, with the label note before the question:
> "May I save these settings in this folder's private settings, install Aegis in this folder, and
> after the install passes its checks, save a short technical log at docs/aegis-install-log.md in
> this folder? Owner: `<OWNER NAME>`, `<OWNER EMAIL>`. Saved versions made in this folder will
> carry the name `<COMMIT NAME>` and the email `<COMMIT EMAIL>`. This name and email are what saved
> versions made in this folder carry by default, including any saved version you make yourself in
> this folder unless you set another name. If you would like a different label, tell me which; it
> must be different from your own name and email. The log will contain a few technical details
> about the install. I am instructed to leave out the owner name and email you gave me, the words
> you used to choose who makes the saved versions, the name of this folder, and paths that contain
> your home folder. Before I save it, I will run a local check on the exact log text; if that check
> does not pass, I will save no log and tell you. Please answer yes or no."

If the person gives a different label, check that it differs from the owner on both name and email,
then ask the yes question again with the new values (for B, with the label note before the
question). Write nothing until you have a clear yes to the exact values you showed. On no: stop,
write no setting, and say "Okay. Nothing is installed and no settings were saved. In your folder the
only change is an empty hidden folder I made at the start, and a temporary folder for the
instructions is in the computer's temporary folder. You can leave the empty folder, or delete this
whole folder if you no longer want it."

### Step 6 - Write the settings, then confirm them

Only after the yes, first run the check block again from the person's folder and require
`RESULT=OK`; it again confirms that the folder and every folder above it are real folders, not
shortcuts, and that `.git` is a real folder. If it stops, use section 4 and write no setting.

Then run these in the person's folder, from PowerShell 7 or a POSIX shell only (not Command Prompt:
cmd.exe treats single quotes as literal characters). Check that each one succeeds before the next.
Quote each value as section 2 says:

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

Run the fetch block from the person's folder. It creates a new temporary helper folder named
`aegis-install-<8 random lowercase hex>` directly in the computer's temporary folder,
outside the product. It clones the source with LF line endings into `<HELPER>/src`, then copies
the two installer scripts from that default-branch checkout into `<HELPER>/installer`, outside
both the clone and the product. Note the `HELPER=` line: it is `<HELPER>` from now on. Leave the
helper folder and the blocks folder alone between steps.

**File `aegis-fetch.ps1`:**

```powershell
# Project Aegis front door - fetch. Run it from the product folder.
# It writes only inside a new helper folder in the system temporary folder.
$ErrorActionPreference = 'Stop'
try {
  $sep = [IO.Path]::DirectorySeparatorChar
  $product = (Get-Location).Path
  $productFull = [IO.Path]::GetFullPath($product).TrimEnd($sep)
  $helper = Join-Path ([IO.Path]::GetTempPath()) ('aegis-install-' + [guid]::NewGuid().ToString('N').Substring(0, 8))
  $cmp = if ($IsWindows) { [StringComparison]::OrdinalIgnoreCase } else { [StringComparison]::Ordinal }
  if (($helper + $sep).StartsWith($productFull + $sep, $cmp)) {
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
} catch {
  Write-Output 'RESULT=STOP BLOCK_ERROR'
  exit 1
}
```

The fixed part of the temporary folder names (`aegis-install-` plus 8 hex characters) is short on
purpose, so the clone's deepest path stays short under the Windows 260-character path limit.

### Step 8 - Check the download before anything runs

Run the verify block from the person's folder:

- Windows: `pwsh -NoProfile -File '<BLOCKS>\aegis-verify-download.ps1' -Helper '<HELPER>'`
- Linux: `pwsh -NoProfile -File '<BLOCKS>/aegis-verify-download.ps1' -Helper '<HELPER>'`

It validates `<HELPER>` (its name, its place directly in the computer's temporary folder, that it
is a real folder and not inside the product, and that it holds `src` and `installer`). It reads the
published hash table twice: from the starter page in the default-branch checkout, and over HTTPS
from the raw default-branch starter page. Both must carry both rows and agree. It then compares the
SHA-256, byte count and LF count of both installer copies with the table, and stops on any
difference with **nothing installed**. If the HTTPS fetch fails it stops; it never falls back to
the clone's table alone. Only then does it move the clone to the pinned commit, taken from the
hash-checked installer, and check the commit, the tree and a clean status. It also checks that the
working copy of `AGENTS.md`, `CLAUDE.md` and the skills folders has no CRLF line endings (`git
ls-files --eol` over those paths only; other files are not checked). On `RESULT=OK` it saves the
verified table as `<HELPER>/verified-table.md` for step 10; step 10 never fetches from main again.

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
  $out = Join-Path $Helper 'raw-table.md'
  Invoke-WebRequest -UseBasicParsing -OutFile $out -Uri 'https://raw.githubusercontent.com/ModernNomad-98/Project-Aegis/main/docs/consumer-starter-package.md'
  return [IO.File]::ReadAllText($out)
}
function Test-OurHelper([string]$Path, [string]$Product) {
  $sep = [IO.Path]::DirectorySeparatorChar
  if (-not $Path) { return $false }
  try { $full = [IO.Path]::GetFullPath($Path).TrimEnd($sep) } catch { return $false }
  if ((Split-Path -Leaf $full) -cnotmatch '^aegis-install-[0-9a-f]{8}$') { return $false }
  $temp = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd($sep)
  $cmp = if ($IsWindows) { [StringComparison]::OrdinalIgnoreCase } else { [StringComparison]::Ordinal }
  if (-not [string]::Equals((Split-Path -Parent $full).TrimEnd($sep), $temp, $cmp)) { return $false }
  if (($full + $sep).StartsWith(([IO.Path]::GetFullPath($Product).TrimEnd($sep)) + $sep, $cmp)) { return $false }
  try { $attrs = [IO.File]::GetAttributes($full) } catch { return $false }
  if (-not ($attrs -band [IO.FileAttributes]::Directory) -or ($attrs -band [IO.FileAttributes]::ReparsePoint)) { return $false }
  foreach ($child in 'src', 'installer') {
    $childPath = Join-Path $full $child
    if (-not (Test-Path -LiteralPath $childPath -PathType Container)) { return $false }
    try { $childAttrs = [IO.File]::GetAttributes($childPath) } catch { return $false }
    if ($childAttrs -band [IO.FileAttributes]::ReparsePoint) { return $false }
  }
  return $true
}
try {
  $product = (Get-Location).Path
  if (-not (Test-OurHelper $Helper $product)) { Write-Output 'RESULT=STOP NOT_OUR_HELPER_FOLDER'; exit 1 }
  $clone = Join-Path $Helper 'src'
  $installer = Join-Path $Helper 'installer'
  # 1. The published hash table (starter page section 7.1), read twice: from the default-branch
  #    checkout, BEFORE the clone moves to the pin, and over HTTPS from the raw default-branch page.
  #    Both must carry both rows, and the two tables must agree.
  $local = Get-PublishedRows ([IO.File]::ReadAllText((Join-Path (Join-Path $clone 'docs') 'consumer-starter-package.md')))
  try { $remoteText = Get-RawTable $Helper; $remote = Get-PublishedRows $remoteText } catch { Write-Output 'RESULT=STOP TABLE_FETCH_FAILED'; exit 1 }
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
  # 3. Move the helper clone to the pinned commit; check commit, tree, clean status and the
  #    working-copy line endings of AGENTS.md, CLAUDE.md and .claude/skills only.
  & git -C $clone -c advice.detachedHead=false checkout -q --detach $pin
  if ($LASTEXITCODE -ne 0) { Write-Output 'RESULT=STOP PIN_CHECKOUT_FAILED'; exit 1 }
  $head = ((& git -C $clone rev-parse HEAD) -join '').Trim()
  $headTree = ((& git -C $clone rev-parse 'HEAD^{tree}') -join '').Trim()
  $dirty = @(& git -C $clone status --porcelain)
  $statusExit = $LASTEXITCODE
  $eolLines = @(& git -C $clone ls-files --eol -- AGENTS.md CLAUDE.md .claude/skills)
  $eolExit = $LASTEXITCODE
  $crlf = @($eolLines | Where-Object { $_ -match 'w/crlf' })
  Write-Output ('pin commit={0} tree={1}' -f $head, $headTree)
  Write-Output ('clean_status={0} crlf_files={1}' -f ($dirty.Count -eq 0), $crlf.Count)
  if ($head -ne $pin) { Write-Output 'RESULT=STOP PIN_COMMIT_MISMATCH'; exit 1 }
  if ($headTree -ne $tree) { Write-Output 'RESULT=STOP PIN_TREE_MISMATCH'; exit 1 }
  if ($statusExit -ne 0 -or $eolExit -ne 0) { Write-Output 'RESULT=STOP BLOCK_ERROR'; exit 1 }
  if ($dirty.Count) { Write-Output 'RESULT=STOP CLONE_NOT_CLEAN'; exit 1 }
  if ($crlf.Count) { Write-Output 'RESULT=STOP CRLF_CHECKOUT'; exit 1 }
  [IO.File]::WriteAllText((Join-Path $Helper 'verified-table.md'), $remoteText, (New-Object Text.UTF8Encoding($false)))
  Write-Output 'RESULT=OK'
  exit 0
} catch {
  Write-Output 'RESULT=STOP BLOCK_ERROR'
  exit 1
}
```

Cross-check the printed `pin commit=` and `tree=` against section 2. If they differ from the values
there but the hash check passed, the starter page governs: continue, and record the difference in
the install log.

### Step 9 - Install, with the published installer unchanged

Run the install block from the person's folder. It validates `<HELPER>` as step 8 does. In the same
run it fetches the published table over HTTPS again, re-hashes both installer files, and only if
both still match launches the hash-checked `install-starter.ps1` unchanged, with `-Src` the pinned
clone, `-Tgt` the person's folder, `-Mode` the person's choice, `-OwnerAuthorization` the person's
exact words, and `-RecordPath` the absolute path of `docs/consumer-install-record.md` inside the
person's folder. On `RESULT=OK` it saves the table it just verified as
`<HELPER>/verified-table.md` for step 10. It omits `-Sh` (the installer finds the POSIX `sh`
itself and checks that it answers) and never passes `-AllowExistingRecord`. The installer runs the
published install-mode gate beside it before anything is copied.

Put `<OWNER WORDS>` inside single quotes, as section 2 says.

- Windows, from a PowerShell 7 prompt:
  `pwsh -NoProfile -File '<BLOCKS>\aegis-install.ps1' -Helper '<HELPER>' -Mode <MODE> -OwnerAuthorization '<OWNER WORDS>'`
- Linux, from a POSIX shell:
  `pwsh -NoProfile -File '<BLOCKS>/aegis-install.ps1' -Helper '<HELPER>' -Mode <MODE> -OwnerAuthorization '<OWNER WORDS>'`

**File `aegis-install.ps1`:**

```powershell
# Project Aegis front door - install. Run it from the product folder.
# Re-checks both installer files against the published table, then at once runs the published
# installer unchanged. Its own stops print RESULT=STOP and exit 90. On installer success it prints
# RESULT=OK and exits 0; on an installer stop it prints installer_exit=<code> and
# RESULT=STOP INSTALLER_STOPPED and exits with the installer's code.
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
  $out = Join-Path $Helper 'raw-table.md'
  Invoke-WebRequest -UseBasicParsing -OutFile $out -Uri 'https://raw.githubusercontent.com/ModernNomad-98/Project-Aegis/main/docs/consumer-starter-package.md'
  return [IO.File]::ReadAllText($out)
}
function Test-OurHelper([string]$Path, [string]$Product) {
  $sep = [IO.Path]::DirectorySeparatorChar
  if (-not $Path) { return $false }
  try { $full = [IO.Path]::GetFullPath($Path).TrimEnd($sep) } catch { return $false }
  if ((Split-Path -Leaf $full) -cnotmatch '^aegis-install-[0-9a-f]{8}$') { return $false }
  $temp = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd($sep)
  $cmp = if ($IsWindows) { [StringComparison]::OrdinalIgnoreCase } else { [StringComparison]::Ordinal }
  if (-not [string]::Equals((Split-Path -Parent $full).TrimEnd($sep), $temp, $cmp)) { return $false }
  if (($full + $sep).StartsWith(([IO.Path]::GetFullPath($Product).TrimEnd($sep)) + $sep, $cmp)) { return $false }
  try { $attrs = [IO.File]::GetAttributes($full) } catch { return $false }
  if (-not ($attrs -band [IO.FileAttributes]::Directory) -or ($attrs -band [IO.FileAttributes]::ReparsePoint)) { return $false }
  foreach ($child in 'src', 'installer') {
    $childPath = Join-Path $full $child
    if (-not (Test-Path -LiteralPath $childPath -PathType Container)) { return $false }
    try { $childAttrs = [IO.File]::GetAttributes($childPath) } catch { return $false }
    if ($childAttrs -band [IO.FileAttributes]::ReparsePoint) { return $false }
  }
  return $true
}
try {
  $product = (Get-Location).Path
  if (-not (Test-OurHelper $Helper $product)) { Write-Output 'RESULT=STOP NOT_OUR_HELPER_FOLDER'; exit 90 }
  $installer = Join-Path $Helper 'installer'
  $harness = Join-Path $installer 'install-starter.ps1'
  $record = Join-Path (Join-Path $product 'docs') 'consumer-install-record.md'
  try { $remoteText = Get-RawTable $Helper; $published = Get-PublishedRows $remoteText } catch { Write-Output 'RESULT=STOP TABLE_FETCH_FAILED'; exit 90 }
  foreach ($name in 'install-mode.ps1', 'install-starter.ps1') {
    $have = Get-FileRow (Join-Path $installer $name)
    Write-Output ('{0}: re-checked sha256/bytes/lf={1}' -f $name, $have)
    if (-not $published.ContainsKey($name) -or $have -ne $published[$name]) {
      Write-Output ('RESULT=STOP HASH_MISMATCH ' + $name + ':MISMATCH'); exit 90
    }
  }
  [IO.File]::WriteAllText((Join-Path $Helper 'verified-table.md'), $remoteText, (New-Object Text.UTF8Encoding($false)))
  $pwshExe = (Get-Process -Id $PID).Path
  & $pwshExe -NoProfile -File $harness -Src (Join-Path $Helper 'src') -Tgt $product -Mode $Mode -OwnerAuthorization $OwnerAuthorization -RecordPath $record
  $code = $LASTEXITCODE
  Write-Output ('installer_exit={0}' -f $code)
  if ($code -eq 0) { Write-Output 'RESULT=OK'; exit 0 }
  Write-Output 'RESULT=STOP INSTALLER_STOPPED'
  exit $code
} catch {
  Write-Output 'RESULT=STOP BLOCK_ERROR'
  exit 90
}
```

Success is exit 0 with the two re-check lines, the two `P2:` lines, five `P8:` lines, then a `P9:`
line whose `rows=`, `serialized_bytes=` and `aggregate=` match the values the verified installer
carries (the receipt values in section 2 are a labelled cross-check example only), a `P9: install
record written: ...` line, the `OK:` line and `installer_exit=0`. A `RESULT=STOP` with the block's
own stop reason and exit 90 is the block's own stop (section 4, block results).
`RESULT=STOP INSTALLER_STOPPED` means the installer stopped with its own code, printed as
`installer_exit=<code>` and used as the exit code (section 4, installer exit codes). Never re-run
with different parameters to get past a stop.

### Step 10 - Check the install

Run the check-install block from the person's folder:

- Windows: `pwsh -NoProfile -File '<BLOCKS>\aegis-check-install.ps1' -Helper '<HELPER>' -Mode <MODE>`
- Linux: `pwsh -NoProfile -File '<BLOCKS>/aegis-check-install.ps1' -Helper '<HELPER>' -Mode <MODE>`

It validates `<HELPER>`, re-hashes **both** installer files against the table saved earlier in this
session at `<HELPER>/verified-table.md` (never fetching main again), then runs the published
read-only `-Verify` mode, which re-reads the 57 installed files and must print the five `P8:` lines
and exit 0. `-Verify` never opens the saved record, so the block then compares the record's three
receipt fields with the values published in the verified installer: rows, serialized bytes and
aggregate. It also checks that the record shows the mode the person chose and says the owner record
is present; the record-line checks tolerate trailing spaces. The record's line "no Git identity was
written" (choice A) describes the installer only; you set the folder's name and email in step 6,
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
function Test-OurHelper([string]$Path, [string]$Product) {
  $sep = [IO.Path]::DirectorySeparatorChar
  if (-not $Path) { return $false }
  try { $full = [IO.Path]::GetFullPath($Path).TrimEnd($sep) } catch { return $false }
  if ((Split-Path -Leaf $full) -cnotmatch '^aegis-install-[0-9a-f]{8}$') { return $false }
  $temp = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd($sep)
  $cmp = if ($IsWindows) { [StringComparison]::OrdinalIgnoreCase } else { [StringComparison]::Ordinal }
  if (-not [string]::Equals((Split-Path -Parent $full).TrimEnd($sep), $temp, $cmp)) { return $false }
  if (($full + $sep).StartsWith(([IO.Path]::GetFullPath($Product).TrimEnd($sep)) + $sep, $cmp)) { return $false }
  try { $attrs = [IO.File]::GetAttributes($full) } catch { return $false }
  if (-not ($attrs -band [IO.FileAttributes]::Directory) -or ($attrs -band [IO.FileAttributes]::ReparsePoint)) { return $false }
  foreach ($child in 'src', 'installer') {
    $childPath = Join-Path $full $child
    if (-not (Test-Path -LiteralPath $childPath -PathType Container)) { return $false }
    try { $childAttrs = [IO.File]::GetAttributes($childPath) } catch { return $false }
    if ($childAttrs -band [IO.FileAttributes]::ReparsePoint) { return $false }
  }
  return $true
}
try {
  $product = (Get-Location).Path
  if (-not (Test-OurHelper $Helper $product)) { Write-Output 'RESULT=STOP NOT_OUR_HELPER_FOLDER'; exit 1 }
  $installer = Join-Path $Helper 'installer'
  $harness = Join-Path $installer 'install-starter.ps1'
  $pwshExe = (Get-Process -Id $PID).Path
  # 0. Re-hash both installer files against the table saved in this session's helper folder by the
  #    verify block (or the install block). The default branch is not fetched again here.
  $tablePath = Join-Path $Helper 'verified-table.md'
  if (-not (Test-Path -LiteralPath $tablePath -PathType Leaf)) { Write-Output 'RESULT=STOP VERIFIED_TABLE_MISSING'; exit 1 }
  $published = Get-PublishedRows ([IO.File]::ReadAllText($tablePath))
  foreach ($name in 'install-mode.ps1', 'install-starter.ps1') {
    if (-not $published.ContainsKey($name)) { Write-Output ('RESULT=STOP HASH_MISMATCH ' + $name + ':NO_SAVED_ROW'); exit 1 }
    if ((Get-FileRow (Join-Path $installer $name)) -ne $published[$name]) {
      Write-Output ('RESULT=STOP HASH_MISMATCH ' + $name + ':MISMATCH'); exit 1
    }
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
  $receiptRx = '^- Rows: (\d+); serialized bytes: (\d+); aggregate: ([0-9a-f]{64})[ \t]*$'
  $receipt = @($lines | Where-Object { $_ -match $receiptRx })
  $fields = @{ rows = ''; bytes = ''; aggregate = '' }
  if ($receipt.Count -eq 1 -and $receipt[0] -match $receiptRx) {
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
  $modeOk = ($modeLine.Count -eq 1) -and ($modeLine[0] -match ('^- Install mode: ' + [regex]::Escape($Mode) + '(?:[ \t]|$)'))
  $ownerOk = ($ownerLine.Count -eq 1) -and ($ownerLine[0] -match '^- Owner record: present on both keys(?:[ \t]|$)')
  Write-Output ('record_mode_matches={0} record_owner_present={1}' -f $modeOk, $ownerOk)
  if (-not ($modeOk -and $ownerOk)) { $ok = $false }
  if ($ok) { Write-Output 'RESULT=OK'; exit 0 }
  Write-Output 'RESULT=STOP INSTALL_CHECK_FAILED'
  exit 1
} catch {
  Write-Output 'RESULT=STOP BLOCK_ERROR'
  exit 1
}
```

On `RESULT=OK`, say:
> "Aegis is installed and checked. Its 57 files are in this folder, and every one matches the
> published copy."

### Step 11 - Leave the temporary folders in place

Do **not** delete, move or rename `<BLOCKS>` or `<HELPER>`, and do not run any clean-up script: this page
has none. The repository's resource rule keeps scratch resources until the work item is completed
**and** merged; this install makes no commit or merge, so the assistant never deletes either folder.
Both stay in the computer's temporary folder. Keep both folder locations (their place and names,
not paths that contain the person's user name) for the install log in step 12.

After `RESULT=OK` in step 10, say once:
> "Two temporary folders were left in the computer's temporary folder. They are safe to delete
> whenever you like."

If step 10 did not print `RESULT=OK`, do not say this; follow section 4, write the log in
`<BLOCKS>` as section 4 says, and keep both folders.

### Step 12 - Write the install log for engineers

After `RESULT=OK` in step 10 only, prepare the install log and save it at `docs/aegis-install-log.md`
in the person's folder with your own file tool, but only after the local log check below prints
`LOG_CHECK=PASS` on the exact text. The yes in question 3 covers this log. Do not commit it. Never
write this log in the person's folder before step 10 prints `RESULT=OK`; for a stop, follow section 4
and write a stop log only in `<BLOCKS>`.

The assistant is instructed to build the log from the fixed template below, to use only the values
this page lists, and to leave out the owner's name or email that the person typed, `<OWNER WORDS>`,
the product folder's name, assistant identity values, and any absolute path that contains the
person's home folder (a path with their user name in it). Write "not recorded" in their place; for
`<PRODUCT>`, `<HELPER>` and `<BLOCKS>` write those placeholders, not real paths; write each
temporary folder's location as the computer's temporary folder plus its actual generated folder
name (for example `aegis-install-1a2b3c4d`), not a full path. The temporary folder names are
generated by the installer and are not derived from the product folder, so recording them does not
reveal the folder's name. Write `sh=present`, never the shell's path. The local check below checks
every variable value in the candidate for the prohibited values and checks each line against the
closed allowed shapes; if any value is present, an extra line or field appears, or a value is not in
the allowed form, the check stops.

**Placeholders in the log template.** Replace every `<...>` placeholder with the value its label
names; the angle brackets are not written into the log. The approved placeholder values that stay
as written are `<PRODUCT>`, `<BLOCKS>`, `<HELPER>` and `<not recorded>`. Use `mode` = `human-only`
or `agent-commit`; `say-back` = `full`, `yes` or `yes-after-clarification`; identity =
`the owner's own` or `a separate assistant identity`; `<blocks-name>` and `<helper-name>` = the
actual generated `aegis-install-<8hex>` folder name; `<sh>` = `present` or `missing`; booleans =
`True` or `False`; counts and hashes are the actual numbers or lowercase hex hashes. In a stop log,
use `not recorded` for a value that was never collected, and `not run` for a D1 condition or table
row that did not run or was not reached; use the full line only when it is true. Do not copy a
condition or result that you cannot state truthfully.

**Log template.** Use this exact shape, LF line endings, UTF-8 without a byte-order mark:

```text
# Project Aegis install log

Written by the AI assistant that installed Project Aegis in this folder, following
docs/install-with-your-assistant.md. It is for engineers. Before saving, the assistant was
instructed to run the local log check on this exact text; the log is saved only if the check
prints `LOG_CHECK=PASS`. The assistant was instructed to leave out owner name or email values,
owner words, the product folder's name, assistant identity values, and absolute paths that
contain the home folder or its user name.

- Date and time (UTC): <datetime>
- Runbook revision: default_branch=<branch> commit=<commit>
- Platform and tools: platform=<platform>; PowerShell <pwsh>; git version <git-version>; sh=<sh>
- Assistant: <assistant>
- Product folder: <PRODUCT> (the folder the install targets; this log is inside it only after step 10 returns RESULT=OK; name and full path are left out, and the local check stops on them; for a stop log it is in the blocks folder instead)
- Blocks folder location: the computer's temporary folder / <blocks-name> (`<BLOCKS>`); left in place, not deleted
- Helper folder location: the computer's temporary folder / <helper-name> (`<HELPER>`); left in place, not deleted
- Project prefix: not recorded yet; this install creates no resource for the new app. The orchestrator records the app's own project_prefix in docs/project-state.md at Stage 0, after the person's preview and yes, before any resource for the app is created
- Any absolute path that contains the person's home folder: not recorded (the local check stops on the home path and its user name)

## Decision D1 conditions
1. Published installer run unchanged; stopped on any error: both hashes matched the starter page table, read from the clone and over HTTPS, and were re-checked just before launch.
2. Mode and authorization stated by the owner in their own words; the assistant did not choose: mode=<mode>; say-back: <sayback>; the owner's words were passed as -OwnerAuthorization and are not recorded here.
3. Owner settings written only after an explicit yes: yes received before the writes; aegis.ownerName and aegis.ownerEmail set (values not recorded); user.name and user.email set to <identity> (values not recorded); git var confirmed them.
4. Empty folder: check result other_entries=0, not inside another repository, the folder and its parents are real folders (not shortcuts), and `.git` is a real folder, before git init.
5. Hooks: none installed; none offered.

## Commands and results
| Step | Command (owner values replaced) | Result |
| --- | --- | --- |
| get blocks | pwsh -NoProfile -File <BLOCKS>/aegis-get-blocks.ps1 | five blocks written; RESULT=OK |
| check (first) | pwsh -NoProfile -File <BLOCKS>/aegis-check.ps1 | platform=<platform>; other_entries=<other-entries>; dot_git=<dot-git>; RESULT=OK |
| prepare | git init | exit 0 |
| check (second) | pwsh -NoProfile -File <BLOCKS>/aegis-check.ps1 | dot_git=True; RESULT=OK |
| check before settings | pwsh -NoProfile -File <BLOCKS>/aegis-check.ps1 | RESULT=OK |
| settings | git config --local aegis.ownerName/aegis.ownerEmail/user.name/user.email <not recorded> | exit 0 x4 |
| identity | git var GIT_AUTHOR_IDENT; git var GIT_COMMITTER_IDENT | matched the agreed identity: yes |
| fetch | pwsh -NoProfile -File <BLOCKS>/aegis-fetch.ps1 | RESULT=OK |
| verify download | pwsh -NoProfile -File <BLOCKS>/aegis-verify-download.ps1 -Helper <HELPER> | both hash rows matched; pin commit=<pin-commit> tree=<pin-tree>; clean_status=<clean-status>; crlf_files=<crlf-files>; RESULT=OK |
| install | pwsh -NoProfile -File <BLOCKS>/aegis-install.ps1 -Helper <HELPER> -Mode <mode> -OwnerAuthorization <not recorded> | both hash rows matched; installer_exit=<installer-exit>; RESULT=OK |
| check install | pwsh -NoProfile -File <BLOCKS>/aegis-check-install.ps1 -Helper <HELPER> -Mode <mode> | saved-table re-check matched; verify_exit=<verify-exit>; p8_lines=<p8-lines>; record_rows=<record-rows>; record_bytes=<record-bytes>; record_aggregate=<record-aggregate>; record_mode_matches=<record-mode-matches>; record_owner_present=<record-owner-present>; RESULT=OK |
```

**Approved redacted installer summary lines.** After the Commands and results table, you may add
only the following installer summary lines that apply, each on its own line, with the values printed
in this run. Do not paste any other installer output. Replace `<count>`, `<bytes>` and `<hash>` with
the actual numbers or lowercase hash; replace `<yes-no>` with `yes` or `no`. Use `not recorded` (or
the hyphen form `not-recorded` from the human-only line) for an assistant identity. The check stops
on any other `P2:`, `P8:` or `P9:` line.

```text
P2: mode=human-only owner_match=<yes-no> identity=not-recorded install_commit=none identity_mutation=none
P2: accepted; this install makes no commit and changes no Git configuration; a later agent commit is re-gated by this same check
P2: mode=agent-commit owner_match=no identity=not recorded
P2: accepted; every agent commit additionally needs current commit authority and a DCO Signed-off-by trailer
P8: count_check=PASS installed=<count> extra=0
P8: manifest_pins=PASS <count>/<count>
P8: source_pins=PASS <count>/<count>
P8: siblings=PASS absent=<count>
P8: forbidden=PASS none
P9: rows=<count> serialized_bytes=<bytes> aggregate=<hash> (matches the published value)
P9: install record written: <PRODUCT>/docs/consumer-install-record.md
P9: install record already present, left unchanged: <PRODUCT>/docs/consumer-install-record.md
```

**Run the local log check.** In a PowerShell 7 process, before any write, set `$candidate` to the
exact text that would be saved and `$facts` to a hashtable with exactly these keys: `route`
(`success` after `RESULT=OK` in step 10, or `stop` for a stop log), `ownerName`, `ownerEmail`,
`ownerWords`, `productFolderName`, `productPath`, `blocksPath`, `helperPath`, `homePath`, `userName`,
`commitName` and `commitEmail`. Use the actual value collected in this run; use `not recorded` only
for a value that was never collected and `not run` only where the step that would collect it did not
run. A collected value whose input is missing makes the check stop; do not omit it. Do not write
`$candidate`, `$facts` or a copy of the check to any file (including a temporary file) for checking.
In memory, put the two assignments and the check text below in one script string, base64-encode the
UTF-8 bytes of that string, and run this one-line command in its own PowerShell 7 process (for
example, pipe the line to `pwsh -NoProfile -NonInteractive -Command -` on standard input):

```powershell
$s=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('<base64>')); & ([scriptblock]::Create($s))
```

Do not keep the encoded text, the candidate or the facts in a file or shell history. If your shell
cannot run that in-memory command, do not write the log and take the failure path. The check prints
exactly one line, `LOG_CHECK=PASS` or `LOG_CHECK=STOP <TOKEN>`, and exits 0 or nonzero. Do not repeat
its input, its output, any value, path or PowerShell error in your message; a missing result or an
exception is a STOP.

**Local log check (PowerShell 7; run in memory, no network, no file write).**

```powershell
$ErrorActionPreference = 'Stop'
function Stop-Check {
  param([string]$Token)
  Write-Output ('LOG_CHECK=STOP ' + $Token)
  exit 1
}
try {
  if (-not (Get-Variable -Name candidate -ErrorAction SilentlyContinue)) { Stop-Check 'INPUT' }
  if (-not (Get-Variable -Name facts -ErrorAction SilentlyContinue)) { Stop-Check 'INPUT' }
  if ($null -eq $candidate -or -not ($candidate -is [string])) { Stop-Check 'INPUT' }
  if ($null -eq $facts -or -not ($facts -is [System.Collections.IDictionary])) { Stop-Check 'INPUT' }
  $candidate = [string]$candidate
  if ($candidate.Length -eq 0 -or $candidate.Length -gt 262144) { Stop-Check 'INPUT' }
  if ($candidate.IndexOf([char]13) -ge 0 -or $candidate.IndexOf([char]0) -ge 0 -or $candidate.IndexOf([char]0xFEFF) -ge 0) { Stop-Check 'INPUT' }

  $factKeys = @('route','ownerName','ownerEmail','ownerWords','productFolderName','productPath','blocksPath','helperPath','homePath','userName','commitName','commitEmail')
  if ($facts.Count -ne $factKeys.Count) { Stop-Check 'INPUT' }
  foreach ($k in $factKeys) {
    if (-not $facts.Contains($k)) { Stop-Check 'INPUT' }
    $v = $facts[$k]
    if ($null -eq $v -or -not ($v -is [string]) -or $v.Length -eq 0 -or $v.Length -gt 4096) { Stop-Check 'INPUT' }
    if ($v.IndexOf([char]10) -ge 0 -or $v.IndexOf([char]13) -ge 0) { Stop-Check 'INPUT' }
  }
  $route = [string]$facts['route']
  if ($route -cne 'success' -and $route -cne 'stop') { Stop-Check 'INPUT' }

  $sentinels = @('not recorded','not run')
  $prohibited = @()
  foreach ($k in $factKeys) {
    if ($k -eq 'route') { continue }
    $v = [string]$facts[$k]
    if ($route -ceq 'success' -and ($sentinels -ccontains $v)) { Stop-Check 'INPUT' }
    if (-not ($sentinels -ccontains $v)) { $prohibited += $v }
  }

  $lines = @($candidate -split "`n")
  if ($lines.Count -gt 300) { Stop-Check 'CANDIDATE' }
  foreach ($ln in $lines) {
    if ($ln.Length -gt 2000) { Stop-Check 'CANDIDATE' }
  }

  function Make-InnerRegex {
    param([string]$Template, [hashtable]$Tokens, [string[]]$NoCapture)
    $p = [regex]::Escape($Template)
    foreach ($tk in $Tokens.Keys) {
      $escapedToken = [regex]::Escape([string]$tk)
      if ($NoCapture -ccontains [string]$tk) {
        $p = $p.Replace($escapedToken, '(?:' + [string]$Tokens[$tk] + ')')
      } else {
        $p = $p.Replace($escapedToken, '(' + [string]$Tokens[$tk] + ')')
      }
    }
    return $p
  }

  $base = @{
    '<blocks-name>' = 'aegis-install-[0-9a-f]{8}'
    '<helper-name>' = 'aegis-install-[0-9a-f]{8}'
    '<mode>' = 'human-only|agent-commit'
    '<sayback>' = 'full|yes|yes-after-clarification'
    '<identity>' = "the owner's own|a separate assistant identity"
    '<other-entries>' = '[0-9]{1,3}'
    '<dot-git>' = 'True|False'
    '<installer-exit>' = '[0-9]{1,3}'
    '<pin-commit>' = '[0-9a-f]{40}'
    '<pin-tree>' = '[0-9a-f]{40}'
    '<clean-status>' = 'True|False'
    '<crlf-files>' = '[0-9]{1,3}'
    '<verify-exit>' = '[0-9]{1,3}'
    '<p8-lines>' = '[0-9]{1,3}'
    '<record-rows>' = '[0-9]{1,3}'
    '<record-bytes>' = '[0-9]{1,9}'
    '<record-aggregate>' = '[0-9a-f]{64}'
    '<record-mode-matches>' = 'True|False'
    '<record-owner-present>' = 'True|False'
    '<count>' = '[0-9]{1,3}'
    '<bytes>' = '[0-9]{1,9}'
    '<hash>' = '[0-9a-f]{64}'
    '<yes-no>' = 'yes|no'
    '<not-recorded-style>' = 'not recorded|not-recorded'
  }
  $s = $base.Clone()
  $s['<datetime>'] = '\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z'
  $s['<branch>'] = '[A-Za-z0-9._/-]{1,80}'
  $s['<commit>'] = '[0-9a-f]{40}'
  $s['<platform>'] = 'windows|linux'
  $s['<pwsh>'] = '[0-9][0-9A-Za-z.\-+]{0,31}'
  $s['<git-version>'] = '[0-9][0-9A-Za-z.\-+]{0,31}'
  $s['<sh>'] = 'present'
  $s['<assistant>'] = 'unknown|[A-Za-z0-9][A-Za-z0-9 ._()+/-]{0,79}'

  $t = $base.Clone()
  $t['<datetime>'] = '\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z|not recorded|not run'
  $t['<branch>'] = '[A-Za-z0-9._/-]{1,80}|not recorded|not run'
  $t['<commit>'] = '[0-9a-f]{40}|not recorded|not run'
  $t['<platform>'] = 'windows|linux|not recorded|not run'
  $t['<pwsh>'] = '[0-9][0-9A-Za-z.\-+]{0,31}|not recorded|not run'
  $t['<git-version>'] = '[0-9][0-9A-Za-z.\-+]{0,31}|not recorded|not run'
  $t['<sh>'] = 'present|missing|not recorded|not run'
  $t['<assistant>'] = 'unknown|[A-Za-z0-9][A-Za-z0-9 ._()+/-]{0,79}|not recorded|not run'

  $resultTemplates = @(
    'five blocks written; RESULT=OK',
    'platform=<platform>; other_entries=<other-entries>; dot_git=<dot-git>; RESULT=OK',
    'exit 0',
    'dot_git=True; RESULT=OK',
    'RESULT=OK',
    'exit 0 x4',
    'matched the agreed identity: yes',
    'RESULT=OK',
    'both hash rows matched; pin commit=<pin-commit> tree=<pin-tree>; clean_status=<clean-status>; crlf_files=<crlf-files>; RESULT=OK',
    'both hash rows matched; installer_exit=<installer-exit>; RESULT=OK',
    'saved-table re-check matched; verify_exit=<verify-exit>; p8_lines=<p8-lines>; record_rows=<record-rows>; record_bytes=<record-bytes>; record_aggregate=<record-aggregate>; record_mode_matches=<record-mode-matches>; record_owner_present=<record-owner-present>; RESULT=OK'
  )
  $reason = '[A-Z][A-Z0-9_]*(?:,[A-Z][A-Z0-9_]*)*'
  $stopAlts = @(
    ('RESULT=STOP (' + $reason + ')'),
    ('RESULT=STOP (' + $reason + ')'),
    'exit [0-9]{1,3}',
    ('RESULT=STOP (' + $reason + ')'),
    ('RESULT=STOP (' + $reason + ')'),
    'exit 0 x[0-4]|exit [0-9]{1,3}',
    'matched the agreed identity: (?:yes|no)',
    ('RESULT=STOP (' + $reason + ')'),
    ('RESULT=STOP (' + $reason + ')'),
    ('installer_exit=[0-9]{1,3}; RESULT=STOP INSTALLER_STOPPED|RESULT=STOP (' + $reason + ')'),
    ('RESULT=STOP (' + $reason + ')')
  )
  for ($i = 0; $i -lt $resultTemplates.Count; $i++) {
    $idx = $i + 1
    $sResult = Make-InnerRegex $resultTemplates[$i] $s @()
    $key = '<result-' + $idx + '>'
    $s[$key] = $sResult
    $t[$key] = '(?:' + $sResult + '|not run|' + $stopAlts[$i] + ')'
  }

  $fieldTemplates = @{
    date = '- Date and time (UTC): <datetime>'
    revision = '- Runbook revision: default_branch=<branch> commit=<commit>'
    platform = '- Platform and tools: platform=<platform>; PowerShell <pwsh>; git version <git-version>; sh=<sh>'
    assistant = '- Assistant: <assistant>'
    blocks = '- Blocks folder location: the computer''s temporary folder / <blocks-name> (`<BLOCKS>`); left in place, not deleted'
    helper = '- Helper folder location: the computer''s temporary folder / <helper-name> (`<HELPER>`); left in place, not deleted'
  }
  $fixed = @(
    '# Project Aegis install log',
    'Written by the AI assistant that installed Project Aegis in this folder, following',
    'docs/install-with-your-assistant.md. It is for engineers. Before saving, the assistant was',
    'instructed to run the local log check on this exact text; the log is saved only if the check',
    'prints `LOG_CHECK=PASS`. The assistant was instructed to leave out owner name or email values,',
    'owner words, the product folder''s name, assistant identity values, and absolute paths that',
    'contain the home folder or its user name.',
    '## Decision D1 conditions',
    '## Commands and results',
    '| Step | Command (owner values replaced) | Result |',
    '| --- | --- | --- |',
    '- Product folder: <PRODUCT> (the folder the install targets; this log is inside it only after step 10 returns RESULT=OK; name and full path are left out, and the local check stops on them; for a stop log it is in the blocks folder instead)',
    '- Project prefix: not recorded yet; this install creates no resource for the new app. The orchestrator records the app''s own project_prefix in docs/project-state.md at Stage 0, after the person''s preview and yes, before any resource for the app is created',
    '- Any absolute path that contains the person''s home folder: not recorded (the local check stops on the home path and its user name)'
  )

  $d1One = '1. Published installer run unchanged; stopped on any error: both hashes matched the starter page table, read from the clone and over HTTPS, and were re-checked just before launch.'
  $d1Two = '2. Mode and authorization stated by the owner in their own words; the assistant did not choose: mode=<mode>; say-back: <sayback>; the owner''s words were passed as -OwnerAuthorization and are not recorded here.'
  $d1Three = '3. Owner settings written only after an explicit yes: yes received before the writes; aegis.ownerName and aegis.ownerEmail set (values not recorded); user.name and user.email set to <identity> (values not recorded); git var confirmed them.'
  $d1Four = '4. Empty folder: check result other_entries=0, not inside another repository, the folder and its parents are real folders (not shortcuts), and `.git` is a real folder, before git init.'
  $d1Five = '5. Hooks: none installed; none offered.'

  $rowTemplates = @(
    '| get blocks | pwsh -NoProfile -File <BLOCKS>/aegis-get-blocks.ps1 | <result-1> |',
    '| check (first) | pwsh -NoProfile -File <BLOCKS>/aegis-check.ps1 | <result-2> |',
    '| prepare | git init | <result-3> |',
    '| check (second) | pwsh -NoProfile -File <BLOCKS>/aegis-check.ps1 | <result-4> |',
    '| check before settings | pwsh -NoProfile -File <BLOCKS>/aegis-check.ps1 | <result-5> |',
    '| settings | git config --local aegis.ownerName/aegis.ownerEmail/user.name/user.email <not recorded> | <result-6> |',
    '| identity | git var GIT_AUTHOR_IDENT; git var GIT_COMMITTER_IDENT | <result-7> |',
    '| fetch | pwsh -NoProfile -File <BLOCKS>/aegis-fetch.ps1 | <result-8> |',
    '| verify download | pwsh -NoProfile -File <BLOCKS>/aegis-verify-download.ps1 -Helper <HELPER> | <result-9> |',
    '| install | pwsh -NoProfile -File <BLOCKS>/aegis-install.ps1 -Helper <HELPER> -Mode <mode> -OwnerAuthorization <not recorded> | <result-10> |',
    '| check install | pwsh -NoProfile -File <BLOCKS>/aegis-check-install.ps1 -Helper <HELPER> -Mode <mode> | <result-11> |'
  )
  $noCap = @('<result-1>','<result-2>','<result-3>','<result-4>','<result-5>','<result-6>','<result-7>','<result-8>','<result-9>','<result-10>','<result-11>')

  $optionalTemplates = @(
    'P2: mode=human-only owner_match=<yes-no> identity=<not-recorded-style> install_commit=none identity_mutation=none',
    'P2: accepted; this install makes no commit and changes no Git configuration; a later agent commit is re-gated by this same check',
    'P2: mode=agent-commit owner_match=no identity=<not-recorded-style>',
    'P2: accepted; every agent commit additionally needs current commit authority and a DCO Signed-off-by trailer',
    'P8: count_check=PASS installed=<count> extra=0',
    'P8: manifest_pins=PASS <count>/<count>',
    'P8: source_pins=PASS <count>/<count>',
    'P8: siblings=PASS absent=<count>',
    'P8: forbidden=PASS none',
    'P9: rows=<count> serialized_bytes=<bytes> aggregate=<hash> (matches the published value)',
    'P9: install record written: <PRODUCT>/docs/consumer-install-record.md',
    'P9: install record already present, left unchanged: <PRODUCT>/docs/consumer-install-record.md'
  )

  function Build-Patterns {
    param([string[]]$Templates, [hashtable]$Tokens, [string[]]$NoCapture)
    $out = @()
    foreach ($tpl in $Templates) {
      $out += ('^' + (Make-InnerRegex $tpl $Tokens $NoCapture) + '$')
    }
    return $out
  }

  $successRequired = @()
  $stopRequired = @()
  foreach ($name in @('date','revision','platform','assistant','blocks')) {
    $successRequired += Build-Patterns @($fieldTemplates[$name]) $s $noCap
    $stopRequired += Build-Patterns @($fieldTemplates[$name]) $t $noCap
  }
  $helperSuccess = '^' + (Make-InnerRegex $fieldTemplates['helper'] $s $noCap) + '$'
  $helperStopInner = Make-InnerRegex $fieldTemplates['helper'] $t $noCap
  $helperNotRun = [regex]::Escape('- Helper folder location: not run')
  $helperStop = '^(?:' + $helperStopInner + '|' + $helperNotRun + ')$'
  $successRequired += $helperSuccess
  $stopRequired += $helperStop

  $d1Success = @(
    ('^' + [regex]::Escape($d1One) + '$'),
    ('^' + (Make-InnerRegex $d1Two $s $noCap) + '$'),
    ('^' + (Make-InnerRegex $d1Three $s $noCap) + '$'),
    ('^' + [regex]::Escape($d1Four) + '$'),
    ('^' + [regex]::Escape($d1Five) + '$')
  )
  $d1Stop = @(
    ('^(?:' + [regex]::Escape($d1One) + '|' + [regex]::Escape('1. not run') + ')$'),
    ('^(?:' + (Make-InnerRegex $d1Two $s $noCap) + '|' + [regex]::Escape('2. not run') + ')$'),
    ('^(?:' + (Make-InnerRegex $d1Three $s $noCap) + '|' + [regex]::Escape('3. not run') + ')$'),
    ('^(?:' + [regex]::Escape($d1Four) + '|' + [regex]::Escape('4. not run') + ')$'),
    ('^(?:' + [regex]::Escape($d1Five) + '|' + [regex]::Escape('5. not run') + ')$')
  )
  $successRequired += $d1Success
  $stopRequired += $d1Stop

  $successRequired += Build-Patterns $rowTemplates $s $noCap
  $stopRequired += Build-Patterns $rowTemplates $t $noCap
  $optionalPatterns = Build-Patterns $optionalTemplates $s $noCap

  $allPatterns = @()
  $required = @()
  if ($route -ceq 'success') {
    $required = $successRequired
  } else {
    $required = $stopRequired
  }
  $allPatterns = @($required) + @($optionalPatterns)

  # Each required fixed line must appear exactly once.
  foreach ($lit in $fixed) {
    $n = 0
    foreach ($ln in $lines) { if ($ln -ceq $lit) { $n++ } }
    if ($n -ne 1) { Stop-Check 'ALLOWLIST' }
  }
  # Each required variable line must match exactly one line.
  foreach ($rx in $required) {
    $n = 0
    foreach ($ln in $lines) { if ([regex]::IsMatch($ln, $rx)) { $n++ } }
    if ($n -ne 1) { Stop-Check 'ALLOWLIST' }
  }

  # Every non-blank line must be a fixed line or match one allowed pattern. Capture token values.
  $captured = New-Object System.Collections.Generic.List[string]
  foreach ($ln in $lines) {
    if ($ln -eq '') { continue }
    if ($fixed -ccontains $ln) { continue }
    $matched = $false
    foreach ($rx in $allPatterns) {
      $m = [regex]::Match($ln, $rx)
      if ($m.Success) {
        $matched = $true
        for ($gi = 1; $gi -lt $m.Groups.Count; $gi++) {
          $gv = $m.Groups[$gi].Value
          if ($gv.Length -gt 0) { [void]$captured.Add($gv) }
        }
      }
    }
    if (-not $matched) { Stop-Check 'ALLOWLIST' }
  }

  $bs = [string][char]92
  $fs = [string][char]47
  foreach ($v in $prohibited) {
    $variants = @($v)
    if ($v.IndexOf($bs) -ge 0) { $variants += $v.Replace($bs,$fs) }
    if ($v.IndexOf($fs) -ge 0) { $variants += $v.Replace($fs,$bs) }
    $trimmed = $v.TrimEnd([char]92,[char]47)
    if ($trimmed.Length -gt 0 -and $trimmed -ne $v) { $variants += $trimmed }
    foreach ($x in $variants) {
      if ($x.Length -eq 0) { continue }
      foreach ($got in $captured) {
        if ($got.IndexOf($x, [StringComparison]::OrdinalIgnoreCase) -ge 0) { Stop-Check 'PROHIBITED' }
      }
    }
  }

  Write-Output 'LOG_CHECK=PASS'
  exit 0
} catch {
  Write-Output 'LOG_CHECK=STOP ERROR'
  exit 1
}
```

**After the check.** If it prints `LOG_CHECK=PASS` and exits 0, write exactly `$candidate` with your
file tool (LF line endings, UTF-8 without a byte-order mark), with no retyping or editing. If your
file tool cannot write exactly that text, do not write it and take the failure path. If it prints
`LOG_CHECK=STOP`, or it cannot run, write no log and do not use the saved-log sentence. Say:
> "Aegis is installed and passed its checks, but I did not save the short technical log. The local
> log check did not pass, so I stopped before saving it. I changed no other file. If someone
> technical is helping you, ask me to show them the details."

If the log was written after `LOG_CHECK=PASS`, say:
> "I also saved a short technical log in this folder, at docs/aegis-install-log.md. Before saving it,
> I ran the local log check on the exact text and it passed. The log contains a few technical details
> about the install. I was instructed to leave out the owner name and email you gave me, the words
> you used to choose who makes the saved versions, the name of this folder, and paths that contain
> your home folder. You do not need to read it; it is there in case someone technical ever needs to
> check the install."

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

The install log records that `project_prefix` is not recorded yet. At Stage 0 the project
orchestrator records the app's own `project_prefix` in `docs/project-state.md`, after the person's
preview and yes, before any resource for the app is created. Do not write `docs/project-state.md`
or choose the prefix yourself in this step.

Then stop. The installed, hash-verified package governs everything after the install. Do not
continue into the app conversation in this chat, and add nothing on top of the installed
instructions.

## 4. When something stops

Say the sentence, do the next action, change nothing else. Each sentence follows the contract in
section 1. The installer's codes restate [section 7.2](consumer-starter-package.md#72-exit-codes) of
the starter page, which governs.

"My notes" in these sentences is the stop log when it was written. For a stop, do **not** write the
log in the person's folder: before the install is verified the log does not belong there, and after
a verified install the folder holds the installed files and the install record. Once the blocks
folder exists (step 1), write the stop log at `<BLOCKS>/aegis-install-log.md` in the same shape as
step 12 only after the local log check from step 12 prints `LOG_CHECK=PASS` on the exact candidate
text. Run the check with `route=stop`; use `not run` for D1 conditions and table rows that were not
reached or did not run, and `not recorded` for values that were never collected. If the check prints
`LOG_CHECK=STOP`, or the check cannot run, write no stop log. When the stop log is written, tell the
person it is in the temporary folder for this install, giving that folder's name only, never a full
path that contains their user name. If no stop log was written, do not use any sentence that says
"my notes" or says a log or notes were saved; say:
> "I did not save notes. If someone technical is helping you, ask me to show them the details in
> this chat."
The fallback sentence contains no value, path or check output. Keep `<BLOCKS>` and, once step 7 has
run, `<HELPER>`; never delete them. If the stop happened before the blocks folder was made (the
platform check), write no log and keep the output in this chat. The log in the person's folder is
written only after step 10 prints `RESULT=OK` (step 12).

**Outside the person's folder.** From step 1 the blocks folder exists in the computer's temporary
folder; from step 7 the helper folder exists there too. A tool may also have been installed in
step 1 with the person's yes. None of these is in the person's folder. After any stop sentence
below, add the applicable plain sentence:

- if a tool was installed: "Outside your folder, the only changes on this computer are the tool you
  agreed to install and temporary folders in the computer's temporary folder."
- otherwise, if the blocks folder exists: "Outside your folder, the only changes on this computer
  are temporary folders in the computer's temporary folder."

**What a stop changed.** Before step 3 nothing in the person's folder has changed. From step 3 the
empty hidden folder is there; from the yes in step 5 the settings the person approved are there
too; once the install block has started, Aegis's files may also have been copied. The sentences
below therefore claim only what is still true: "I have not added anything else to your folder"
before or after step 3, and "the settings you approved and the empty hidden folder I made at the
start" after the yes. Never say nothing in the folder changed after step 3, and never delete or
change what an earlier step put there.

**Block results:**

| Reason | Say | Next action |
| --- | --- | --- |
| `PLATFORM_NOT_SUPPORTED` | "Aegis's installer has not been tried on this kind of computer yet, so I have stopped to be safe. I have not added anything else to your folder. It has been checked on Windows computers." | Stop. macOS is not run (README and starter page). |
| `GIT_MISSING`, `POWERSHELL_7_MISSING` | The missing-tool question in step 1. | Install only after a yes; then get the blocks (section 1, "Get the blocks") if you do not have them yet, and run the check block from the person's folder. If the new tool is not found until the app restarts, say the restart sentence in step 1. |
| `SH_MISSING` | "A small tool that Aegis needs for one of its checks was not found. It comes with the same free, standard tool that keeps a history of your project's files, or with a small free tool that the installer needs. May I install or repair the missing one on this computer? I will get it from this computer's own software installer, or from its official website, and I can tell you its name first if you would like to check it. Please answer yes or no." | On a yes only, install Git for Windows (it includes the helper) on Windows, or Git or a POSIX shell with the distribution's package manager on Linux, as step 1 says. Then get the blocks if you do not have them yet and run the check block from the person's folder again. If it still reports `SH_MISSING`, stop and ask someone technical to check where Git is installed. |
| `FOLDER_NOT_EMPTY` | "This folder already has files in it. To keep your files safe, Aegis only installs into an empty folder. Please make a new empty folder, open it here, and paste the same sentence. I have not added anything else to your folder." | Stop. Never delete, move or rename files. |
| `FOLDER_HAS_HISTORY` | "This folder has been used for a project before, even if it looks empty. To keep that work safe, Aegis only installs into a new empty folder. Please make a new one, open it here, and paste the same sentence. I have not added anything else to your folder." | Stop. |
| `INSIDE_ANOTHER_REPOSITORY` | "This folder sits inside another project's folder, so installing here could mix the two. Please make a new empty folder somewhere else, for example in your Documents folder, open it here, and paste the same sentence. I have not added anything else to your folder." | Stop. If step 3 already ran, the only change in your folder is the hidden `.git` folder it made. |
| `FOLDER_IS_LINK` | "This folder, or a folder it sits in, is a shortcut to another place, so files could end up somewhere else. I stopped before adding anything else to your folder. Please make a new empty folder somewhere else, open it here, and paste the same sentence." | Stop. Never delete or move the shortcut. The check block runs before step 3 and before step 6, so settings are not written into a shortcut; this mirrors installer exit 23. |
| `DOT_GIT_NOT_REAL` | "Something hidden in this folder is not an ordinary folder, so I cannot use it safely. I stopped before adding anything else to your folder. Please make a new empty folder, open it here, and paste the same sentence." | Stop. Never delete, move or replace the item. `.git` must be a real folder, and the git folder it names must be inside the product folder. |
| `GIT_ENV_OVERRIDE`, `GIT_FOLDER_UNREADABLE` | "Something about how this computer or this folder is set up stops me from installing safely, so I have stopped. Nothing is installed. I have not added anything else to your folder. If someone technical is helping you, ask me to show them the details." | Stop; keep the block output. |
| `HELPER_INSIDE_PRODUCT` | "The temporary download folder this step would make is inside your folder, so I have stopped. Nothing is installed; the only changes in your folder are the settings you approved and the empty hidden folder I made at the start. If someone technical is helping you, ask me to show them the details." | Stop; keep the block output. The computer's temporary folder must be outside the product folder; do not pass a different helper path. |
| `NOT_OUR_HELPER_FOLDER` | Before step 10: "The temporary download folder does not look like the one this run made, so I have stopped. Nothing is installed; the only changes in your folder are the settings you approved and the empty hidden folder I made at the start." At step 10: say the `INSTALL_CHECK_FAILED` sentence instead. | Stop; keep the block output. Use the `<HELPER>` value from the fetch block's `HELPER=` line; never point a block at another folder. |
| `PIN_NOT_FOUND`, `PIN_CHECKOUT_FAILED` | "I could not confirm the downloaded copy of Aegis, so I have stopped. Nothing is installed; the only changes in your folder are the settings you approved and the empty hidden folder I made at the start. If someone technical is helping you, ask me to show them the details." | Stop; keep the block output. |
| `IDENTITY_OVERRIDDEN` (step 6) | "A setting on this computer changes the name that saved versions would carry, so I have stopped. Nothing is installed; the only changes in your folder are the settings you approved and the empty hidden folder I made at the start. If someone technical is helping you, ask me to show them the details." | Stop. Do not change the environment. |
| `DOWNLOAD_FAILED` | From get-blocks (step 1), when no other blocks were written: "I could not download the instructions for Aegis. Please check that this computer is online, then tell me to try again. I have not added anything else to your folder." From fetch (step 7): "I could not download Aegis. Please check that this computer is online, then tell me to try again. Nothing is installed; the only changes in your folder are the settings you approved and the empty hidden folder I made at the start." | On the person's go-ahead, in this same chat: from get-blocks, run get-blocks again in the same folder; from fetch, run fetch again (it makes a new helper folder) and then verify again. |
| `TABLE_FETCH_FAILED` | "I could not download Aegis's published check table. Please check that this computer is online, then tell me to try again. Nothing is installed; the only changes in your folder are the settings you approved and the empty hidden folder I made at the start." | On the person's go-ahead, run the block that reported it again: verify (step 8) or install (step 9). |
| `HASH_MISMATCH` (any file, any step) | "The downloaded installer did not match the published copy, so I stopped before running it. Nothing is installed; the only changes in your folder are the settings you approved and the empty hidden folder I made at the start." At step 10 (after the install): say the `INSTALL_CHECK_FAILED` sentence instead. | Stop. Never run the files. Do not retry silently; tell the person they may try again later. |
| `VERIFIED_TABLE_MISSING` | "The record of the download check is missing, so I could not finish the final check. Aegis's files are in this folder, but please do not use them yet. I have stopped and deleted nothing. If someone technical is helping you, ask me to show them the details." | Stop; do not run the install block again. A technical helper can inspect the helper folder. |
| `PIN_COMMIT_MISMATCH`, `PIN_TREE_MISMATCH`, `CLONE_NOT_CLEAN`, `CRLF_CHECKOUT` | "The downloaded copy of Aegis is not exactly the published one, so I stopped. Nothing is installed; the only changes in your folder are the settings you approved and the empty hidden folder I made at the start. Shall I download it again?" | On a yes, run fetch and verify again with a new helper folder; if it repeats, stop. |
| `INSTALLER_STOPPED` | No separate sentence: the installer's own code decides. | Read the `installer_exit=` line and use the installer exit-code row below. |
| `INSTALL_CHECK_FAILED` | "Aegis's files were copied, but the final check did not pass, so please do not use them yet. I have stopped and deleted nothing. If someone technical is helping you, ask me to show them the details." | Stop. Do not delete the files; write the log in `<BLOCKS>` as above and record the block output. |
| `BLOCKS_FOLDER_NAME` | "I could not use the temporary folder for this install, so I have stopped. I have not added anything else to your folder." | Make the folder name exactly as section 1 says: `aegis-install-` followed by 8 random lowercase hex characters, directly in the computer's temporary folder. Copy the block again and run it from the person's folder. |
| `BLOCK_NOT_FOUND` | "I could not read one of the instructions from the page, so I have stopped. I have not added anything else to your folder." | Check that the page text is the raw page from main and that the block was copied exactly; run get-blocks again in the same folder. |
| `BLOCK_ERROR` | Use the fallback sentence for the stage (section 2): the `GIT_ENV_OVERRIDE` sentence before the settings are saved, the "Something unexpected went wrong..." sentence after the settings are saved and before the install block has run, or the "Aegis's files may have been copied into this folder..." sentence once the install block has started. | Stop; keep the block output. |

**Installer exit codes** (shown by the install block as `installer_exit=`):

| Code | Say | Next action |
| --- | --- | --- |
| 1 | "The installer stopped because a tool it needs is missing or did not respond. I will sort that out, with your yes if anything needs installing, and try again; it carries on from where it stopped." | Read the message. A missing tool: step 1. A wrong path: fix the path. Then get the blocks if you do not have them yet and run the install block again. Files already copied are skipped only when they are identical; if the retry reports 20, 22, 30 or 31 because something already in the folder differs, stop and start again in a new empty folder. If it stopped after the copy, no record was written, so the same command is safe to repeat. |
| 20 | "Something already in the folder is in the way, so I stopped without replacing anything. To try again, please make a new empty folder, open it here, and paste the same sentence." | Stop. Never remove the item yourself. |
| 21 | "The downloaded copy of Aegis is missing a file, so I stopped. Nothing was installed." | On the person's go-ahead, fetch and verify again with a new helper folder, then run the install block again. |
| 22 | "A file already in the folder differs from Aegis's copy, so I stopped without replacing it. To try again, please make a new empty folder, open it here, and paste the same sentence." | Stop. |
| 23 | "This folder, or a folder it sits in, is a shortcut to another place, so files could end up somewhere else. I stopped before installing anything; the only changes in your folder are the settings you approved and the empty hidden folder I made at the start. Please make a new empty folder somewhere else, open it here, and paste the same sentence." | Stop. The check block caught this before settings in step 6; if the installer still reports it, stop here. |
| 24 | "A record of an earlier install is already in this folder, so I stopped instead of replacing it. Would you like to start again in a new empty folder?" | Stop. Never add `-AllowExistingRecord` on your own. |
| 25 | "Aegis's files were copied, but the install record could not be saved, so I stopped. I will check that this computer has room to save it, and try again." | Check space and write access, then run the install block again with the same arguments. Files already copied are skipped only when they are identical; if the retry reports 20, 22, 24, 30 or 31 because a file or record is already there or differs, stop and start again in a new empty folder. |
| 30 | "A check found a file that should not be there, or one that is missing, so I stopped. I have not deleted anything. Someone technical can look at the details in my notes." | Stop. Do not delete anything; write the log in `<BLOCKS>` and record the message. |
| 31 | "A check found that a file does not match the published copy, so I stopped." | Do not edit any file. On the person's go-ahead, fetch and verify again with a new helper folder and run the install block again. Files already copied are skipped only when they are identical; if the retry reports 20, 22 or 30 because something already in the folder differs, stop and start again in a new empty folder. If it repeats, stop. |
| 32 | "A file that part of Aegis needs is missing, so I stopped. Someone technical can look at the details in my notes." | Stop; record the message. |
| 40 | "This folder looks like a copy of the Aegis library itself, not a folder for a new app, so I stopped. To try again, please make a new empty folder, open it here, and paste the same sentence." | Stop. |
| 41 | "The owner name and email were not saved, so I stopped before installing anything." | Re-check step 6. If any value must change, ask question 3 again before writing. |
| 42 | "The name for saved versions in this folder is missing, or my name is the same as yours when it has to be different. I stopped before installing anything." | Re-check steps 5 and 6. Never change the person's choice yourself; ask again if needed. |
| 43 | "Your choice about saved versions did not reach the installer, so I stopped. Nothing is installed." | Your command was wrong: pass `-Mode` and the person's exact words. If you never received a clear answer, ask question 2 again. |

90 is not an installer exit code: it is the install block's own stop, shown with `RESULT=STOP` (block
results above).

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
- deleting, moving or renaming any of the person's files, or deleting, moving or renaming the two
  temporary folders (leave them in the computer's temporary folder);
- writing the install log in the person's folder before step 10 returns `RESULT=OK`, or writing the
  stop log there instead of in `<BLOCKS>`;
- pointing a block at a helper folder other than the one the fetch block printed as `HELPER=`;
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
> **Assistant:** May I save these settings in this folder's private settings, install Aegis in
> this folder, and after the install passes its checks, save a short technical log at
> docs/aegis-install-log.md in this folder? Owner: Maria Lopez, maria@example.com. Saved versions
> made in this folder will carry the name Maria Lopez and the email maria@example.com. The log will
> contain a few technical details about the install. I am instructed to leave out the owner name
> and email you gave me, the words you used to choose who makes the saved versions, the name of
> this folder, and paths that contain your home folder. Before I save it, I will run a local check
> on the exact log text; if that check does not pass, I will save no log and tell you. Please
> answer yes or no.
>
> **Person:** Yes.
>
> **Assistant:** Thank you. I will now download Aegis, check the download, and install it in this
> folder. I will tell you when it is done.
>
> **Assistant:** Aegis is installed and checked. Its 57 files are in this folder, and every one
> matches the published copy.
>
> Two temporary folders were left in the computer's temporary folder. They are safe to delete
> whenever you like.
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
- **Limit of the download check.** The wrapper blocks, the installer files and the hash table all
  come from the same repository. The wrapper blocks are run but are not hash-verified; only the
  two installer scripts are hash-verified against the starter page's table. Reading the table a
  second time over HTTPS from the raw default-branch page catches a changed local clone or helper
  copy, but not a change made in the repository itself, which would change the files and both
  copies of the table together. The same-repository limit therefore covers the wrapper blocks as
  well. The manual route has the same property. The re-check just before launch narrows, but cannot
  close, the gap between the check and the run.
- **Naming of the temporary folders and the project prefix.** The repository's resource rule
  requires scratch resources to be named `<prefix>-<item>-*` from the product's recorded
  `project_prefix` in `docs/project-state.md`, and defers creation when no prefix is recorded. At
  install time the new app does not exist and its folder must stay empty, so the new app has no
  recorded prefix. The two temporary folders this page creates are the Aegis installer's own
  working folders, not resources of the new app: they use the Aegis product's recorded prefix
  `aegis` (the source library's product slug in `AGENTS.md`) and the item `install`, and are named
  `aegis-install-<8hex>` directly in the computer's temporary folder. Their names are not derived
  from the product folder's name or the person's name. This page does not propose a
  `project_prefix`; the install log records that none is recorded yet. At Stage 0 the project
  orchestrator records the new app's own `project_prefix` in `docs/project-state.md`, after the
  person's preview and yes, before any resource for the new app is created. The by-hand route's
  `C:\aegis-install` helper uses the same `aegis` product prefix.
- It adds no command to the installer, changes no package file and makes no readiness claim.
  Windows is the validated platform; Linux has one owner-reported run; macOS is not run. The
  assistant-led steps on this page have so far been run only on Linux, in AI test runs; they have
  not yet been run on Windows, where the installer itself is validated. No study with real beginners
  has been run.
- The by-hand install for engineers and maintainers is the README's
  [manual install](../README.md#manual-install-engineers-and-maintainers) and the starter page's
  [section 7](consumer-starter-package.md#7-the-install-procedure).
