# Manual setup: the Aegis setup preference, without an agent

**Status:** source-library documentation. This page is **manual and opt-in**. It is not package content, not an installation route, and not copied by the starter package; it is not covered by the install record or its aggregate. The `aegis-setup` skill it describes is **MANUAL-ONLY** and is not installed by the starter package (its section 4.1). This page is for a human: no agent may start it, run it, or record the opt-in for you.

**Applies to:** the starter package at pin `7563dc15c8bceb473ab129c534e312b9cc684ea2` (the 54-file install). The saved-state writer is tested only on one Windows account, one local checkout and Windows PowerShell 5.1. Nothing on this page installs, verifies or repairs Aegis.

## 1. What this is, and what it is not

This page is a by-hand route to two things:

1. copy the three or four files of the `aegis-setup` skill that are allowed outside the package, and
2. save one **Aegis-only** preference for one checkout, using the skill's own script.

It is not:

- an install, a verify or a repair - the starter package's section 7 is the install procedure;
- a helper, a provider, a model connection or a credential;
- a saved authorization - `selected` is a preference, not `verified`;
- a package file - it is a source-library `docs/` page, and copying it is not part of the install.

The preference changes nothing outside `%LOCALAPPDATA%`. It does not route work, grant a tool, or measure token savings.

## 2. Before you start: dependencies and checks

The page is optional. Do it only after the starter install has reached **CP6** (the install record is written and the aggregate matches). The install is complete without it.

| Dependency | Why it is needed | Check | Expected |
| --- | --- | --- | --- |
| Windows | The saved-state writer refuses non-Windows (`$env:OS -ne 'Windows_NT'`) | `$env:OS` | `Windows_NT` |
| Windows PowerShell 5.1 | The writer refuses PowerShell 7 by design | `$PSVersionTable.PSEdition` and `$PSVersionTable.PSVersion` | `Desktop`, major `5` |
| Product folder | The preference is keyed to this checkout; the writer refuses a drive root | `Test-Path $TGT`; `(Get-Item $TGT).PSIsContainer`; not the drive root | `True`; a directory below the root |
| Drive-letter path | UNC, namespace, rooted-relative and drive-relative spellings get different keys or are refused | `$TGT -match '^[A-Za-z]:[\\/](?![\\/])'` | `True` |
| No redirect on the product path | Junctions, symlinks and redirected cloud folders are refused | walk `$TGT` and its parents for `ReparsePoint`; the section 5 block also walks the destination's existing ancestors | none |
| Pinned helper clone | The files must be the pin's bytes | `git -C $SRC rev-parse HEAD` | `7563dc15c8bceb473ab129c534e312b9cc684ea2` |
| Clean clone | A modified clone can change the bytes | `git -C $SRC status --porcelain=v1` | empty |
| Source files (three required, one optional) | Wrong bytes produce a wrong copy | `Get-Item.Length` and `Get-FileHash` | the sizes and SHA-256 values in section 5; an absent optional self-test is a NOTE, not a STOP |
| Destination absent or identical | The installer's rule is never overwrite | `Test-Path $DST`; if present, compare the hashes in section 6 | absent, or every present file's hash matches |
| `%LOCALAPPDATA%` | The state path is chosen from it | `[Environment]::GetFolderPath('LocalApplicationData')` | a non-empty existing path |
| State outside the checkout | The writer refuses state inside the checkout | compare the state path with `$TGT` | state is outside |
| `-ExecutionPolicy Bypass` allowed | Host policy can block the script | run section 7; a block is reported, not repaired | the save works, or it is reported unavailable |
| Git (clone/update only) | The copy and save steps do not call Git | `Get-Command git` | a version, if you need to clone |

Replace `$SRC` and `$TGT` in the block with your own paths. Run this block in the **Windows PowerShell 5.1** window you will use for the saved-state steps. It prints `OK`/`STOP` lines, changes no file and writes no preference. If any line starts with `STOP`, fix it and run the block again; do not copy or save.

~~~powershell
$ErrorActionPreference = 'Stop'
$SRC = 'C:\aegis-install\source'
$TGT = 'C:\work\my-product'
$global:fail = New-Object System.Collections.ArrayList

