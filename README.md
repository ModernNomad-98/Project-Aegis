# Project Aegis

New here and not technical? Go straight to [Start here](#start-here).

Project Aegis is a public library of instructions, called **skills**, for
artificial intelligence (AI) coding assistants. It helps people, developers or
not, plan, build, review and troubleshoot software with explicit evidence and
human approval at consequential steps. Your AI assistant can copy the skills
into your own project folder for you, or product teams copy them into their own
repository by hand; Project Aegis maintainers work in this source-library
checkout. The library does not itself build, deploy or operate an application:
your AI assistant does that work, and Aegis is the set of instructions it follows.

## Start here

You do not need to know anything technical to install Aegis. Your AI coding assistant installs Aegis for you. It
asks you a few simple questions. Apart from preparing the empty folder, which adds only a hidden
settings folder, it asks for your yes before it installs a tool, saves a setting, installs Aegis or
saves the short log.

Use a Windows computer if you can: that is where the installer has been checked. Macs have not been
tried, so the assistant stops on a Mac before it installs anything. Linux has one reported install.

1. Open your AI coding assistant on your computer. It has to be one that can open a folder on your
   computer and work inside it. A chat-only assistant cannot do this install.
2. Make a new, empty folder for your app, for example in your Documents folder, and open that
   folder in your assistant. If you are not sure how, ask the assistant to show you. The folder
   must be empty: to keep your files safe, Aegis only installs into an empty folder.
3. Copy the whole line below, including the web address, and paste it into your assistant. The
   address is how the assistant finds the instructions, so do not leave it out. It is easiest to
   read this page on the same computer as your assistant, so that you can copy and paste.

   ```text
   Install Project Aegis here. Instructions: https://github.com/ModernNomad-98/Project-Aegis/blob/main/docs/install-with-your-assistant.md
   ```

4. Answer its questions, one at a time. If this computer is missing a free tool the install needs,
   the assistant first asks for a yes before it installs it. Approve an action only when you
   understand what it is for; if you do not, ask the assistant to explain.
5. When the assistant says Aegis is ready, start a new chat with the same folder open and describe
   the app you want to build.
6. Let Aegis guide the assistant through creating and testing your app, an independent review that
   includes a basic security check, and running it on your computer.
7. Open and use your working app.

What you will be asked, what "done" looks like, and what to do if the assistant stops: see the
[one-page card](docs/consumer-route-b-card.md).

**For AI assistants:** follow [docs/install-with-your-assistant.md](docs/install-with-your-assistant.md)
step by step.

**What to expect.** Step 7 is the goal, not a promise. Aegis is built for a simple first app that
runs on your own computer. After the install, the assistant asks many questions and asks your
permission before each thing it records. In one AI-run trial on Linux, where an AI played the
person (not a study), a first small app took about 50 exchanges. The person's answers were short,
but many of the assistant's messages were long. In that trial the assistant could not start a
separate reviewer, so the independent checks did not run and the person chose to go on without
them. The independent checks need
an assistant that can start a separate reviewer; if yours cannot, it tells you, and for important
checks it stops or asks you to decide. A first app with screens may make the assistant stop and
name extra pieces that are not in the first install. A full security review, putting the app
online, AI features and detailed screen design are not part of the first install either.

**What is proven so far.** This assistant-led route is new, and no study with real beginners has
been run yet, so no time estimate is given. The assistant-led steps have been run only on Linux so
far; Windows is where the installer itself is validated. Engineers can see what has been checked for each
assistant in the [host status table](#host-status-what-is-shipped-and-what-is-proven).

## Manual install (engineers and maintainers)

This is the same install done by hand, for engineers and maintainers. If you would rather have
your AI assistant do it for you, use [Start here](#start-here) instead.

**Before step 1: install Git and PowerShell 7.** Open a **PowerShell 7** window (on Windows: press
the Windows key, type "PowerShell 7", press Enter) and check that
`$PSVersionTable.PSVersion.Major -ge 7` prints `True`. If it prints `False` (the major version
is `5`), you are in Windows PowerShell 5.1, not PowerShell 7: install PowerShell 7 from
[Microsoft's PowerShell install page](https://learn.microsoft.com/powershell/scripting/install/installing-powershell-on-windows)
if needed, then close that window and open "PowerShell 7". The scripted install — the starter
package's install procedure, run as a script whose exit codes report the result — uses
**PowerShell 7 on Windows**. If `git --version` does not print a version, install Git from
[git-scm.com/downloads](https://git-scm.com/downloads), close and reopen the PowerShell 7 window,
and run `git --version` again. The not-found message tells you which shell you are in: PowerShell 7
prints `git: The term 'git' is not recognized ...`; Windows PowerShell 5.1 prints
`git : The term 'git' is not recognized ... as the name of a cmdlet`. If you see the 5.1 form, you
are in the wrong shell. If PowerShell 7 still prints either form after a Git install, Git is not on
that window's PATH: reopen the window, and if that fails, reinstall Git and keep the option that
adds Git to your PATH. **macOS is UNKNOWN** (not run). The scripted install is specific to
PowerShell 7 on Windows, so a macOS reader should stop here rather than run these blocks. Linux,
macOS and the evidence limits are recorded in the starter package's
[prerequisites and platform section](docs/consumer-starter-package.md#6-before-you-install-prerequisites).

1. **Create or open your product folder.** This is where all product work happens. Run the code
   block (the boxed commands you paste into PowerShell 7 and run) for your starting point; both
   stop at the first failure. In these blocks, `Set-Location` means "change to this folder",
   `-LiteralPath` means "use this path exactly as written", and `-ErrorAction Stop` means "stop
   the block if this command fails".

   **Do not use the library checkout as your product folder.** The folder you cloned or downloaded
   to read these skills is the Project Aegis source library: it is the maintainers' checkout of the
   library, not a product repository. The **If you already have a product folder** block below
   stops if it recognizes that checkout, and installing the skills there would put them inside the
   library. Open your own product repository, or use the **If you are starting a new one** block
   below to create a separate `$HOME\my-product` folder.

   **If you already have a product folder:** open it and prove it is the repository root (the top
   folder of your Git repository). The path `'C:\path\to\your-product'` in the `Set-Location`
   command is a placeholder: replace this with the path to your folder. For example, if your folder is
   `C:\Users\Alex\Projects\acme-app`, that command becomes
   `Set-Location -LiteralPath 'C:\Users\Alex\Projects\acme-app' -ErrorAction Stop`. In File
   Explorer, hold Shift, right-click the folder and choose **Copy as path** to copy the exact text.

   ```powershell
   $ErrorActionPreference = 'Stop'
   $gitOk = $false
   try {
       $gitVersion = (& git --version 2>$null | Out-String).Trim()
       if ($LASTEXITCODE -eq 0 -and $gitVersion.StartsWith('git version ')) { $gitOk = $true }
   } catch { $gitOk = $false }
   if (-not $gitOk) {
       Write-Host 'STOP: Git is not installed, or not working in this window.'
       Write-Host 'Install Git from https://git-scm.com/downloads, close and reopen this PowerShell 7 window, then run this block again.'
       return
   }
   if ($env:GIT_DIR -or $env:GIT_WORK_TREE) {
       Write-Host 'STOP: GIT_DIR or GIT_WORK_TREE is set in this window.'
       Write-Host 'These variables make Git use another repository. Remove them, open a new window, then run this block again. Nothing was created.'
       return
   }
   try {
       Set-Location -LiteralPath 'C:\path\to\your-product' -ErrorAction Stop
       $null = Get-ChildItem -LiteralPath . -Force -ErrorAction Stop | Select-Object -First 1
   } catch {
       Write-Host 'STOP: this folder cannot be opened.'
       Write-Host 'It may be a broken link or a path that no longer exists; check the folder path, then run this block again.'
       return
   }
   $aegisDocs = Test-Path -LiteralPath 'docs\skills-catalog.md'
   $aegisValidator = Test-Path -LiteralPath 'scripts\validate-skills.py'
   $aegisBaseline = Test-Path -LiteralPath 'artifacts\audits\skill-contract-audit-baseline.json'
   $aegisFirstLine = (Get-Content -LiteralPath 'README.md' -TotalCount 1 -ErrorAction SilentlyContinue)
   $aegisReadme = $aegisFirstLine -eq '# Project Aegis'
   if ($aegisDocs -and $aegisValidator -and $aegisBaseline -and $aegisReadme) {
       Write-Host 'STOP: this is the Project Aegis source-library checkout, not your product folder.'
       Write-Host 'The library is for reading and maintenance; open or create your own product folder instead.'
       return
   }
   $probeErr = $null
   try {
       $probeErr = [System.IO.Path]::GetTempFileName()
       $workTree = (& git rev-parse --is-inside-work-tree 2>$probeErr | Out-String).Trim()
       $probeExit = $LASTEXITCODE
       $probeError = ([System.IO.File]::ReadAllText($probeErr, [System.Text.Encoding]::UTF8)).Trim()
   } catch {
       Write-Host 'STOP: this block could not capture Git''s repository check; the result is unknown.'
       if ($_.Exception.Message) { Write-Host ('Detail: {0}' -f $_.Exception.Message) }
       Write-Host 'Do not run git init. Check that Git works in this window, then run this block again.'
       return
   } finally {
       if ($probeErr) { Remove-Item -LiteralPath $probeErr -Force -ErrorAction SilentlyContinue }
   }
   if ($probeExit -ne 0) {
       if ($probeError -match '(?m)^fatal: not a git repository' -and -not (Test-Path -LiteralPath '.git')) {
           Write-Host 'STOP: this folder is not a Git repository.'
           Write-Host ('Git reported: {0}' -f $probeError)
       } else {
           Write-Host 'STOP: Git could not read this folder as a Git repository.'
           Write-Host ('Git reported: {0}' -f $probeError)
           Write-Host 'Do not run git init for this error: fix the Git problem above, then run this block again.'
       }
       return
   }
   if ($workTree -ne 'true') {
       Write-Host 'STOP: this folder is a Git repository, but it has no working tree (it is a bare repository).'
       Write-Host 'A bare repository has no working-tree folder: clone it into a normal repository instead.'
       return
   }
   $prefix = "$(git rev-parse --show-prefix)"
   if ($LASTEXITCODE -ne 0) { Write-Host 'STOP: git rev-parse failed.'; return }
   if ($prefix.Trim()) {
       Write-Host 'STOP: not at the repository root. Run git rev-parse --show-toplevel, go there, or stop.'
       return
   }
   if (-not (Test-Path -LiteralPath '.git')) {
       Write-Host 'STOP: this folder is the root Git reports, but it has no .git entry.'
       Write-Host 'A real repository root has a .git entry: a folder, or a file in a linked worktree. Check the folder path and any GIT_DIR or GIT_WORK_TREE setting, then run this block again.'
       return
   }
   Write-Host 'OK: this folder is the repository root.'
   ```

   **If the block stops:** the first check is Git itself, and it runs before anything else. If
   it prints `STOP: Git is not installed, or not working in this window.`, the block changed
   nothing: install Git from [git-scm.com/downloads](https://git-scm.com/downloads), close and
   reopen the PowerShell 7 window, then run the block again. If it prints
   `STOP: GIT_DIR or GIT_WORK_TREE is set in this window.`, a Git environment variable is
   pointing Git at another repository; the block changed nothing. Remove `GIT_DIR` and
   `GIT_WORK_TREE` from the window, or open a new PowerShell 7 window, then run the block
   again. If it prints
   `STOP: this folder cannot be opened.`, the folder path is wrong or is a broken link: check
   the path, then run the block again. If it prints
   `STOP: this is the Project Aegis source-library checkout, not your product folder.`, you
   opened the library checkout, not a product folder: open your own product repository, or use the
   **If you are starting a new one** block below. If it prints
   `STOP: this block could not capture Git's repository check; the result is unknown.`, the
   block changed nothing and did not run `git init`: check that Git works in this window, then
   run the block again. If it prints
   `STOP: this folder is a Git repository, but it has no working tree`, the folder is a bare
   repository (a Git repository with no working tree) or inside one. A bare repository has no
   working-tree folder to open, so clone it into a normal repository. If it prints
   `STOP: Git could not read this folder as a Git repository.`, Git found a repository entry but
   could not read it; the next line repeats Git's own diagnostic (for example a malformed
   `.git\config`). This is not proof that the folder is not a Git repository: the block changed
   no files, and you should not run `git init`; fix the Git error, then run the block again. If
   it prints `STOP: this folder is not a Git repository.`, Git itself confirmed that no
   repository was found here or in a parent folder; the next line repeats Git's diagnostic. The
   block changed no files and does not create a repository in your folder. Safe next choices:
   use a folder that is already a Git repository (for example a clone), or use the **If you are
   starting a new one** block below, which starts in a new `$HOME\my-product` folder. If your
   files must stay in this folder, make it a Git repository first: run `git init` in this folder
   (it creates only `.git\` and changes no product file), then run this block again. The starter
   package's [guided walkthrough](docs/consumer-starter-package.md#the-guided-walkthrough)
   requires the same repository; the decision to create it is yours, and this block does not
   create it for you. If it prints
   `STOP: this folder is the root Git reports, but it has no .git entry.`, Git reported this
   folder as the repository root but the folder has no `.git` entry, so that report cannot be
   trusted; the block changed no files. Check the folder path and any `GIT_DIR` or
   `GIT_WORK_TREE` setting, then run the block again.

   **If you are starting a new one:** create the folder **`my-product`** inside your user home
   folder. The block builds the path `$HOME\my-product`, where `$HOME` is your user profile, so
   on Windows the folder is `C:\Users\<you>\my-product` (for example
   `C:\Users\Alex\my-product`). If that path already exists at all — even as an empty folder, a
   folder holding only hidden files, a link, or a file — the block stops before creating or
   changing anything and tells you to choose an unused name, for example `my-product-2`. An empty
   folder can still belong to someone, so the block never reuses or initialises an existing path.
   Otherwise it creates the folder, enters it, and initialises a repository only when Git
   finds no repository there or in a parent folder:

   ```powershell
   $ErrorActionPreference = 'Stop'
   # Keep this block identical to the other "If you are starting a new one" block.
   function Invoke-GitCommand {
       param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Arguments)
       $result = [pscustomobject]@{
           Failure = $null
           ExitCode = $null
           StdOut = ''
           StdErr = ''
       }
       $outFile = $null
       $errFile = $null
       try {
           try {
               $outFile = [System.IO.Path]::GetTempFileName()
               $errFile = [System.IO.Path]::GetTempFileName()
           } catch {
               $result.Failure = 'Capture'
               $result.StdErr = $_.Exception.Message
               return $result
           }
           try {
               $process = Start-Process -FilePath $gitExe -ArgumentList $Arguments -NoNewWindow -Wait -PassThru -RedirectStandardOutput $outFile -RedirectStandardError $errFile
           } catch {
               $result.Failure = 'Launch'
               $result.StdErr = $_.Exception.Message
               return $result
           }
           $result.ExitCode = $process.ExitCode
           try {
               $result.StdOut = ([System.IO.File]::ReadAllText($outFile, [System.Text.Encoding]::UTF8)).Trim()
               $result.StdErr = ([System.IO.File]::ReadAllText($errFile, [System.Text.Encoding]::UTF8)).Trim()
           } catch {
               $result.Failure = 'Capture'
               $result.StdOut = ''
               $result.StdErr = $_.Exception.Message
               return $result
           }
           return $result
       } finally {
           if ($outFile) { Remove-Item -LiteralPath $outFile -Force -ErrorAction SilentlyContinue }
           if ($errFile) { Remove-Item -LiteralPath $errFile -Force -ErrorAction SilentlyContinue }
       }
   }
   function Remove-EmptyCreatedFolder {
       param([string]$Folder)
       try {
           Set-Location -LiteralPath (Split-Path -Parent $Folder) -ErrorAction Stop
           $entries = @(Get-ChildItem -LiteralPath $Folder -Force -ErrorAction Stop)
           if ($entries.Count -eq 0) {
               Remove-Item -LiteralPath $Folder -Force -ErrorAction Stop
               Write-Host ('Removed the empty folder this block created: {0}' -f $Folder)
           } else {
               Write-Host ('Left the folder this block created in place because it is not empty; remove it before retrying: {0}' -f $Folder)
           }
       } catch {
           Write-Host ('Could not remove the folder this block created; remove it manually before retrying: {0}' -f $Folder)
       }
   }
   function Write-CreatedFolderRecovery {
       param([bool]$InitRan, [string]$Folder)
       if ($InitRan) {
           Write-Host ('The block ran git init and left {0} in place. Remove that folder (including any partial .git inside it) before running this block again.' -f $Folder)
       } else {
           Write-Host ('The block created {0} and did not run git init.' -f $Folder)
           Remove-EmptyCreatedFolder $Folder
       }
   }
   function Get-GitEntryState {
       param([string]$Folder)
       try {
           $null = Get-Item -LiteralPath (Join-Path $Folder '.git') -Force -ErrorAction Stop
           return 'Exists'
       } catch [System.Management.Automation.ItemNotFoundException] {
           return 'NotFound'
       } catch {
           return 'Unknown'
       }
   }
   $gitExe = 'git'
   $gitCommand = Get-Command git -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
   if ($null -eq $gitCommand) {
       Write-Host 'STOP: Git is not installed, or no Git executable is on PATH in this window.'
       Write-Host 'Install Git from https://git-scm.com/downloads, close and reopen this PowerShell 7 window, then run this block again.'
       return
   }
   $gitExe = $gitCommand.Source
   $gitVersion = Invoke-GitCommand --version
   if ($gitVersion.Failure) {
       if ($gitVersion.Failure -eq 'Launch') {
           Write-Host 'STOP: Git could not be started (the launch failed), so the version check did not run.'
       } else {
           Write-Host 'STOP: this block could not capture the version check output; the version is unknown.'
       }
       if ($gitVersion.StdErr) { Write-Host ('Detail: {0}' -f $gitVersion.StdErr) }
       if ($gitVersion.Failure -eq 'Launch') {
           Write-Host 'Install Git from https://git-scm.com/downloads, close and reopen this PowerShell 7 window, then run this block again.'
       } else {
           Write-Host 'Nothing was created. Check that Git works in this window, then run this block again.'
       }
       return
   }
   if ($gitVersion.ExitCode -ne 0 -or -not $gitVersion.StdOut.StartsWith('git version ')) {
       Write-Host 'STOP: Git is installed but could not run in this window.'
       if ($gitVersion.StdOut) { Write-Host ('Git reported: {0}' -f $gitVersion.StdOut) }
       if ($gitVersion.StdErr) { Write-Host ('Git reported: {0}' -f $gitVersion.StdErr) }
       return
   }
   if ($env:GIT_DIR -or $env:GIT_WORK_TREE) {
       Write-Host 'STOP: GIT_DIR or GIT_WORK_TREE is set in this window.'
       Write-Host 'These variables make Git use another repository. Remove them, open a new window, then run this block again. Nothing was created.'
       return
   }
   $product = Join-Path $HOME 'my-product'
   if (Test-Path -LiteralPath $product) {
       Write-Host ('STOP: {0} already exists. Nothing was created or changed.' -f $product)
       $example = Join-Path $HOME 'my-product-2'
       Write-Host ('The name is my-product inside your home folder; change the last part of the path to an unused name, for example {0}.' -f $example)
       return
   }
   $created = $false
   try {
       New-Item -ItemType Directory -Path $product -ErrorAction Stop | Out-Null
       $created = $true
       Set-Location -LiteralPath $product -ErrorAction Stop
   } catch {
       Write-Host ('STOP: {0} could not be created or opened. Check your home folder, then run this block again.' -f $product)
       if ($created) { Remove-EmptyCreatedFolder $product }
       return
   }
   $initRan = $false
   $probe = Invoke-GitCommand rev-parse --is-inside-work-tree
   if ($probe.Failure) {
       if ($probe.Failure -eq 'Launch') {
           Write-Host 'STOP: Git could not be started for the repository check (the launch failed).'
       } else {
           Write-Host 'STOP: this block could not capture the repository check output; the result is unknown.'
       }
       if ($probe.StdErr) { Write-Host ('Detail: {0}' -f $probe.StdErr) }
       Write-Host 'Do not run git init. Check that Git works in this window, then run this block again.'
       Write-CreatedFolderRecovery $false $product
       return
   }
   if ($probe.ExitCode -ne 0) {
       $hereState = Get-GitEntryState (Get-Location).Path
       $parent = (Get-Item -LiteralPath (Get-Location).Path).Parent
       $parentEntry = $null
       $parentUnknown = $null
       while ($null -ne $parent) {
           $state = Get-GitEntryState $parent.FullName
           if ($state -eq 'Exists') { $parentEntry = $parent.FullName; break }
           if ($state -eq 'Unknown') { $parentUnknown = $parent.FullName; break }
           $parent = $parent.Parent
       }
       if ($hereState -eq 'Unknown') {
           Write-Host 'STOP: could not determine whether a .git entry exists in this folder.'
           Write-Host ('Git reported: {0}' -f $probe.StdErr)
           Write-CreatedFolderRecovery $false $product
           return
       }
       if ($hereState -eq 'Exists') {
           Write-Host 'STOP: Git could not read this folder as a Git repository.'
           Write-Host ('Git reported: {0}' -f $probe.StdErr)
           Write-Host ('A .git entry already exists here; the block created {0} and did not run git init.' -f $product)
           Write-Host ('Remove or repair {0} and its .git entry before running this block again.' -f $product)
           Remove-EmptyCreatedFolder $product
           return
       }
       if ($null -ne $parentUnknown) {
           Write-Host ('STOP: could not determine whether a parent folder has a .git entry: {0}' -f $parentUnknown)
           Write-Host ('Git reported: {0}' -f $probe.StdErr)
           Write-CreatedFolderRecovery $false $product
           return
       }
       if ($null -ne $parentEntry) {
           Write-Host ('STOP: a parent folder contains a physical .git entry: {0}' -f $parentEntry)
           Write-Host ('Git reported: {0}' -f $probe.StdErr)
           Write-CreatedFolderRecovery $false $product
           return
       }
       $initRan = $true
       $init = Invoke-GitCommand init
       if ($init.Failure) {
           if ($init.Failure -eq 'Launch') {
               Write-Host 'STOP: the block tried to run git init, but Git could not be started (the launch failed).'
           } else {
               Write-Host 'STOP: the block tried to run git init, but could not capture its output; the init result is unknown.'
           }
           if ($init.StdErr) { Write-Host ('Detail: {0}' -f $init.StdErr) }
           Write-CreatedFolderRecovery $true $product
           return
       }
       if ($init.ExitCode -ne 0) {
           Write-Host 'STOP: git init did not create a repository.'
           if ($init.StdOut) { Write-Host ('Git reported: {0}' -f $init.StdOut) }
           if ($init.StdErr) { Write-Host ('Git reported: {0}' -f $init.StdErr) }
           Write-CreatedFolderRecovery $true $product
           return
       }
       if ($init.StdOut) { Write-Host $init.StdOut }
       if ($init.StdErr) { Write-Host $init.StdErr }
       $probe = Invoke-GitCommand rev-parse --is-inside-work-tree
       if ($probe.Failure) {
           if ($probe.Failure -eq 'Launch') {
               Write-Host 'STOP: the block ran git init, but Git could not be started for the repository check (the launch failed).'
           } else {
               Write-Host 'STOP: the block ran git init, but could not capture the repository-check output; the result is unknown.'
           }
           if ($probe.StdErr) { Write-Host ('Detail: {0}' -f $probe.StdErr) }
           Write-CreatedFolderRecovery $true $product
           return
       }
       if ($probe.ExitCode -ne 0) {
           Write-Host 'STOP: git init did not create a repository.'
           if ($probe.StdOut) { Write-Host ('Git reported: {0}' -f $probe.StdOut) }
           if ($probe.StdErr) { Write-Host ('Git reported: {0}' -f $probe.StdErr) }
           Write-CreatedFolderRecovery $true $product
           return
       }
   }
   if ($probe.StdOut -ceq 'false') {
       Write-Host 'STOP: this folder has no working tree (for example, it is a bare repository).'
       Write-Host 'A bare repository has no working-tree folder: clone it into a normal repository instead.'
       Write-CreatedFolderRecovery $initRan $product
       return
   }
   if ($probe.StdOut -cne 'true') {
       Write-Host 'STOP: unexpected output from git rev-parse --is-inside-work-tree.'
       Write-Host ('Git reported: {0}' -f $probe.StdOut)
       if ($probe.StdErr) { Write-Host ('Git diagnostic: {0}' -f $probe.StdErr) }
       Write-CreatedFolderRecovery $initRan $product
       return
   }
   $prefix = Invoke-GitCommand rev-parse --show-prefix
   if ($prefix.Failure) {
       if ($prefix.Failure -eq 'Launch') {
           Write-Host 'STOP: Git could not be started for the repository-root check (the launch failed).'
       } else {
           Write-Host 'STOP: this block could not capture the repository-root check output; the result is unknown.'
       }
       if ($prefix.StdErr) { Write-Host ('Detail: {0}' -f $prefix.StdErr) }
       Write-CreatedFolderRecovery $initRan $product
       return
   }
   if ($prefix.ExitCode -ne 0) {
       Write-Host 'STOP: git rev-parse --show-prefix failed.'
       if ($prefix.StdErr) { Write-Host ('Git reported: {0}' -f $prefix.StdErr) }
       Write-CreatedFolderRecovery $initRan $product
       return
   }
   if ($prefix.StdOut) {
       Write-Host 'STOP: not at the repository root. Run git rev-parse --show-toplevel, go there, or stop.'
       Write-CreatedFolderRecovery $initRan $product
       return
   }
   Write-Host 'OK: this folder is the repository root.'
   ```

   `git rev-parse --show-prefix` prints nothing at the repository root and a relative path below
   it; the block stops if the folder cannot be opened, has no working tree (for example a bare
   repository), the prefix is non-empty, or a Git command that must succeed fails. If `$HOME` is
   itself inside a Git repository, the new folder is not the repository root, and the block stops
   instead of creating a nested repository. The parent check looks for a physical `.git` entry and
   is deliberately conservative; it does not honor Git discovery controls such as
   `GIT_CEILING_DIRECTORIES`. The block reads Git's standard output and standard error separately
   and decides from the exit code, the literal `true`/`false` value, and whether a physical `.git`
   entry exists; it does not interpret or depend on Git's diagnostic text, so a translated Git
   takes the same path. Each Git command reports one of three outcomes: a start (launch) failure,
   a failure to capture the output, or Git's own exit code and streams. A launch
   or capture failure on the first repository check is indeterminate: the block stops before it
   considers `git init`, so it makes no init attempt and creates no `.git`. A capture failure
   after a `git init` attempt keeps the ran-`git init` advice, leaves the folder and any content
   in place, and does not call the pre-init cleanup. It runs `git init` only when the worktree
   probe fails, no `.git` entry exists in the folder or any parent folder, and
   `GIT_DIR`/`GIT_WORK_TREE` are not set. On a stop before `git init`, it removes the empty
   `my-product` folder it just created and says so; if the folder is not empty or cannot be
   removed, it leaves it and says why. If a check after `git init` fails, it leaves the folder
   and any `.git` in place and tells you to remove them before retrying. If it prints
   `STOP: Git could not read this folder as a Git repository.`, a `.git`
   entry exists here but Git could not read it (for example a malformed `.git\config`); the next
   line repeats Git's own diagnostic, and the block did not run `git init`. The folder is not empty,
   so it is left in place; remove or repair it before retrying. If a `STOP` line says Git could
   not be started (the launch failed) or that the block could not capture the output,
   that command's result is unknown. Before `git init`, the block stops without running init and
   follows the pre-init cleanup above; after an init attempt, it keeps the ran-`git init` advice
   and leaves the folder and any content in place. If it prints
   `STOP: git init did not create a repository.`, the block already ran `git init`; it leaves the
   folder and any partial `.git` in place and tells you to remove them before retrying. Safe stop:
   no product or package files have changed (`git init` creates only `.git\`).
   All product-work commands run from this folder; the installer uses a separate helper clone
   (the step labelled P3 in the starter package's install procedure).
2. **Install the skills into your product folder.** Follow the
   [starter package's install procedure](docs/consumer-starter-package.md#7-the-install-procedure)
   — section 7, steps P0 to P9 in that order (P0 is the first install step; these are step labels,
   not priority levels) — or, if you are new to Git, terminals and Aegis, start at the
   [guided walkthrough](docs/consumer-starter-package.md#the-guided-walkthrough) and keep the
   [one-page Route B card](docs/consumer-route-b-card.md) beside you (the card restates section 7;
   section 7 remains the procedure). The library's own checkout is for maintenance; the
   [Maintainer reading routes](#maintainer-reading-routes) are separate.

   **After a successful install (CP6), optional: the `aegis-setup` preference.**
   The starter install is complete without this step. If you want to save an
   Aegis-only preference by hand, follow the
   [manual setup guide](docs/consumer-manual-setup.md) (UNRUN end to end; read its limits before using it). It records the opt-in
   without creating `docs/project-state.md`, gives a preference-only one-file
   copy (`scripts/selection.ps1`, 10,173 B) that adds no `SKILL.md` for a host
   to load, and gives the three required skill files (20,933 B; 28,314 B
   with the optional self-test) when you also want the setup conversation.
   `MANUAL-ONLY` is a policy, not an enforcement gate: copying `SKILL.md` into
   `.claude/skills` can make a host list it, and the guide explains the
   host-discovery check and the one-file alternative. The skill's saved-state
   writer is tested only on single-user **Windows PowerShell 5.1** (one local
   checkout); the manual page itself has not been run end to end. The by-hand
   preference steps do not invoke the skill and do not require the manual-only
   policy. Only for the setup conversation, if you have adopted that policy,
   record the named invocation in your own authority register first. If you
   have not adopted it, do not invoke the skill at all. Only the Aegis-alone
   selection can currently be completed and remembered; local and online
   helpers remain unavailable; no provider is connected and no token saving is
   measured. Ordinary project work still starts with `project-orchestrator`.
   `aegis-setup` is MANUAL-ONLY and not installed by the starter package: it is
   an optional setup conversation,
   not an installation route, and a completed starter install does not include
   it.

3. **Describe your task in the right repository.** Open your product folder
   for product work, or this source checkout for Aegis maintenance. For example:
   "Review this change for customer-data access problems and explain your
   evidence." The assistant selects a relevant skill when its host supports
   skill discovery; you can also name a skill explicitly. Read the
   [skills catalog](docs/skills-catalog.md) to see the shipped roles.

### Two ways to start — same route, same checks

Both doors use the same [starter package](docs/consumer-starter-package.md), the same documented install procedure, the same verification steps and the same authorization rules; they differ only in how much explanation they add before the first command. If you are unsure which door you are, use the second one.

- **Route A — you are comfortable with Git and a terminal, and you are new to Aegis.** Follow the starter package's [install procedure](docs/consumer-starter-package.md#7-the-install-procedure) — section 7, steps P0 to P9 in that order — and use its ordered [P0–P9 execution checklist](docs/consumer-starter-package.md#authoritative-execution-order-p0p9) and the [guided walkthrough](docs/consumer-starter-package.md#the-guided-walkthrough) for the shared checkpoints (CP1–CP8; CP9 is failure-only) and the first useful task. Expect the exact output and exit codes section 7 lists; there is no second procedure.
- **Route B — you are new to Git, terminals and Aegis.** Start at the starter package's [guided walkthrough](docs/consumer-starter-package.md#the-guided-walkthrough), which explains the concepts first, says where each action runs, gives the expected output per step and marks safe stopping points (CP1–CP8, plus the failure-only CP9) before the same actions. You may stop at a checkpoint and resume there later; do not stop in the middle of a step.

The first useful task both doors share is a small, fictional local requirements brief (Stage 1 only). It is described in the guided walkthrough, is not executed by this page and does not complete J1 or claim readiness. The [consumer readiness guide](docs/consumer-readiness/consumer-guide-v1.md) is a DRAFT / EVIDENCE-ONLY page that explains the evidence and limits; it is not an installation instruction.

### Host status: what is shipped and what is proven

| Host | Host-specific instruction file | Generic AGENTS.md / CLAUDE.md | Block-before-tool evidence | Capability label | Supported here? |
| --- | --- | --- | --- | --- | --- |
| Claude Code CLI | `CLAUDE.md`, which imports `AGENTS.md` | Yes — reads both | `PreToolUse` hook; the raw denial result is logged in [the enforcement host matrix](docs/aegis-enforcement/README.md#host-status-matrix). On CLI 2.1.311 it denied a protected Write and a Bash call. | `tool gate proven` | **Yes — CLI 2.1.311** |
| Codex | `AGENTS.md` | Yes — reads it natively | None native: no tested pre-tool hook, and the container profile does not apply Aegis tool policy. | `instruction only` | **Yes — instruction only** |
| DeepSeek Harness | **no host-specific instruction file** | **documented to read; loading unverified** | No test recorded; no row in the enforcement host matrix. | `instruction only` | **Yes — instruction only, loading unverified** |
| Gemini | **no host-specific instruction file** | **loading unverified** | The adapter accepts `BeforeTool`, but no Gemini hook is installed; L2 UNKNOWN. | `instruction only` | **No — no proven compatibility** |
| Copilot | **no host-specific instruction file** | **loading unverified** | None. | `instruction only` | **No — no proven compatibility** |
A **status** table, not a supported-host list: only Claude Code CLI 2.1.311 has a proven tool gate. Codex and DeepSeek Harness have an instruction file here but no proven gate (`instruction only`); Gemini and Copilot are **not supported here** — no proven compatibility. `SessionStart is not a block-before-tool gate (did not block, as expected)`.

**Rules.** This table is a status table, not a supported-host list. A host is listed as supported only after a native WS6 run shows its agent loaded the routing rules; a label moves to `tool gate proven` only after a native hook denies a protected write and logs the raw result. Which file Gemini, Copilot or DeepSeek Harness actually loads is UNVERIFIED.

**Protection statement (B-025).** **No claim that a hook is installed in your product folder or by this README.** For Claude Code **CLI 2.1.311** under the qualified **L3 container profile**, real protection requires that profile and its L3 pages. Instruction-only hosts have **no proven tool gate**. Whether DeepSeek Harness loads its instruction file is **unverified**. See [docs/aegis-enforcement/README.md](docs/aegis-enforcement/README.md).

### Plain-language approvals (for guided work)

When guided work reaches a decision point, the assistant must explain it in outcomes before asking. Say plainly: what will change; what stays untouched; how to undo or say no; and the safe default (usually no). Do not ask a bare technical yes/no, and explain any Git or GitHub term you use at that point. If a step is only part of the save-and-review flow, ask only about the part that will actually happen.

A usable approval question follows; adapt the wording if needed, but do not skip the four parts:

> I have finished the draft files for this step. I want to save them in a separate line of work (called a branch) so your main line stays exactly as it is. I will then upload that line and create a review page (a pull request) so you can see the changes; nothing in your main line changes until you press Merge. If you change your mind before Merge, I can close the review page and delete the uploaded branch; your main line stays unchanged. The safe default is no. If you say no, I will not commit, upload or open a review page, and I will tell you what, if anything, already exists. OK to save the drafts in the separate line and show you the review page?

Answer in your own words. Any of these answers is valid:
- Yes, save it and show me the review page.
- Not yet - explain more.
- No, do not save or upload these changes.

The assistant maps the answer to its technical actions and states what it did. For 'no', it stops and says what, if anything, already exists (for example uncommitted draft files) so you can decide whether to remove them.

Terms in plan words (define any you use at the decision point):

| Term | What it means for you |
| --- | --- |
| Repository | The project folder Aegis is working in, including its history. |
| Branch | A separate line of work, so your main line stays as it is. |
| Commit | A saved snapshot of changes in that line of work. |
| Push | Uploading that line so it can be shared for review. |
| Pull request | A review page showing the changes and asking you to approve them. |
| Merge | Applying the reviewed changes to your main line. |
| Main | The main line of your project that others normally see or use. |
| Clone | A separate copy of the repository, often used for experiments. |

Agent self-check before a technical question: Would a non-technical person understand this without reading docs? If not, rewrite it in outcomes: what changes, what stays the same, how to undo, and what the default is.

This guidance changes no package behaviour and adds no capability. It is not an approval, authority, readiness or human-usability claim. If an actual step differs, describe the actual change instead of replaying the example.

**Optional, off by default: local workflow-outcomes reporting.** The opt-in, offline reporter in [the instrumentation directory](docs/instrumentation/README.md) lets a participant record locally whether a workflow reaches delivery, using allowlisted enums and day-precision dates only — no prompts, output, code, file or repository names, URLs or identities, and no network. It is **off by default**; nothing is recorded unless a workflow is explicitly opted in. An **owner-local pilot** is active with the owner as first participant: **no external-participant intake, no Aegis-operated or hosted service and no publication** are authorised, and **external reporting is not yet available**. **Owner-local names the data scope only** — owner-only (single-owner) workflow data with no external-participant data — and does **not** mean the data never leaves this machine. **Channel policy:** the **primary channel is the owner-controlled Google Drive folder** (a **third-party provider**), designated, access-reviewed and privately rehearsed for the owner's own rehearsal; the **fallback is a local non-synced folder**, with no external-participant intake and external participation closed. The owner may keep data in a local non-synced folder instead of using the Drive channel. If the Drive folder is used, the **sync client — not the tool — transmits the files, and the provider can access, log, retain and back up them** (not only metadata). The reporter tool itself makes no network call, and this pointer makes no adoption, readiness or human-evidence claim and claims no copyable template or answer options.

## What is included

| Part | What it is for | Current boundary |
| --- | --- | --- |
| [Skills and guided paths](docs/skills-catalog.md) | Reusable instructions for architecture, development, security, testing and review. | The host assistant performs the work; a skill is not a standalone service. |
| [Behavioral Eval Runner](tools/behavioral_eval_runner/README.md) | Maintainer harness for inventorying cases and grading recorded skill behavior. | General commands use offline data; measured model calibration remains gated. |
| [Delivery control plane](tools/aegis_delivery_control/README.md) | Maintainer kernel for deciding whether an interrupted operation can safely continue, plus a read-only continuous-integration run-duration reader (`ci-durations`, PR #740) and an offline synthetic FAST SAVE checkpoint capture (`fast-save`, PR #741). | Shipped kernel uses synthetic authorities and targets only; the checkpoint capture (`fast-save`) is offline and synthetic, while the duration reader (`ci-durations`) is offline from fixtures by default and, only under its opt-in `--allow-network` flag, makes one read-only live read of public GitHub run metadata on `api.github.com`; it never writes or dispatches anything. |
| [Offline setup routing advice](tools/aegis_setup/README.md) | Offline package that validates a small agent-and-skill offer and a proposed selection for the optional conversational setup path. | Synthetic facts only: it has no host hook, provider, network client, credential, write or dispatch function. |
| [Documentation readability acceptance index](tools/readability_acceptance/README.md) | Maintainer instrument that maps each reader page to the revision at which it was last accepted full-page. | It decides nothing, accepts no page and replaces no independent review; since the index-repair switch it prints the official pending count at the pinned ref. |

The consumer companions are documented separately: [Aegis Adopt](docs/aegis-adopt/README.md) (record a local Aegis checkout in an existing repository), [Aegis Run Record](docs/aegis-run/README.md) (record one run and export a hashed, verifiable pair) and [Aegis Guard](docs/aegis-enforcement/README.md) (the local policy check and its deliberately narrow host status). None of the three is part of the starter package's fixed 57-file set, and Aegis Adopt refuses before writing, with no override and no second command that proceeds, only when a receipt at either documented path — including the published v1 receipt — is in the gate's recognised format and already pins `AGENTS.md` or `CLAUDE.md`; it writes nothing on refusal, and the [Adopt page](docs/aegis-adopt/README.md) carries the detail, the recognised formats and the generation-specific recovery.

For the engineering principles, read
[Zero Trust AI Engineering Discipline](docs/ZERO_TRUST_AI_ENGINEERING_DISCIPLINE.md).
For current work and decisions, use the [documentation index](docs/README.md)
and [owner approval register](docs/approvals/APPROVAL_REGISTER.md).
Contributors should start with [CONTRIBUTING.md](CONTRIBUTING.md); security
reports follow [SECURITY.md](SECURITY.md). The
[construction history](docs/HISTORY.md) records why the library took this form.

## The roles Aegis can play

Under the hood, Aegis is a library of skills organized into discipline families — the marked
totals in [What's in the library](#whats-in-the-library) are the authoritative counts. In
practical terms, Aegis can make your coding agent act as:

| Aegis can act as… | What that means for you | Example skills |
|---|---|---|
| **an AI engineering governance lead** | Sets the rules for how humans and AI build software together — and audits that they were actually followed. | `ai-sdlc-operating-model`, `agent-governance-audit` |
| **a principal software architect** | Designs how the whole system fits together and where each new piece belongs. | `architecture-designer`, `architecture-advisor` |
| **a domain-driven design facilitator** | Turns how your business actually works into a clear model the software is built around. | `domain-modeler` |
| **a staff or principal software engineer** | Writes the code the disciplined way — tests first, small reviewable changes, honest review. | `tdd-engineer`, `code-reviewer` |
| **a software-as-a-service (SaaS) platform and multi-tenancy architect** | Designs how many customers share one system without ever seeing each other's data. | `saas-platform-architect`, `tenant-isolation-reviewer` |
| **an application security and row-level security (RLS) specialist** | Hardens the app and locks down exactly who can read which rows in the database. | `rls-policy-auditor`, `security-pr-reviewer` |
| **a quality assurance (QA) automation and Playwright engineer** | Builds automated tests that click through your app like a real user and catch breakage before customers do. | `playwright-e2e-engineer`, `qa-automation-architect` |
| **a cloud, DevOps (development and operations) and reliability architect** | Decides where and how it runs in production — and keeps it up. | `cloud-architecture-decider`, `slo-reliability-architect` |
| **an after-launch operations engineer** | Keeps a live product healthy — learns from incidents, designs the routine checks and recovery tests that a person runs, watches for security and environment drift, and plans version or feature/customer retirement. | `incident-response-runbook`, `production-safe-smoke-tester`, `saas-offboarding-architect` |
| **an AI security and agentic-red-team architect** | Red-teams your own AI features before an outsider does — prompt injection, data leaks, runaway agents — by designing the defenses; live adversarial probing runs only as an explicitly authorized scoped suite in the manual-only `ai-evaluation-harness`. | `ai-threat-modeler`, `prompt-injection-defender`, `ai-evaluation-harness` |
| **an AI agent operating-environment architect** | Designs how your AI agent runs safely — what it's allowed to do, what it can see, and when it stops — so it can't overreach, leak data, or run away. | `agent-harness-architect`, `model-context-designer`, `agentic-loop-designer` |
| **a security and AI-governance audit-readiness advisor** | Gets you audit-ready for what enterprise customers ask for: International Organization for Standardization (ISO) certification for security (27001) and AI governance (42001), and a System and Organization Controls 2 (SOC 2) attestation report. | `iso-27001-isms-architect`, `soc2-trust-criteria-mapper` |
| **a product discovery and specification facilitator** | Interviews you to turn a vague idea into clear written requirements and a spec. | `requirements-gathering-facilitator`, `product-spec-writer` |
| **a product analytics and experimentation architect** | Decides what to measure and designs and analyzes experiments (honest A/B tests; execution is a separately authorized implementation/operations handoff), so decisions rest on evidence, not guesses. | `product-analytics-instrumenter`, `ab-test-designer` |
| **a data engineer and data-platform architect** | Designs how data moves, lands and stays trustworthy — schemas and migrations that do not break the live app, warehouse/lake layout, event transport between services, and data-quality/PII controls. | `schema-evolution-planner`, `warehouse-lake-architect`, `data-quality-monitor-designer` |
| **a UX/UI design conductor** | Turns "help me design my app's UI" into one guided design pass: picks one of four fixed plays, names every UX/UI skill in order before starting, hands the design path's context/classification, specification and design-authority steps to their owners, and hands implementation and manual-only execution back to you or your project route. It never writes code, drives a browser, captures screenshots or claims a design was built. | `design-orchestrator`, `ux-design-iteration`, `screen-composition-designer`, `edge-state-ux-designer` |
| **a technical writer and documentation engineer** | Writes the docs — READMEs, guides, application programming interface (API) references — and keeps them from drifting out of date. | `readme-craftsman`, `docs-as-code-architect` |
| **a staff+ technical leadership advisor** | Brings the senior-engineer judgment call: what's worth building, how to scope it, when to say no. | `staff-scope-selector`, `tech-spec-writer` |
| **a full-codebase auditor** | Reads an entire codebase and reports its real health, risks, and technical debt. | `full-codebase-auditor`, `principal-code-analyst` |
| **a senior production troubleshooter** | When something breaks, drives from symptom to root cause instead of guessing. | `systematic-debugger`, `incident-response-runbook` |
| **an access-revocation and stale-authority specialist** | When removing someone or revoking access doesn't fully stick — they still see data, stay signed in, or keep the old plan — finds every place the old access survives, designs the fix, and proves the change took effect. | `authority-invalidation-architect` |
| **a superadmin console and platform-observability designer** | Designs the internal console operators use to watch the whole platform — signups, database health, security posture, cost — and secures that all-seeing view so it can never defeat customer isolation. | `superadmin-observability-console-designer`, `admin-console-architect` |

### Start here: pick your path

You never have to pick from the list above yourself — describe your situation to your agent
tool (Claude Code, OpenAI's Codex command-line interface (Codex CLI), or any Agent Skills tool) and Aegis
routes you to the right starting point; for anything not listed, ask for a shortlist of skills.
Find the sentence that sounds like you: each door leads to a short guided path through the right
skills, in the right order. (Auto-selection quality varies by
tool — Claude Code reads the full skill descriptions; some tools' native selection reads only
a short description prefix. Dated host caveats (checked 2026-09-26) are in [Using Aegis with
Codex CLI and other Agent Skills tools](#using-aegis-with-codex-cli-and-other-agent-skills-tools).)

- **"I have an idea, but I'm not a developer."** → [From idea to shipped: the no-experience
  path](#from-idea-to-shipped-the-no-experience-path). One pasted prompt starts it;
  `project-orchestrator` drives the rest.
- **"I already built something — maybe with AI — and I don't know if it's safe."** →
  [Check your app before you trust it](docs/paths/check-your-app.md): find what was
  actually built, stop the urgent leaks, prove customers can't see each other, then get an
  honest go/no-go.
- **"Something's broken and I don't know why."** → [Describe the symptom, not the
  cause](docs/paths/something-is-broken.md). Say it in plain words — "users can see someone
  else's data", "I removed someone and they still have access" — and the matching
  specialist takes it from there.
- **"I want to test my app and find the bugs."** → [Test your app and find the bugs](docs/paths/test-your-app.md): one QA pass through the right skills, what it will and will not cover on a fresh starter install, and what you need to copy first.
- **"I want to add AI features without opening a security hole."** → [Add AI features
  safely](docs/paths/add-ai-safely.md): threat-model first, then design the guardrails,
  then prove they hold.
- **"I want to design or build screens — or extend an app's UI — and keep it
  consistent."** → [Design and build UI](docs/paths/design-and-build-ui.md): start
  where you are (brief, existing app, design file, or a named tool), keep each design decision's
  authority, and hand off between agents without re-explaining. The guide's steps 1-3 come
  first; after them, `design-orchestrator` is the optional invocable door for a whole design pass.
  **Changing chat mid-design?** The same guide's step 7 carries one copyable handoff
  record — the task, design sources with the revision or snapshot actually read,
  approved decisions with the source that authorizes each, open composition decisions,
  every in-scope target device and input method, and one observable success
  condition — so a fresh session continues the next scoped task without another round
  of routine questions; the [UI guide](docs/paths/design-and-build-ui.md) holds the
  canonical instructions.
- **"I know what I want to do — I just don't know which skill."** → [Find a specialist](docs/paths/find-a-specialist.md): name your situation in plain words and the page maps it to the specialist who owns it — data, documentation, analytics, performance — or the next step when you cannot name the goal.
- **"Enterprise customers are asking for SOC 2 or ISO."** → [Prepare for a compliance audit](docs/paths/get-audit-ready.md): map the four situations and the fixed order of the nine compliance skills, with the preconditions each one checks before it starts.
- **"It works — now I want to launch."** → tell your coding agent: *"My app is built — use
  project-orchestrator to get me ready to release."* It picks up at the deploy-prep stage
  and ends with a plain-language GO / NO-GO that **you** authorize. The
  [release-with-agents path](docs/paths/release-with-agents.md) explains how to
  use independent reviewers when the host supports them, keep one release
  candidate and deployment path, and learn what each invoked skill does.
- **"It's live — help me keep it healthy."** → [After launch](docs/paths/after-launch.md): learn from an incident, run a routine health check, plan the next version, or retire a feature or customer — each step names the specialist that owns it and what it needs first.

**How Aegis chooses models.** The orchestrator is instructed to route by capability, not by model name: routine text work uses the lightest sufficient model, coding uses a balanced one, architecture and security use an advanced one, and audits or reviews must use an independent verification model and agent. Your assistant host supplies the actual models; this routing policy contains no model names or versions. If your host offers only one model or no model chooser, Aegis says so and records the limitation instead of claiming an independent review. This is a routing contract, not a measured quality or cost claim.

## The discipline behind it: Zero Trust AI Engineering Discipline

Security taught the industry its hardest lesson decades ago: never trust by default —
verify everything. We call it Zero Trust, and nobody serious argues with it anymore. Then
AI-assisted development arrived and quietly reintroduced blind trust everywhere: trust in
the AI's "done", trust in its summaries of what it changed, trust in the docs it says it
updated. **Zero Trust AI Engineering Discipline** applies "never trust, always verify" to
the entire development lifecycle — every completion claim, test result, and line of
documentation is checked against reality before it is believed.

Why adopt it? Because unverified AI work fails in two quiet ways: **drift** — docs and
plans slowly stop describing what the code actually does — and **rot** — tests and
safeguards silently decay until the day you need them. The discipline is how you get AI's
speed *without* inheriting its silent decay. Every skill in this library is built to
operate under it. In practice it comes down to six rules:

- **"Done" isn't done until it's verified** — a completion claim is checked against the
  real repo and the real test run, never taken on faith.
- **Demand evidence, not assertion** — a summary saying it works is not proof it works.
- **Assume drift** — docs and memory are probably slightly stale until reconciled against
  reality; check by default instead of waiting for proof they're wrong.
- **Small, reviewable changes — nothing smuggled in** — diffs stay small enough for a
  human to genuinely review, and contain exactly what they claim to.
- **Human authority governs the merge** — approval may be specific or a recorded
  standing grant covering the action; verify its effective scope before use.
- **Track every decision** — dated, written down, never rewritten.

> **"Never trust, always verify — every step of the lifecycle."**
> *Assume drift. Demand evidence. Track everything.*

The full doctrine:
[docs/ZERO_TRUST_AI_ENGINEERING_DISCIPLINE.md](docs/ZERO_TRUST_AI_ENGINEERING_DISCIPLINE.md).

## From idea to shipped: the no-experience path

You do not need to be a developer to use this. You do not need to know a single skill name, or
what "RLS" or continuous integration (CI) or "architecture" means. If you have a real problem and
the patience to answer questions about your own business, Aegis supplies the engineering
discipline to take you from that idea to a working, shipped product.

**The deal, stated plainly.** You bring the business truth — the problem, how your business
actually works, who's involved, what "done" looks like, and the decisions only you can make.
Aegis brings the engineering — the questions you didn't know to ask, the technical translation,
the architecture, the security, the tests, the reviews, and the evidence that it all works. You
are never asked to know a technical term. You are asked to know your business, and to decide.

**The one prompt to start.** Paste this into Claude Code (see [Getting started](#getting-started)
for how to get it running first). This one message is the whole on-ramp:

> "I have an idea for an application, but I'm not a developer and I don't know what questions I
> should be asking. Guide me from the idea through requirements, design, development, testing,
> security review and deployment. Ask me one plain-language question at a time. Don't expect me
> to know technical terminology — select and coordinate the right expertise yourself, explain
> decisions in business language, bring me in when a human decision or approval is needed, and
> never move to coding until the earlier stage is confirmed."

You don't have to name a skill: `project-orchestrator` picks this up automatically, works out
where your project is, and drives the rest. That automatic selection is model-driven behavior enabled by the repo's startup instructions (`CLAUDE.md` for Claude Code, `AGENTS.md` for Codex) — for Claude Code, most recently checked by a [live acceptance run on 2026-09-27](docs/evidence/startup-routing/2026-09-live-acceptance.md) (8 of 8 scored cases passed, one run each, against the startup files at commit `da2636d`), not a mechanical guarantee. Codex routing through `AGENTS.md` was not part of that run. An earlier live test ran on 2026-07-30 against the startup files from decision D61 in the [planning record](docs/reconciliation/step-0-reconciliation-v4.md) ([test record](docs/audits/volunteerflow/Project-Aegis-VolunteerFlow-Defect-Handoff-AEGIS-001-to-059.md)).

**What it actually feels like.** A short, real exchange — not the whole interview, just enough to
show the shape of it:

> **You:** "I run a small maintenance company. We use text messages and spreadsheets to assign
> work. Jobs get missed, technicians lose instructions, and customers keep calling for updates. I
> think I need an app, but I don't know how to build one."
>
> **Aegis:** "Before we decide what to build, I'll help you understand the problem — who
> experiences it, what happens today, and what success would change. One question at a time, no
> technical terms needed. Walk me through what happens today when a customer calls with a request,
> from the phone call to the job being finished."
>
> *…several plain-language questions later, a technical decision arrives as a business question:*
>
> **Aegis:** "When you send a customer a link to check their job's status, should that link
> expire after 30 days, stay available indefinitely, or stop working once the job is closed?"

Notice the last one. Under the hood that is a decision about scoped, revocable access links — but
you are never asked to design that. You are asked the business question: how long should a
customer be able to see their job? You answer in the language of your business; Aegis handles the
engineering it implies.

**The nine stages, in plain language.** Every project walks the same path. At each stage Aegis
does the engineering work and brings you the decisions that are genuinely yours:

1. **Understand the problem** — Aegis interviews you; you describe how the business really works
   and what success would change.
2. **Define the product** — what's in the first version, and what's deliberately left out for
   later. You approve the scope.
3. **Design the system** — the structure, the data, who can see what. You approve the tradeoffs in
   business terms: cost, time, risk.
4. **Design the security** — keeping each customer's data separate, how customer links work,
   uploads, AI safety. You choose the business behavior (for example, how long a customer link
   stays alive).
5. **Plan the build** — the work is broken into small, demonstrable releases. You approve the
   order things get built.
6. **Build each slice** — docs first, tests first, small reviewable changes, security review,
   evidence at every step. You approve anything irreversible before it happens.
7. **Test and accept** — automated tests, plus a short list of real-world scenarios for a human to
   walk through. Aegis writes the step-by-step instructions; you (or a business tester on your
   team) follow them.
8. **Prepare to deploy** — hosting, cost, uptime, backups, and a way to undo a bad release. You
   answer the business questions: how much downtime can you tolerate, what monthly cost is
   acceptable?
9. **Decide to release** — independent reviewers check the architecture, security, testing and
   readiness, and you get a plain-language **GO / CONDITIONAL GO / NO-GO** with the evidence behind
   it. **You** authorize the release. Aegis merges or deploys only under
   applicable human authorization, including a recorded standing grant when
   its scope covers the action.

**What you decide vs. what Aegis decides.** The line is bright, and it is the point of the whole
system: you own the business decisions, Aegis owns the engineering ones — and always tells you
their cost, time, and risk so you can judge:

| You decide (the business) | Aegis decides (the engineering) — and explains in business terms |
|---|---|
| What goes in the first release | The data architecture and how records relate |
| Whether a completed job can be reopened | Retry and failure behavior when something goes wrong |
| Who can see what | How access control is implemented and enforced |
| How customers are notified | Caching, performance, and reliability targets |
| Your pricing tiers | The continuous integration (CI) pipeline and how each change is validated |
| Whether to accept a known risk | Infrastructure layout and AI rate limits |
| The final authorization to deploy | The test strategy and what it covers |

You are never asked to choose the right-hand column. But you are always told what it costs you in
money, time, or risk — so the business decisions on the left are made with real information.

**One honest line.** This doesn't remove the need for judgment, it doesn't guarantee your product
will succeed in the market, and it doesn't take you out of the loop — you remain the person who
says yes. What it does is make sure that when you say yes, you're saying it to work that was done
with discipline and backed by evidence.

## How to use this

### Getting started

Step 1 creates or opens your product folder; Step 2 installs the skills into it. Then pick the
option that matches how you work. The options below
are the **Claude Code path** (the reference surface): Options 1–5 all run Claude Code, and
Option 6 is the honest fallback for when you can't run Claude Code at all. **Using a different
Agent Skills tool** (OpenAI Codex, Cursor, Gemini CLI, …)? The same files are copied for every tool;
whether a host reads them is in the [host status table](#host-status-what-is-shipped-and-what-is-proven);
then skip to [Using Aegis with Codex CLI and other Agent Skills
tools](#using-aegis-with-codex-cli-and-other-agent-skills-tools) below.

**Step 1 — create or open your product folder** (every option starts here):

You'll need a PowerShell 7 window for this step. On Windows: press the Windows key, type
"PowerShell 7", press Enter, and check `$PSVersionTable.PSVersion.Major -ge 7`; it prints `True` in
PowerShell 7 and `False` in Windows PowerShell 5.1. If you see `False`, install PowerShell 7 from
[Microsoft's install page](https://learn.microsoft.com/powershell/scripting/install/installing-powershell-on-windows)
and open "PowerShell 7". If `git --version` says it is not recognized, install Git from
[https://git-scm.com/downloads](https://git-scm.com/downloads), close and reopen the window, and
run `git --version` again. PowerShell 7 prints `git: The term 'git' is not recognized ...`; Windows
PowerShell 5.1 prints `git : The term 'git' is not recognized ... as the name of a cmdlet`, so the
message also tells you which shell you are in. **macOS is UNKNOWN** (not run) in this revision: the
scripted install is specific to PowerShell 7 on Windows, so a macOS reader should stop here rather
than run these blocks.

**Do not use the library checkout as your product folder.** The folder you cloned or downloaded to
read these skills is the Project Aegis source library: it is the maintainers' checkout of the
library, not a product repository. The **If you already have a product folder** block below stops
if it recognizes that checkout, and installing the skills there would put them inside the library.
Open your own product repository, or use the **If you are starting a new one** block below to
create a separate `$HOME\my-product` folder.

**If you already have a product folder:** open it and prove it is the repository root (the top
folder of your Git repository). The path `'C:\path\to\your-product'` is the same placeholder as in
[Manual install](#manual-install-engineers-and-maintainers): replace this with the path to your folder, for example
`C:\Users\Alex\Projects\acme-app`.

```powershell
$ErrorActionPreference = 'Stop'
$gitOk = $false
try {
    $gitVersion = (& git --version 2>$null | Out-String).Trim()
    if ($LASTEXITCODE -eq 0 -and $gitVersion.StartsWith('git version ')) { $gitOk = $true }
} catch { $gitOk = $false }
if (-not $gitOk) {
    Write-Host 'STOP: Git is not installed, or not working in this window.'
    Write-Host 'Install Git from https://git-scm.com/downloads, close and reopen this PowerShell 7 window, then run this block again.'
    return
}
if ($env:GIT_DIR -or $env:GIT_WORK_TREE) {
    Write-Host 'STOP: GIT_DIR or GIT_WORK_TREE is set in this window.'
    Write-Host 'These variables make Git use another repository. Remove them, open a new window, then run this block again. Nothing was created.'
    return
}
try {
    Set-Location -LiteralPath 'C:\path\to\your-product' -ErrorAction Stop
    $null = Get-ChildItem -LiteralPath . -Force -ErrorAction Stop | Select-Object -First 1
} catch {
    Write-Host 'STOP: this folder cannot be opened.'
    Write-Host 'It may be a broken link or a path that no longer exists; check the folder path, then run this block again.'
    return
}
$aegisDocs = Test-Path -LiteralPath 'docs\skills-catalog.md'
$aegisValidator = Test-Path -LiteralPath 'scripts\validate-skills.py'
$aegisBaseline = Test-Path -LiteralPath 'artifacts\audits\skill-contract-audit-baseline.json'
$aegisFirstLine = (Get-Content -LiteralPath 'README.md' -TotalCount 1 -ErrorAction SilentlyContinue)
$aegisReadme = $aegisFirstLine -eq '# Project Aegis'
if ($aegisDocs -and $aegisValidator -and $aegisBaseline -and $aegisReadme) {
    Write-Host 'STOP: this is the Project Aegis source-library checkout, not your product folder.'
    Write-Host 'The library is for reading and maintenance; open or create your own product folder instead.'
    return
}
$probeErr = $null
try {
    $probeErr = [System.IO.Path]::GetTempFileName()
    $workTree = (& git rev-parse --is-inside-work-tree 2>$probeErr | Out-String).Trim()
    $probeExit = $LASTEXITCODE
    $probeError = ([System.IO.File]::ReadAllText($probeErr, [System.Text.Encoding]::UTF8)).Trim()
} catch {
    Write-Host 'STOP: this block could not capture Git''s repository check; the result is unknown.'
    if ($_.Exception.Message) { Write-Host ('Detail: {0}' -f $_.Exception.Message) }
    Write-Host 'Do not run git init. Check that Git works in this window, then run this block again.'
    return
} finally {
    if ($probeErr) { Remove-Item -LiteralPath $probeErr -Force -ErrorAction SilentlyContinue }
}
if ($probeExit -ne 0) {
    if ($probeError -match '(?m)^fatal: not a git repository' -and -not (Test-Path -LiteralPath '.git')) {
        Write-Host 'STOP: this folder is not a Git repository.'
        Write-Host ('Git reported: {0}' -f $probeError)
    } else {
        Write-Host 'STOP: Git could not read this folder as a Git repository.'
        Write-Host ('Git reported: {0}' -f $probeError)
        Write-Host 'Do not run git init for this error: fix the Git problem above, then run this block again.'
    }
    return
}
if ($workTree -ne 'true') {
    Write-Host 'STOP: this folder is a Git repository, but it has no working tree (it is a bare repository).'
    Write-Host 'A bare repository has no working-tree folder: clone it into a normal repository instead.'
    return
}
$prefix = "$(git rev-parse --show-prefix)"
if ($LASTEXITCODE -ne 0) { Write-Host 'STOP: git rev-parse failed.'; return }
if ($prefix.Trim()) {
    Write-Host 'STOP: not at the repository root. Run git rev-parse --show-toplevel, go there, or stop.'
    return
}
if (-not (Test-Path -LiteralPath '.git')) {
    Write-Host 'STOP: this folder is the root Git reports, but it has no .git entry.'
    Write-Host 'A real repository root has a .git entry: a folder, or a file in a linked worktree. Check the folder path and any GIT_DIR or GIT_WORK_TREE setting, then run this block again.'
    return
}
Write-Host 'OK: this folder is the repository root.'
```

**If the block stops:** the first check is Git itself, and it runs before the folder check. If it
prints `STOP: Git is not installed, or not working in this window.`, no folder was opened and
nothing changed: install Git from [git-scm.com/downloads](https://git-scm.com/downloads), close
and reopen the PowerShell 7 window, then run the block again. If it prints
`STOP: GIT_DIR or GIT_WORK_TREE is set in this window.`, a Git environment variable is
pointing Git at another repository; the block changed nothing. Remove `GIT_DIR` and
`GIT_WORK_TREE` from the window, or open a new PowerShell 7 window, then run the block again.
If it prints
`STOP: this folder cannot be opened.`, the folder path is wrong or is a broken link: check the
path, then run the block again. If it prints
`STOP: this is the Project Aegis source-library checkout, not your product folder.`, you opened
the library checkout, not a product folder: open your own product repository, or use the **If you
are starting a new one** block below. If it prints
`STOP: this block could not capture Git's repository check; the result is unknown.`, the block
changed nothing and did not run `git init`: check that Git works in this window, then run the
block again. If it prints
`STOP: this folder is a Git repository, but it has no working tree`, the folder is a bare
repository (a Git repository with no working tree) or inside one. A bare repository has no
working-tree folder to open, so clone it into a normal repository. If it prints
`STOP: Git could not read this folder as a Git repository.`, Git found a repository entry but
could not read it; the next line repeats Git's own diagnostic (for example a malformed
`.git\config`). This is not proof that the folder is not a Git repository: the block changed no
files, and you should not run `git init`; fix the Git error, then run the block again. If it
prints `STOP: this folder is not a Git repository.`, Git itself confirmed that no repository was
found here or in a parent folder; the next line repeats Git's diagnostic. No files were changed
and no repository was created. Safe next choices: use a folder that is already a Git repository,
or use the **If you are starting a new one** block below, which starts in a new
`$HOME\my-product` folder. If your files must stay in this folder, make it a Git repository
first: run `git init` in this folder (it creates only `.git\` and changes no product file), then
run this block again. The starter package's
[guided walkthrough](docs/consumer-starter-package.md#the-guided-walkthrough) requires the same
repository; the decision to create it is yours, and this block does not create it for you. If
it prints `STOP: this folder is the root Git reports, but it has no .git entry.`, Git reported
this folder as the repository root but the folder has no `.git` entry, so that report cannot be
trusted; the block changed no files. Check the folder path and any `GIT_DIR` or
`GIT_WORK_TREE` setting, then run the block again.

**If you are starting a new one:** create `$HOME\my-product` (the folder `my-product` inside your
user home folder, for example `C:\Users\Alex\my-product`). If that path already exists at all —
even as an empty folder, a folder holding only hidden files, a link, or a file — the block stops
before creating or changing anything and tells you to choose an unused name, for example
`my-product-2`. An empty folder can still belong to someone, so the block never reuses or
initialises an existing path. Otherwise it creates the folder, enters it, and initialises a
repository only when Git finds no repository there or in a parent folder:

```powershell
$ErrorActionPreference = 'Stop'
# Keep this block identical to the other "If you are starting a new one" block.
function Invoke-GitCommand {
    param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Arguments)
    $result = [pscustomobject]@{
        Failure = $null
        ExitCode = $null
        StdOut = ''
        StdErr = ''
    }
    $outFile = $null
    $errFile = $null
    try {
        try {
            $outFile = [System.IO.Path]::GetTempFileName()
            $errFile = [System.IO.Path]::GetTempFileName()
        } catch {
            $result.Failure = 'Capture'
            $result.StdErr = $_.Exception.Message
            return $result
        }
        try {
            $process = Start-Process -FilePath $gitExe -ArgumentList $Arguments -NoNewWindow -Wait -PassThru -RedirectStandardOutput $outFile -RedirectStandardError $errFile
        } catch {
            $result.Failure = 'Launch'
            $result.StdErr = $_.Exception.Message
            return $result
        }
        $result.ExitCode = $process.ExitCode
        try {
            $result.StdOut = ([System.IO.File]::ReadAllText($outFile, [System.Text.Encoding]::UTF8)).Trim()
            $result.StdErr = ([System.IO.File]::ReadAllText($errFile, [System.Text.Encoding]::UTF8)).Trim()
        } catch {
            $result.Failure = 'Capture'
            $result.StdOut = ''
            $result.StdErr = $_.Exception.Message
            return $result
        }
        return $result
    } finally {
        if ($outFile) { Remove-Item -LiteralPath $outFile -Force -ErrorAction SilentlyContinue }
        if ($errFile) { Remove-Item -LiteralPath $errFile -Force -ErrorAction SilentlyContinue }
    }
}
function Remove-EmptyCreatedFolder {
    param([string]$Folder)
    try {
        Set-Location -LiteralPath (Split-Path -Parent $Folder) -ErrorAction Stop
        $entries = @(Get-ChildItem -LiteralPath $Folder -Force -ErrorAction Stop)
        if ($entries.Count -eq 0) {
            Remove-Item -LiteralPath $Folder -Force -ErrorAction Stop
            Write-Host ('Removed the empty folder this block created: {0}' -f $Folder)
        } else {
            Write-Host ('Left the folder this block created in place because it is not empty; remove it before retrying: {0}' -f $Folder)
        }
    } catch {
        Write-Host ('Could not remove the folder this block created; remove it manually before retrying: {0}' -f $Folder)
    }
}
function Write-CreatedFolderRecovery {
    param([bool]$InitRan, [string]$Folder)
    if ($InitRan) {
        Write-Host ('The block ran git init and left {0} in place. Remove that folder (including any partial .git inside it) before running this block again.' -f $Folder)
    } else {
        Write-Host ('The block created {0} and did not run git init.' -f $Folder)
        Remove-EmptyCreatedFolder $Folder
    }
}
function Get-GitEntryState {
    param([string]$Folder)
    try {
        $null = Get-Item -LiteralPath (Join-Path $Folder '.git') -Force -ErrorAction Stop
        return 'Exists'
    } catch [System.Management.Automation.ItemNotFoundException] {
        return 'NotFound'
    } catch {
        return 'Unknown'
    }
}
$gitExe = 'git'
$gitCommand = Get-Command git -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if ($null -eq $gitCommand) {
    Write-Host 'STOP: Git is not installed, or no Git executable is on PATH in this window.'
    Write-Host 'Install Git from https://git-scm.com/downloads, close and reopen this PowerShell 7 window, then run this block again.'
    return
}
$gitExe = $gitCommand.Source
$gitVersion = Invoke-GitCommand --version
if ($gitVersion.Failure) {
    if ($gitVersion.Failure -eq 'Launch') {
        Write-Host 'STOP: Git could not be started (the launch failed), so the version check did not run.'
    } else {
        Write-Host 'STOP: this block could not capture the version check output; the version is unknown.'
    }
    if ($gitVersion.StdErr) { Write-Host ('Detail: {0}' -f $gitVersion.StdErr) }
    if ($gitVersion.Failure -eq 'Launch') {
        Write-Host 'Install Git from https://git-scm.com/downloads, close and reopen this PowerShell 7 window, then run this block again.'
    } else {
        Write-Host 'Nothing was created. Check that Git works in this window, then run this block again.'
    }
    return
}
if ($gitVersion.ExitCode -ne 0 -or -not $gitVersion.StdOut.StartsWith('git version ')) {
    Write-Host 'STOP: Git is installed but could not run in this window.'
    if ($gitVersion.StdOut) { Write-Host ('Git reported: {0}' -f $gitVersion.StdOut) }
    if ($gitVersion.StdErr) { Write-Host ('Git reported: {0}' -f $gitVersion.StdErr) }
    return
}
if ($env:GIT_DIR -or $env:GIT_WORK_TREE) {
    Write-Host 'STOP: GIT_DIR or GIT_WORK_TREE is set in this window.'
    Write-Host 'These variables make Git use another repository. Remove them, open a new window, then run this block again. Nothing was created.'
    return
}
$product = Join-Path $HOME 'my-product'
if (Test-Path -LiteralPath $product) {
    Write-Host ('STOP: {0} already exists. Nothing was created or changed.' -f $product)
    $example = Join-Path $HOME 'my-product-2'
    Write-Host ('The name is my-product inside your home folder; change the last part of the path to an unused name, for example {0}.' -f $example)
    return
}
$created = $false
try {
    New-Item -ItemType Directory -Path $product -ErrorAction Stop | Out-Null
    $created = $true
    Set-Location -LiteralPath $product -ErrorAction Stop
} catch {
    Write-Host ('STOP: {0} could not be created or opened. Check your home folder, then run this block again.' -f $product)
    if ($created) { Remove-EmptyCreatedFolder $product }
    return
}
$initRan = $false
$probe = Invoke-GitCommand rev-parse --is-inside-work-tree
if ($probe.Failure) {
    if ($probe.Failure -eq 'Launch') {
        Write-Host 'STOP: Git could not be started for the repository check (the launch failed).'
    } else {
        Write-Host 'STOP: this block could not capture the repository check output; the result is unknown.'
    }
    if ($probe.StdErr) { Write-Host ('Detail: {0}' -f $probe.StdErr) }
    Write-Host 'Do not run git init. Check that Git works in this window, then run this block again.'
    Write-CreatedFolderRecovery $false $product
    return
}
if ($probe.ExitCode -ne 0) {
    $hereState = Get-GitEntryState (Get-Location).Path
    $parent = (Get-Item -LiteralPath (Get-Location).Path).Parent
    $parentEntry = $null
    $parentUnknown = $null
    while ($null -ne $parent) {
        $state = Get-GitEntryState $parent.FullName
        if ($state -eq 'Exists') { $parentEntry = $parent.FullName; break }
        if ($state -eq 'Unknown') { $parentUnknown = $parent.FullName; break }
        $parent = $parent.Parent
    }
    if ($hereState -eq 'Unknown') {
        Write-Host 'STOP: could not determine whether a .git entry exists in this folder.'
        Write-Host ('Git reported: {0}' -f $probe.StdErr)
        Write-CreatedFolderRecovery $false $product
        return
    }
    if ($hereState -eq 'Exists') {
        Write-Host 'STOP: Git could not read this folder as a Git repository.'
        Write-Host ('Git reported: {0}' -f $probe.StdErr)
        Write-Host ('A .git entry already exists here; the block created {0} and did not run git init.' -f $product)
        Write-Host ('Remove or repair {0} and its .git entry before running this block again.' -f $product)
        Remove-EmptyCreatedFolder $product
        return
    }
    if ($null -ne $parentUnknown) {
        Write-Host ('STOP: could not determine whether a parent folder has a .git entry: {0}' -f $parentUnknown)
        Write-Host ('Git reported: {0}' -f $probe.StdErr)
        Write-CreatedFolderRecovery $false $product
        return
    }
    if ($null -ne $parentEntry) {
        Write-Host ('STOP: a parent folder contains a physical .git entry: {0}' -f $parentEntry)
        Write-Host ('Git reported: {0}' -f $probe.StdErr)
        Write-CreatedFolderRecovery $false $product
        return
    }
    $initRan = $true
    $init = Invoke-GitCommand init
    if ($init.Failure) {
        if ($init.Failure -eq 'Launch') {
            Write-Host 'STOP: the block tried to run git init, but Git could not be started (the launch failed).'
        } else {
            Write-Host 'STOP: the block tried to run git init, but could not capture its output; the init result is unknown.'
        }
        if ($init.StdErr) { Write-Host ('Detail: {0}' -f $init.StdErr) }
        Write-CreatedFolderRecovery $true $product
        return
    }
    if ($init.ExitCode -ne 0) {
        Write-Host 'STOP: git init did not create a repository.'
        if ($init.StdOut) { Write-Host ('Git reported: {0}' -f $init.StdOut) }
        if ($init.StdErr) { Write-Host ('Git reported: {0}' -f $init.StdErr) }
        Write-CreatedFolderRecovery $true $product
        return
    }
    if ($init.StdOut) { Write-Host $init.StdOut }
    if ($init.StdErr) { Write-Host $init.StdErr }
    $probe = Invoke-GitCommand rev-parse --is-inside-work-tree
    if ($probe.Failure) {
        if ($probe.Failure -eq 'Launch') {
            Write-Host 'STOP: the block ran git init, but Git could not be started for the repository check (the launch failed).'
        } else {
            Write-Host 'STOP: the block ran git init, but could not capture the repository-check output; the result is unknown.'
        }
        if ($probe.StdErr) { Write-Host ('Detail: {0}' -f $probe.StdErr) }
        Write-CreatedFolderRecovery $true $product
        return
    }
    if ($probe.ExitCode -ne 0) {
        Write-Host 'STOP: git init did not create a repository.'
        if ($probe.StdOut) { Write-Host ('Git reported: {0}' -f $probe.StdOut) }
        if ($probe.StdErr) { Write-Host ('Git reported: {0}' -f $probe.StdErr) }
        Write-CreatedFolderRecovery $true $product
        return
    }
}
if ($probe.StdOut -ceq 'false') {
    Write-Host 'STOP: this folder has no working tree (for example, it is a bare repository).'
    Write-Host 'A bare repository has no working-tree folder: clone it into a normal repository instead.'
    Write-CreatedFolderRecovery $initRan $product
    return
}
if ($probe.StdOut -cne 'true') {
    Write-Host 'STOP: unexpected output from git rev-parse --is-inside-work-tree.'
    Write-Host ('Git reported: {0}' -f $probe.StdOut)
    if ($probe.StdErr) { Write-Host ('Git diagnostic: {0}' -f $probe.StdErr) }
    Write-CreatedFolderRecovery $initRan $product
    return
}
$prefix = Invoke-GitCommand rev-parse --show-prefix
if ($prefix.Failure) {
    if ($prefix.Failure -eq 'Launch') {
        Write-Host 'STOP: Git could not be started for the repository-root check (the launch failed).'
    } else {
        Write-Host 'STOP: this block could not capture the repository-root check output; the result is unknown.'
    }
    if ($prefix.StdErr) { Write-Host ('Detail: {0}' -f $prefix.StdErr) }
    Write-CreatedFolderRecovery $initRan $product
    return
}
if ($prefix.ExitCode -ne 0) {
    Write-Host 'STOP: git rev-parse --show-prefix failed.'
    if ($prefix.StdErr) { Write-Host ('Git reported: {0}' -f $prefix.StdErr) }
    Write-CreatedFolderRecovery $initRan $product
    return
}
if ($prefix.StdOut) {
    Write-Host 'STOP: not at the repository root. Run git rev-parse --show-toplevel, go there, or stop.'
    Write-CreatedFolderRecovery $initRan $product
    return
}
Write-Host 'OK: this folder is the repository root.'
```

The check prints `OK: this folder is the repository root.` at the root; it stops if the folder
cannot be opened, has no working tree (for example a bare repository), the prefix is non-empty,
or a Git command that must succeed fails. If `$HOME` is itself inside a Git repository, the new
folder is not the repository root, and the block stops instead of creating a nested repository.
The parent check is a conservative physical `.git` scan and does not honor Git discovery controls
such as `GIT_CEILING_DIRECTORIES`. The block reads Git's standard output and standard error
separately and decides from the exit code, the literal `true`/`false` value, and whether a
physical `.git` entry exists; it does not interpret or depend on Git's diagnostic text, so a
translated Git takes the same path. Each Git command reports one of three outcomes: a start
(launch) failure, a failure to capture the output, or Git's own exit code and
streams. A launch or capture failure on the first repository check is indeterminate: the block
stops before it considers `git init`, so it makes no init attempt and creates no `.git`. A capture
failure after a `git init` attempt keeps the ran-`git init` advice, leaves the folder and any
content in place, and does not call the pre-init cleanup. It runs `git init` only when the
worktree probe fails, no `.git` entry exists in the folder or any parent folder, and
`GIT_DIR`/`GIT_WORK_TREE` are not set.
On a stop before `git init`, it removes the empty folder it just created and says so; if the
folder is not empty or cannot be removed, it leaves it and says why. If a check after `git init`
fails, it leaves the folder and any `.git` in place and tells you to remove them before retrying.
If it prints `STOP: Git could not read this folder as a Git repository.`, a `.git` entry exists
here but Git could not read it; the next line repeats Git's own diagnostic, and the block did not
run `git init`. The folder is not empty, so it is left in place; remove or repair it before
retrying. If a `STOP` line says Git could not be started (the launch failed) or that the block
could not capture the output, that command's result is unknown. Before `git init`, the
block stops without running init and follows the pre-init cleanup above; after an init attempt,
it keeps the ran-`git init` advice and leaves the folder and any content in place. If it prints
`STOP: git init did not create a repository.`, the block already ran
`git init`; it leaves the folder and any partial `.git` in place and tells you to remove them
before retrying. Safe stop: no product or package files have changed (`git init` creates only
`.git\`). Every local option below opens this folder; none of them opens a copy of the Aegis
library.

**Step 2 — install the skills into your product folder.** Follow the
[starter package's install procedure](docs/consumer-starter-package.md#7-the-install-procedure)
— section 7, steps P0 to P9 in that order (P0 is the first install step; these are step labels,
not priority levels) — or, if you are new to Git, terminals and Aegis, start at the
[guided walkthrough](docs/consumer-starter-package.md#the-guided-walkthrough) with the
[one-page Route B card](docs/consumer-route-b-card.md) beside you (the card restates section 7;
section 7 remains the procedure). Before you start a project, choose one installation route:

- **Starter package (first product slice).** [docs/consumer-starter-package.md](docs/consumer-starter-package.md) defines the fixed 57-file set (45 skill-directory files for 21 skills, 2 startup files, the nine path guides and the manifest), its dependency ledger, the one PowerShell 7 on Windows install procedure with a runnable harness, its fail-closed checks, the owner record it requires, the explicit `human-only`/`agent-commit` install mode, and the commit identity the startup gate checks and requires. The install writes the full 57-file set (21 skill directories / 45 skill-directory files, the two startup files, the nine path guides and the manifest) plus the optional install record at the `-RecordPath` you pass; your repository's other files are outside its scope, and the **helper clone of this library** must be an LF checkout (the procedure checks it).
- **Selected skills (any product slice).** Copy only the skills a slice needs with the allow-list block in [Using the skills in your own project](#using-the-skills-in-your-own-project); this is also how you extend the starter package.
- **Maintenance route (not a product installation route).** Use the library clone described in [Maintainer reading routes](#maintainer-reading-routes).

**Updating to a newer pin.** Create a **fresh helper clone at the new pin** and follow the documented reinstall or migration route; **in-place updates are not supported in this revision** (the upgrade step is not shipped). A fresh run against an existing install refuses at exit 22 or 31; do not edit installed files by hand.

*Host facts below checked 2026-09-26 against the official
[platforms](https://code.claude.com/docs/en/platforms),
[quickstart](https://code.claude.com/docs/en/quickstart),
[VS Code](https://code.claude.com/docs/en/vs-code),
[JetBrains](https://code.claude.com/docs/en/jetbrains),
[Desktop](https://code.claude.com/docs/en/desktop),
[web](https://code.claude.com/docs/en/claude-code-on-the-web) and
[Cursor skills](https://cursor.com/docs/context/skills) pages; product plans, user interfaces and
third-party behavior change — the linked official pages win.*

**One engine, many surfaces.** Claude Code is one engine available on several surfaces —
the terminal, VS Code (and forks like Cursor), JetBrains integrated development environments (IDEs), a Desktop app, the web,
and the Claude mobile app. The skills in `.claude/skills/` load the same way on every
local surface, so pick whichever matches how you work. The current full list is at
[https://code.claude.com/docs/en/platforms](https://code.claude.com/docs/en/platforms).

**Option 1 — Claude Code CLI (terminal, any operating system, works alongside any editor).**

1. Install Claude Code — follow the install steps on the official docs at
   [https://code.claude.com/docs](https://code.claude.com/docs). It requires a Claude
   subscription (Pro/Max/Team/Enterprise), a Claude Console account, or access through a
   supported cloud provider. (Install commands change
   over time; the official page is always current, so we link instead of copying them here.)
2. From your product folder, run:

   ```powershell
   claude
   ```

3. That's the whole setup. Claude Code auto-discovers everything under `.claude/` — every
   skill and subagent is discovered automatically. There is no registration step.
4. **How you invoke a skill** — describe a task that matches its trigger, or name it. A
   manual-only skill (`disable-model-invocation: true`) is the exception: Claude Code loads it
   only when you type `/skill-name` (for example `/aegis-setup`) and blocks Claude from loading
   it on its own (checked 2026-09-27 against
   [Claude Code skills](https://code.claude.com/docs/en/skills)). This repo's startup
   instructions also allow a manual-only skill only when you name it, so typing `/skill-name`
   is the reliable way. Two literal prompts to type at the Claude Code prompt:
   - "I want to build a new feature but the requirements are vague — use the
     requirements-gathering-facilitator skill to run discovery with me."
   - "Review this diff for tenant-isolation problems." (no skill named — the matching skill
     is selected from the task itself)
5. Leaving and coming back: `claude --continue` resumes your most recent session in this repo.

**Option 2 — VS Code — and Cursor, Windsurf, VSCodium (any VS Code fork).**

1. Install the official **Claude Code** extension by Anthropic: open the Extensions view
   (`Ctrl+Shift+X` / `Cmd+Shift+X`), search "Claude Code", and install the one from verified
   publisher Anthropic.
2. **File → Open Folder** → your product folder. Claude Code works on the
   workspace root, so the skills under `.claude/` are picked up from there.
3. Open the panel via the Spark icon in the editor toolbar (or Command Palette →
   "Claude Code"). First launch signs you in via your browser.
4. Type the same trigger-style prompts as in Option 1 — the extension and the CLI are the
   same Claude Code. Prefer a terminal? Open the integrated terminal
   (`` Ctrl+` `` / `` Cmd+` ``) and run `claude` there instead.
5. **Using a fork like Cursor?** The steps above are the same — Anthropic's docs link a
   Cursor install, and other forks install the same extension from their Extensions view or
   the [Open VSX registry](https://open-vsx.org/extension/Anthropic/claude-code). If a fork
   can't install it, run `claude` in its integrated terminal instead. One distinction,
   stated plainly: Aegis is built for **Claude Code**, not for the fork's own AI. Cursor's
   own agent also discovers `.claude/skills/` for compatibility and applies skills it judges
   relevant, but Aegis's subagents and CI validator are Claude Code features, and this repo
   has not verified skill selection in Cursor's agent.

**Option 3 — JetBrains IDEs (IntelliJ, PyCharm, WebStorm, Rider…).**

1. Install the Claude Code CLI **first** — the JetBrains plugin does not bundle it; it
   connects to the CLI you install. Follow the install steps at
   [https://code.claude.com/docs](https://code.claude.com/docs) (same as Option 1, step 1).
2. In the IDE: **Settings → Plugins → Marketplace**, search "Claude Code" (by Anthropic),
   click **Install**, then restart the IDE.
3. **Open** your product folder as the project. The plugin connects to the
   CLI, shows Claude's changes in the IDE's own diff viewer, and shares your current
   selection — prompt the same way as in Option 1.

Any other editor (Neovim, Emacs, Sublime, classic Visual Studio…): no plugin needed — open
a terminal in your product folder and type `claude`.

**Option 4 — Claude Code Desktop app (no terminal at all).** The same engine in a graphical
app — visual diff review, parallel sessions, and not a command line in sight. Install it
from [https://claude.com/download](https://claude.com/download) (current platforms listed at
[https://code.claude.com/docs/en/desktop](https://code.claude.com/docs/en/desktop)), open your
product folder, and type the same prompts as in Option 1. For people who never want
to see a terminal.

**Option 5 — Claude Code on the Web (zero install).**
[claude.ai/code](https://claude.ai/code) runs Claude Code in the cloud (Anthropic-managed by
default) against a GitHub repository — point it at your own product repository (or any
repository you've copied skills into) and prompt the same way, with nothing installed. Commit and push
the files first, because a local Step 2 install is not visible to the web session. It works from a
browser and the Claude mobile app (iOS and Android). One honest caveat: it works on the
cloud copy of the repository, not on the files on your machine.

**Option 6 — Claude.ai / the Claude apps (no Claude Code).** The Claude apps don't read your
repo's `.claude/` folder, but they can use Aegis skills you upload. Zip one skill folder (for
example `.claude/skills/threat-modeler/`, with `SKILL.md` inside) and upload it under
**Customize > Skills** (**+**, then **Create skill**, then **Upload a skill**). Code execution
must be on: on Free, Pro and Max, turn on **Code execution and file creation** under
**Settings > Capabilities**; on Team and Enterprise, an owner turns on **Cloud code execution
and file creation** and **Skills** under **Organization settings > Plugins & skills** (the
**Policy** tab). With that on, Claude uses uploaded skills automatically when they're
relevant, so you don't have to invoke them. You still don't get Claude Code's read-only
subagents, the repo-wide startup routing in `CLAUDE.md`/`AGENTS.md`, or the CI validator. The
Claude apps help page doesn't document the `disable-model-invocation` field, so only the
description sentinel is known to apply; don't upload manual-only (`MANUAL-ONLY`) skills unless
you accept that Claude may use them automatically. As a lighter fallback, paste a `SKILL.md`
into project instructions or the
conversation (checked 2026-09-26 against
[Using Skills in Claude](https://support.claude.com/en/articles/12512180-using-skills-in-claude)).

#### Using the skills in your own project

Copy the `.claude/skills/<name>/` folders you want
into your own repo's `.claude/skills/` — Claude Code discovers them there exactly the same
way. If your repo has no `.claude/skills/` folder yet, create it first (it's just a folder). To also reproduce this repo's startup routing, copy the repo-root `CLAUDE.md` and `AGENTS.md` into your repo root — `CLAUDE.md` is Claude Code's startup file and imports `AGENTS.md`.

**Intended consumer route (install, verify, then run).** The documented route this page describes, in order (a documentation path, not a supported-profile or readiness claim):

1. Select the skills you need and their actual runtime files: `SKILL.md` plus the runtime folders it has (`references/`, `assets/`, `scripts/`).
2. Assemble the copy with the allow-list copy rules below; use the staging route outside the product repository when you want the stronger guarantee that unverified files never enter the product repo, at the cost of an extra assembly step.
3. Run the post-write verifier described in this section; it exits nonzero on eval material and verifies the assembled destination after the write.
4. Open your own product repository and work there under its startup routing.

**Installation status - v1** (2026-10-27; evidence bound to candidate `534d6bbf92e5371215c5fc7d620de979e73cbaf5`, installed from base `ffb040c7a363648856475280646bbd142dfabe4e`; v1 evidence record: [local-starter-v1](docs/evidence/consumer-readiness/local-starter-v1.md)). The v2 native run (2026-10-28) is recorded in [local-starter-v2](docs/evidence/consumer-readiness/local-starter-v2.md).
**One documented Windows environment is validated, not a set of them.** Windows 11 10.0.26200 (UBR 9711); PowerShell 7.6.6 for the scripted procedure, and Windows PowerShell 5.1.26100.9711 measured only for its scripted-load refusal (effective policy Restricted); Git 2.55.0.windows.5; `sh` from `C:\Program Files\Git\bin\sh.exe`; host agent DeepSeek Harness (`deepseek-flash`). Claude Code 2.1.311 was present on that host but was not the agent used.

**The v1 starter file set was closed for J1 (39 files verified), and J1 acceptance is incomplete: 26 PASS, 0 FAIL, 9 UNRUN.** The UNRUNs are the AC-17 owner-coverage table, independent plan audit, independent code review, delivery GO, cross-session continuation and authority reuse, screenshot capture, and E3 confirmation; each has its exact remaining action in the evidence record. Independent audit/review and cross-host testing remain, and a closed file set is not evidence of consumer readiness. All 39 v1 packaged files check out LF (`git ls-files --eol` reports `w/lf` for every one; re-checked 2026-10-27), as the source `.gitattributes` requires, and the published 39-file aggregate was reproduced. The **v2 definition** (2026-10-28) adds the two `scoped-approval-register` files that the state schema composes: **41 files / 18 skills**, aggregate `fcff1124…b699` over 5,420 serialized bytes. The **Layer 2 revision** (2026-11-13) adds `.claude/skills/model-routing-policy/SKILL.md`: **42 files / 19 skills**, aggregate `d6b24395…c958` over 5,539 serialized bytes. The **53-file / 20-skill** definition (2026-11-18) was superseded by the **54-file / 20-skill** re-pin (2026-12-09, adding `project-orchestrator/references/answer-shape.md`), and that by the **current definition** (2026-12-09): the **57-file package — 21 skills (45 skill-directory files), 2 startup files, 9 path guides and `tools/skills-manifest.json`**, which adds the owner-approved `aegis-feedback-tracker` three rows at the unchanged pin. This is as stated above and on the package page; neither 41/18 nor 42/19 is the current set. "Rows" in the aggregate tables and "files" in the package count are the same unit; "skills" counts skill directories. The 57-file counts are recomputed from the pinned commit's bytes. Separately, on 2026-10-28 the published harness installed the 41-file v2 set on the measured Windows host with **exit 0**, 18/18 manifest pins, 23/23 source pins and the published aggregate; disposable fixtures refused changed bytes, eval material, a conflicting `AGENTS.md` and a missing source reference, and a fresh isolated context distinguished valid lifecycle scope from a late-recorded revocation, a malformed target and duplicate IDs. The [v2 evidence record](docs/evidence/consumer-readiness/local-starter-v2.md) carries the commands, outputs and retained UNRUN items; it is one host's install evidence, not consumer readiness or a J1 acceptance result.

**The startup gate is required behaviour, not automatic enforcement.** Installing it ships the contract and its check, not a hook or a security boundary; the commit identity is checked and required by the procedure, never enforced by the files themselves.

**Solo-owner commit identity — decided (2026-10-28):** a solo owner may commit under their own identity; only agent-authored commits must use the documented repository-local agent identity. The install mode makes that route explicit: `human-only` installs without an agent commit or any Git identity change, while `agent-commit` keeps the startup gate's fail-closed check for agent commits. The check is unchanged, and the package still makes no consumer-readiness claim (package sections P2 and 8.3; owner decision via [OWNER BRIEF] #910 comment 6463527894).

The package's definition, its 57-file selection and the one install procedure are in [docs/consumer-starter-package.md](docs/consumer-starter-package.md). The [v2 evidence record](docs/evidence/consumer-readiness/local-starter-v2.md) is the historical 41-file measurement (host, installed-file hashes, each check's result and every UNRUN), not evidence for the 57-file selection; the [v1 record](docs/evidence/consumer-readiness/local-starter-v1.md) remains the historical 39-file record. The explicit install-mode branch and its native before/after evidence are in [human-commit-install-v1](docs/evidence/consumer-readiness/human-commit-install-v1.md).

Not claimed here: consumer readiness, production readiness, multi-tenant or SaaS readiness, a second host, a hosted deployment, live-model evaluation, or CI-green equality. The setup/control-plane warnings elsewhere on this page still apply.

**Platform status.** The published harness is specific to **PowerShell 7 on Windows** in this revision. **Linux: owner-reported MET on one Linux container** (owner exception 18, 2026-12-06; one install run; the raw record and log are not in this repository, so it is UNVERIFIED here; the exact harness and commands were not recorded; one run is not a portability, platform-support or second-host claim). **macOS: UNKNOWN** (not run).

**Do not copy each skill's `evals/` folder.** Every shipped skill carries `evals/evals.json`
and (usually) `evals/trigger-evals.json`. Those are the skill's **answer keys**: each case
records its `id`, the exact `prompt`, and the `assertions` a good response must satisfy.
This repository's own design classifies that corpus as trusted control-plane data that must
*never* be readable from an agent workspace
([`docs/design/behavioral-eval-runner-v1.md`](docs/design/behavioral-eval-runner-v1.md) §5a).
They are maintainer material for evaluating the library — they do nothing for you in your
own project, and leaving them in place means any agent working in your repo can read the
criteria it would be judged against.

**What this rule is, and what it is not.** §5a binds an **evaluation that uses that corpus** — the
agent under test must not be able to read the answer keys it is judged against. It is not a claim
that ordinary users may never hold public examples, and it is not a duty imposed on every consumer
repository. The narrow, demonstrated point here is that copying a skill folder as it stands carries
that skill's own answer keys into your workspace, where an agent working there can read them — so
exclude them.

**The rule covers every route that copies a skill folder, not only the commands further down.** Two
other routes documented on this page can carry the same `evals/` files. Zipping a whole skill folder for
upload to the Claude apps (**Option 6**, above) puts them inside the uploaded zip; and native mode's copy step
below assembles the `.agents/skills` destination from the same allow-list, so it excludes them when
you follow it; only a hand-made recursive copy of the entire `.claude/skills` tree still puts them in
the agent-visible project tree. Build an upload zip from an allow-list copy rather than from the
skill folder as it stands, and use the allow-list native-mode step below rather than a raw tree copy.
Leaving either route as an unexcluded exception is a deliberate choice this page does not recommend.

**Assemble the copy from an allow-list — never copy the folder and then delete from it.** Copy the
skill's `SKILL.md` and its runtime folders (`references/`, `assets/`, `scripts/` — whichever it
has), and copy nothing else. Nothing is deleted at any point, and no recursive copy of the whole
skill folder is taken, so the skill's own top-level `evals/` folder is never copied.

**What these commands guarantee, stated exactly — the verifier runs after the write.** The check
below detects eval material *after* the allow-list has been assembled and **fails closed**
(`exit 30`). It does **not** roll back. So if the **source** is contaminated somewhere the allow-list
still reaches — a stray `references/evals/evals.json`, say — that file **is copied first and then
reported**: the destination is left in place, and **you must remove it yourself before retrying**.
The commands therefore do **not** provide a "never enters your repo, not even transiently"
guarantee for that case. What they do guarantee by construction is narrower and true: the skill's
own top-level `evals/` folder is never in the allow-list, so the ordinary case never copies a key.

**The stronger route — stage outside the consumer repository.** Assemble the candidate in a scratch
directory that is *not* the consumer repo, run the same allow-list copy and the same verification
there, and move the verified result into place only once it passes. Nothing unverified then exists
inside the consumer repository at any moment, including after a failed check. That is the
staging-design route; prefer it whenever the stronger guarantee is worth the extra step.

**The demonstrated journey copies one selected skill — a *standalone* one.** Swap `tdd-engineer`
for the skill you want, as the copy steps in this section do. **The allow-list copies that skill's
`SKILL.md`, plus the runtime folders it has** (`references/`, `assets/`, `scripts/` — runtime
folders, not extras). **Even the demonstrated skill is not entirely self-contained:** its own text
requires the repo-root policy `docs/skill-generation-standard.md` for the Task-Authorized Local
Implementation (TALI) route (`SKILL.md:54-57`), and a one-folder copy does not carry that file.
Treat a citation like that as the library-meta note in this section treats its inputs: copy the
named dependency, or accept it as a source-repo-bound reference the copy does not resolve.

**`evals/` is excluded for ordinary product-skill execution — not universally.** For a normal
skill, `evals/` is the library's answer key rather than something the skill reads in order to run,
and the evals-exclusion rule in this section keeps it out. But a **library-meta** skill can name
`evals/` as an *input*: `skill-quality-reviewer` reads the reviewed skill's `evals/evals.json` and
`evals/trigger-evals.json` (`SKILL.md:46-48`, and Check 4 at `:90-95`), and the validator it runs
first errors when `evals/evals.json` is absent (`scripts/validate-skills.py:976-978`). **A
one-folder copy cannot both strip `evals/` and run that reviewer:** keep the eval files the skill
names, or use a source checkout — or an equivalent maintainer corpus — instead of a one-folder
copy.

This is a plain file copy: no installer, no hooks, no pre-approved tools, nothing that runs by
itself.

**Not every skill is standalone — check before you swap.** Some skills are **library-meta**: their
required inputs are the repository's own files, not only their own folder. `skill-quality-reviewer`
is the clear case — it runs `scripts/validate-skills.py` and sweeps the shipped-skill corpus, and
its own `SKILL.md` names `docs/skill-generation-standard.md` and `docs/skills-catalog.md` as inputs.
A copy of its directory alone cannot run that validator or that sweep. **If the skill you want names
repo-root inputs (`docs/`, `scripts/`) the same way, the allow-list copy is not a complete
installation:** copy every repo-root dependency it names, plus whatever corpus it reads, or accept
that it is not intended for standalone consumer use. Its `SKILL.md` lists what it reads — check
there before copying.

**A mention is not a dependency.** Skills name other skills in their routing text. Where that is a
prose hand-off, it is not a required file: the named skill is not something the naming skill reads
in order to run. **One exception is worth naming, and it does not weaken the rule:**
`project-orchestrator`'s own documented inputs cite artifacts it is told to read — the library
skill inventory, and the gate/authority map it is told to read to *cite* — and those are
dependencies of *its* journey, which this section does not promise to carry. What does not follow
is that a skill named in routing text is a file you must copy. The biggest case is the beginner
front door — `project-orchestrator` names other skills across
its stage map, and it CITES and DELEGATES to them by name. It does not own that map, and its own
text says so: the canonical stage list, per-stage gate, authority model and
change-classification matrix are owned by
[`ai-sdlc-operating-model`](.claude/skills/ai-sdlc-operating-model/SKILL.md) — whose
[`references/stage-gate-map.md`](.claude/skills/ai-sdlc-operating-model/references/stage-gate-map.md)
holds the stage table — and by
[`change-classification-gate`](.claude/skills/change-classification-gate/SKILL.md). The
orchestrator's own words: *"this skill CITES and DELEGATES to them by name — copying any
inline is failure."*

**Its stage groups are conditional on your project, not a fixed list.** The orchestrator's own rule
([`.claude/skills/project-orchestrator/SKILL.md`](.claude/skills/project-orchestrator/SKILL.md),
lines 293-298), quoted in full with no elision:

> *"**Invoke by evidence, not by default.** The stage-4 security skills, the SaaS
> architecture-depth family, the AI/agentic-security packs, and the analytics skills are
> CONDITIONAL — invoke a skill only when the project's actual features call for it (a file-upload
> feature earns `file-upload-storage-architect`; an large language model (LLM) feature earns
> `prompt-injection-defender`; a purely internal single-tenant tool earns none of the tenancy
> skills)."*

So there is no fixed number of skills you must copy to use this library. A count of the skills
`project-orchestrator` *mentions* is a count of
**mentions, not of required dependencies**: the groups above are conditional on the features your
project actually has, and the list changes as the library grows. The orchestrator assumes the
owning skill for a stage is present rather than checking for it — its inventory input says the
owning skill for each stage "already exists; route to it, do not invent a new procedure" — which is
why the skills it names are worth having when a stage applies, and not a bundle you must copy
up front. The shipped-skill inventory is owned by
[`docs/skills-catalog.md`](docs/skills-catalog.md) along with this README's own roster.

**Both copy blocks below need a separate source checkout.** They read the skill from a clone of this library in a helper folder outside your product (for example `C:\aegis-install\Project-Aegis`), because a relative `.claude\skills` source does not exist in a fresh product folder. The destination is always your product folder's `.claude/skills/`.

On Windows (PowerShell) — **the copy block below was validated on Windows PowerShell 5.1.26100.9444 and PowerShell 7.6.6 in an earlier run**. It was not validated under the Stage E host's Windows PowerShell **5.1.26100.9711**, where only scripted-load behaviour was measured (a `.ps1` run through `powershell.exe -File` fails at load under the effective Restricted policy), not this copy block:

```powershell
$ErrorActionPreference = 'Stop'
$src  = 'C:\aegis-install\Project-Aegis\.claude\skills\tdd-engineer'  # swap for the skill you want
$root = "C:\path\to\your-product\.claude\skills"
$dst  = Join-Path $root (Split-Path -Leaf $src)

# Reject an existing destination: this never merges, overwrites or deletes.
if (Test-Path -LiteralPath $dst) {
  [Console]::Error.WriteLine("A20-E-DEST-EXISTS: refusing to install over an existing path: $dst"); exit 20
}

# Allow-list: SKILL.md plus the runtime classes. evals/ is never in the list.
$srcFull = (Get-Item -LiteralPath $src -Force).FullName
$files = @(Join-Path $srcFull 'SKILL.md')
foreach ($class in 'references','assets','scripts') {
  $d = Join-Path $srcFull $class
  if (Test-Path -LiteralPath $d) { $files += (Get-ChildItem -LiteralPath $d -Recurse -File).FullName }
}
New-Item -ItemType Directory -Path $dst | Out-Null
foreach ($f in $files) {
  $out = Join-Path $dst $f.Substring($srcFull.Length + 1)
  New-Item -ItemType Directory -Force -Path (Split-Path -Parent $out) | Out-Null
  Copy-Item -LiteralPath $f -Destination $out
}

# Verify: every allowed file is present, and no eval material is.
$found = @(Get-ChildItem -LiteralPath $dst -Recurse -File).Count
if ($found -ne $files.Count) {
  [Console]::Error.WriteLine("A20-E-VERIFY: expected $($files.Count) files, found $found"); exit 30
}
$bad = @(Get-ChildItem -LiteralPath $dst -Recurse -Force |
         Where-Object { $_.Name -in 'evals','evals.json','trigger-evals.json' })
if ($bad.Count) {
  [Console]::Error.WriteLine("A20-E-VERIFY: eval material present: $($bad[0].FullName)"); exit 30
}
[Console]::Error.WriteLine("OK: $dst assembled by allow-list; $found file(s); no eval material")
```

macOS/Linux — **NOT validated on macOS or Linux.** The block below was exercised only under Git's
`sh` on Windows; treat it as unverified on macOS/Linux and check the result yourself. The
manifest step in particular has not been run on either platform:

```sh
set -eu
src='/path/to/aegis-install/Project-Aegis/.claude/skills/tdd-engineer'  # swap for the skill you want
root="/home/you/your-product/.claude/skills"
dst="$root/$(basename "$src")"
[ -e "$dst" ] && { echo "refusing to install over an existing path: $dst" >&2; exit 20; }

# Build the allow-list into a manifest FIRST, and check that this step succeeded.
# A pipeline reports only its last command's status, so an unreadable source
# subtree could yield a partial list and still look successful -- the manifest
# cannot. `pipefail` is not POSIX `sh`, so the status is checked directly instead.
manifest=$(mktemp) || { echo "verify failed: cannot create a manifest" >&2; exit 30; }
trap 'rm -f "$manifest"' EXIT
( cd "$src" && find . -type f \( -name SKILL.md -o -path './references/*' \
  -o -path './assets/*' -o -path './scripts/*' \) -print ) > "$manifest" \
  || { echo "verify failed: incomplete allow-list (unreadable source subtree?)" >&2; exit 30; }
count=$(wc -l < "$manifest")

while IFS= read -r rel; do
  mkdir -p "$dst/$(dirname "$rel")"
  cp -p "$src/$rel" "$dst/$rel"
done < "$manifest"

# Verify from the SAME manifest: every allowed file present, then no eval material.
missing=0
while IFS= read -r rel; do [ -f "$dst/$rel" ] || missing=$((missing + 1)); done < "$manifest"
[ "$missing" -eq 0 ] || { echo "verify failed: $missing allowed file(s) missing" >&2; exit 30; }
bad=$( cd "$dst" && find . \( -name evals -o -name evals.json -o -name trigger-evals.json \) -print -quit )
[ -z "$bad" ] || { echo "verify failed: eval material present: $bad" >&2; exit 30; }
echo "OK: $dst assembled by allow-list; $count file(s); no eval material"
```

**Prove the check can fail before you trust it.** The verify step is the only thing standing
between you and a silently incomplete copy. Run it once against a deliberately contaminated tree —
put an `evals/` folder inside the copy and confirm the check reports it. A check you have never
seen fail is not evidence. (Measured behaviour: clean copy → `exit 0` and 4 files for
`aegis-setup`; contaminated copy → the detector reports `evals`; a populated destination →
`exit 20`.)

**Why not `Copy-Item -Exclude`.** `-Exclude` filters only the paths resolved from `-Path`, and it
is effective **only when `-Path` contains a wildcard**; it is **not** a filter over items discovered
while recursing. It is therefore the wrong tool for excluding a nested `evals/` folder — which is
why the copy above is built from an explicit allow-list instead. The published comment
*"`-Exclude` does NOT work with `-Recurse`"* is broader than Microsoft's documented behaviour and
should not be repeated.

**How it fails.** Any failure ends the run non-zero with a message and **leaves nothing deleted**:
an existing destination (`exit 20`), a failed copy, or a failed verify (`exit 30`). `set -eu`
(`sh`) and `$ErrorActionPreference = 'Stop'` (PowerShell) make the shell stop at the first error
rather than continuing past it.

Copied skills add nothing that runs automatically: no hooks, no `allowed-tools` pre-approvals, no `!` shell injection and no plugin or Model Context Protocol (MCP) server files. The source repository's validator enforces this on every shipped skill, so invoking a copied skill never runs code by itself. One skill also carries scripts: the manual-only `aegis-setup` includes PowerShell scripts, which the assistant can run only through its ordinary command tool, under your normal permission checks.

**Copying the startup files does not make your repo the Project Aegis source.**
Copying `.claude/skills`, `CLAUDE.md`, and `AGENTS.md` into your own repo is the supported consumer installation, and those copied files stay *tools inside your product repository*.
They do NOT convert it into the Project Aegis source repository — the copied root instructions are role-aware and say so.
After copying, open your OWN product repository and work there: for a new project, Claude (via `project-orchestrator`) creates `docs/project-state.md` in that current product repo and starts at Stage 0.
You do NOT need to create a second project folder just because the Aegis files are present.
The Project Aegis source repository is identified by its source-package landmarks — a `# Project Aegis` `README.md`, `docs/skills-catalog.md`, `scripts/validate-skills.py`, and `artifacts/audits/skill-contract-audit-baseline.json` — not by the copied skills alone.

**Before you install, state the install mode, record the owner, and give an agent its own commit identity.** The starter procedure asks for two identity records, and they do different jobs. The **owner record** — `git config --local aegis.ownerName "<owner name>"` and `git config --local aegis.ownerEmail "<owner email>"` — is repository-local only: it names the human every approval in `docs/project-state.md` belongs to, and it is never committed. The **commit identity** — `user.name` and `user.email`, which may come from any Git scope P2 can measure (local, global or environment) — signs commits. A command-scoped `git -c user.name=…` given only to a later `git commit` is not visible to the P2 gate's separate `git var`, so this route does not accept it; the route fails closed on the identity it measured. The startup gate is the agent's startup check: it compares the effective author and committer with the owner record and refuses a match on either name or email, so an agent-authored commit must carry a different name and email from the owner's. A solo owner may commit under their own identity; only agent-authored commits must use the separate agent identity. The install therefore takes an explicit mode: `-Mode human-only` (you make the commits) installs without an agent commit or any Git identity change — an owner-matching identity is accepted there, because the install never commits — while `-Mode agent-commit` (an agent commits) still refuses an owner-matching identity (exit 42). A missing owner record stops with the exact `git config --local` commands (exit 41); a missing, empty or unclear mode stops with one question (exit 43). All of these checks run before the copy phase, so a stop there changes nothing.

[`docs/skill-generation-standard.md`](docs/skill-generation-standard.md) defines the
format if you want to write your own.

### Using Aegis skills — record what you used

Anyone using Aegis skills records which skills they used, why, and the
result. The record is one line per skill, six fields separated by `/`:

```text
skill@<manifest-sha256[:12]> / reason / applied / result / incomplete / by
```

`skill@<hash>` binds the record to the exact instructions applied:
the hash is that skill's entry in
[`tools/skills-manifest.json`](tools/skills-manifest.json), the
validator-generated manifest of every shipped skill's `SKILL.md` content
SHA-256 (CRLF-normalized, checkout-independent). Paste the block into the
pull-request description (or your own ledger); the
`skill-usage-ledger` skill produces the block for you — it emits the record
in conversation and writes nothing.

This is deliberately trivial, verifiable, and expected: trivial (one line
per skill), verifiable (every hash resolves in the manifest), and expected
(as the repository's own delivery workflow already requires each stage agent
to record its skills). Compliance remains yours — the record is an aid to
verifiability, never a replacement for your own accountability.

#### Optional workflow-outcomes reporting (offline, off by default)

An optional, offline-only reporter can record whether a consenting workflow
reaches delivery, without collecting prompts, output, code, project or
repository names, paths, content hashes or identities. It is off by default,
opts in one workflow at a time, and writes an export only to local disk after an
exact byte preview is confirmed. Rates use prospectively acknowledged starts as
the denominator, never clone, opt-in or closeout counts, and no public pilot
figures are authorised.

The contract, privacy rules and metric definitions are in
[`docs/instrumentation/`](docs/instrumentation/README.md); the tool's usage is in
[`tools/aegis_usage/README.md`](tools/aegis_usage/README.md). An **owner-local pilot**
is active with the owner as first participant and the Lead as local
steward-operator. **Owner-local names the data scope only** — owner-only data with
no external-participant data — and does **not** mean data never leaves the machine.
**Channel policy:** the **primary channel is the owner-controlled Google Drive
folder** (a **third-party provider**), designated, access-reviewed and privately
rehearsed for the owner's own rehearsal; the **fallback is a local non-synced
folder**, with no external-participant intake and external participation closed.
The owner may keep data in a local non-synced folder instead of using the Drive
channel. This documentation is **not itself an authorisation** for external
participant intake, hosting or publication: external participation remains closed
pending the owner's per-participant sharing + consent steps, no external-participant
data has been collected (intake closed), and hosting or publication of aggregates
remains a separate owner decision.

#### Using Aegis with Codex CLI and other Agent Skills tools

Aegis skills use the open Agent Skills format — one `SKILL.md` with frontmatter (a short settings block written in YAML, a plain-text data format) per
skill — the same format Claude Code, OpenAI Codex, Cursor, Gemini CLI and other tools
consume (as verified 2026-09-26 against the [Agent Skills client list](https://agentskills.io/home)).
The one labelled host status table — which host has a proven tool gate and which hosts ship
instruction only — is in [Host status](#host-status-what-is-shipped-and-what-is-proven).
Two ways in:

- **Out of the box (recommended):** the repo-root [`AGENTS.md`](AGENTS.md) is read
  natively by Codex CLI; Claude Code reads [`CLAUDE.md`](CLAUDE.md), which imports AGENTS.md via `@AGENTS.md` (per the Claude Code memory documentation) — one shared contract, two documented entry points. It points agents into
  `.claude/skills/`, and they select and follow the right `SKILL.md` from there — in
  testing, Codex picked the correct skill and followed its workflow from the pointer
  alone. Verified against codex-cli 0.138.0-alpha.7 on 2026-07-18; tool behavior is a
  verification item — recheck on new versions. The entry-point facts were rechecked
  against the official [Codex AGENTS.md](https://developers.openai.com/codex/guides/agents-md)
  and [Claude Code memory](https://code.claude.com/docs/en/memory) docs on 2026-09-26;
  re-verification of the skill-selection behavior on a current Codex release is pending.
- **Optional native mode:** copy a **selection** of skills to where the other tool discovers
  them — never the whole tree — using the allow-list copy above (assemble each skill from its
  `SKILL.md` plus its runtime folders, never `evals/`), then place the assembled folder under
  `.agents/skills/` inside a project, or `~/.agents/skills/` for a user-level install (the locations
  in the official [Codex skills docs](https://developers.openai.com/codex/skills), checked
  2026-09-26; earlier versions of this README said `.codex/skills`). A selection-based copy also
  leaves the manual-only operate-class skills out — but only when the selection excludes them
  explicitly; choosing skills one at a time never copies the whole tree. Use real
  copies (git symlinks are unreliable on Windows checkouts; Codex itself supports symlinked
  skill folders, checked 2026-09-26). Verified caveats before you choose this path (the first
  is fixed, kept for the record):
  1. ~~Strict-YAML consumers silently drop skills whose descriptions contain an unquoted
     `: `~~ — **fixed by the D50 normalization** (decision 50 in the [planning record](docs/reconciliation/step-0-reconciliation-v4.md)): every description is now a
     strict-YAML-valid scalar (single-quoted where needed, parsed values byte-identical),
     so strict consumers parse the full corpus, and the validator hard-fails any future
     skill whose frontmatter a spec-strict parser rejects.
  2. The Agent Skills specification caps descriptions at 1024 characters; hosts add their
     own listing limits (Claude Code truncates description plus `when_to_use` at 1,536
     characters; Codex budgets the whole skills list and shortens descriptions first).
     (Verified against the [Agent Skills specification](https://agentskills.io/specification),
     [Claude Code skills](https://code.claude.com/docs/en/skills) and
     [Codex skills](https://developers.openai.com/codex/skills) docs on 2026-09-26;
     verification item — recheck on new versions.)
  3. Native selection may see only a short description prefix — roughly the first 92
     characters in Codex, per an internal measurement recorded as decision
     [D49](docs/reconciliation/step-0-reconciliation-v4.md) (2026-07-18; not an official
     figure). Codex's docs confirm only that it shortens descriptions when the skills list
     exceeds its budget.
  4. Codex's skills docs do not list `disable-model-invocation`; its documented control is
     `allow_implicit_invocation: false` in a per-skill `agents/openai.yaml` (verified
     against the [Codex skills docs](https://developers.openai.com/codex/skills) on
     2026-09-26; verification item — recheck on new versions). Cursor, by contrast,
     documents and honors `disable-model-invocation: true` (per the
     [Cursor skills docs](https://cursor.com/docs/context/skills), checked 2026-09-26).
     Either way, do **not** copy the manual-only operate-class skills across — the selection-based
     native-mode step above leaves them out only when you exclude them explicitly on the allow-list;
     choosing skills one at a time never copies the whole tree — and do not rely on their leading
     "MANUAL-ONLY" description sentinels alone
     (they reduce auto-invocation risk; they are not enforcement).

  For those reasons, don't commit a `.agents/skills` copy to this repo — a committed copy
  drifts on every skill edit and bakes in the three live caveats. The copy is per-user
  opt-in only.

**Starting in ChatGPT or another chat app.** In one user-reported run (ChatGPT free plan, mobile
web; not verified by the project), a link plus "please use Project Aegis" did not load the
skills. With a start prompt that told the assistant to open the orchestrator skill file, the
assistant's replies carried the skills' markers; whether it opened the files is not known. The
prompt below is new and has not been trialled by the project. Paste the start prompt at the
beginning of every new chat.

> "I have an idea for an application, but I'm not a developer. Please open
> https://github.com/ModernNomad-98/Project-Aegis and read the file
> .claude/skills/project-orchestrator/SKILL.md, then follow it to guide me from my idea to a
> first version, opening any other skill file it sends you to. Ask me one question at a time, in
> plain language, and in each reply tell me which stage we are in. Build nothing until I approve
> the first version. If you cannot open a file, stop and tell me. Never say you used a skill
> file you did not open."

After the first reply, ask: "Which skill files did you open?" `aegis-setup` is MANUAL-ONLY: do
not ask a chat app to run it.

#### Your first session

**From a vague idea.** If you're not a developer and you have an idea but
no idea what to do first, name the front door: `project-orchestrator`. It works out where your
project is, asks you one plain-language business question at a time, routes each step to the
right skill for you (no skill name needed), keeps a human as the approval gate on anything
irreversible, and records the decisions in a `docs/project-state.md` so you can stop and resume
anytime. Literal first prompt to paste:

> "I run a maintenance company and jobs keep getting missed — I think I need an app but I'm not
> a developer and don't know where to start. Use the project-orchestrator skill to guide me."

If you are stopping for a while or moving to a new chat and do not want to lose anything, name the manual-only complete-project-checkpoint skill yourself — naming is not authorization: copy it first (it is not in the starter package), record a trigger-scoped override in your consumer-local register and a DECISION before first use (see [Find a specialist](docs/paths/find-a-specialist.md#save-and-resume)), and the ordinary resume path is still the latest STATE SNAPSHOT.

`project-orchestrator` opens your project by handing the discovery step to
`requirements-gathering-facilitator`. If you already KNOW you need the requirements interview,
you can name that skill directly instead:

> "I'm starting a new feature. Use the requirements-gathering-facilitator skill: interview
> me with structured questions until we have a requirements brief, then hand off to
> product-spec-writer."

From there the natural chain is `requirements-gathering-facilitator` → `product-spec-writer`
→ the architecture and tech-spec skills (`architecture-designer`, `tech-spec-writer`) → build,
with the discipline skills below enforcing the loop — and `project-orchestrator` walking you
across the whole chain if you'd rather not track it yourself.

**Run the core loop.** Every change, large or small, follows the same rhythm:

1. **Classify the change** — what kind of change is this, and what validation and
   approval path does that class require?
2. **Verify against evidence** — run the checks; never assume state from memory.
3. **Keep the diff small and reviewable** — one intent, exact files, nothing smuggled in.
4. **Verify human merge authority** — use the person's current instruction or an
   applicable active grant; obtain any missing approval before merging.
5. **Record the decision** — a dated entry in the planning record, so history never
   drifts.

This loop is not overhead layered on top of the discipline; it **is** the discipline in
practice.

**Follow the non-negotiable operating rules** (full text with rationales in
[CONTRIBUTING.md](CONTRIBUTING.md)): evidence before merge; one coordinated writer per
checkout; no auto-merge arming; verified human authority; and every decision tracked as a dated
entry in the reconciliation doc.

**What a change looks like.** One realistic pass through the loop:

> A developer asks for a new feature. The assistant classifies the change and locks the
> scope, then composes the relevant shipped skills — say, domain modeling, test-first
> implementation, and a security review matching the change class. It produces a small
> diff with passing tests as evidence and opens a pull request, which the validator
> gates in CI. After review, the maintainer or an agent with applicable human
> authorization merges the verified revision. The decision lands as a dated entry in the
> planning record.

## Map of the system

- **Skills** ([`.claude/skills/`](.claude/skills/)) — the shipped procedures, organized
  into discipline families (authoritative counts: the marked totals in [What's in the library](#whats-in-the-library)), fronted by
  `project-orchestrator`, the beginner-facing router that walks a non-developer through
  them from idea to shipped. See **[What's in the
  library](#whats-in-the-library)** below for the roster (each family, its purpose, and
  example skills), and [Skills (shipped)](#skills-shipped) for the full per-skill tables.
- **Subagents** — the read-only specialist reviewers, one per lens; see
  [Subagents (read-only reviewers)](#subagents-read-only-reviewers).
- **The planning record**
  ([`docs/reconciliation/step-0-reconciliation-v4.md`](docs/reconciliation/step-0-reconciliation-v4.md))
  — its dated §5 entries form the project's immutable decision log. A `D`
  code means a decision: D12 and D14 are decisions 12 and 14; D12.8 is the
  eighth subentry of decision 12. Those candidate scopes were initially banked.
  Later decisions D21 and D22 recorded delivery of the D12.8 operational pack
  and completion of the D13 library-meta scope, respectively.
- **The doctrine**
  ([docs/ZERO_TRUST_AI_ENGINEERING_DISCIPLINE.md](docs/ZERO_TRUST_AI_ENGINEERING_DISCIPLINE.md))
  and **the operating rules** ([CONTRIBUTING.md](CONTRIBUTING.md)) — why the system
  works this way, and the eight enforceable rules every session follows.
- **Validation + CI** — the local structural gate ([Validation](#validation)) and the
  merge gate ([CI (merge gate)](#ci-merge-gate)).

## What's in the library

**Skill roles at a glance.** The <!-- SKILL-COUNT -->264<!-- /SKILL-COUNT --> skills comprise **263 in <!-- FAMILY-COUNT -->26<!-- /FAMILY-COUNT --> discipline families** (each a shipped
build batch) plus one beginner-facing orchestrator. This is the scannable map of what
*kinds* of help exist; the full per-skill tables are in [Skills (shipped)](#skills-shipped) below. Abbreviations used below: SDLC = software development lifecycle; CI = continuous integration; PR = pull request; SAST/DAST = static/dynamic application security testing; E2E = end-to-end; IaC = infrastructure as code; LLM = large language model; OWASP = Open Worldwide Application Security Project; RAG = retrieval-augmented generation; PII = personally identifiable information; ADR = architecture decision record; AWS = Amazon Web Services; SLO = service level objective; PM = product management; IC = individual contributor; NIST AI RMF = the US National Institute of Standards and Technology AI Risk Management Framework.

**Start here — `project-orchestrator` (the front door).** If you're a non-developer with an
idea and no idea what to do first, this is the one skill to name. It isn't one of those families — it's
the navigator *above* them all: it works out which stage your project is in, routes you to
the right skill below (you never need its name), turns every technical choice into a
plain-language business question, records each dated decision in a `docs/project-state.md`, and
keeps a human as the approval gate on anything irreversible. See
*[Your first session](#your-first-session)* for the opening prompt.

1. **Operating discipline** *(Phase 1, 11)* — the always-on rules that keep AI-assisted work
   honest: classify before acting, verify against evidence, keep diffs small, halt for
   approval, close out honestly. *e.g.* `change-classification-gate`, `human-approval-boundary`,
   `reviewable-diff-discipline`, `ai-closeout-reporter`, `complete-project-checkpoint`.
2. **AI-SDLC governance** *(Phase 1.5, 7)* — the human+agent lifecycle contract: named stages
   and gates, standing agent authority, memory governance, task planning, after-the-fact
   process audit.
   *e.g.* `ai-sdlc-operating-model`, `agent-authorization-matrix`, `agent-memory-governance`,
   `agent-governance-audit`.
3. **Core architecture & engineering** *(Phase 2, 30)* — modeling and building systems well:
   domain models, architecture design, ADRs, docs-first + test-first implementation, debugging,
   code review. *e.g.* `domain-modeler`, `architecture-designer`, `adr-writer`, `tdd-engineer`,
   `systematic-debugger`.
4. **SaaS & tenant isolation** *(Phase 3, 20)* — multi-tenant foundations: platform structure,
   tenant semantics, per-store scoping, roles/permissions, plans, audit trail, cost, external
   API contracts, the feature-flag system (added by D64), and the Batch 2 SaaS lifecycle,
   preference, export, demo-tenant, offboarding, localization and timezone skills. *e.g.* `saas-platform-architect`, `tenant-isolation-reviewer`,
   `authorization-matrix-designer`, `audit-log-architect`, `api-event-architect`.
5. **Security, RLS & supply chain** *(Phase 4, 14)* — hands-on appsec: threat modeling, RLS
   policy audit, secrets hardening, supply-chain review, security PR review, migration safety,
   SAST triage. *e.g.* `threat-modeler`, `rls-policy-auditor`, `secrets-identity-hardener`,
   `supply-chain-security-reviewer`, `security-pr-reviewer`.
6. **QA, E2E & evidence** *(Phase 5, 29)* — test strategy through execution and proof: QA
   strategy, test plans, coverage mapping, Playwright/unit/build QA, flake control, test data,
   evidence policy, and CI run failure classification (added by D68). *e.g.* `qa-strategy-architect`, `test-coverage-mapper`,
   `playwright-e2e-engineer`, `flaky-test-detective`, `screenshot-evidence-planner`.
7. **Cloud, DevOps, reliability & release** *(Phase 6, 15)* — running it in production: cloud
   choice, Azure/AWS mapping, IaC review, cloud security baseline review, CI pipelines, release
   readiness, rollback, observability, SLOs, incidents, failure and disaster-recovery review, environment parity. *e.g.*
   `cloud-architecture-decider`, `iac-reviewer`,
   `release-readiness-reviewer`, `rollback-runbook-author`, `slo-reliability-architect`.
8. **AI security & LLM systems** *(Phase 7, 16)* — securing LLM features against the OWASP LLM
   Top 10: injection, RAG/tool safety, output handling, evals, cost guardrails, disclosure,
   routing. *e.g.* `ai-threat-modeler`, `prompt-injection-defender`, `rag-security-architect`,
   `ai-evaluation-harness`, `ai-cost-guardrail-designer`.
9. **Agentic AI security** *(Phase 7.5, 6)* — the OWASP Agentic Top 10 risks layered on top of
   the LLM ones: goal hijack, agent identity/privilege, memory poisoning, inter-agent comms,
   containment, human-trust. *e.g.* `agent-goal-hijack-defender`,
   `agent-identity-privilege-reviewer`, `memory-context-poisoning-reviewer`,
   `agent-containment-reviewer`.
10. **Compliance & governance** *(D9, 9)* — auditor-grade readiness for ISO 27001 / ISO 42001 /
    SOC 2 (+ NIST AI RMF): one control foundation, framework projections, a crosswalk, evidence,
    gap audit. *e.g.* `compliance-control-foundation`, `multi-framework-crosswalk`,
    `compliance-gap-auditor`, `soc2-trust-criteria-mapper`.
11. **Library meta / self-application** *(D13, 5 + selector, 6)* — the library applied to itself:
    quality review, whole-PR review, eval-execution design, usage instrumentation, deprecation
    planning, and goal→skill-set selection. *e.g.* `skill-quality-reviewer`,
    `library-diff-reviewer`, `eval-runner-designer`, `skill-usage-instrumenter`,
    `skill-deprecation-planner`, `skill-selection-advisor`.
12. **Operational workflow patterns** *(D12.8, 10)* — the concrete, invocable rules of the
    **Zero Trust AI Engineering Discipline**: approval registers, CI-mirror preflight,
    risk-tiered + sharded validation, merge-is-deploy governance. *e.g.*
    `scoped-approval-register`, `local-ci-mirror-preflight`, `risk-tiered-validation-selector`,
    `merge-is-deploy-governance`.
13. **Data + performance engineering & load validation** *(D23, 15)* — the data plane and its
    speed: schema evolution, streaming, data quality, warehouse/lake, PII; profiling, query
    plans, N+1 queries (one query per item instead of one batched query), caching, latency; plus performance/load test harnesses. *e.g.*
    `schema-evolution-planner`, `pii-lifecycle-designer`, `query-plan-reader`,
    `n-plus-one-detector`, `load-test-planner`.
14. **Product, PM & growth** *(D24, 23 + iteration + design conductor, 26)* — turning product intent into shippable, measured work:
    requirements elicitation feeding specs, then prioritization, flag-gated rollout,
    analytics instrumentation, an optional pre-implementation design-iteration
    path, a UX/UI design conductor for whole design passes, and (Batch 3/D110)
    frontend architecture and client-state craft: maps,
    component boundaries, route protection, design tokens, server/URL/client state
    and PWA boundaries — see
    [Your first session](#your-first-session) for the entry-point walkthrough.
    *e.g.* `requirements-gathering-facilitator`, `product-spec-writer`,
    `prioritization-frame-picker`, `feature-flag-rollout-strategist`, `event-schema-architect`,
    `ab-test-designer`, `design-orchestrator`, `ux-design-iteration`,
    `screen-composition-designer`.
15. **Docs engineering** *(D25, 8)* — durable documentation as a discipline: README craft,
    ADR-corpus sequencing, Diátaxis organization, the docs-as-code pipeline, generated API
    reference, onboarding. *e.g.* `readme-craftsman`, `diataxis-doc-organizer`,
    `docs-as-code-architect`, `api-doc-generator-designer`, `onboarding-doc-designer`.
16. **Staff+ IC, architecture advisory & framework refresh** *(D26, 11)* — technical leadership
    and currency: tech specs, design review, dependency negotiation, promotion/scope, the
    architecture-style advisor, framework-edition tracking. *e.g.* `tech-spec-writer`,
    `design-review-facilitator`, `staff-scope-selector`, `architecture-advisor`,
    `framework-edition-tracker`.
17. **OWASP web-app gap closure** *(D28, 2)* — the two web-app categories that previously had no
    owner: security logging/alerting design (A09) and error-path security review (A10). *e.g.*
    `security-logging-alerting-architect`, `error-handling-security-reviewer`.
18. **SaaS architecture depth — strong cluster** *(D31, 11)* — deep multi-tenant surfaces: the
    command gateway, realtime, background jobs, horizontal scaling, search, file storage, usage
    metering, synthetic monitoring, offline-first, the admin console (the acting surface), and
    the superadmin observability console (the seeing surface, added by D47). *e.g.*
    `command-gateway-architect`, `realtime-subscription-architect`,
    `background-job-orchestration-architect`, `admin-console-architect`,
    `superadmin-observability-console-designer`.
19. **SaaS architecture depth — low-priority set** *(D32, 4)* — the scale-stage partitioning
    surfaces: cell-based architecture, online transaction processing (OLTP) database sharding, a below-tenant scope axis, and guest
    share-link access. *e.g.* `cell-based-architecture-designer`,
    `data-partitioning-sharding-strategist`, `intra-tenant-scope-architect`,
    `share-link-access-architect`.
20. **CONSTRAIN/CURATE design pack** *(D42, 3)* — the DESIGN skills for the AI's own operating
    environment, making the doctrine's inward-facing pillars real: the governed harness every
    model/tool call passes through, the curated context diet, and the honestly-bounded agentic
    loop — they produce what the AI-security families (8–9) review. *e.g.*
    `agent-harness-architect`, `model-context-designer`, `agentic-loop-designer`.
21. **Security scanning & orchestration** *(D12.10, 3)* — running and aggregating security
    scans (SAST/DAST/whole-repo) and the DAST safety harness — orchestrate-and-report,
    human-approves-action, yielding finding triage to the judgment skills. *e.g.*
    `security-scan-orchestrator`, `sast-orchestration-designer`, `dast-safety-harness-designer`.
22. **Authority invalidation & propagation** *(D46, 1)* — the "change didn't take effect"
    access-bug class: a removed user still sees data, a revoked role still works, logout
    doesn't end the session, a plan change shows the old tier — inventory every place old
    authority survives, design per-surface invalidation against a revocation-latency bound
    (deny direction first), verify the change actually took — composing the per-surface
    mechanism owners. *e.g.* `authority-invalidation-architect`.
23. **Optional Aegis setup** *(Issue #101 package 2, 1)* — the manual four-choice
    conversation and tested Windows PowerShell Aegis-only saved selection.
    Local and online helpers remain unavailable. *e.g.* `aegis-setup`.
24. **Layer 2 addition (2026-11-13)** *(Layer 2, 1)* — the capability-based,
    model-agnostic routing policy registered as its own model-invocable skill,
    matching the catalog family of the same name. *e.g.* `model-routing-policy`.
25. **Operational continuity** *(EVG-1, 3)* — the business side of resilience:
    a business impact analysis that ranks what must survive and what losing it costs
    over time, continuity strategies for people, workplace, suppliers/SaaS vendors
    and manual workarounds, crisis communications, and the ownership, review cadence
    and exercises that keep the plan alive; the cloud zone/region topology that
    survives a zone or region loss with the RTO/RPO its replication actually
    delivers; plus the technical disaster-recovery plan with traceable RTO/RPO
    targets, declaration authority, scenario runbooks, recovery order and gates,
    failback and a dated test-and-update loop.
    *e.g.* `business-continuity-planner`, `site-resilience-architect`,
    `disaster-recovery-plan-author`.
26. **Data protection** *(EVG-1, 1)* — design-only encryption across data classes,
    stores and trust boundaries: what is encrypted in transit and at rest and who
    holds the keys; TLS/mTLS termination, certificate ownership and lifecycle; the
    per-store choice of provider-default or customer-managed key with envelope
    encryption; the KMS key hierarchy with custody, separation of duties, rotation
    and revocation; crypto-shredding versus record deletion; inherited protection
    for backups, replicas and disaster-recovery copies; and the evidence each claim
    rests on. Stored-credential hashing, secret envelopes and rotation stay with
    `secrets-identity-hardener` (manual-only); execution and provider work stay with
    the named owners.
    *e.g.* `data-encryption-architect`.

## Maintainer reading routes

**Library checkout.** Maintainers work in a clone of this repository:

```bash
git clone https://github.com/ModernNomad-98/Project-Aegis.git
cd Project-Aegis
```

This is the only route that runs the repository's validator and CI-equivalent checks.

For current work, start with the [documentation index](docs/README.md),
[skills catalog](docs/skills-catalog.md), and
[skill authoring standard](docs/skill-generation-standard.md). The
[changelog](CHANGELOG.md), [offline CI guide](docs/offline-ci.md), and
source-specific [owner approval register](docs/approvals/APPROVAL_REGISTER.md)
provide release, verification, and authority context. For Behavioral Eval
Runner (BER) work,
use its [active backlog](docs/roadmaps/behavioral-eval-runner-backlog.md).
The delivery-control kernel is implemented for synthetic-only use. Use its
[implementation guide](tools/aegis_delivery_control/README.md) for current
guarantees and limitations, and its
[durable backlog](docs/roadmaps/resumable-control-plane-backlog.md) for status.
Control-plane work package 002 (CP-WP-002) delivered that kernel in
[pull request #99](https://github.com/ModernNomad-98/Project-Aegis/pull/99).
On its reviewed final head, the 543-test package suites passed on Windows and
Linux (three expected Linux skips). All 28 transition, 9 crash-boundary, and
22 acceptance-family rows had independently accepted coverage. The
[review handoff](docs/evidence/control-plane/cp-wp-002-codex-handoff.md)
records the exact test and review history. No real delivery integration or
deployment is implemented or authorized.

The [proof coverage map](docs/evidence/proof-coverage-map.md) sets the 23 discipline
families against Proof #1 — 1 EXERCISED, 22 NOT EXERCISED — and names the recorded
invocation behind every EXERCISED mark.

The version 4 (v4) references below record the library's construction
history. Here, "canonical" describes that earlier planning context; the
generation prompts are not current work orders. For current status and
authoring, use the index, catalog, and standard linked above.

1. [`docs/reconciliation/step-0-reconciliation-v4.md`](docs/reconciliation/step-0-reconciliation-v4.md) — how the former generation plans were reconciled.
2. [`docs/research/claude-skills-architecture-audit-findings-v4.md`](docs/research/claude-skills-architecture-audit-findings-v4.md) — architecture audit of the former `nguyenpv1980-wq/Claude-Skills` repository.
3. [`docs/prompts/claude-skills-master-generation-prompts-v4.md`](docs/prompts/claude-skills-master-generation-prompts-v4.md) — historical master and phase prompts.
4. [`docs/300-repeatable-software-saas-skills-roadmap.md`](docs/300-repeatable-software-saas-skills-roadmap.md) — the strategic capability map; under decision 12 (D12), the original 300+ target is a backlog, not a count cap.

For category-level construction backlogs, see [`docs/skills/`](docs/skills/).

**Earlier reference inputs** (superseded by the v4 pair and reconciliation at
the time; retained for provenance):

- [`docs/prompts/senior-principal-claude-skills-execution-plan.md`](docs/prompts/senior-principal-claude-skills-execution-plan.md) — earlier combined execution plan (now historical).
- `docs/research/claude-skills-principal-architecture-findings.md`
- `docs/prompts/master-claude-skills-and-agents-development-prompt.md`
- `docs/prompts/phased-claude-skills-prompts.md`
- `docs/roadmaps/product-agnostic-skill-and-agent-roadmap.md`
- `docs/150-claude-skills-roadmap.md` (superseded by the original 300-skill roadmap — per the D12 standing rule a 300+ target backlog, not a cap)

## Terms used in the reference tables

The phase, subagent, and skill tables below use many abbreviations. This list
defines each one not already spelled out earlier on this page, for example in
[What's in the library](#whats-in-the-library). Plurals such as SLIs or URLs
follow the singular entry.

| Term | Meaning |
|---|---|
| A02, A04, A09, A10 | category numbers in the OWASP Top 10:2025 web-application list; A09 is Security Logging and Alerting Failures, A10 is Mishandling of Exceptional Conditions |
| a11y | accessibility (a, then 11 letters, then y) |
| A2A | Agent2Agent, an open protocol for agent-to-agent communication |
| ACL | access control list |
| AEGIS-APR-nnn | an entry in the [owner approval register](docs/approvals/APPROVAL_REGISTER.md) |
| AICPA | American Institute of Certified Public Accountants |
| AIMS | AI management system (ISO/IEC 42001) |
| Amd | amendment (as in ISO/IEC 27001 Amd 1:2024) |
| ASI01–ASI10 | risk numbers in the OWASP Top 10 for Agentic Applications (2026) |
| authn / authz | authentication / authorization |
| cat NN #n, roadmap #n | category and item number in the [300-skill roadmap](docs/300-repeatable-software-saas-skills-roadmap.md) |
| CDC | change data capture |
| CDK | AWS Cloud Development Kit |
| CDN | content delivery network |
| CIs (in `ab-test-designer`) | confidence intervals; everywhere else CI means continuous integration |
| CPA | certified public accountant |
| CPU | central processing unit |
| DB | database |
| DLQ | dead-letter queue |
| DOM | Document Object Model |
| DoS | denial of service |
| ETA | estimated time of arrival (expected completion time) |
| EU | European Union (as in the EU AI Act) |
| exfil | exfiltration (data taken out without authorization) |
| HiPPO | highest-paid person's opinion |
| IA | information architecture |
| IAM | identity and access management |
| IC (in `incident-response-runbook`) | incident commander; elsewhere IC means individual contributor |
| ID | identifier |
| IDOR | insecure direct object reference |
| ISMS | information security management system (ISO/IEC 27001) |
| JWT | JSON Web Token |
| LLM01–LLM10 | risk numbers in the OWASP Top 10 for LLM Applications (2026) |
| MCP | Model Context Protocol |
| MDE | minimum detectable effect |
| MoSCoW | Must have, Should have, Could have, Won't have |
| NL | natural language |
| OIDC | OpenID Connect |
| OTP | one-time password |
| P0, P1, P2 | priority levels; P0 is the highest (not the starter package's P0–P9 install steps) |
| perf | performance |
| prod | production |
| RBAC | role-based access control |
| RCE | remote code execution |
| RFC | request for comments (a written design proposal) |
| RICE | Reach, Impact, Confidence, Effort |
| SARIF | Static Analysis Results Interchange Format |
| SCA | software composition analysis |
| SCD | slowly changing dimension |
| SCP | service control policy (AWS Organizations) |
| SHA | Secure Hash Algorithm; SHA pinning fixes a dependency to one exact commit hash |
| SKU | stock-keeping unit (a provider's product or pricing tier) |
| SLA | service level agreement |
| SLI | service level indicator |
| SLSA | Supply-chain Levels for Software Artifacts |
| SOA | service-oriented architecture |
| SoA | Statement of Applicability (ISO/IEC 27001 and 42001) |
| SQL | Structured Query Language |
| SRM | sample ratio mismatch |
| SSE | server-sent events |
| SSR | server-side rendering |
| SSRF | server-side request forgery |
| STRIDE | Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege |
| TP / FP | true positive / false positive |
| TSC | Trust Services Criteria (SOC 2) |
| TTL | time to live |
| URL | uniform resource locator (a web address) |
| UX | user experience |
| VNet | virtual network (Azure) |
| VPC | virtual private cloud |
| WCAG | Web Content Accessibility Guidelines |
| WS | WebSocket |
| WSJF | weighted shortest job first |
| XSS | cross-site scripting |
| ≠ | "is distinct from": names the neighboring skill that owns the other side of a boundary |

## Reconciled phase plan (historical v4)

The v4 phase structure was canonical for the earlier construction plan. See
[the reconciliation doc](docs/reconciliation/step-0-reconciliation-v4.md) §3
for its per-phase skill lists and how older execution-plan names merged in.
For current shipped skills, use the [catalog](docs/skills-catalog.md).

| Phase | Pack | Priority | Status |
|---:|---|---|---|
| 0 | Foundation: standard, templates, eval convention, validator, catalog, README, 7 subagents, `_template` | P0 | ✅ merged |
| 1 | AI engineering **operating-discipline** pack (8 skills) | P0 | ✅ merged |
| 1.5 | AI-SDLC **governance completion** (4 skills: roadmap #261/#268/#279/#280) | P0/P1 | ✅ merged |
| 2 | Core architecture & engineering (10) | P0 | ✅ merged |
| 3 | SaaS & tenant isolation (9) | P0/P1 | ✅ merged |
| 4 | Security, RLS & supply chain (9) | P0/P1 | ✅ merged |
| 5 | QA, E2E, manual QA & evidence (16 = 13 canonical + 3 pulled forward from the QA backlog: roadmap #184/#185/#204) | P0/P1 | ✅ merged |
| 6 | Cloud, DevOps, reliability & release (10) | P1 | ✅ merged |
| 7 | AI security & LLM systems (historical D6 row: 14 = v4's 10 + 4 OWASP LLM Top 10 additions; current family-8 count is 16 after D70 + Batch 5) | P1 | ✅ merged |
| 7.5 | Agentic AI security (OWASP Agentic Top 10, D7: 6 new + 3 extensions) | P1 | ✅ merged |
| D9 | Compliance & Governance batch (9 = 3 shared foundation + 3 framework projections + 3 cross-cutting; ISO 27001 + ISO 42001 + SOC 2, NIST AI RMF companion) | P1 | ✅ merged |
| D13 | Library meta / self-application (5 = `skill-quality-reviewer`, D18, + the 4 completing the scope: `library-diff-reviewer`, `eval-runner-designer`, `skill-usage-instrumenter`, `skill-deprecation-planner`, D22) | P1 | ✅ shipped (D18 + D22) |
| D12.8 | Operational workflow patterns (10 evidence-extracted skills — the concrete rules of the Zero Trust AI Engineering Discipline, D16/D21; sourced from the workflow extraction report) | P1 | ✅ shipped (D21) |
| D23 | Data + performance + QA-validation batch (15 = D12.1 data engineering 7 + D12.3 performance engineering 6 + D10 Tier 1 perf/load validation 2; D12.3 designs FOR performance, D10 measures it — seam pinned both sides) | P1 | ✅ shipped (D23) |
| D24 | Product / PM / growth batch (15 = D12.2 product-engineering craft 5 + D12.5 PM/product-engineering interface 6 + D12.6 growth/analytics engineering 4; two hard seams — `product-spec-writer`≠`adr-writer`, `sunset-deprecation-communicator`≠`skill-deprecation-planner` — and the two three-way event/analytics seams pinned in trigger-evals) | P1/P2 | ✅ shipped (D24) |
| D25 | Docs engineering batch (8 = D12.4 technical writing / docs engineering; `adr-sequencer` extends `adr-writer`, `docs-retention-index`≠`skill-deprecation-planner` pinned both ways, `api-doc-generator-designer`≠`api-event-architect`) — PART A of the D12.4+D12.7+D12.9+D14 two-PR batch, 140→148 | P1 | ✅ shipped (D25) |
| D26 | Staff-IC / architecture / framework-refresh batch (11 = D12.7 staff+ IC craft 7 + D12.9 architecture-advisor 1 + D14 framework refresh 3) — PART B of the D12.4+D12.7+D12.9+D14 two-PR batch, 148→159. Seams: `tech-spec-writer`≠`adr-writer`, `phased-work-handoff-designer`≠`ai-closeout-reporter`≠`ai-sdlc-operating-model`, `architecture-advisor`≠`architecture-designer`, D14 detect→propose→human-review | P2 | ✅ shipped (D26) |
| D28 | OWASP web-app gap-closure pair (2 = `security-logging-alerting-architect` closes A09:2025 + `error-handling-security-reviewer` closes A10:2025 — the D8 audit's two zero-coverage categories; all 10 OWASP web-app categories now owned), 159→161. Seams: A09 skill ≠ `audit-log-architect`/`observability-operator`/`slo-reliability-architect`/`incident-response-runbook`; A10 skill ≠ `security-pr-reviewer`/`appsec-implementer`/`static-analysis-reviewer`/`error-taxonomy-designer` | P1 | ✅ shipped (D28) |
| D31 | SaaS architecture depth — D12.11 STRONG cluster (10 = `command-gateway-architect`, `realtime-subscription-architect`, `background-job-orchestration-architect`, `horizontal-scalability-reviewer`, `search-architecture-designer`, `file-upload-storage-architect`, `usage-metering-and-cost-attribution-pipeline-designer`, `synthetic-monitoring-architect`, `offline-first-sync-architect`, `admin-console-architect`), 161→171. Hard-pinned seams: usage-metering ≠ `saas-cost-architect` (pipeline vs cost model), background-job ≠ `streaming-event-architect` (execution vs transport), realtime ↔ offline-first (online push vs offline sync, in-batch); `command-gateway-architect` enforces `authorization-matrix-designer`'s policy. usage-metering resolved STANDALONE. The 4 low-priority D12.11 candidates were the deferred Build B, since built in D32 (next row). | P1 | ✅ shipped (D31) |
| D32 | SaaS architecture depth — D12.11 LOW-PRIORITY set (4 = `cell-based-architecture-designer`, `data-partitioning-sharding-strategist`, `intra-tenant-scope-architect`, `share-link-access-architect`), 171→175. Completes the D12.11 pack (all 14 candidates resolved: 10 strong D31 + 4 low-priority D32). Both flags resolved STANDALONE: `intra-tenant-scope-architect` ≠ `multi-tenant-data-architect` (subordinate per-user scope axis vs the tenant_id axis), `share-link-access-architect` ≠ `authorization-matrix-designer` (bearer-capability guest access vs member RBAC). Seams also pinned: cell-based ≠ `saas-platform-architect`/`architecture-advisor`/`agent-containment-reviewer`; sharding ≠ `multi-tenant-data-architect`/`warehouse-lake-architect`/`operational-vs-analytical-splitter`. | P2 | ✅ shipped (D32) |
| D38 | Beginner-facing lifecycle orchestrator / library front door (1 = `project-orchestrator`), 175→176. The top-level navigator that takes a non-developer from a vague idea to a shipped product: runtime stage detection + next-skill routing along existing seams + plain-language business-question translation + a persistent dated `docs/project-state.md`. Composes `ai-sdlc-operating-model`'s stage-gate map (**cited, never copied** — the anti-duplication condition) and keeps the human as the approval/merge gate via `human-approval-boundary` + `change-classification-gate` + `agent-authorization-matrix`. Defers elicitation to `requirements-gathering-facilitator`, team-policy authoring to `ai-sdlc-operating-model`. | P1 | ✅ shipped (D38) |
| D42 | CONSTRAIN/CURATE design pack (3 new + 1 extension = `agent-harness-architect`, `model-context-designer`, `agentic-loop-designer` + `structured-output-validator` extended with type-level policy encoding and the parse → strict schema → policy/banned-content scan ladder), 176→179. Makes the doctrine's D41 inward-facing pillars real: the DESIGN skills for harness/context/loop engineering. Hard seam: **design-not-review** — each yields the attack review explicitly (harness → `prompt-injection-defender`/`agent-tool-safety-guard`/`agent-containment-reviewer`; context → `memory-context-poisoning-reviewer`; loop → `agent-goal-hijack-defender`/`ai-threat-modeler`); in-batch harness ↔ loop seam pinned both ways. Threads *"a verifier that cannot fail is theater with an exit code."* Generalized from the D40 read-only production audit. | P1 | ✅ shipped (D42) |
| D44 | Security scanning & orchestration pack (D12.10, 3 = `security-scan-orchestrator`, `sast-orchestration-designer`, `dast-safety-harness-designer`), 179→182. The last banked capability (banked D27, deferred until after the D33 sweep). The ORCHESTRATION layer the JUDGMENT security skills lacked: RUN and AGGREGATE security scans (SAST/DAST/whole-repo) into one report, never triaging or fixing. Hard seam: **orchestrate-and-report, human-approves-action** — finding TRIAGE yielded to `static-analysis-reviewer` (mandatory in skills 1–2), dep/provenance judgment to `supply-chain-security-reviewer`, DAST authorization to `human-approval-boundary` (written authorization, staging-only, rate/impact limits, no destructive probes); in-batch `security-scan-orchestrator` ↔ `sast-orchestration-designer` pinned both ways. Fail-closed: a scan that can't run is not a clean scan. Product-agnostic (tool categories, no vendors). | P2 | ✅ shipped (D44) |
| D46 | Authority invalidation & propagation (1 = `authority-invalidation-architect`), 182→183. The symptom-triggered owner of the "change didn't take effect" access-bug class — a removed user still sees data, a revoked role still works, logout doesn't end the session, a plan change shows the old tier, a deleted item stays visible. Verified by a twice-run read-only discovery: the mechanism existed as islands across ≥8 skills, but nothing triggered on the SYMPTOM, and JWT/token-claims staleness, client-state purge, and the cross-surface verify battery had zero coverage anywhere. Owns CHANGE → PROPAGATE → VERIFY: surface inventory + differential, an owner-confirmed revocation-latency bound, token policy (short-TTL+refresh vs session-version/epoch vs denylist), server-session invalidation, client purge (incl. the next-user-on-shared-device leak), and the deny-direction-first battery for the CHANGED principal. Hard seam: **compose, never restate** (the D38 pattern) — cache mechanics stay with `caching-strategy-designer` (its authz-caching Safety Rule cited, never re-approved), realtime teardown with `realtime-subscription-architect`, plan resolution with `plan-entitlement-architect`, link revocation with `share-link-access-architect`, policy SQL with `rls-policy-auditor`, custody implementation with `secrets-identity-hardener`; never-worked access routes to the correctness owners (the discriminator: did it behave correctly before the change?). | P1 | ✅ shipped (D46) |
| D47 | Superadmin observability console design (1 = `superadmin-observability-console-designer`, joins family 18), 183→184. The cross-tenant MONITORING/observability console DESIGN owner — closes the three-way pointer hole (`admin-console-architect` explicitly punts "dashboards/metrics/traces/logs to SEE system state" → `observability-operator` operates Grafana-class backends (manual-only, designs no console) → `slo-reliability-architect` only decides what pages; nobody designed the console). Owns: layered panel IA with restraint (one health answer first, drill-down groups, escalation badges); the cross-tenant READ-security model (dedicated deny-all-RLS platform-admin registry with grant provenance, NO self-service grant, three-layer server-side re-check off one SECURITY-DEFINER membership function, read-only-by-default with privileged-write-only telemetry, denied-access-as-metric, break-glass CONTENT reveal with five checkable properties, two caller lanes with narrowing-only destructive filters); the server-shaped read model; honest-gap typing (`wired: false` + a known-gaps page); the DB/query-perf panel spec (the most commonly missing panel, honest limits stated); posture-as-verification-results + the DB self-monitoring caveat. Hard seam: **compose, never restate** — every panel names its feed owner (~12 cited: `slo-reliability-architect`, `audit-log-architect`, `security-logging-alerting-architect`, `synthetic-monitoring-architect`, `usage-metering-and-cost-attribution-pipeline-designer`, `ai-cost-guardrail-designer`, `product-analytics-instrumenter`, `incident-response-runbook`, `authorization-matrix-designer`, + the RLS/tenancy verification cluster). Three seams pinned: SEEING-vs-ACTING (`admin-console-architect` owns actions/impersonation/break-glass ELEVATION; this skill's break-glass is the narrower CONTENT reveal in the read path — complementary, not duplicative), DESIGN-vs-OPERATE (`observability-operator`), CONSOLE-vs-FEED (the owners above). Grounded in a read-only discovery mining three production implementations that independently converged on the read-security core; product-agnostic. | P1 | ✅ shipped (D47) |
| D67 (PR #124, APR-007) | Optional Aegis setup (1 = `aegis-setup`, family 23), 184→185. Issue #101 package 2, delivered 2026-09-23 under owner grant AEGIS-APR-007 (consumed per AEGIS-APR-052); decision row D67 added retroactively on 2026-09-27. The manual-only four-choice setup conversation, run only when a person explicitly invokes `aegis-setup` by name (a setup phrase alone may show the four choices in ordinary conversation, but nothing is saved until that named invocation), plus an Aegis-only saved selection — a versioned user-local record keyed to one validated checkout — on tested single-user Windows PowerShell. Local and online helper integrations remain unavailable; other operating systems may show the conversation but claim no saved-state support, and a saved choice grants no provider authority. No install, credential, provider/model call, host routing hook, or measured token-saving claim. | — | ✅ shipped (PR #124) |
| D64 | Feature-flag system design (1 = `feature-flag-architect`, joins family 4 / the Phase 3 SaaS & tenant isolation pack), 185→186. The owner-requested (2026-09-26) system half of roadmap cat 01 #27 + cat 02 #65: the flag store build-vs-buy taught as an owner choice (terms, per-option fit and costs, one question; the answer authorizes nothing), one internal flag interface, evaluation placement per flag class, a targeting model with server-side sources of truth and tenant-qualified caching, the fail-safe MECHANISM (code defaults, last-known-good cache, non-blocking timeout, cold start with a metric), kill-switch propagation bound and flip authority, the flag-change audit event, and flag-debt hooks. Hard seam: **system vs one rollout** — `feature-flag-rollout-strategist` keeps each change's ramp, guardrails, removal and each flag's safe VALUE, and now consumes the system from this skill (pinned both ways). Further seams pinned in trigger-evals: `plan-entitlement-architect`, `authorization-matrix-designer`, `ab-test-designer`, `ci-pipeline-architect` (manual-only), `saas-platform-architect`, `tenant-isolation-reviewer`, `caching-strategy-designer`, `authority-invalidation-architect`, `frontend-perf-engineer`. Designs; writes nothing. | P1 | ✅ shipped (D64) |
| D68–D71 | Expansion builds (9 skills), 186→195: QA Tier 1 (D68: `acceptance-criteria-reviewer`, `test-tenant-provisioner`, `ci-failure-classifier`, family 6), task planning (D69: `ai-task-decomposer`, family 2), AI human-in-the-loop design (D70: `ai-human-in-the-loop-designer`, family 8) and the Phase 6 expansion (D71: `database-backup-verifier`, `resilience-architecture-reviewer`, `cloud-security-baseline-reviewer`, `environment-parity-reviewer`, family 7). The phase rows above keep their original counts; current family counts are in [What's in the library](#whats-in-the-library). | — | ✅ shipped (D68–D71) |
| 8 | Backlog expansion in ≤20-skill validated batches | P2 | backlog |

## Subagents (read-only reviewers)

Real project subagents live under `.claude/agents/<name>.md` (reconciled decision D2),
read-only by default. Each maps to a v4 orchestrator role (see reconciliation §5):

| Subagent | Lens |
|---|---|
| `principal-architecture-reviewer` | Architecture boundaries, coupling, data ownership, scalability. |
| `secure-saas-reviewer` | Tenant isolation, RLS, authz, secrets, cross-tenant leakage. |
| `qa-automation-lead` | Test strategy, coverage gaps, flake risk, release evidence. |
| `full-codebase-auditor` | Whole-repo inventory, evidence-based risk, debt map. |
| `senior-troubleshooting-lead` | Reproduction, hypothesis ranking, root cause. |
| `ai-security-red-team-reviewer` | Prompt injection, tool/RAG abuse, data exfil. |
| `release-readiness-reviewer` | CI/build/test evidence, migrations, rollback, go/no-go. |

## Skills (shipped)

Abbreviations in these tables are defined in
[Terms used in the reference tables](#terms-used-in-the-reference-tables).

**Start here — the beginner's front door** (D38; full detail:
[`docs/skills-catalog.md`](docs/skills-catalog.md)):

| Skill | What it does | Invocation |
|---|---|---|
| `project-orchestrator` | The top-level, beginner-facing navigator: takes a non-developer from a vague idea to a shipped product. Detects the current lifecycle stage (reads `docs/project-state.md` + inspects the repo), routes to the owning stage skill by name, turns every technical decision into one plain-language business question, and records each dated decision in `docs/project-state.md`. Keeps a human as the approval/merge gate on every irreversible step — composes `ai-sdlc-operating-model`'s stage-gate map (cited, never copied), `change-classification-gate`, `human-approval-boundary`, `agent-authorization-matrix`. Defers the requirements interview to `requirements-gathering-facilitator` and team-policy authoring to `ai-sdlc-operating-model`. | auto + manual |

Phase 1 — AI engineering operating-discipline pack, under `.claude/skills/<name>/`
(full detail: [`docs/skills-catalog.md`](docs/skills-catalog.md)):

| Skill | What it does | Invocation |
|---|---|---|
| `agent-startup-context-gate` | Verifies repo identity and loads governing context before any work; halts when the location can't be verified (a path that exists is not proof it's the right repo); Git identity set/verify + pre-commit identity hook stop owner-identity commits; shared local-resource coordination reference. | auto + manual |
| `source-of-truth-reconciler` | Resolves conflicts between instructions, docs, code, tests, and memory by evidence-cited precedence; surfaces every assumption. | auto + manual |
| `change-classification-gate` | Classifies a change before work → validation floor + approval path; locks scope to the approved class. | auto + manual |
| `human-approval-boundary` | Halts for explicit approval before schema, RLS/security, prod-data, secrets, deploy, billing, or destructive work; stops when security impact is unclear. | auto + manual |
| `reviewable-diff-discipline` | Keeps diffs small and intentional; stages exact files only; staged set must equal declared intent. | manual only |
| `ai-closeout-reporter` | Terminal closeout report with a mandatory "intentionally not done / omitted" section — scope reductions are never silent; live read-back for every GitHub/remote-change claim in ALL status reports (missing or negative read-back = UNVERIFIED). | auto + manual |
| `skill-usage-ledger` | Emits the six-field record of which Aegis skills a task used, each bound to its skills-manifest SHA-256, for pasting into a PR description or ledger; writes nothing itself. | auto |
| `aegis-feedback-tracker` | Keeps the Aegis improvement tracker automatically: a cited, append-only log of process problems and what worked, with its anonymized copy, time log and owner-questions record; asks once per session before the first write, shows each entry first, and leaves saving and sharing to the delivery route and the owner. | auto |
| `agent-failure-recovery` | Preserve-first recovery from broken git/tree state; destructive cleanup only with backup + explicit approval. | **manual only** |
| `agent-instruction-consolidator` | Aligns CLAUDE.md / AGENTS.md / Cursor / Copilot instruction files to one canonical source with rule-preservation proof. | **manual only** |
| `complete-project-checkpoint` | Owner instruction 6560045180 (beyond roadmap; joins this family). Finish existing authorized finite work and save a complete project checkpoint for a fresh chat: drain finite agents AND processes to terminal evidence; reconcile late results; preserve the complete known queue, responsibilities, models, workflow, authority, decisions, technical state, schedules, evidence and documented operational knowledge with FULL/BOUNDED/NOT-READ limits; emit an immutable generation plus readback and an exact-bound resume card. Never an emergency stop, skill-authoring request, handoff design or startup restore; grants no authority. | **manual only** |

Phase 1.5 — AI-SDLC governance completion (roadmap #261/#268/#279/#280, plus #266 under
D69 plus the two plan-stage skills under the external owner decision OD-6 (beyond-roadmap, no repository D-number); completes the category-08 layer Phase 1 started — composes the Phase 1 skills, never
restates them):

| Skill | What it does | Invocation |
|---|---|---|
| `ai-sdlc-operating-model` | End-to-end human+agent lifecycle contract: named stages with entry/exit gates, per-stage authority (human / agent / agent-with-approval), enforcing skill per stage, failure routing, learning loop; grounded in observed PR practice with a gap list. | auto + manual |
| `agent-authorization-matrix` | Deny-by-default action × context matrix of standing agent authority — merge to protected branches requires a named human always; auto-merge arming is forbidden to agents (armed state re-checked after every push); approval scope/expiry semantics; proposal-first. | **manual only** |
| `agent-memory-governance` | Persistent-memory WRITE/TRUST/HYGIENE rules: confirmed durable facts with provenance and absolute dates, never secrets; remembered repo/PR state verified against live git/gh before acting; disposition-approved cleanups. | **manual only** |
| `agent-governance-audit` | Audits one AI-assisted change's process compliance from primary evidence (PR timeline incl. who armed auto-merge, commits, CI runs): per-control PASS/FAIL/UNVERIFIABLE verdicts; closeout claims cross-checked; missing evidence is never a PASS. | auto + manual |
| `ai-task-decomposer` | (D69, #266) Splits a broad goal, epic or approved spec into ordered, PR-sized tasks: one intent each, an observable done criterion with its evidence, likely files or layers, a provisional change class, risks, dependencies and approval flags; unknowns become spikes or owner questions. Plans only; starts nothing and edits nothing. | auto + manual |
| `plan-of-record-author` | (external owner decision OD-6, 2026-10-25; beyond-roadmap) Turns a request or owner directive into ONE plan-of-record artifact package before implementation: objective/why, blast radius and paths, five-question necessity/reuse, scope + protected-path/authority map, acceptance criteria, executable fail-before/pass-after closures, surfaced owner decisions, verification/re-base and non-circular evidence bindings. Never implements and never approves its own plan; hands the captured revision to an independent plan auditor. | auto + manual |
| `plan-audit-reviewer` | (external owner decision OD-6, 2026-10-25; beyond-roadmap) Independently audits a captured plan-of-record revision: completeness, feasibility, authority/boundary, count/protected-path coherence, acceptance observability, closure fail-before validity and owner-decision disclosure. Returns ACCEPT or REVISE/REJECT (Stage-B vocabulary) with a minimal fix list bound to the exact captured revision hash; never authors or self-approves; findings are backlog input only. | auto + manual |

Phase 2 — core architecture & engineering pack:

| Skill | What it does | Invocation |
|---|---|---|
| `domain-modeler` | Domain model from requirements/code — language, bounded contexts, aggregates with invariants; hard "do not code yet" gate at the end. | auto + manual |
| `architecture-designer` | Inspects the CURRENT architecture first, then component/dependency/data-ownership maps, tradeoffs, ADR draft, and an incremental migration plan. | auto + manual |
| `adr-writer` | Architecture Decision Records with honest alternatives, consequences, operational impact, mandatory rollback/reversal plan and review date. | auto + manual |
| `docs-first-implementer` | Pins the exact installed library version (lockfile), reads version-matching docs before coding, verifies with real commands; declares uncertainty instead of guessing. | manual only |
| `tdd-engineer` | Strict red-green-refactor: confirms each test fails for the intended reason before the minimal implementation; reports exact commands and results. | manual only |
| `systematic-debugger` | Reproduce → reduce → isolate → fix one thing → verify → prevent; prediction-tested hypotheses, single-variable fixes, regression test kept. | manual only |
| `code-reviewer` | Reviews actual diffs only — severity-ranked findings with file:line evidence and remediation; no diff, no review. | auto + manual |
| `code-simplifier` | Behavior-preserving simplification with the suite green before and after every move; coverage gate; restraint ("not done" list) is a deliverable. | **manual only** |
| `principal-code-analyst` | Subsystem-level strategic analysis laddering code findings to architecture, security, cost; risk register + small-step remediation with validation signals. | auto + manual |
| `full-codebase-auditor` | Whole-repo audit with inventory-first coverage; findings filed as confirmed / likely / hypotheses / missing information. (Skill = procedure; same-named subagent composes it.) | auto + manual |
| `validation-boundary-designer` | (G3, #37/#38/#141/#157) Designs where validation lives at each boundary (API, command, form, database, integration): per-boundary schema choices, non-negotiable invariants with named enforcement points, database constraint backstops. Designs; writes and reviews no code. | auto + manual |
| `observability-by-design` | (G3, #22) Designs the telemetry contract: per-component logs/metrics/traces, correlation-ID scheme, bounded metric sets, redaction composed by reference to `sensitive-disclosure-guard`. Designs; instruments nothing. | auto + manual |
| `layered-architecture-enforcer` | Enforces an existing layered/hexagonal architecture: real layer map, cross-layer violations, smallest compliant change and verification; read-only. | auto + manual |
| `dependency-direction-guard` | Derives the real import graph, finds cycles/inversions/feature coupling/platform leaks, states allowed direction, ranks minimal fixes and records exceptions; read-only. | auto + manual |
| `interface-first-designer` | Designs contracts before internals: callers/constraints, interfaces/adapters, compatibility/versioning, test doubles and ordered migration; stops before implementation. | auto + manual |
| `data-flow-diagrammer` | Produces a trustworthy data-flow diagram: sources/sinks/stores/transforms/side effects, trust boundaries, assumptions and unverified elements labeled; documentation-only. | auto + manual |
| `concurrency-race-reviewer` | Reviews interleaving operations for lost updates, double-create, check-then-act and retry duplicates; proposes serialization/idempotency/locking fixes with tests; review-only. | auto + manual |
| `state-machine-modeler` | Model state machines: states, events, guards, side effects, terminal states, retry/compensation edges and invalid-transition handling before code hardens the wrong lifecycle. | auto + manual |
| `transaction-scope-designer` | Design transaction scope across tables and services: atomic vs staged writes, isolation, lock order, retries, idempotency and compensation. | auto + manual |
| `cqrs-read-model-designer` | Design CQRS read models: split decision, projections, rebuild/backfill and the consistency contract between writes and reads. | auto + manual |
| `configuration-architect` | Design config layers: build/runtime/tenant/user precedence, validation, ownership, secret references, drift detection and migration. | auto + manual |
| `extensibility-boundary-designer` | Design extensibility boundaries: extension points, plugin contracts, capability limits, versioning, isolation and failure containment. | auto + manual |
| `application-layer-pattern-advisor` | Decide application-layer patterns: when adapters, facades, repositories, service objects or use-case layers earn their cost, and where they belong. | auto + manual |
| `technical-debt-classifier` | Classify technical debt with a ledger: type, evidence, interest, principal, owner, priority and reversal cost, ranked for decisions. | auto + manual |
| `modernization-cutover-planner` | Plan incremental modernization cutover: migration sequence, dual writes/backfill, cutover gates, rollback points and decommission. | auto + manual |
| `architecture-fitness-function-designer` | Design architecture fitness functions: measurable rules for dependency direction, coupling, layering and latency with budgets and owners. | auto + manual |
| `architecture-spike-planner` | Plan timeboxed architecture spikes: question, hypotheses, timebox, evidence, exit criteria and the resulting decision. | auto + manual |
| `graphql-boundary-reviewer` | Review GraphQL boundaries: schema ownership, resolvers, authorization, pagination/depth limits, batching, caching and tenant scoping. | auto + manual |
| `outbound-integration-adapter-designer` | Design outbound integration adapters: provider contract, mapping, timeouts/retries, idempotency, circuit breakers, signing and pinning. | auto + manual |
| `edge-function-designer` | Design edge functions: boundary auth, environment validation, timeouts, cold-start/concurrency, retry/idempotency, logging and platform limits. | auto + manual |

Phase 3 — SaaS & tenant isolation pack:

| Skill | What it does | Invocation |
|---|---|---|
| `saas-platform-architect` | Platform structure: per-component pooled/siloed/bridge decisions with named isolation mechanisms, control-plane/data-plane split, capability inventory, rollout plan with per-step rollback. | auto + manual |
| `tenant-modeler` | Tenant semantics: definition, hierarchy, membership-as-entity (roles on membership), invitations, ownership, and a lifecycle state machine with per-state access/data/billing/jobs posture. | auto + manual |
| `tenant-isolation-reviewer` | Reviews real systems for cross-tenant leakage across all 15 surfaces (identity → audit, incl. AI retrieval); evidence-cited findings, isolation test matrix, negative tests, honest not-inspected list. | auto + manual |
| `multi-tenant-data-architect` | Per-store tenant scoping decisions (incl. caches, search, vector stores), server-derived tenant-context propagation, ownership map, expand→contract migration with verification and rollback. | auto + manual |
| `authorization-matrix-designer` | Deny-by-default roles × permissions × resources matrix, object-level rules, enforcement-point map, brokered support access, grant ceilings, role/resource inheritance, tenant-defined custom roles, negative tests, additive role migration. | auto + manual |
| `plan-entitlement-architect` | Plan × entitlement matrix with one resolution point enforced uniformly on every surface; metering hooks; plan transitions with no silent data loss; grandfathering + rollback. | auto + manual |
| `feature-flag-architect` | The feature-flag SYSTEM: flag store build-vs-buy taught as an owner choice, one internal flag interface, evaluation placement, tenant-safe targeting, the fail-safe mechanism when the flag service is down, kill-switch propagation and flip authority, change audit, flag-debt hooks. Designs; writes nothing. Pinned ≠ `feature-flag-rollout-strategist` (one change's rollout). | auto + manual |
| `audit-log-architect` | Audit event taxonomy, versioned record schema, append-only integrity with explicit write-failure policy, retention/redaction, tenant-scoped access, negative tests. | auto + manual |
| `saas-cost-architect` | Bill-grounded cost drivers, per-tenant attribution (or admitted overhead), distribution-based unit economics vs revenue, exposure math, guardrails with observe-first rollout. | auto + manual |
| `api-event-architect` | External API/event contracts: credential-derived tenant context, idempotency, per-operation request/response schemas, per-tenant/plan rate limits, versioning with dual-run deprecation, tenant-scoped signed webhooks. | auto + manual |
| `tenant-provisioning-designer` | (G4, #57) Designs the tenant-creation workflow: entry paths, idempotent creation, first-owner assignment, seed data, failure rollback, lifecycle handoff. Designs; creates nothing. | auto + manual |
| `membership-invitation-designer` | (G4, #58) Designs the membership-invitation workflow: single-use tokens, identity binding, seat checks, spam limits, re-invite/bulk paths, audit hooks. Designs; sends nothing. | auto + manual |
| `subscription-lifecycle-designer` | (Batch 2, #61) Designs the subscription lifecycle as an explicit state machine: states/transitions, entitlement per state, proration, dunning and grace, cancellation timing, reactivation, grandfathering and idempotent transitions with rollback; design-only. | auto + manual |
| `user-preference-architect` | (Batch 2, #67) Designs per-user preferences with precedence: preference taxonomy and defaults, single user -> tenant -> global resolution, tenant-policy ceilings and non-overridable controls, typed storage, migration and rollback; never entitlements. | auto + manual |
| `export-pipeline-architect` | (Batch 2, #76) Designs the tenant-data export pipeline: requester authority and tenant scope, async job/status model, field-level redaction, expiry and secure delivery, audit evidence and partial/failed export handling; designs, does not implement. | auto + manual |
| `demo-tenant-safety-designer` | (Batch 2, #80) Designs demo-tenant safety: demo-vs-production separation of identity/data/secrets/infrastructure, synthetic seed policy, mutation guardrails, access limits, reset and expiry, misuse monitoring and conversion-to-real rules; designs only. | auto + manual |
| `saas-offboarding-architect` | (Batch 2, #83) Designs ordered user/tenant offboarding: trigger/actor matrix, revoke non-owner access first (the last owner's authority only after a verified successor/executor), then export/retention/deletion, billing close and ownership transfer, with legal-hold exceptions, reversible vs irreversible steps and per-step audit evidence; designs only. | auto + manual |
| `saas-localization-architect` | (Batch 2, #86) Defines localization system boundaries: localizable dimensions and their owners, locale negotiation and fallback precedence, translated content vs runtime formatting, currency/date/number rules, tenant- and locale-safe cache keys and a test matrix; no UI implementation. | auto + manual |
| `saas-timezone-architect` | (Batch 2, #87) Defines the timezone contract: time-bearing data/job inventory, UTC instant vs local-intent storage, tenant/user zone precedence, DST and ambiguous-time handling, reminder uniqueness, reporting cutoffs, migration and audit trail; design-only. | auto + manual |
| `import-pipeline-architect` | (Batch 5, #75/#150) Design the tenant-data import pipeline as staged contracts: inspect source and target, map columns with validation, define preview/review/confirm semantics and authorization, handle partial failure with per-row recovery and reversal, dedupe/idempotency, status tracking and audit evidence, tenant isolation of imported rows, and a test plan mirroring the export pipeline. | auto + manual |

Phase 4 — security, RLS & supply-chain pack:

| Skill | What it does | Invocation |
|---|---|---|
| `threat-modeler` | Design-time threat model: assets/actors/trust-boundaries, STRIDE per boundary, abuse cases, exploit-path-gated severity, mitigations mapped to negative tests; consumes tenant/authz outputs instead of re-deriving them. | auto + manual |
| `appsec-implementer` | Implements one NAMED security control test-first — negative test red→green, minimal server-side control, scoped diff, residual risk stated. | **manual only** |
| `multi-tenant-security-tester` | Executable cross-tenant/authorization negative suite: two-tenant fixtures, forbidden-action-denied assertions, positive controls, IDOR/list/mass-assignment/exports/jobs, honest coverage. | manual only |
| `rls-policy-auditor` | Per-command RLS audit/authoring (merges rls-policy-author + rls-negative-test-designer): recursion, unsafe SECURITY DEFINER, broad grants, missing tenant scope, service-role leakage, frontend-derived scope; mandatory negative-test plan; policies delivered as a migration, never run live. | auto + manual |
| `secrets-identity-hardener` | Env classification (catches VITE_/NEXT_PUBLIC_ leaks), moves secrets server-side with a client-bundle-absence proof, rotates leaked credentials, least-privilege service accounts, session/token flags. | **manual only** |
| `supply-chain-security-reviewer` | SLSA-style: lockfile-based dependency set, reachability triage of scanner output, install/build-script and CI compromise paths, SHA pinning, compromise-path-gated severity. | auto + manual |
| `security-pr-reviewer` | Security lens on an actual diff: authz/object-level/tenant-scope, injection, secrets, SSRF, control-weakening detection; exploit-path-gated findings; no diff, no review. | auto + manual |
| `secure-migration-reviewer` | Whole-migration deploy safety: RLS/policy gaps, GRANT widening, unsafe defaults, destructive/irreversible ops, tenant-scoped backfills, lock risk, expand→contract deploy order, rollback; delegates policy text to `rls-policy-auditor`. | auto + manual |
| `static-analysis-reviewer` | Triages SAST/CodeQL/SARIF on first-party code: dedup, confirm-against-code disposition (TP/FP/dup/accepted), five-axis ranking (reachability/exploitability/asset/tenant/business), written suppression policy. | auto + manual |
| `security-regression-harness-designer` | Turns a fixed security/access-control bug into a permanent regression harness: safe fixtures, expected-denial cases, CI placement and retest evidence; design-only. | auto + manual |
| `security-impact-note-author` | Authors a reviewable security impact note: assets/impact, threats, mitigations, tests, rollback, approvals and residual risk, separating verified from assumed; authoring-only. | auto + manual |
| `browser-boundary-reviewer` | (Batch 5, #110, #120) Review a web application browser/origin boundary and security-header policy as one review: inventory every mutating endpoint, form and auth callback; assess cookie attributes and SameSite posture; build the CSRF defense matrix (token, origin check, custom header, SameSite) with bypass paths; produce a header policy table with enforcement point (application vs CDN/proxy) and required values; rank findings with evidence and list what could not be verified. | auto + manual |
| `authentication-flow-reviewer` | (Batch 5, #108) Review authentication as one flow set rather than isolated endpoints: inventory flows and state map, token/session lifecycle and refresh semantics, logout/revocation and re-authentication paths, MFA enrollment/recovery edge cases, SSO/federation and account-linking boundaries, denial/error/audit expectations, and review-only findings with recovery/failure test plan. | auto + manual |
| `security-drift-detector` | (Batch 5, #130) Detect security drift against a recorded baseline: select and record the baseline, compare control by control, classify weakening (removed, narrowed, default-changed), flag ownership findings (unowned), detect undocumented changes and expiry/staleness, attach evidence and an owner/action per finding, and recommend re-baselining; read-only, no live probing. | auto + manual |

Phase 5 — QA, E2E, manual QA & evidence pack (13 canonical + 3 pulled forward from the
QA backlog, roadmap #184/#185/#204, plus QA Tier 1 builds under D68 and the Batch 1
production-safe smoke delivery #188):

| Skill | What it does | Invocation |
|---|---|---|
| `qa-orchestrator` | The QA conductor: one plain entry ("help me test my app"), at most four intake questions, one fixed play (find bugs now / plan tests for a change / pre-release check / set up automated tests) with every skill named in order before starting, absent-skill and manual-only handling through the consumer policy, one bounded fix round, and ONE plain-language report plus, when `docs/project-state.md` exists, one STATE SNAPSHOT row. Runs no app, writes no tests, fixes nothing. | auto + manual |
| `export-qa-strategy-designer` | Export QA strategy: staged contracts, dataset/edge coverage, partial-failure recovery, idempotency, tenant isolation, expected-result evidence; design-only. | auto + manual |
| `import-qa-strategy-designer` | Import QA strategy: staged contracts, dataset/edge coverage, partial-failure recovery, idempotency, tenant isolation, expected-result evidence; design-only. | auto + manual |
| `qa-strategy-architect` | Product-level QA strategy: ranked risk inventory → cheapest-reliable-layer decisions, explicit automation/manual split, evidence per change class, CI gates, ownership. | auto + manual |
| `test-plan-designer` | Per-change test plan: risk-traced items with layer/data/environment, objective entry/exit criteria, named artifacts and CI placement, explicit out-of-scope list. | auto + manual |
| `test-coverage-mapper` | Coverage audit: surface inventory first, maps tests by reading assertions (theater ≠ coverage), risk-ranked gaps with cheapest fill layer, honest not-inspected list; reads mutation reports as gap evidence. | auto + manual |
| `qa-automation-architect` | Automation blueprint: tools per layer with rationale, structure/fixtures/auth-state, parallel-safe isolation, CI tiers with bounded logged retries, per-layer timeout policy, flake policy, migration steps. | auto + manual |
| `playwright-e2e-engineer` | Critical-journey Playwright specs: role/label locators, web-first assertions, zero sleeps/networkidle, storageState per persona, failure traces, honest run reports. | **manual only** |
| `clickthrough-test-engineer` | Pre-planned interactive walkthrough of a running app (forms with invalid input, dialogs, permissions, states, console), severity-rated defects with masked evidence, honest coverage. | **manual only** |
| `manual-test-case-creator` | Stranger-executable manual cases: exact data/roles/environment, one observable expected result per step, screenshot checkpoints, verdict rules, cleanup. | auto + manual |
| `screenshot-evidence-planner` | Evidence policy: risk-justified checkpoints, deterministic naming, mandatory pre-storage masking, metadata, storage/retention classes, case/PR/closeout linkage. | auto + manual |
| `vitest-unit-component-engineer` | Vitest unit/component tests: intentional node-vs-DOM environment per file, owned-seam mocks, Testing Library queries, determinism, real run output. | **manual only** |
| `vite-build-qa-engineer` | Build-artifact QA: `VITE_` env classification, dist-level secret proof, build/preview parity (base, deep links, modes), bundle budgets, sourcemap policy. | **manual only** |
| `flaky-test-detective` | Classify → reproduce with counts → fix ONE cause → prove stability; no retries/sleeps/weakened assertions; product races routed as product bugs; quarantine with owner/ticket/expiry. | manual only |
| `test-data-architect` | Test-data design: read-only persona/baseline catalog, per-layer sources, determinism, worker-scoped isolation, synthetic-only PII posture, cleanup + seed evolution. | auto + manual |
| `regression-suite-curator` | Evidence-based promote/retain/demote/retire with written rationale, protected security regressions, enforced quarantine registry, tier-budget fit. | auto + manual |
| `integration-test-designer` | (pulled forward, #184) The layer between unit and E2E: real service/command/DB/auth/permission boundaries, named faked seams, persisted-state assertions, no browser. | auto + manual |
| `api-contract-test-designer` | (pulled forward, #185) Contract verification: provider/consumer roles, schema + error-envelope validation, additive-vs-breaking CI gate, version coverage; design stays with `api-event-architect`. | auto + manual |
| `accessibility-test-harness` | (pulled forward, #204) WCAG-pinned a11y harness: automated scans (baseline+ratchet) AND manual keyboard/focus/contrast/screen-reader checklists; honest about automation limits. | auto + manual |
| `acceptance-criteria-reviewer` | (D68, #226) Reviews EXISTING acceptance criteria: per-criterion TESTABLE / NEEDS-REWRITE / UNTESTABLE verdict (observable outcome, pass/fail threshold, evidence), vague words flagged with suggested rewrites for the author, missing negative/boundary/permission cases listed as gaps, one owner question per unclear item. Edits nothing; the definition-of-done gate (#227) stays with `release-readiness-reviewer`. | auto + manual |
| `test-tenant-provisioner` | (D68, #198) Makes the catalog's test tenants/users exist in a named non-production environment: validate-only drift report by default, apply repairs only marked rows, credentials by variable name, backup-gated grants with inline rollback, production-reach lint. | **manual only** |
| `ci-failure-classifier` | (D68, #214/#215) Classifies a finished CI run from logs it is given: one cause class per failed job (product bug, test bug, missing secret/config, timeout-only, infrastructure, skipped-runtime, indeterminate) with quoted lines and durations; scans green runs for hidden markers. Read-only: fetches, reruns and edits nothing; refuses to mask failures. | auto + manual |
| `visual-regression-test-designer` | (G1, #203) Designs visual/pixel-regression coverage: stable-state capture, baseline/diff, positive snapshot-selection + update review, deterministic rendering. Designs; captures nothing. | auto + manual |
| `exploratory-charter-designer` | (G1, #228) Designs timeboxed exploratory-testing charters: mission, risks, personas, data, entry paths, note/evidence conventions. Designs; executes nothing. | auto + manual |
| `mobile-journey-test-designer` | (G1, #230) Designs mobile-journey QA: critical journeys × breakpoints/touch/dialogs/navigation/orientation/keyboard/safe area, device+data matrix, evidence composition. Layout stays with `mobile-viewport-craft`. | auto + manual |
| `role-coverage-test-designer` | (G1, #229) Designs role-coverage QA: role × surface allowed-path matrix, interface-consistency deltas across roles, layer-mapped coverage with persona data and execution handoffs. Designs; executes nothing. | auto + manual |
| `property-based-test-designer` | (G2, #194) Designs property-based test coverage: domain invariants per target, bounded generator domains with shrinking, counterexample triage, runner handoff. On-demand specialized coverage. Designs; writes and runs no tests. | auto + manual |
| `production-safe-smoke-tester` | Designs production-safe smoke checks: read-only probes only, pre-seeded isolated/disposable-tenant fixtures only (no real customer data), forbidden operations, stop/escalation and explicitly unexercised areas; execution delegated, and any write is not a smoke check (separate explicit authorization required). | auto + manual |
| `defect-triage-facilitator` | (Batch 5, #224/#225) Facilitate consistent defect reporting and triage: complete the bug report (repro steps, expected vs actual, environment, evidence, suspected area), rank defects by severity, frequency, customer impact, security and release risk with explicit rationale, assign one owner and next action per decision, and route security/release-risk findings; refuses invented facts and fixes. | auto + manual |

Phase 6 — cloud, DevOps, reliability & release pack (`rollback-strategy-designer`
merged into `rollback-runbook-author` per reconciliation §3; expansion builds under D71):

| Skill | What it does | Invocation |
|---|---|---|
| `cloud-architecture-decider` | Cloud-neutral platform decision: nine-axis requirements record, provider-neutral logical architecture, isolation/compliance hard filters before scoring, managed platforms compared side by side with hyperscalers, one recommendation and one owner question, managed-vs-self-hosted with the operational bill, exit costs and reopen triggers. | auto + manual |
| `azure-saas-architect` | Maps a decided logical architecture to provider-idiomatic Azure: Entra ID/managed identities/OIDC, VNets + Private Link, per-store tenant isolation, compute by team maturity, Azure Policy/Defender posture, Bicep/Terraform, tag-keyed cost controls; SKU/limit/price claims become verification items. | auto + manual |
| `aws-saas-architect` | Maps a decided logical architecture to provider-idiomatic AWS: Organizations/SCPs, IAM roles + OIDC, VPC/PrivateLink, per-store tenant isolation, compute by team maturity, Security Hub/GuardDuty posture, Terraform/CDK, cost-allocation tags; quota/type/price claims become verification items. | auto + manual |
| `iac-reviewer` | Review-only IaC audit with blast radius first: destructive replaces, public exposure, IAM width deltas, secrets in code and state, tenant-isolation impact, drift, pinning, cost flags; never applies or runs plan against live backends. | auto + manual |
| `ci-pipeline-architect` | Pipeline stage graph with blocking semantics and a latency budget, CI secret governance (OIDC over stored keys, fork-PR posture), artifact provenance, promotion gates with named humans, branch-protection alignment; composes qa-automation-architect tiers. | **manual only** |
| `release-readiness-reviewer` | Evidence-based ship/no-ship gate: every dimension cites a verifiable artifact or is MISSING; CI evidence pinned to the release SHA; unknown = No-Go with the evidence that flips it. (Skill = procedure; same-named subagent composes it.) | **manual only** |
| `rollback-runbook-author` | Rollback strategy + stranger-executable runbook in one artifact: decision criteria with time-box, per-layer primitives in order, bad-window data repair, rehearsal log and staleness triggers; authors only, never executes. | auto + manual |
| `observability-operator` | Hands-on observability: structured redacted instrumentation, truthful health checks, alerts with severity/owner/runbook-link/justified threshold, query-verified claims, silences only with owner+expiry. | **manual only** |
| `slo-reliability-architect` | Journey-derived SLOs: symptom-based SLIs with measurement points, error budgets in user units, burn-rate paging with cause-alert demotion, budget policy with consequences, per-tenant reliability views. | auto + manual |
| `incident-response-runbook` | Incident machinery: one-minute severity ladder, IC/comms/ops roles, triage to decision points, containment invoking the rollback artifact by reference, tenant-aware comms, blameless postmortem where every finding lands as a test/alert/fix or owned risk. | auto + manual |
| `database-backup-verifier` | (D71, #253) Proves per store that a usable backup exists: read-only evidence mode checks exists, non-empty, current against the RPO (recovery point objective), retained, encrypted and off-account copy; drill mode restores only into a new non-production scratch target after approval of the exact plan with its estimated cost, checks row-count and checksum parity and restore time against the RTO (recovery time objective), then deletes the copy; flags database dumps in the repository history; credentials by variable name. | **manual only** |
| `resilience-architecture-reviewer` | (D71) Reviews how a system survives failure: per-dependency timeouts, retry budgets, circuit breakers, bulkheads and graceful degradation; single points of failure and zone/region redundancy; failover tested only with a dated drill record; disaster-recovery (DR) fit of the backup design against recovery time and recovery point objectives (RTO/RPO); a game-day plan for a person to run. Runs no fault injection; backup evidence goes to `database-backup-verifier`. | auto + manual |
| `cloud-security-baseline-reviewer` | (D71, Phase 6 expansion) Reviews a CONFIGURED cloud account, subscription or managed platform project (AWS, Azure, Google Cloud, Vercel, Supabase) against a named baseline, control by control: MET / GAP / UNVERIFIED from cited evidence the user exports; missing evidence is never MET. Reads only what it is given, calls no cloud interface, never prints a secret value, changes nothing. | auto + manual |
| `environment-parity-reviewer` | (D71, #244 + #246) Parity matrix across local, CI, preview, staging and production: runtime and dependency versions, variable names and non-secret values, flag defaults, database version and extensions, sandbox versus live provider modes, auth callbacks, build mode, region, time zone, data shape. Each difference INTENDED (documented), ACCIDENTAL or UNKNOWN with evidence and a fix owner; drafts the required-configuration manifest and fail-fast startup validation. Never reads secret values; connects to nothing. | auto + manual |
| `branching-strategy-designer` | (Batch 5, #236) Design and record a repository branching and release flow: choose trunk-based or branch/release branching with alternatives and rejected options, define branch naming/protection/review rules, merge method and queue, release and hotfix flow, migrate from the current model with safe defaults and risks; refuses to change repository settings or invent team constraints. | auto + manual |

Phase 7 — AI security & LLM systems pack (current family-8 count **16** = historical D6 row **14** [v4's 10 + 4 OWASP LLM Top 10 gap additions] + `ai-human-in-the-loop-designer` under D70 + Batch 5 `retrieval-engineering-designer`). Anchored to the OWASP Top 10 for LLM Applications (2026),
re-anchored on 2026-09-26 from the 2025 edition D6 cited; IDs below are 2026
IDs (the renumbering crosswalk is in `ai-threat-modeler`'s threat catalog). These
skills **compose** the shipped tenant/security/cost/governance packs rather than
re-deriving them. **LLM04** is extend-existing (the shipped
`supply-chain-security-reviewer` was extended to models/datasets/adapters);
**LLM06** DoS/denial-of-wallet is baked into `ai-cost-guardrail-designer`;
`ai-evaluation-harness` absorbs the AI security test harness:

| Skill | What it does | Invocation |
|---|---|---|
| `ai-threat-modeler` | AI-specific threat model: AI assets + trust boundaries (all untrusted content), per-boundary threats anchored to the OWASP LLM Top 10, abuse cases, exploit-path-gated severity, each mitigation mapped to an owning skill + red-team case; composes `threat-modeler` for the classic surface. | auto + manual |
| `prompt-injection-defender` | Layered injection defense (LLM01): trust zones, the untrusted-content invariant, content/instruction separation, and the primary layer — deterministic action authorization OUTSIDE the model; direct + indirect payloads; red-team suite with SAFE-outcome assertions. | **manual only** |
| `rag-security-architect` | RAG/vector-store security (LLM09): authorization AT RETRIEVAL TIME (never post-filter), per-tenant index scoping, document-ACL propagation, embedding risks (inversion/membership/poisoning/stale-permission); composes `tenant-isolation-reviewer` + `multi-tenant-data-architect`. | auto + manual |
| `agent-tool-safety-guard` | Least-privilege tool access (LLM03): per-tool blast-radius matrix, calling-user authority (no service-account confused deputy), argument validation before execution, approval gates on irreversible actions, tool-chain abuse; composes `human-approval-boundary` + `agent-authorization-matrix`. | auto + manual |
| `llm-output-safety-reviewer` | Output-handling review (LLM10): model output as untrusted data to render/execute/URL/tool/store sinks (XSS/RCE/SSRF/injection/second-order), context-correct encoding, generated-code sandboxing; exploit-flow-gated findings. | auto + manual |
| `ai-evaluation-harness` | Versioned eval dataset (representative + adversarial/red-team + regression), per-dimension graders + thresholds (quality/schema/safety/grounding/injection/latency/cost), CI regression gate; absorbs the AI security test harness; honest real-run reporting. | **manual only** |
| `ai-cost-guardrail-designer` | Consumption guardrails (LLM06 DoS/denial-of-wallet): per-request token caps, tenant-scoped budgets/rate limits, agent loop/recursion bounds, fail-safe degraded mode + kill switch, burn-rate alerts before exhaustion; composes `saas-cost-architect` + `observability-operator`. | auto + manual |
| `ai-governance-risk-reviewer` | AI governance/risk posture: impact-based risk tiering, oversight-to-tier matching, accountable ownership, AI disclosure/consent, model/feature card, obligation→control mapping (EU AI Act tiers, NIST AI RMF) without asserting legal conclusions. | auto + manual |
| `ai-router-architect` | Centralized model-routing layer: one interface, server-side-only credentials, task/cost routing, choke-point cost enforcement, per-call telemetry, resilient fallback + circuit breaker + no-deploy kill switch, idempotent retries; composes `secrets-identity-hardener` + `observability-operator`. | **manual only** |
| `structured-output-validator` | Output-shape contract (LLM10 companion, extended in D42): schema (fields/types/enums/ranges) encoded in TYPES where possible (non-compliant output unrepresentable), the validate-before-use ladder (parse → strict schema → policy/banned-content scan; failures logged as safety evidence + rejected, never silently repaired), semantic checks beyond shape (tenant-scoped ids), bounded shape-only repair-retry; shape-is-not-safety handoffs to `llm-output-safety-reviewer` + `agent-tool-safety-guard`. | auto + manual |
| `sensitive-disclosure-guard` | (NEW, LLM02) Disclosure defense: data-minimization + pre-model redaction of secrets/PII/other-tenant data, output-path echo/bleed checks, log redaction at emission, provider retention/training posture; composes `tenant-isolation-reviewer` + `secrets-identity-hardener`. | auto + manual |
| `model-poisoning-reviewer` | (NEW, LLM05) Training/feedback/ingestion integrity: contributor-trust assessment, poisoning paths, feedback-loop Sybil defense, ingestion-as-truth integrity, provenance/holdout controls; acquire-vs-ingest boundary with `supply-chain-security-reviewer`. | auto + manual |
| `hidden-context-exposure-reviewer` | (NEW, LLM08 Hidden Context Exposure — full scope) Every hidden source the model sees — system prompt, developer instructions, retrieved policy text, tool/function schemas, other directives — reviewed on two axes: no secrets or attacker-useful logic in hidden context AND no security dependence on its secrecy — **hidden context is NOT a security control**; enforcement is deterministic and lives OUTSIDE the LLM; LLM08 severity scale; disclosure-is-harmless framing. | auto + manual |
| `ai-misinformation-guard` | (NEW, LLM07) Grounding in retrieved sources (not memory), citation-to-claim verification, calibrated uncertainty/refusal, fact validation before action, package/API hallucination (slopsquatting) checks, overreliance-aware UX. | auto + manual |
| `ai-human-in-the-loop-designer` | (D70, #285/#286 with #287) Designs how an AI feature's output becomes product state: every AI-originated action sorted AUTONOMOUS / CONFIRM / FORBIDDEN by risk tier, advisory-only by default; for CONFIRM, a pending proposal that is not yet state, a reviewer queue showing the exact change and its sources, approve/edit/reject/expiry, no self-approval, commit through the normal write path, an audit record per decision, consent-fatigue budgets and human-on-the-loop controls. Designs only. | auto + manual |
| `retrieval-engineering-designer` | (Batch 5, GOV-02) Design semantic/hybrid retrieval quality: characterize corpus and query intents, choose a chunking and embedding plan, design dense/lexical fusion and reranking, build the relevance evaluation plan (golden sets, recall/precision, regression gate), analyze failure modes (staleness, ambiguity, poisoning surface) and hand authorization/leakage to the security owner; refuses live tuning or eval execution. | auto + manual |

Edition anchors last checked 2026-09-26; re-check with `framework-edition-tracker`. Anchored to the [OWASP Top 10 for LLM Applications 2026](https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/) (v1.0, 2026-08-03), re-anchored from the 2025 edition by owner decision 2026-09-26.

Phase 7.5 — agentic AI security pack (6 new + 3 extensions). Anchored to the
OWASP Top 10 for Agentic Applications (2026), ASI01–ASI10, per reconciliation
§3 (D7). The Agentic Top 10 **extends** the LLM Top 10: agent systems inherit
every Phase 7 risk; this pack adds autonomy, tool, identity, memory, and
multi-agent risks on top. **ASI08+ASI10 merged** into one
`agent-containment-reviewer` (D7). **Extensions (scoped diffs, not new
skills):** `agent-tool-safety-guard` extended for ASI02 + the tool-side slice
of ASI05 (tool misuse, side-effect limits, code-execution tool class);
`llm-output-safety-reviewer` extended for ASI05 (autonomous generate-and-run
loops, ephemeral sandboxes, NL-to-execution paths);
`supply-chain-security-reviewer` extended again (after D6/LLM04) for ASI04
(MCP servers/manifests, tool/skill registries, plugins, A2A dependencies):

| Skill | What it does | Invocation |
|---|---|---|
| `agent-goal-hijack-defender` | (ASI01) Goal/plan integrity for multi-step agents: pinned goal record outside the model context, principal-only mutation channel, per-step tracing, deviation detection, drift response, per-channel hijack red-team suite; builds on `prompt-injection-defender` (LLM01 owns the vector). | **manual only** |
| `agent-identity-privilege-reviewer` | (ASI03) Agent identity architecture: distinct least-privilege identity per agent, task/time-scoped credentials, delegation chains that attenuate (never amplify), confused-deputy closure, dual attribution (principal + agent); complements `secrets-identity-hardener`. | auto + manual |
| `memory-context-poisoning-reviewer` | (ASI06) Persistent memory poisoning review: write-path trust, validation-before-write, provenance, tenant/user/session scoping at write AND recall, TTL + purge with rollback, recalled memory as data never instructions; distinct from `model-poisoning-reviewer` (LLM05) and `rag-security-architect` (LLM09). | auto + manual |
| `inter-agent-comms-reviewer` | (ASI07) A2A/MCP message security: per-edge mutual authn, end-to-end integrity, replay bounds, confidentiality, topology allowlists, spoofed results; authenticated ≠ trusted — peer messages never re-task or assert authority. | auto + manual |
| `agent-containment-reviewer` | (ASI08+ASI10 merged) Cascade half: blast-radius isolation, bounded upstream trust, circuit breakers, checkpoints/rollback, retry-storm limits. Rogue half: drift baselines, agent inventory/lifecycle, kill switches that SEVER AUTHORITY (credentials revoked, not processes killed); composes `ai-cost-guardrail-designer` + `incident-response-runbook`. | auto + manual |
| `human-agent-trust-reviewer` | (ASI09) Adversarial review of the approval layer: consent fatigue (rate/latency signals), self-reported summaries vs system-verified facts, bundling, urgency manipulation, automation-bias controls; counterpart to `human-approval-boundary`. | auto + manual |

Edition anchors last checked 2026-09-26; re-check with `framework-edition-tracker`.

D42 — CONSTRAIN/CURATE design pack (3 new + 1 extension). Makes the
doctrine's D41 inward-facing pillars real: the DESIGN skills for the AI's own
operating environment — harness (CONSTRAIN), context (CURATE), loop
(CONSTRAIN) — plus `structured-output-validator` extended (CURATE's output
side: type-level policy encoding + the policy/banned-content scan ladder
step). The hard seam is **design-not-review**: these skills PRODUCE the
artifacts the Phase 7/7.5 security clusters REVIEW, and each yields the
attack review explicitly. All three thread the doctrine's VERIFY principle —
*a verifier that cannot fail is theater with an exit code*:

| Skill | What it does | Invocation |
|---|---|---|
| `agent-harness-architect` | (CONSTRAIN) The governed operating environment: ONE server-side mediation point every model/tool call crosses; identity from credentials (never model-supplied), propagated; deny-by-default pre-flight ladder (authenticate → authorize → entitlement → budget → input policy) BEFORE the model runs, each rung fail-closed; CLOSED tool/provider registry; server-side versioned instruction custody; fail-closed audit (cannot-record ⇒ does-not-execute). Builds on `command-gateway-architect`; enforces `agent-authorization-matrix`; attack review yielded to `prompt-injection-defender` + `agent-tool-safety-guard` + `agent-containment-reviewer`. | auto + manual |
| `model-context-designer` | (CURATE) Per-call context curation — a curated diet, not open access: server-side assembly under hard caps with designed degradation; closed input schemas; secret/PII minimization with an explicit persisted-vs-transient split; honest reconstructibility; designed, documented exclusions. ≠ `agent-startup-context-gate` (session-start) / `ai-cost-guardrail-designer` (cap price) / `rag-security-architect` (retrieval authz); poisoning review yielded to `memory-context-poisoning-reviewer`. | auto + manual |
| `agentic-loop-designer` | (CONSTRAIN) Loop shape and bounds: single-shot-vs-agentic as an explicit up-front decision; clamped ceilings; TYPED retryability (policy rejection TERMINAL, never retried; transient retried once on IDENTICAL input under a reproducibility key); honest terminal states incl. the honest empty set — never padded into fabricated output. Consumes `ai-cost-guardrail-designer` caps; runs INSIDE `agent-harness-architect`'s harness; manipulation review yielded to `agent-goal-hijack-defender` + `ai-threat-modeler`. | auto + manual |

Compliance & Governance batch (D9) — ISO 27001:2022 + ISO 42001:2023 + SOC 2,
with NIST AI RMF 1.0 as voluntary companion. Architecture: **one shared
control foundation + framework projections + a crosswalk** — not three
parallel skill sets. The batch **maps controls that largely already exist**
(Phases 3/4 technical controls, the Phase 5 evidence pack, Phase 1.5 +
Phase 7 AI governance) and produces auditor-grade evidence on top. Every
skill encodes the D9 precision flags (SOC 2 = AICPA **attestation**, never
certification; Annex A counts secondary-sourced/conflicting — verify before
citing; ~60–80% overlap = industry estimate) in a Compliance Precision
Rules section:

| Skill | What it does | Invocation |
|---|---|---|
| `compliance-control-foundation` | One framework-agnostic control catalog (access control, crypto, change mgmt, logging/monitoring, incident response, vendor mgmt, risk assessment + AI governance): each control written once with objective, owner, mechanism mapped by name to shipped skills, evidence hook, honest status. | auto + manual |
| `compliance-evidence-collector` | Operating-effectiveness evidence OVER TIME (SOC 2 Type 2's core demand, reused for ISO surveillance): per-control cadence matched to operating frequency, populations for sampling, retention/integrity, window-coverage matrix with holes; never mutates a live evidence store. | auto + manual |
| `statement-of-applicability-author` | The ISO-mandatory SoA serving both 27001 and 42001: per-control include/exclude justified by 6.1.3 risk-treatment traces, controlled-document diffs, licensed-Annex-A-only rows — never reconstructed from memory. | auto + manual |
| `iso-27001-isms-architect` | ISMS clauses 4–10 (incl. Amd 1:2024 climate-relevance check), four-theme Annex A selection via the foundation; headline net-new = risk register, internal audit program, management review cadence; readiness plan, never a certification claim. | auto + manual |
| `iso-42001-aims-architect` | AIMS clauses 4–10 + AI risk assessment (6.1.2/8.2), AI risk treatment (6.1.3/8.3), AI system impact assessment (6.1.4/8.4 — individuals/societies); maps the Phase 1.5 governance pack as operational mechanisms; Annex A counts never stated (sources conflict). | auto + manual |
| `soc2-trust-criteria-mapper` | SOC 2 scoping as ATTESTATION (never certification): system boundary, commitment-driven TSC category selection (Security baseline + optional four), Type 1 vs Type 2 with window feasibility, subservice carve-outs; Type definitions flagged CPA-firm-sourced. | auto + manual |
| `multi-framework-crosswalk` | One control → 27001 Annex A + SOC 2 TSC + 42001 Annex A (+ AI RMF function): edition-pinned, text-in-hand cells only, FULL/PARTIAL(residue) honesty, explicit joint sets — the do-the-work-once engine. | auto + manual |
| `compliance-gap-auditor` | ONE parameterized gap audit vs chosen framework(s): MET/PARTIAL/GAP/UNVERIFIABLE per requirement from cited evidence (missing evidence is never MET), blockers-first remediation order; readiness assessment, never an audit opinion. | auto + manual |
| `ai-lifecycle-risk-manager` | NIST AI RMF GOVERN/MAP/MEASURE/MANAGE operationalized across the AI lifecycle with owners, triggers, and a risk register; voluntary and under revision per NIST (NIST page checked 2026-09-26; reference sheet [`ai-rmf-function-map.md`](.claude/skills/ai-lifecycle-risk-manager/references/ai-rmf-function-map.md) dated 2026-09-24) — never a certification target; companion to `iso-42001-aims-architect`. | auto + manual |

Edition anchors last checked 2026-09-26; re-check with `framework-edition-tracker`.

D13 — library meta / self-application (D18 + D22): the library applies its
own discipline to itself, end to end. All five D13 skills, and the later family-11
addition, are pure review/design skills (verdicts, specs, plans — none edits
anything) → model-invocable.
`skill-quality-reviewer` **composes** `scripts/validate-skills.py` as its
entry gate; `library-diff-reviewer` composes `skill-quality-reviewer` as
its single-skill inner loop (the seam pinned at D18, now owned from both
sides); `skill-usage-instrumenter` produces the evidence package
`skill-deprecation-planner` consumes; `docs-retention-index` (the
DOC-lifecycle twin, D12.4) was banked at the time and has since shipped in
D25, with the SKILL-vs-DOC seam pinned in trigger-evals:

| Skill | What it does | Invocation |
|---|---|---|
| `skill-quality-reviewer` | The judgment layer above the mechanical validator: validator-first gate, then the seven checks it cannot script — trigger quality (trigger-oriented vs merely descriptive), trigger collision against the full shipped corpus (colliding skills NAMED), duplication/extension (the LLM04/ASI04 precedent), eval integrity (boundary cases vs hollow filler), section substance (Stop Conditions that actually refuse), scope discipline, invocation posture. Per-check PASS/CONCERN/FAIL with quoted evidence → ship / revise / reject / make-it-an-extension. | auto + manual |
| `library-diff-reviewer` | Reviews a whole skill-library PR end-to-end: fresh validator evidence pinned to the PR head, registration consistency (placement, post-merge voice, banked-candidate graduation, count arithmetic at every site), collision sweep against the shipped corpus AND in-batch siblings, diff coherence, per-skill quality via `skill-quality-reviewer` as the inner loop → one approve/request-changes verdict; performs no platform action (no merge, no auto-merge arming). | auto + manual |
| `eval-runner-designer` | Designs how the eval corpus would actually EXECUTE — per-case-type semantics (fresh isolated session; refusal cases fire AND refuse), pairwise discrimination scoring, deterministic-vs-LLM-judge assertion routing with `JUDGE_ERROR` honesty, UNRUN-default reporting, cost/sampling tiers, flake policy, advisory-first CI. Design/spec only: never claims a runner exists or that evals pass. | auto + manual |
| `skill-usage-instrumenter` | Designs the usage-evidence layer: invocation signals (auto vs explicit, coarse enums — never prompt content or user identifiers), wrong-fire/correction events, never-fired lists over a stated window, evidence tiers, thresholds naming an action AND consumer, and the rare-but-critical exemption so low usage alone never condemns a safety-net skill. Adds no hooks; edits nothing. | auto + manual |
| `skill-deprecation-planner` | Plans a skill's staged retirement: qualifying trigger (superseded + coverage diff / absorbed / evidenced disuse / defect), reverse-link sweep with a disposition per inbound reference, mark → redirect-window → remove with rollback per stage (squash removal reverts as one ordinary commit), registration rows moved to a retired record. Plan only; every stage is human-approved. | auto + manual |
| `skill-selection-advisor` | Turns a goal into a ranked shortlist of existing shipped skills: roles, fit, order, gaps, manual-only flags and the source revision it read; read-only, never invents, never invokes any skill; flags MANUAL-ONLY skills for the human. | auto + manual |

D12.8 — operational workflow patterns (D21): the 10 evidence-extracted
patterns from the read-only audit of two production multi-agent repositories
([extraction report](docs/research/aegis-workflow-extraction-report.md)) —
the concrete, invocable rules of the
[Zero Trust AI Engineering Discipline](docs/ZERO_TRUST_AI_ENGINEERING_DISCIPLINE.md)
(D16), product-agnostic with identifiers templated as placeholders:

| Skill | What it does | Invocation |
|---|---|---|
| `scoped-approval-register` | Durable immutable grants and appended lifecycle events; derives effective authority from human evidence, expiry, use and invalidation history. Honors existing authorization before transcription, verifies persistence, and composes `human-approval-boundary` for WHERE approval is needed. | auto + manual |
| `standing-approval-and-auto-advance` | Governed anti-approval-fatigue: named-scope standing approval for the mechanical loop, phase-advance only into already-approved phases, per-session restatement, explicit opt-out, reviewer-block path; merge-after-green strictly opt-in (never default); never covers protected-branch merge or arming auto-merge — rationale anchored to the ungoverned-auto-merge incident. | **manual only** |
| `chat-backlog-reconciliation` | Cadenced extraction of chat-only decisions/bugs/backlog into dated repo docs, each item audited against PR/source evidence (completed/partial/active/not-active/unknown); chat "done" caps at unknown without repo proof. | auto + manual |
| `context-co-update-ci-gate` | CI gate failing PRs that touch important paths without a context-map update (declared, reviewable no-op hatch — never silent) + the honest-update protocol (date+SHA stamps, evidence-only status moves, risk notes never deleted without proof); write-back half of `agent-startup-context-gate`. | auto + manual |
| `lane-authoring-guide` | Pre-work, evidence-cited guide per parallel agent lane — lifecycle slice, contracts, per-unit recipe/checklist, explicit "must NOT do" boundary; mutually exclusive lanes; authored at work's BEGINNING (the closeout owns the end). | auto + manual |
| `local-ci-mirror-preflight` | Per-commit CI mirror: derive local equivalents of every PR-triggered check from workflow files, baseline on clean mainline first (separate git worktree), classify failures PR-caused / pre-existing / CI-infra / cannot-determine; declared docs-only path. | manual only |
| `risk-tiered-validation-selector` | Fail-closed classifier: changed files → validation depth (docs-only / fast / full) with never-docs-only + forced-full lists, max-over-files aggregation, diffable rules; routes validation COST where `change-classification-gate` routes APPROVAL. | auto + manual |
| `sharded-validation-with-resume` | Full tier as named functional shards: persisted status (failed ≠ interrupted), resume only past timeout/infra interruptions (never past real failures), empty-or-fail uncategorized catch-shard, ONE aggregate gate as the sole required check. | auto + manual |
| `merge-is-deploy-governance` | Standing governance for merge==deploy platforms: documented reality, PR validation as the authoritative gate, post-merge demoted to verification, branch protection recorded in-repo (human-only changes), stated exposure window, revert-PR rollback with strategy-correct mechanics. | auto + manual |
| `gated-deployment-prompt-template` | Reusable operator prompt for recurring risky ops: placeholders only, hard rules with required inputs, stop conditions with safe halt states, backup-then-verify gating, per-phase smoke expectations, required per-run report, history-index-anchored ETAs; uncited claims labeled "unverified". | auto + manual |

D12.1 — data engineering pack (D23): multi-tenant operational + analytical
data as a first-class discipline; the internal-pipeline-vs-external-contract
seam against `api-event-architect` is pinned both ways:

| Skill | What it does | Invocation |
|---|---|---|
| `schema-evolution-planner` | Staged expand→migrate→contract plans for live-store schema change: per-stage old×new compatibility guarantees, consumer enumeration incl. events and analytics extracts, verification gates, deprecation register, rollback per stage; runbook and safety review handed off. | auto + manual |
| `streaming-event-architect` | INTERNAL event/stream backbone: per-flow stream-vs-queue, keys with honest ordering scope, at-least-once + idempotent consumers ("exactly-once" interrogated), DLQ with owner and replay, retention vs compaction, event-schema compatibility, CDC; external webhooks/feeds stay with `api-event-architect`. | auto + manual |
| `data-quality-monitor-designer` | Data-content checks across six dimensions placed at ingest/transform/serving, each with severity, owner, and block/quarantine/alert-and-pass — never silent auto-fix; per-dataset quality SLAs; wiring handed to `observability-operator`. | auto + manual |
| `operational-vs-analytical-splitter` | Decides which workloads leave the transactional store and how (replica / CDC / materialized views / cache) against owner-stated freshness tolerance, with the one-bad-query escape, a stop-doing list with enforcement, and staged cutover. | auto + manual |
| `warehouse-lake-architect` | Analytical estate design: warehouse/lake/lakehouse by workload and team maturity, zones with contracts, modeling + SCD policy per mart, tenant key mandatory in every zone, PII per lifecycle rules, catalog governance, cost posture. | auto + manual |
| `pii-lifecycle-designer` | Personal-data lifecycle estate-wide: classification, per-store data map incl. logs/caches/vector stores/backups/vendors, minimization, retention with mechanics, propagating erasure with an honest backup stance, re-identification checks, residency. | auto + manual |
| `data-migration-runbook-author` | Operator-executable data-move runbooks: plan + safety review + VERIFIED backup as prerequisites, signal-tuned batching with idempotent resume, per-batch verification with expected outputs, numeric abort criteria naming safe halt states, human-approved no-return points. Authors documents; executes nothing. | auto + manual |

D12.3 — performance engineering pack (D23): these skills design FOR
performance; the D10 pair below MEASURES it (seam pinned both sides):

| Skill | What it does | Invocation |
|---|---|---|
| `profiling-methodology-designer` | Where-does-time-go methodology: attribution level first (low utilization = waiting → off-CPU), measurement conditions with an overhead budget, narrowing loop with stop rule and ruled-out register, handoff map to the narrow tools. Production attach approval-gated; fixes nothing. | auto + manual |
| `query-plan-reader` | ONE query's plan → ranked verdict: dominant cost node, estimate-vs-actual divergence first, sargability rewrites, composite indexes priced in write amplification, tenant/row-security predicate cost read, re-verification at representative volume. | manual only |
| `n-plus-one-detector` | Chatty data-access patterns (N+1, repeated identical, serial awaits, over-fetch) evidenced by per-request counts, fixed by pattern with request-scoped loaders (a tenant-leak boundary), guarded by query-count budgets in tests; refuses the cache-the-storm reflex. | manual only |
| `caching-strategy-designer` | What/where/how-it-stays-correct caching: written consistency envelope per item, invalidation before shipping with backstop TTLs, tenant-qualified keys, stampede and cold-start protection, failure semantics, hit-ratio targets with a removal trigger; authorization results never cached by default. | auto + manual |
| `latency-budget-architect` | End-to-end target → per-hop budgets with closing arithmetic: overhead rows, honest fan-out tail math, timeouts DERIVED from budgets with cascade checks, explicit headroom, the budget-claim review rule; consumes SLO targets, never sets them. | auto + manual |
| `frontend-perf-engineer` | The browser's share: metrics pinned to a device/network class, deletion-first weight audit, splitting with a floor, asset/font strategy, SSR/hydration honesty, evidence-based runtime fixes, bundle-size and metric budgets as CI gates. | auto + manual |

D10 Tier 1 — performance/load validation (D23): the QA roadmap's headline
pair; both MEASURE (pre-release validation counterpart to
`slo-reliability-architect`'s production targets), and neither runs against
production without explicit human approval:

| Skill | What it does | Invocation |
|---|---|---|
| `performance-test-harness` | The measurement instrument: per-surface measured set, environment contract stamped on every result, baselines + variance-derived noise bands (single-run diffs banned), thresholds CONSUMED from budget/SLO owners, CI tiers with advisory→blocking promotion, UNRUN as a first-class status. | auto + manual |
| `load-test-planner` | The traffic plan: workload model from production evidence (write share explicit, arrival model chosen), whale + long-tail tenant mix with the noisy-neighbor scenario judged per-tenant, volumes with skew, load/stress/soak/spike by question, ramps with abort criteria, owner-cited pass/fail. | auto + manual |

D12.2 — product engineering craft (D24; plus the eight Batch-3 frontend
architecture/client-state additions under D110): 13 advisory design/review
skills in two groups — the original five are the API/UX craft INSIDE the
contract that `api-event-architect` owns (craft details, not the contract
itself), and the Batch-3 group covers frontend architecture maps, component
boundaries, route protection, design-token governance, server/client/URL state
and PWA boundaries; all advisory, edit nothing:

| Skill | What it does | Invocation |
|---|---|---|
| `pagination-cursor-designer` | The pagination MECHANISM inside a contract: cursor (keyset) vs offset with drift/deep-page costs stated, opaque versioned cursor (sort key + tiebreaker), strict total ordering, page-size bounds, honest end signaling, the tenant/permission predicate bound server-side (a cross-tenant paging boundary), surface pattern chosen. | auto + manual |
| `error-taxonomy-designer` | The error MODEL: a finite taxonomy with stable machine codes, one envelope (code/message/details/correlation-id/retryable), an honest client-vs-server-vs-retryable split, actionable messages, ONE exception→taxonomy boundary, and a disclosure rule keeping stack traces/internals/PII out. | auto + manual |
| `edge-state-ux-designer` | The per-view non-happy-path state matrix: the three distinct empties (first-run/filtered/error), honest loading (skeleton vs spinner, delay threshold, optimistic rollback), error placement by blast radius, partial failure, refetch/offline, forbidden-not-empty. Renders `error-taxonomy-designer`'s codes. | auto + manual |
| `notification-webhook-ux-designer` | The human-facing UX of notifications (channels, per-category preferences, digest/dedup noise control, read-state, opt-out that works) and developer webhooks (delivery log, test-send, replay, secret rotation with an overlap window); the delivery CONTRACT stays with `api-event-architect`. | auto + manual |
| `mobile-viewport-craft` | Mobile/responsive viewport correctness: content-driven breakpoints, touch-target sizing, safe-area/notch, the 100vh→dvh/svh/lvh fix, input/keyboard behavior, hover-absence and gestures, wide-table reflow; page WEIGHT stays with `frontend-perf-engineer`. | auto + manual |
| `frontend-architecture-mapper` | (Batch 3, #161) Maps an existing frontend before change: route/layout/provider tree, state owners, data hooks, permission gates and shared-UI boundaries, with risks, assumptions and a verification plan; design-only. | auto + manual |
| `component-boundary-designer` | (Batch 3, #162) Designs component boundaries and ownership: page/container/feature/shared/primitive layers, props/events/context contracts, dependency direction, abstraction-vs-duplication rule, violations and migration; design-only. | auto + manual |
| `route-protection-designer` | (Batch 3, #164) Designs consistent route protection: per-route auth/role/onboarding/admin gates, server enforcement as source of truth, explicit redirect/denied/deep-link behavior and negative tests; design-only. | auto + manual |
| `design-system-token-governor` | (Batch 3, #163) Governs design tokens: semantic taxonomy (color, spacing, typography, state, theme), naming rules, one source of truth and export pipeline, theming/dark-mode contract, drift-proof migration and change governance; design-only. | auto + manual |
| `server-state-architect` | (Batch 3, #167) Designs the client contract for server data: query-key taxonomy, cache/invalidation and stale-time policy, optimistic updates with rollback, retries, loading boundaries and SSR/hydration; design-only. | auto + manual |
| `client-state-boundary-reviewer` | (Batch 3, #168) Reviews where UI state lives: classifies state as local/shared/URL/server-cache/persistent and flags over-globalization, duplication, derived-state drift, hydration and persistence risks with file evidence; review-only. | auto + manual |
| `url-state-architect` | (Batch 3, #169) Designs URL state: which filters/tabs/search/sort/pagination/dialogs belong in the URL, a versioned schema, serialization, defaults/canonicalization, untrusted-input validation, history and privacy rules; design-only. | auto + manual |
| `pwa-boundary-reviewer` | (Batch 3, #176) Reviews PWA boundaries: service-worker registration/scope, per-class cache strategy, update/activation flow, offline fallback, install prompt, push boundary, cached-data security and production-only behavior; review-only. | auto + manual |

D12.5 — PM / product-engineering interface (D24): the engineering/PM
boundary. Two hard seams pinned both ways in trigger-evals —
`product-spec-writer` ≠ `adr-writer` (product spec vs architecture
decision) and `sunset-deprecation-communicator` ≠
`skill-deprecation-planner` (product-feature sunset vs library-skill
retirement):

| Skill | What it does | Invocation |
|---|---|---|
| `requirements-gathering-facilitator` | Elicits requirements BEFORE a spec: separates the problem from stakeholders' solutions, draws out users/jobs and the current workaround, surfaces the implicit (assumptions, non-goals, constraints), reconciles conflict to a decider; produces a confidence-marked brief that feeds `product-spec-writer`. Facilitates; does not decide. | auto + manual |
| `product-spec-writer` | The PRODUCT spec: problem/job, goals and explicit non-goals, scenarios, functional requirements with TESTABLE acceptance criteria, edge/error behavior + repeated-request outcomes per state-changing action, rollout intent + success metrics, open questions, and a completeness check before the spec is called ready (who can see what, one person in several organizations, statuses and links, time rules, linked records, what each channel reveals, devices; brief constraints and sources carried over). Pinned ≠ `adr-writer` (a product spec is not an architecture decision record). | auto + manual |
| `roadmap-under-uncertainty-planner` | Plans nonbinding Now/Next/Later horizons using confidence, dependencies and learning goals. Readiness and horizon movement neither create nor cancel human commitments; composes `roadmap-to-commitments-translator` for evidenced commitment decisions. | auto + manual |
| `prioritization-frame-picker` | Picks the RIGHT prioritization frame (RICE/WSJF/value-effort/Kano/MoSCoW) instead of defaulting, marks input reliability, refuses false rigor (buckets + a sensitivity check), and pulls must-dos out of the value formula. Ranks; sequencing over time is `roadmap-under-uncertainty-planner`'s. | auto + manual |
| `feature-flag-rollout-strategist` | The ROLLOUT strategy: flag classified by purpose, progressive stages with advance/rollback criteria, sticky targeting, guardrails + a tested kill switch, a fail-safe default, flag-debt removal. Pinned ≠ `plan-entitlement-architect`/`authorization-matrix-designer` (entitlement/permission) and ≠ `ab-test-designer` (experiment). | auto + manual |
| `sunset-deprecation-communicator` | Sunsetting a PRODUCT feature/API to users: rationale, impact, migration path, a firm timeline, an escalating multi-channel comms plan, grandfathering, and a tombstone (not a silent 404). Pinned ≠ `skill-deprecation-planner` (retiring a library SKILL) and ≠ `api-event-architect` (standing policy). | auto + manual |

D12.6 — growth / analytics engineering (D24): user-facing product
analytics, distinct from system telemetry. The two three-way seams pinned
in trigger-evals — `event-schema-architect` ≠ `api-event-architect` ≠
`streaming-event-architect`, and `product-analytics-instrumenter` ≠
`observability-operator` ≠ `skill-usage-instrumenter`:

| Skill | What it does | Invocation |
|---|---|---|
| `event-schema-architect` | The ANALYTICS event schema/tracking plan: naming taxonomy, typed properties, global properties, identity stitching, a registry as source of truth, additive versioning, PII minimization. THREE-way seam pinned ≠ `api-event-architect` (external contract) ≠ `streaming-event-architect` (internal pipeline). | auto + manual |
| `funnel-definition-designer` | Rigorous funnel/conversion/retention definition: steps from real events, a counting model with a pinned denominator, a stated window, order semantics, attribution, and WHERE-not-WHY discipline (causes need an experiment). Consumes `event-schema-architect`; ≠ `ab-test-designer`. | auto + manual |
| `ab-test-designer` | Designs AND reads experiments: falsifiable hypothesis, one primary metric + guardrails, power/sample-size from a practical MDE, a fixed horizon (no peeking), sticky assignment; readout with CIs, multiple-comparison/SRM/Simpson's/novelty checks, ship/kill/iterate with residual uncertainty. Pinned ≠ `feature-flag-rollout-strategist`. | auto + manual |
| `product-analytics-instrumenter` | The product-analytics INSTRUMENTATION: client-vs-server capture, identity at capture, consent-gating + PII minimization at the source, capture reliability, de-dup, tracking QA. THREE-way seam pinned ≠ `observability-operator` (system telemetry) ≠ `skill-usage-instrumenter` (library usage). | auto + manual |

Optional design-iteration addition (owner instruction 2026-10-20; not a new family):

| Skill | What it does | Invocation |
|---|---|---|
| `ux-design-iteration` | Runs optional bounded design iteration before implementation: one up-front A/B choice, evidence-backed brief, end-to-end story, meaningfully different flows, smallest interactive prototype, independent rendered-UI review, per-evaluation records, disposition/retest, readiness/false-completion gate and reviewed handoff. Composes the nearest owners; advisory: it returns the iteration records to the host/user or project state owner for persistence, and does not write project artefacts, run commands, launch browsers or use the network; any persistence is performed by the host/user or state owner. | auto + manual |

D123 — UX/UI design conductor addition (scope decisions recorded under the standing decision protocol, D-15/D-16/D-17; one skill in family 14, no new family):

| Skill | What it does | Invocation |
|---|---|---|
| `design-orchestrator` | The design conductor: one plain-language door after the design path guide's steps 1-3, at most four intake questions, exactly one fixed play (design from scratch / improve existing screens / audit UI consistency / hand off a design-system change) with every UX/UI skill named in order before starting, conditional-step and absent-skill handling, manual-only execution handed to the human, and ONE plain-language design report (plus, only when `docs/project-state.md` exists and recording is authorized, one STATE SNAPSHOT row). Routes and records design work; never implements, drives a browser, captures screenshots or claims a built design. | auto + manual |

D124 — UX/UI screen-composition addition (scope decisions recorded under the standing decision protocol, D-15/D-16/D-17; one skill in family 14, no new family):

| Skill | What it does | Invocation |
|---|---|---|
| `screen-composition-designer` | The read-only screen-composition advisor: from a supplied brief and the applicable recorded design authority it returns one buildable arrangement — primary task, entry prominence and why, phone/desktop content and action order, deferral, and one complete interaction with return/recovery — explained against the brief; reuses an approved composition and proposes only the missing decision; never implements, approves, browses, captures or writes product files; preserves iteration, design-system/UI-lock and mobile-craft ownership. | auto + manual |

D12.4 — technical writing / docs engineering (D25): durable documentation
as its own discipline. `adr-sequencer` EXTENDS `adr-writer` (longitudinal
ADR management, composed not duplicated); `docs-retention-index` is the
DOC-lifecycle counterpart to `skill-deprecation-planner` (pinned both
ways); `api-doc-generator-designer` documents the contract
`api-event-architect` owns:

| Skill | What it does | Invocation |
|---|---|---|
| `readme-craftsman` | The README as entry point, not manual: first-screen what/why/who, a verified quickstart, common-case usage, and routes OUT to deeper docs; resists the kitchen sink and stays maintainable. | auto + manual |
| `adr-sequencer` | Longitudinal ADR CORPUS management atop `adr-writer`: the index, status lifecycle, bidirectional superseding links, contradiction detection, new-ADR-vs-amend, and append-only history (supersede, never overwrite). Composes `adr-writer` for single records. | auto + manual |
| `diataxis-doc-organizer` | Organizes the whole docs SET by the four Diátaxis modes (tutorial/how-to/reference/explanation), diagnosing actual-vs-claimed mode, splitting two-job docs, and setting the discipline that keeps modes from bleeding. | auto + manual |
| `docs-as-code-architect` | The docs TOOLCHAIN/pipeline: in-repo PR-reviewed docs, generator choice, per-PR previews, CI link/prose/build checks, executable-sample testing (the drift-killer), versioned publishing, and URL stability. | auto + manual |
| `api-doc-generator-designer` | GENERATED API reference from the source of truth (OpenAPI/GraphQL/docstrings) so it can't drift: the generated-vs-authored split, upstream enrichment, validated examples, versioning. Documents the contract `api-event-architect` owns. | auto + manual |
| `contribution-guide-author` | The zero-to-merged CONTRIBUTING guide: verified setup, the real workflow, automated standards, honest review expectations, governance + private security disclosure, and first-contribution on-ramps. Product-agnostic. | auto + manual |
| `onboarding-doc-designer` | New-hire onboarding: the day1/week1/month1 ramp, verified setup, a mental-model orientation (not the manual), how-we-work incl. unwritten norms, a glossary + who-to-ask, an early-win first task, and a self-heal currency plan. | auto + manual |
| `docs-retention-index` | The numbered DOC-lifecycle index: retention category + reason-to-keep + superseded-by + cleanup rule per doc (mirrored in frontmatter), reverse-reference sweep, staged mark→redirect→remove with human-approved deletion. DOC counterpart to `skill-deprecation-planner` (pinned both ways). | auto + manual |

D12.7 — staff+ IC craft (D26): technical leadership without management
authority. `tech-spec-writer` ≠ `adr-writer` (whole design vs one
decision) ≠ `product-spec-writer`; `phased-work-handoff-designer` ≠
`ai-closeout-reporter` (one turn) ≠ `ai-sdlc-operating-model` (lifecycle);
`staff-scope-selector` ≠ `promotion-packet-writer` (future scope vs past
impact, both ways):

| Skill | What it does | Invocation |
|---|---|---|
| `tech-spec-writer` | The whole-design tech spec / RFC: problem/goals/non-goals, proposed design (data model, APIs, components), alternatives, cross-cutting concerns (security/perf/observability/migration/testing), risks, sign-off. Composes `adr-writer` (decisions) + `architecture-designer` (structure). ≠ one ADR, ≠ product spec. | auto + manual |
| `design-review-facilitator` | Facilitates the design review: pre-read + right reviewers, importance-first discussion, actively elicited dissent, an EXPLICIT outcome (approved/changes/rework/blocked), captured decisions — countering rubber-stamp/bikeshed/HiPPO/no-decision. Reviews a design; doesn't write it. | auto + manual |
| `cross-team-dependency-negotiator` | Cross-team dependencies: two-way map, early surfacing, CONCRETE commitments (deliverable+date+owner both sides), de-risking (stub/flag/parallel), honest accounting for the other team's priorities, and a pre-agreed escalation trigger. The org side; the contract is `api-event-architect`'s. | auto + manual |
| `roadmap-to-commitments-translator` | Separates evidenced human commitments from readiness-based candidates. Capacity, dependencies and honest date ranges inform proposals; only an evidenced human decision creates a commitment. Names the not-committed gap and preserves commitments independently of planning horizons. | auto + manual |
| `staff-scope-selector` | Chooses a staff+ IC's highest-leverage FUTURE scope: level-relative leverage, under-owned problems, matched to strengths, screened against the traps (only-fun/firefighting/too-narrow/invisible-glue/over-reach), with a rationale + explicit NOT-doing list. ≠ `promotion-packet-writer` (past impact). | auto + manual |
| `promotion-packet-writer` | Assembles the promotion case: impact-not-activity, mapped to every rubric dimension, a sustained pattern, honest gap analysis, corroboration, committee language — no inflation. ≠ `staff-scope-selector` (future scope), ≠ `ai-closeout-reporter` (one task). | auto + manual |
| `phased-work-handoff-designer` | The cross-stage handoff protocol: a decision-ID register carried across stages, per-stage changed/NOT-touched lists, proven-invocation evidence (tell-tale output), deviation flags, and a cold-start continuation contract. ≠ `ai-closeout-reporter` (one turn), ≠ `ai-sdlc-operating-model` (lifecycle). | auto + manual |

D12.9 — architecture advisory (D26): the STYLE/paradigm advisor that filled
the gap between `architecture-designer` (concrete architecture) and
`cloud-architecture-decider` (cloud posture):

| Skill | What it does | Invocation |
|---|---|---|
| `architecture-advisor` | Advises the architecture STYLE (monolith/modular-monolith/microservices/event-driven/serverless/SOA/hybrid): interviews the need FIRST, relevant candidates only, case-specific tradeoffs, a clear recommendation + sensitivity; resists trend-chasing both ways (willing to say "boring modular monolith"). ≠ `architecture-designer` (concrete), `cloud-architecture-decider`, `saas-platform-architect`, `domain-modeler`. | auto + manual |

D14 — framework refresh / source-currency discipline (D26): keeping the
library current with EXTERNAL truth. A pipeline — `framework-edition-tracker`
(detect edition drift + delta) → `framework-mapping-refresher` (propose
edits, human review) — plus `source-currency-auditor` (broad staleness
sweep); none auto-updates:

| Skill | What it does | Invocation |
|---|---|---|
| `framework-edition-tracker` | Tracks cited standard EDITIONS (OWASP/ISO/SOC 2/NIST): an edition register, drift detection, and a DELTA report — verify-don't-assert edition facts; reports drift, updates nothing. Feeds `framework-mapping-refresher`. ≠ broad staleness (`source-currency-auditor`). | auto + manual |
| `framework-mapping-refresher` | Turns a verified edition delta into SPECIFIC proposed edits across affected skills/references/coverage maps, judging meaning-not-labels, surfacing new coverage GAPS, flagged for HUMAN review — never auto-applied. Downstream of `framework-edition-tracker`, upstream of `library-diff-reviewer`. | auto + manual |
| `source-currency-auditor` | Broad citation-currency sweep: inventory external-source citations, volatility-tuned staleness thresholds, flag stale/broken/superseded with reason and load-bearing priority — flags for re-verification, verifies/changes nothing. ≠ edition tracking (`framework-edition-tracker`). | auto + manual |

D28 — OWASP web-app A09/A10 gap closure: the D8 audit's two zero-coverage
OWASP Top 10:2025 categories, built from the Phase 8 backlog — all 10
web-app categories now have an owning skill (A02/A04 remain "partial" by
the D8 rubric). Both edit nothing:

| Skill | What it does | Invocation |
|---|---|---|
| `security-logging-alerting-architect` | The security-event DETECTION/ALERTING design (closes A09:2025): detection coverage map (which events must be logged, with detectable fields), alert-vs-ticket rules with baseline-justified thresholds + bounded noise control, response wiring (owner, severity, escalation, runbook link), coverage tests, honest blind spots. ≠ `audit-log-architect` (records, never detects/alerts), `observability-operator` (implements alert config), `slo-reliability-architect` (reliability paging), `incident-response-runbook` (the playbook AFTER). | auto + manual |
| `error-handling-security-reviewer` | The error/exception-path security REVIEW (closes A10:2025): fail-closed defaults, error-path authorization, exception-driven bypass, leak-free error responses — file:line findings, a fail-closed matrix, missing-negative-test list; recommends fixes, never applies them. ≠ `security-pr-reviewer` (broad diff gate), `appsec-implementer` (builds the fix), `static-analysis-reviewer` (scanner triage), `error-taxonomy-designer` (the error MODEL). | auto + manual |

Edition anchors last checked 2026-09-26; re-check with `framework-edition-tracker`.

D31 — SaaS architecture depth (D12.11 STRONG cluster): 10 net-new
architecture-depth surfaces for a multi-tenant SaaS, surfaced by a
read-only audit of production SaaS patterns; scheduled ahead of the D12.10
SAST/DAST pack. All design/review skills that edit nothing → model-invocable;
the three that can touch live systems (command-gateway backstop,
synthetic-monitoring probes, offline-first reconciliation) carry Stop
Conditions forbidding execution against production without human approval.
The 4 low-priority D12.11 candidates were the deferred Build B, since built in
D32 (below):

| Skill | What it does | Invocation |
|---|---|---|
| `command-gateway-architect` | The single server-mediated write path (command bus): a per-command pipeline (validate → authenticate actor from token → authorize → server-derive tenant scope → idempotency → execute → emit audit+events → safe error envelope) + the no-direct-client-writes invariant. Idempotency states the different-payload and in-flight outcomes, not just the happy replay. ≠ `api-event-architect` (external contract), `authorization-matrix-designer` (the policy it ENFORCES), `audit-log-architect` (records it emits). | auto + manual |
| `realtime-subscription-architect` | Live client delivery (WS/SSE/DB-change/presence): channel model, authorize-at-subscribe-time (per-tenant AND per-user leak boundary), fan-out, stateful-connection scaling, backpressure, reconnect/replay. ≠ `streaming-event-architect` (internal backbone), `api-event-architect` (webhooks), `offline-first-sync-architect` (offline sync, in-batch), `notification-webhook-ux-designer` (UX). | auto + manual |
| `background-job-orchestration-architect` | The async job/worker EXECUTION model: worker pools, cron, job idempotency + resumability, retry/backoff, DLQ, visibility timeouts, per-tenant fairness. ≠ `streaming-event-architect` (transport vs execution — hard pin), `performance-test-harness`/`load-test-planner` (measure it), `command-gateway-architect` (sync protected write). | auto + manual |
| `horizontal-scalability-reviewer` | Can-it-scale-out review: statelessness, connection-ceiling math, sticky-session / in-process-singleton / local-cache / run-N-times smells, autoscaling + graceful drain — ranked readiness verdict. ≠ `slo-reliability-architect` (targets), `latency-budget-architect` (latency), `caching-strategy-designer` (cache design). | auto + manual |
| `search-architecture-designer` | Keyword/faceted search: in-DB full-text vs engine, indexing + freshness, ranking, the query-side AND index-side per-tenant isolation boundary (fail-closed), pagination seam. ≠ `retrieval-engineering-designer` (vector/semantic retrieval quality), `rag-security-architect` (vector/semantic security), `multi-tenant-data-architect` (base tenancy), `pagination-cursor-designer` (cursor mechanics). | auto + manual |
| `file-upload-storage-architect` | File/object storage + upload: direct-vs-proxied, narrowly-scoped signed URLs, tenant-prefixed keys, magic-byte content validation, malware scan, off-request derivatives, retention, CDN. ≠ `pii-lifecycle-designer` (personal-data lifecycle of contents), `rls-policy-auditor` (audits supplied DATABASE RLS policies governing object metadata/access; bucket permissions, public serving, and signed-URL enforcement unverified unless separately scoped). | auto + manual |
| `usage-metering-and-cost-attribution-pipeline-designer` | The metering→rollup→reconciliation DATA PIPELINE: billing-safe metadata-only event table, time-bounded rate cards, idempotent cost entries, additive rollups, budgets/alerts, invoice reconciliation. **STANDALONE (D31).** ≠ `saas-cost-architect` (unit-economics cost MODEL — closest neighbor, hard pin), `ai-cost-guardrail-designer` (AI spend enforcement), `operational-vs-analytical-splitter` (rollup placement). | auto + manual |
| `synthetic-monitoring-architect` | Black-box PRODUCTION monitoring: scheduled prod-safe probes/journeys + dependency/heartbeat, a hard no-mutate/no-fixture-leak safety contract, synthetic SLIs + alerting. DESIGNS probes, does not run them against prod. ≠ `performance-test-harness`/`load-test-planner` (pre-release), `playwright-e2e-engineer` (CI E2E), `slo-reliability-architect` (targets), `observability-operator` (white-box). | auto + manual |
| `offline-first-sync-architect` | The client OFFLINE data layer: durable idempotent write queue, optimistic apply + rollback, version-based conflict detection + eyes-open resolution (refuses silent data loss), background sync, reconciliation integrity. ≠ `edge-state-ux-designer` (UX states), `caching-strategy-designer` (server cache), `realtime-subscription-architect` (live online push, in-batch). | auto + manual |
| `admin-console-architect` | The internal ops/support/superadmin CONSOLE: least-privilege tiers, audited-by-construction cross-tenant access (reads too), bounded/marked/time-boxed impersonation, break-glass elevation, gated control-plane actions. ≠ `authorization-matrix-designer` (the policy it ENFORCES), `observability-operator` (telemetry vs action), `agent-authorization-matrix` (AI-agent vs human), `incident-response-runbook` (the playbook it serves). | auto + manual |
| `superadmin-observability-console-designer` | (D47, joins family 18) The cross-tenant superadmin monitoring console DESIGN — the surface operators use to SEE platform health (signups, database health, security posture, cost, incidents): layered panels with one health answer first, a deny-by-default cross-tenant read-security model with audited break-glass content reveal, and honest gaps for unwired panels; every panel names its feed owner. ≠ `admin-console-architect` (the acting surface), `observability-operator` (operates telemetry backends). Designs; edits nothing. | auto + manual |

D32 — SaaS architecture depth (D12.11 LOW-PRIORITY set): the 4 deferred
Build-B candidates, completing the D12.11 pack (all 14 candidates now
resolved: 10 strong built D31, 4 low-priority built D32). Two carried a
standalone-vs-extension flag resolved at build time — `intra-tenant-scope-architect`
(~60% distinct from `multi-tenant-data-architect`) and `share-link-access-architect`
(~60% distinct from `authorization-matrix-designer`) — both shipped STANDALONE.
All design/review skills that edit nothing → model-invocable; the three that
DESIGN a production-reshaping change (cell migration/rebalancing, a reshard, an
add-a-scope-axis migration) carry Stop Conditions forbidding execution against
production without human approval — they design, they do not run.

| Skill | What it does | Invocation |
|---|---|---|
| `cell-based-architecture-designer` | Cell (blast-radius) partitioning: a self-contained full-stack cell per tenant-subset, tenant→cell mapping + placement, a THIN cell-router, cell-by-cell deploy/canary, global-concern enumeration, migration/rebalancing. SCALE-STAGE — tests the premise first and recommends NOT adopting cells when a cheaper lever suffices. ≠ `saas-platform-architect` (per-component pooled/siloed isolation), `architecture-advisor` (the style choice, whose menu omits cells), `agent-containment-reviewer` (agent blast radius). | auto + manual |
| `data-partitioning-sharding-strategist` | OLTP partitioning/sharding for WRITE/size scale: shard-key selection (tenant_id + its hot-tenant limit), range/hash/list partitioning, cross-shard cost, reshard/rebalance runbook — gated behind DON'T-SHARD-PREMATURELY (single well-indexed primary + replicas first; shard only on evidenced ceiling). ≠ `multi-tenant-data-architect` (isolation scoping), `warehouse-lake-architect` (analytical partitioning), `operational-vs-analytical-splitter` (what leaves the OLTP store). | auto + manual |
| `intra-tenant-scope-architect` | A second mandatory scoping axis BELOW the tenant (site/region/org-unit): per-user scope-grant model, the composite tenant+scope row-filter predicate on every scoped table, scope-restricted vs tenant-wide roles, server-derived propagation, live add-axis migration. **STANDALONE (D32).** ≠ `tenant-modeler` (tenant semantics/hierarchy), `multi-tenant-data-architect` (tenant_id-axis storage), `authorization-matrix-designer` (roles×permissions vs a row-filter), `command-gateway-architect` (execute-time write scope). | auto + manual |
| `share-link-access-architect` | Guest/public share-link (bearer-capability) access: opaque expiring revocable tokens, per-link scope, ephemeral guest sessions, optional password/OTP gate, enumeration/abuse defense, audit — the link exposes exactly its resource, never a hole into the tenant. **STANDALONE (D32).** ≠ `authorization-matrix-designer` (member RBAC + impersonation), `api-event-architect` (machine API credentials / webhook signing). | auto + manual |

D44 — Security scanning & orchestration pack (D12.10, the last banked
capability): the ORCHESTRATION layer the JUDGMENT security skills lacked —
RUN and AGGREGATE security scans (SAST/DAST/whole-repo) into one report,
never triaging or fixing. Orchestrate-and-report, human-approves-action:
finding TRIAGE is yielded to `static-analysis-reviewer` (mandatory in the two
static skills), DAST authorization to `human-approval-boundary`. Fail-closed
— a scan that can't run is not a clean scan. Product-agnostic (scanner
categories, not vendors). All three DESIGN/orchestrate and edit nothing →
model-invocable:

| Skill | What it does | Invocation |
|---|---|---|
| `security-scan-orchestrator` | Orchestrates a WHOLE-REPO scan and aggregates it into ONE prioritized report: scan-scope definition, tool-agnostic coordination of the static suite (SAST + dependency/SCA + secret + IaC/config), cross-tool normalization/dedup into one finding schema, severity aggregation, and an explicit coverage/GAP account. RUNS and AGGREGATES; never fixes/PRs/configures. Yields finding TRIAGE to `static-analysis-reviewer`, dependency/provenance judgment to `supply-chain-security-reviewer`. Fail-closed: a scanner that can't run is a GAP, not a clean pass. ≠ `sast-orchestration-designer` (in-batch: the SAST run it aggregates), `dast-safety-harness-designer` (dynamic vs static), `ci-pipeline-architect` (pipeline vs scan contract). | auto + manual |
| `sast-orchestration-designer` | Designs HOW a SAST suite is RUN: category-level analyzer selection (not a vendor), ruleset/config versioned in-repo, baseline + diff-scanning (gate NEW-since-baseline on PRs vs full scans), incremental-vs-full strategy on the CI latency budget, a GOVERNED false-positive suppression list (rationale/owner/date/review — never silent inline muting), fail-closed CI integration. Designs the RUN that PRODUCES findings; the INTERPRETATION (TP/FP, ranking, suppression VERDICT) is `static-analysis-reviewer`'s (yield). Feeds `security-scan-orchestrator` (in-batch, both ways). ≠ `supply-chain-security-reviewer` (SCA vs SAST). | auto + manual |
| `dast-safety-harness-designer` | Designs a SAFE dynamic (running-app) DAST harness — the safety harness IS the deliverable: EXPLICIT WRITTEN AUTHORIZATION before any run (scope/target/window/blast-radius recorded — composes `human-approval-boundary`, classified via `change-classification-gate`), staging-only unless prod is explicitly authorized, rate/impact limits + abort condition (no self-DoS), no destructive/state-mutating probes without separate sign-off, data-handling for surfaced secrets/PII, run/result contract. Fail-closed: no authorization → no run. NOT a pen-test playbook; enumerates no exploits (out of scope) — WHAT to test → `threat-modeler`. ≠ `multi-tenant-security-tester` (tenant-isolation testing). | auto + manual |

D46 — Authority invalidation & propagation: the symptom-triggered owner of
the "change didn't take effect" access-bug class, the common silent failure
of vibe-coded apps — the change looks done, the old access keeps working,
and nobody reports it. Compose-never-restate: the per-surface mechanism
owners are cited and routed; this skill owns the symptom entry, the
token/session/client-purge designs, the revocation-latency bound, and the
cross-surface verify battery. Design/diagnosis only, edits nothing →
model-invocable:

| Skill | What it does | Invocation |
|---|---|---|
| `authority-invalidation-architect` | Diagnoses and designs the fix when an authority change fails to take effect — a removed user still sees data, a revoked role still works, logout doesn't end the session, a plan change shows the old tier, a deleted item stays visible. CHANGE → PROPAGATE → VERIFY: classify the change (deny direction first; access that NEVER worked routes to the correctness owners), inventory the eleven surfaces where old authority survives (server sessions, JWT/token claims, client stores/data caches, server/CDN caches, in-process/distributed server caches, DB session context, realtime subscriptions, share links, entitlements, search indexes, signed URLs), locate the holder by its diagnostic tell ("works in incognito" → client copy; "fixes at a fixed interval" → token TTL), state an owner-confirmed revocation-latency bound, design invalidation per surface — owning token policy (short-TTL+refresh / session-version / denylist), server-session invalidation, and client purge (incl. the shared-device next-user leak) while composing `caching-strategy-designer`, `realtime-subscription-architect`, `plan-entitlement-architect`, `share-link-access-architect`, `rls-policy-auditor` — and verify with the deny-direction-first battery for the CHANGED principal. ≠ cache design, permission-matrix authoring, RLS auditing, generic debugging. | auto + manual |

Optional Aegis setup (PR #124, family 23): manual-only; a setup phrase may show the four
choices, but nothing is saved until a person invokes `aegis-setup` by name:

| Skill | What it does | Invocation |
|---|---|---|
| `aegis-setup` | The four-choice setup conversation (Aegis only, a local helper, an online helper, help choosing) and an Aegis-only saved selection for one user and one checkout, tested on single-user Windows PowerShell. Local and online helpers remain unavailable; it connects no provider, measures no token saving, and does not replace `project-orchestrator`. | **manual only** |

Layer 2 addition (2026-11-13, family 24): the capability-based, model-agnostic routing
policy registered as its own model-invocable skill, matching the catalog family of the
same name:

| Skill | What it does | Invocation |
|---|---|---|
| `model-routing-policy` | Capability-based, model-agnostic routing policy: four capability roles, runtime host model inventory with no hardcoded model or provider names, least-cost sufficient role, and independent verification that records or stops when a distinct model is unavailable. | auto + manual |

Operational continuity (EVG-1, EVG-10, EVG-11, family 25): the business side of
resilience — what must survive an outage, what losing it costs over time, who
decides, the cloud topology that survives a zone or region loss, and the technical
plan that recovers it. The family exists with three skills; the continuity
conductor is not built at this base. The site design is cloud zones and regions
only: on-premises, colocation and hybrid hosting are not covered (owner scope
decision D2, undecided). Design/author only → model-invocable:

| Skill | What it does | Invocation |
|---|---|---|
| `business-continuity-planner` | Designs the business continuity plan and its business impact analysis (BIA): critical processes ranked by impact over time (1h/4h/1d/3d/1w) and maximum tolerable downtime, dependency traces (people, systems, workplace, suppliers), a recovery-target table in which every RTO/RPO states its source record, date and owner or is marked UNDECIDED, continuity strategies for people/workplace/suppliers and SaaS vendors/manual workarounds (weakened control and reconciliation named), crisis communications (audiences, named speaker and deputy, approval authority, status page, licensed source for regulator obligations), and per-process ownership, review cadence and an exercise programme. Refuses to invent RTO/RPO, to declare the plan compliant or certified, and to design without a named business owner. ≠ `incident-response-runbook` (the written incident procedure), `slo-reliability-architect` (reliability targets and paging), `resilience-architecture-reviewer` (per-dependency cloud failure review), `disaster-recovery-plan-author` (technical recovery plan), and the compliance family (standard conformance from a licensed copy). | auto + manual |
| `disaster-recovery-plan-author` | Authors the technical disaster-recovery (DR) plan a team executes: service tiers whose RTO/RPO each carry a source record, date and owner or are UNDECIDED; observable declaration criteria with a named declarer, deputy, out-of-hours path, stand-down and record; the recovery strategy per tier from the site-resilience design (backup-and-restore, pilot light, warm standby, active-active, site switch) with the design gap recorded where none exists; recovery order with identity and DNS before applications and data before services; six scenario runbooks with one action per step, exact path, expected result, verification, approval gate and abort; failback with reconciliation and split-brain handling; and a test schedule whose dated evidence updates the plan. It also owns the plan's failover playbooks; reviewer seam recorded: `resilience-architecture-reviewer` currently routes that authoring to `incident-response-runbook`/`rollback-runbook-author`, not yet to this skill. Refuses to invent RTO/RPO, to claim a tier tested without dated evidence, and to execute any recovery. ≠ `business-continuity-planner` (the BIA and business tolerance), `resilience-architecture-reviewer` (design review), `database-backup-verifier` (manual-only restore drill), `incident-response-runbook` (written incident procedure), `rollback-runbook-author` (release backout), site-resilience-architect (site design), and the compliance family. | auto + manual |
| `site-resilience-architect` | Designs how a cloud-hosted product survives the loss of a zone or a region: one topology per tier from the single-zone, multi-zone, pilot-light, warm-standby and active-active ladder, with the failure each survives and the one it does not; the replication mode and the RPO its measured lag actually delivers (synchronous latency, asynchronous lag distribution), the DNS failover path and its trigger, and the RTO as detection + decision + promotion + validation + DNS TTL. Audits every dependency of the failover path itself (identity and login, token signing, session store, secrets, CI and deploy, observability, certificates, third parties, quota) so a multi-region claim is not data replication behind a single-region front door; gates every replica on a named residency obligation and its source; and admits multi-cloud only against a named requirement. Cloud zones and regions only: on-premises, colocation and hybrid hosting are explicitly not covered (owner scope decision D2, undecided), and it writes no DR plan, runbook or backup-restore proof. ≠ `disaster-recovery-plan-author` (the technical plan), `resilience-architecture-reviewer` (design review and drills), `cloud-architecture-decider` (provider choice), `business-continuity-planner` (BIA and business targets), `horizontal-scalability-reviewer` (capacity), `iac-reviewer` (infrastructure-as-code), `slo-reliability-architect` (SLOs and paging). | auto + manual |

Data protection (EVG-12, family 26): design-only encryption across data classes,
stores and trust boundaries — what is encrypted in transit and at rest, and who
holds the keys. The family exists with one skill; it decides encryption as
architecture and hands execution to the named owners. Stored-credential hashing,
secret envelopes and rotation stay with `secrets-identity-hardener` (manual-only);
backup-encryption verification stays with `database-backup-verifier` (manual-only).
Design only → model-invocable:

| Skill | What it does | Invocation |
|---|---|---|
| `data-encryption-architect` | Design-only encryption across data classes, stores and trust boundaries: a transit table (TLS or mTLS per hop, every termination point, certificate ownership, issuance, renewal, revocation and trust-anchor lifecycle, and stated plaintext hops); a per-store at-rest table (provider-default versus customer-managed key, envelope encryption, key reference, custody, rejected alternative) covering databases, object stores, caches, search indexes, queues, logs, backups, analytics and third-party processors; the KMS key hierarchy with per-store and per-tenant scoping, separation of use/administer/delete duties, rotation triggers, revocation and compromise response; crypto-shredding versus record deletion and what remains readable in backups, replicas, caches and logs; inherited protection for backups, replicas and DR copies or a named exception; and the evidence each claim needs, with uncollected evidence marked UNVERIFIED. Never claims a control is configured, rotated or compliant, and touches no key, credential, console or rotation. ≠ `secrets-identity-hardener` (stored-credential hashing, secret envelopes and rotation versions; manual-only), `database-backup-verifier` (backup-encryption and restore verification; manual-only), `cloud-security-baseline-reviewer` (configured accounts), `iac-reviewer` (infrastructure-as-code review), `pii-lifecycle-designer` (PII lifecycle and data-subject deletion mechanics), `appsec-implementer` (implementation; manual-only) and the compliance family (certification). | auto + manual |

## Authoring a new skill

1. Read [`docs/skill-generation-standard.md`](docs/skill-generation-standard.md).
2. Copy `.claude/skills/_template/` to `.claude/skills/<your-skill-name>/`.
3. Set frontmatter `name` to match the new directory exactly.
4. Fill in all required sections; keep `SKILL.md` under 500 lines (push detail to `references/`).
5. Add `evals/evals.json` (and `evals/trigger-evals.json` if the trigger overlaps another skill).
6. List the skill in [`docs/skills-catalog.md`](docs/skills-catalog.md) **and** this README.
7. Run the validator until it passes.

Side-effecting skills (writes, network, deploy, spend) MUST set `disable-model-invocation: true`
and document the irreversible step under **Stop Conditions** (the standard's §5 rule — its
approved documentation/state exception and separate, explicitly activated Task-Authorized
Local Implementation (TALI) exception
are defined in the [current standard](docs/skill-generation-standard.md)).

## Validation

One-time setup: the strict frontmatter parse (D50) requires PyYAML — the validator fails
closed without it (CI installs it automatically):

```bash
python -m pip install -r requirements.txt
```

Run from the repo root:

```bash
python scripts/validate-skills.py
```

Checks: `name` matches directory; `description` present and < 1024 chars; only allowed
frontmatter keys, with no `allowed-tools`, `hooks` or `shell` and no `!` shell injection;
`SKILL.md` < 500 lines; all required sections present in order; `evals/evals.json`
exists and parses (structural validation, not execution of skill evals); `evals/trigger-evals.json` parses when
present; catalog integrity (every on-disk skill is listed in the catalog and README) and
matching README skill and family counts; bundled-name collision and duplicate-name checks;
read-only subagent definitions; no plugin, hook, MCP or settings files inside skill folders;
and workflow actions pinned to full commit SHAs. The docstring at the top of
`scripts/validate-skills.py` lists every check.

Behavior: `_template` is exempt from the per-skill structure checks, but its frontmatter-security and `!` shell-injection checks still run. When `_template` is the only skill directory, the validator
prints a "no skills found" status and exits `0`. Exit `0` = clean (warnings allowed); non-zero
= at least one error. Run it before every commit that touches `.claude/skills/`.

For the full offline test environment, install `requirements-ci.txt` instead and
follow [the CI reproduction guide](docs/offline-ci.md). The Behavioral Eval Runner
has offline regression and acceptance coverage; passing those tests does not
establish live skill efficacy or measured calibration.

## CI (merge gate)

Every pull request targeting `main`, and every push to `main`, runs
[`.github/workflows/validate-skills.yml`](.github/workflows/validate-skills.yml), which
uses Python 3.14 and provides these jobs:

| Check | What it does |
| --- | --- |
| `validate-skills` | Required Ubuntu check: CI-helper tests, validator self-tests and skill validation, contract-audit self-tests, BER self-check and regression suite, PowerShell Core acceptance, and a PR-only Developer Certificate of Origin (DCO) sign-off check; it also runs the Markdown link-checker self-tests and the link checker over the repository's own tracked pages (the corpus step, with its 600-path floor), and the pull-request body's bound-field check (`Run PR-body bound-field checker self-tests` and the `pr-body-skills-check` step). Every commit in the pull request's range must carry a `Signed-off-by:` trailer, except two exempt machine authors that cannot sign off — `dependabot[bot]` and `github-actions[bot]`; [D60](docs/reconciliation/step-0-reconciliation-v4.md) records the exemption and that it is deliberately **not an authentication boundary**. |
| `windows-offline-checks` | Additional Windows coverage: the Python checks plus native Windows PowerShell and PowerShell Core acceptance. This job is not registered as a required branch-protection check. |
| `tools-tests-linux`, `tools-tests-windows` | Tools test suites (setup host-bridge callback tests on Node.js 24, setup routing-contract, delivery-control, readability-acceptance, usage-contract, skill-reachability, skill-preservation, plan-preservation and context-map tests) on separate Ubuntu and Windows runners, isolated from the gate jobs because a pull request can change this test code without tripping `gate-guard`. These jobs are not registered as required branch-protection checks. |
| `local-tool-tests` | Advisory local-tool self-test suites on Ubuntu: the manifest-ancestry, evidence-pack and scaffold-skill tests, plus the Aegis run-record, adopt, guard and Claude adapter tests. They use only the standard library and install nothing. This job is not registered as a required branch-protection check. |
| `gate-guard` | Required PR-only check: deliberately fails when protected validation, workflow, agent-definition, Claude Code or Git configuration, runtime, test or dependency paths change (including the Dependabot configuration, `.github/dependabot.yml`), so those changes receive explicit review. |
| `changes` | Reads the pull request's changed paths and decides which advisory jobs run. `changes`, `validate-skills` and `gate-guard` run on every pull request to `main`; `windows-offline-checks` runs only when the change touches `tools/`, `requirements-ci.in` or `requirements-ci.txt`, and `tools-tests-linux` and `tools-tests-windows` only when it touches `tools/` or `docs/instrumentation/workflow-outcomes-v1.schema.json`, and `local-tool-tests` only when it touches `scripts/` or `tools/`. One exception: the workflow drops the generated `tools/skills-manifest.json` from the changed-path list before it applies these path tests, so a pull request whose only `scripts/` or `tools/` change is that file skips `local-tool-tests`, and that file alone starts none of the four path-filtered jobs. On a push to `main` every job runs except the pull-request-only `gate-guard`. Record a skipped job as skipped, not as passed. The [CI guide](docs/offline-ci.md#reading-a-failure) explains how to read a skip. |

Notes:

- Keep the required `validate-skills` and `gate-guard` names stable and unique.
- A protected-path `gate-guard` failure is an intentional review signal; do not
  weaken the guard to make it green. The [CI guide](docs/offline-ci.md) describes
  the full protected surface, commands, platform skips and evidence limits.
- Dependencies are pinned in `requirements.txt` and hash-locked in `requirements-ci.txt`
  (compiled from `requirements-ci.in`); an OpenAI software development kit (SDK)
  precheck prevents silently skipping transport tests. Tests use mocks and local
  fixtures. Installing dependencies requires package downloads.
- `actions/checkout`, `actions/setup-python`, `actions/setup-node` and
  `actions/upload-artifact` are pinned to full commit SHAs. Command logs and environment evidence are retained
  as artifacts for 14 days, including on failures.
- Merge follows human authority. The source repository owner's
  [standing grants](docs/approvals/APPROVAL_REGISTER.md) permit agents to perform
  administrator merges of authorized work without repeat consent after verification
  and review. Auto-merge is not armed. See the
  [current merge policy](docs/reconciliation/auto-merge-policy.md); these owner
  grants do not transfer to consumer repositories.

## Target repository layout

```text
.claude/
  agents/                 # real read-only reviewer subagents
    <agent-name>.md
  skills/
    _template/            # reference template (exempt from structure checks)
    <skill-name>/
      SKILL.md
      references/
      assets/
      evals/
        evals.json
        trigger-evals.json   # when trigger overlaps another skill

docs/
  README.md                # current documentation and continuation index
  approvals/  design/  evidence/  reconciliation/  research/
  prompts/  roadmaps/  skills/  paths/  audits/  acceptance/  assets/
  offline-ci.md
  skill-generation-standard.md
  skills-catalog.md

artifacts/
  audits/  evidence/     # skill-contract audit baseline and retained evidence

scripts/
  validate-skills.py
  audit-skill-contracts.py # skill contract audit
  check_dco.py             # DCO sign-off check
  ci/  tests/              # offline CI, validator and contract-audit checks
  acceptance/             # deterministic PowerShell acceptance checks

tools/
  aegis_delivery_control/  # offline synthetic delivery control-plane kernel
  aegis_setup/             # offline setup routing contract (maintainers)
  behavioral_eval_runner/  # offline core, grading and gated calibration controls

requirements.txt           # pinned structural-validator dependency
requirements-ci.in         # hand-edited input for the CI lock
requirements-ci.txt        # hash-locked full CI dependencies (generated)
CHANGELOG.md               # dated deliveries, not release tags
```

## Core rules

- Skills are reusable procedures, not essays. Agents are isolated read-only specialists.
- Build in waves. Do not create the backlog at once (the original 300-skill roadmap, per the D12 standing rule a 300+ target backlog — ship on demand and framework coverage, not count; roadmap = backlog, not a batch command).
- Start with standards, templates, eval convention, and validators (Phase 0).
- Every skill needs `SKILL.md` with clear frontmatter, concise workflow, output format,
  validation checklist, gotchas, stop conditions, and `evals/evals.json`.
- Do not use `allowed-tools`, `hooks` or `shell` frontmatter or `!` shell injection (the validator rejects them); use `disable-model-invocation: true` for side-effect workflows, subject to the narrowly defined exceptions in the [standard's §5](docs/skill-generation-standard.md).
- Use read-only exploration first for audits, architecture, code, security, and QA review.
- Treat security, tenant isolation, QA evidence, and verification as first-class requirements.
- Keep product-specific skills out of this reusable foundation.

## Safety note

Claude Code Skills and subagents can influence future code, tests, reviews, and tool usage.
Review every generated skill and agent before trusting it. A reusable skill library is useful
only if it is specific, testable, constrained, maintained, and validated.

## License & contributing

Project Aegis is licensed under the [Apache License 2.0](LICENSE). The **"Project
Aegis"** and **"Zet-AI Engineering"** names are protected — see
[TRADEMARKS.md](TRADEMARKS.md). Contributions are welcome. External contributions
are reviewed by the maintainer before merge; pull requests touching a security-relevant
surface receive an additional explicit security review — see
[CONTRIBUTING.md](CONTRIBUTING.md). Report vulnerabilities privately through GitHub
Private Vulnerability Reporting — see [SECURITY.md](SECURITY.md).