function Show-Check([bool]$ok, [string]$name, [string]$detail) {
    if ($ok) { Write-Host ("OK   " + $name) }
    else {
        Write-Host ("STOP " + $name + " - " + $detail)
        [void]$global:fail.Add($name)
    }
}

Show-Check ($env:OS -eq 'Windows_NT') 'Windows' 'this page is Windows-only'
Show-Check (($PSVersionTable.PSEdition -eq 'Desktop') -and ($PSVersionTable.PSVersion.Major -eq 5)) 'Windows PowerShell 5.1 window' ("this window is " + $PSVersionTable.PSEdition + " " + $PSVersionTable.PSVersion + "; open powershell.exe")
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
    $dirty = & git -C $SRC status --porcelain=v1 2>$null
    Show-Check (($LASTEXITCODE -eq 0) -and (-not $dirty)) 'clone has no local changes' 'a modified clone can change the bytes; re-clone or restore it'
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
    $p = Join-Path $SRC ('.claude\skills\aegis-setup\' + $f.Rel)
    $exists = Test-Path -LiteralPath $p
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

$dstExists = Test-Path -LiteralPath (Join-Path $TGT '.claude\skills\aegis-setup')
if ($dstExists) {
    Write-Host 'NOTE destination already exists: compare the hashes in section 6 before copying; do not overwrite.'
}

if ($global:fail.Count -eq 0) {
    Write-Host ''
    Write-Host 'OK: all dependency checks passed. Continue at section 3 (opt in).'
} else {
    Write-Host ''
    Write-Host ("STOP: " + $global:fail.Count + " dependency check(s) failed. Do not copy or save. Fix them and run this block again.")
}
~~~

**What the block does not prove.** It does not prove that host policy allows `-ExecutionPolicy Bypass`, and it does not write or read a preference. Those are tested by section 7; if the host blocks the script, report the save as unavailable and do not change machine policy.

## 3. Opt in, in your own folder

The default is **not opted in**. The starter install is complete without this page. If you do not want the preference, stop here; nothing is missing.

Before you copy anything, write your decision in **your product repository**. This is the explicit opt-in. A record written by an agent, or inferred from the fact that the files exist, is not an opt-in.

**Required: the opt-in decision.** Add a dated `DECISION` to your `docs/project-state.md`, in the form your repository already uses. It must say that you opted in to the optional manual `aegis-setup` preference for this checkout, that the copy is outside the starter package, and that it configures no helper, provider or authority. A template:

~~~text
DECISION (date): Opted in to the optional manual aegis-setup preference.
Scope: this checkout only; outside the starter package.
Files: the three or four allowed aegis-setup files from pin 7563dc15 (20,933 B / 28,314 B).
Saved state: %LOCALAPPDATA%\ProjectAegis\setup\v1, Aegis-only, preference only.
No provider, helper, credential, install or authority is configured.
~~~

**Only if you want the setup conversation: the manual-only invocation record.** Before you say the phrase in section 10, add one append-only entry to `docs/consumer-authority-register.md`. The Aegis manual-only policy requires the actor identity, the exact skill name, the reason, the named trigger, the task/scope, the date, and the exact head/commit where the authorization references a code tree. The policy is installed at `.claude/skills/human-approval-boundary/references/consumer-manual-only-policy.md`; the one-page contract is in the source library at `docs/consumer-contract-manual-only.md`. If you have not adopted that policy, do not invoke the skill at all; the file and script steps on this page are complete without it and do not invoke the skill.

| Register field | What to write |
| --- | --- |
| Actor identity | the named human who opted in |
| Exact skill name | `aegis-setup` |
| Reason | save an Aegis-only preference for this checkout |
| Named trigger | the exact phrase `Help me set up Aegis` or `Help me change my Aegis setup` |
| Task/scope | this checkout; setup preference only |
| Date | the date of the record |
| Pin/head | `7563dc15c8bceb473ab129c534e312b9cc684ea2` |
| Policy | cites the manual-only policy and the one-page contract |

The skill remains **MANUAL-ONLY**. If an AI assistant is reading this page, stop: the human must perform the steps and record the opt-in.

## 4. Which shell, for which job

| Job | Shell | Why |
| --- | --- | --- |
| Install the starter package (P2 gate, P5-P9) | **PowerShell 7** (`pwsh`) | The install harness is a PowerShell 7 artifact; its control flow is its exit codes. This page does not replace it. |
| This page's file checks and copies | **Either** PowerShell 7 or Windows PowerShell 5.1; **recommended 5.1** | `Copy-Item`, `New-Item`, `Get-ChildItem` and `Get-FileHash` exist in both; using 5.1 avoids a window switch before the saved-state step. |
| Save, read or repair the preference | **Windows PowerShell 5.1 only** (`powershell.exe`) | `selection.ps1` throws `Saved-state commands are supported on Windows PowerShell 5.1 only.` when `$PSVersionTable.PSEdition -ne 'Desktop'` or `$env:OS -ne 'Windows_NT'` (`selection.ps1:163-165`). |
| Optional self-test of the saver | **Windows PowerShell 5.1** (recommended) | `test-selection.ps1` uses synthetic temporary directories and calls `powershell` for one check. |

The starter page's dependency row says "PowerShell 7 for the scripted procedure; PowerShell 5.1 for interactive inspection only". That row is about the **install harness**, not this saver. The two scripts are different: the harness needs 7; the saver needs 5.1. Do not paste the install harness into a 5.1 session (its `exit` closes the window), and do not run the saver with `pwsh -File`.

## 5. Copy the allowed files - not the folder

The source skill directory at the pin contains six files, **34,525 B** total. Copying the directory copies two eval fixtures (`evals/evals.json` and `evals/trigger-evals.json`, **6,211 B**) that the starter package never ships. Do not copy the directory.

| File at the pin | Bytes | SHA-256 | Copy? |
| --- | --- | --- | --- |
| `SKILL.md` | 8,260 | `d82bbbfca59944f6eb04cd9ab2127e89c67e6a59d58902d518a6c7f5c8a84f13` | **Required** |
| `references/state-contract.md` | 2,500 | `545eca18d37bc287ab9f7ee81b8b5406689c72125c10702f7ffad2fab9965ba7` | **Required** |
| `scripts/selection.ps1` | 10,173 | `eae30c39d61c6bf35961326b3301b44a18ba508eb38b83bf4eb9aef5f028e174` | **Required** |
| `scripts/test-selection.ps1` | 7,381 | `65c13b21da854acf10831782033cc43f2cfcd0e72e26ec8de117db6f1cedccd9` | Optional (self-test) |
| `evals/evals.json` | 4,367 | not copied | **Never** |
| `evals/trigger-evals.json` | 1,844 | not copied | **Never** |

- Three required files: **20,933 B**.
- Three required plus the optional self-test: **28,314 B** (the four installable files).
- Six files: **34,525 B** - do not copy this set; the two evals are **6,211 B** of it.
- 20,933 + 7,381 = 28,314; 28,314 + 6,211 = 34,525.

Copy from the **pinned helper clone** (the install procedure's `$SRC`), not from an arbitrary checkout. If the clone is at another revision, the bytes may differ; stop.

~~~powershell
$ErrorActionPreference = 'Stop'
$SRC = 'C:\aegis-install\source'
$TGT = 'C:\work\my-product'
$DST = Join-Path $TGT '.claude\skills\aegis-setup'
$copySelfTest = $true   # set to $false to copy only the three required files

$blocked = $false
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
    if ($copySelfTest) {
        $files += [pscustomobject]@{ Rel='scripts\test-selection.ps1'; Bytes=7381 }
    }
    New-Item -ItemType Directory -Force -ErrorAction Stop -Path (Join-Path $DST 'references'), (Join-Path $DST 'scripts') | Out-Null
    foreach ($f in $files) {
        Copy-Item -LiteralPath (Join-Path $SRC ('.claude\skills\aegis-setup\' + $f.Rel)) -Destination (Join-Path $DST $f.Rel) -ErrorAction Stop
    }
    $copied = @(Get-ChildItem -LiteralPath $DST -Recurse -File)
    $bytes = ($copied | Measure-Object -Property Length -Sum).Sum
    $expectedBytes = ($files | Measure-Object -Property Bytes -Sum).Sum
    if (($copied.Count -eq $files.Count) -and ($bytes -eq $expectedBytes)) {
        Write-Host ("Copied " + $copied.Count + " files (" + $bytes + " B); matches the expected set.")
    } else {
        Write-Host ("STOP: copied " + $copied.Count + " files (" + $bytes + " B); expected " + $files.Count + " files and " + $expectedBytes + " B. See section 6.")
    }
}
~~~

The block sets `$ErrorActionPreference = 'Stop'` and passes `-ErrorAction Stop` to `New-Item` and every `Copy-Item`, so a missing source file, an unreadable source or a failed directory creation stops the block instead of printing success. It prints the number of files and bytes it actually copied and compares them with the set you chose. Set `$copySelfTest = $false` at the top to copy only the three required files (**20,933 B**); the success line then reports 3 files and 20,933 B. If a copy fails, the block prints no success line; the destination may contain a partial copy, so compare it with section 6, remove only the files you copied, and run section 5 again. The block also refuses a missing product folder, an existing destination, and a redirected destination path: it walks the destination's existing ancestors for `ReparsePoint`.

The copy does **not** change the install record, its aggregate, the package row count or any exit code. It is outside the package by construction: `scripts/` is never present in the installed package, and the page is not a package row. The installer's own verify (`-Verify`) does not scan this directory because it is not one of the installed skill directories.

## 6. Check the copy

Run in either shell (5.1 recommended). This block lists the copied files and fails on any file outside the allowed set, including an eval fixture:

~~~powershell
$DST = 'C:\work\my-product\.claude\skills\aegis-setup'
$allowed = @('SKILL.md','references\state-contract.md','scripts\selection.ps1','scripts\test-selection.ps1')
if (-not (Test-Path -LiteralPath $DST -PathType Container)) {
    Write-Host ("STOP: destination not found: " + $DST)
} else {
    $present = @(Get-ChildItem -LiteralPath $DST -Recurse -File)
    $present | Select-Object FullName, Length
    $extra = @($present | Where-Object {
        $rel = $_.FullName.Substring($DST.Length).TrimStart([char]92)
        $allowed -notcontains $rel
    })
    if ($extra.Count -gt 0) {
        Write-Host ("STOP: " + $extra.Count + " file(s) outside the allowed set; remove only those and redo section 5:")
        $extra | ForEach-Object { Write-Host ("  " + $_.FullName) }
    } elseif ($present.Count -lt 3) {
        Write-Host ("STOP: only " + $present.Count + " allowed file(s) present; 3 or 4 expected. See section 5.")
    } else {
        Write-Host ("OK: " + $present.Count + " allowed files present (3 or 4 expected).")
    }
}
~~~

Expected: three or four files, with the lengths 8,260; 2,500; 10,173; and, if you copied it, 7,381. An `evals.json` or `trigger-evals.json` file means you copied the folder; the block prints `STOP` and names it. Remove only the extra files you copied and redo section 5.

Then compare the hashes:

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
    if (Test-Path -LiteralPath $p) {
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

Optional self-test (5.1; uses synthetic temp directories and does not touch your preference):

~~~powershell
$TGT = 'C:\work\my-product'
Set-Location -LiteralPath $TGT
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .claude\skills\aegis-setup\scripts\test-selection.ps1
~~~

A pass prints one line beginning `PASS:` and ending `selection assertions`. If it fails, stop; the copy is not the pin's testable set.

## 7. Save the preference (Windows PowerShell 5.1 only)

Open **Windows PowerShell 5.1** (`powershell.exe`), not PowerShell 7 (`pwsh`). Then:

~~~powershell
Set-Location -LiteralPath 'C:\work\my-product'
$aegisProjectRoot = (Resolve-Path -LiteralPath .).ProviderPath
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .claude\skills\aegis-setup\scripts\selection.ps1 -Action select -ProjectRoot $aegisProjectRoot
~~~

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

Your values and timestamps will differ. `evidence_version` is `package-2` in this writer; it is a schema value, not the 54/57 package count.

**Where it is saved.** `%LOCALAPPDATA%\ProjectAegis\setup\v1\<key>.json`. The key is the lowercase SHA-256 of the uppercase normalized absolute checkout path. A moved or renamed checkout has a different key and starts unselected. The state is per Windows account and per checkout; there is no sync across computers. You may also see `<key>.lock`; the writer takes a bounded per-project lock and leaves the lock file. That is expected.

**If it fails:** see section 11. A failed write is not completion, and a malformed prior record is not overwritten silently.

## 8. Read it back

In the same 5.1 window and folder:

~~~powershell
$aegisProjectRoot = (Resolve-Path -LiteralPath .).ProviderPath
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .claude\skills\aegis-setup\scripts\selection.ps1 -Action status -ProjectRoot $aegisProjectRoot
~~~

Expected: the same JSON with `Status: selected` and the same `selected_at_utc`. If you have not selected yet, `Status` is `unselected` and `Record` is `null`; that is the ordinary behavior, not an error.

To change the preference back to Aegis-only, run `-Action select` again. It keeps the original `selected_at_utc` when replacing a valid record and sets new `updated_at_utc` and `setup_completed_at_utc` values.

Only after an explicit human decision to repair a corrupt or unknown record, run:

~~~powershell
$aegisProjectRoot = (Resolve-Path -LiteralPath .).ProviderPath
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .claude\skills\aegis-setup\scripts\selection.ps1 -Action repair -ProjectRoot $aegisProjectRoot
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

`selected` is not `verified`. `verified` requires separate host proof and is not emitted by this writer. The skill's four choices are reproduced below from `SKILL.md:47-52`; the skill is the authority, and this copy is checked against it.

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

The skill is **MANUAL-ONLY**. A model must not auto-apply, preload, chain or simulate it. If the host cannot prove the human invocation, the named trigger, the current pin or the override record (where the policy applies), the skill is not applied; if in doubt, do not run it. If you have not adopted the manual-only policy, do not invoke the skill at all. On another operating system, the conversation may show the four choices, but saved-state support is unverified/unavailable.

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

**Refresh.** The copy is a snapshot; later starter-package re-pins do not update it. Compare the three or four hashes in section 6 with the pin (the optional `scripts/test-selection.ps1` is compared only if present). If every present file matches, nothing is needed. If one differs, stop and decide: the copy is a snapshot you added, so you may remove only those three or four files and re-run section 5, or copy the new files to a temporary folder and compare before deciding. This page does not overwrite automatically.

**Stop using it.** Remove only the files you copied (the three or four files in `.claude\skills\aegis-setup`). The preference is outside the checkout, at `%LOCALAPPDATA%\ProjectAegis\setup\v1\<key>.json`; it is inert without the script, and this page provides no uninstall command. Do not delete a corrupt record by hand; use the explicit repair path in section 8. Removing the copy does not change the install, its record or its aggregate.

## 13. Limits and what is not claimed

- **One tested host.** The saved-state writer is tested only on Windows PowerShell 5.1, in one user account and one local checkout. Windows 10, other Windows builds, other accounts, other operating systems, mapped drives, substituted drives and short-name aliases are not claimed.
- **No sync, no helper, no provider.** There is no state sync across computers, no helper installed, no provider connection, no credential and no measured token saving.
- **Preference only.** `selected` is not authority and not `verified`.
- **Not an install.** This page does not install, verify or repair Aegis; the starter package's section 7 is the install procedure, and a run that does not use this page is complete.
- **Not package content.** This page is a source-library `docs/` page. It is not one of the package rows, it is not copied by the install, and it is not covered by the install record or its aggregate.
- **Optional self-test.** `scripts/test-selection.ps1` is optional. Its absence is not a failure; a present copy is checked by section 6, and the self-test is run only if you copied it.
- **Execution status.** This page has not been run end to end: the dry run (A1) and the unaided-human check (A3) are UNRUN. A pass in a later review would be a recorded run, not a claim made here.
