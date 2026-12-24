#Requires -Version 7.0
# aegis_guard.ps1 -- WS3 Stage C, phase C4: the PowerShell 7.3+ hook port.
#
# #Requires stays at 7.0 so the N2 startup gate below can refuse 7.0-7.2 with
# the JSON error contract at exit 2.  A #Requires -Version 7.3 failure would
# exit 1, outside this port's 0/2 contract.
#
# Contract (plan 8.6): one hook JSON object on stdin, capped at 8 MiB;
# --lines/--repo on argv; PreToolUse (and its aliases preToolUse/BeforeTool)
# only.  A decision is exactly one JSON object {decision, reason,
# policy_sha256} and one LF on stdout.  An error is exactly one JSON object
# {"error": "..."} and one LF on stderr.  The process exits 0 for allow and 2
# for every block (deny, malformed input, bad line file, unsupported event,
# usage).  No other exit code is emitted.
#
# A raw NUL byte and a decoded U+0000 in any key or string value are both
# refused (exit 2) before any rule reads a field.
#
# Rules 1-3 are the line policy's rules (plan 3):
#   1. protect-path on the RESOLVED target: this port resolves the target with
#      the host (every existing component is converted through the Win32
#      GetLongPathNameW API; reparse points are followed) because the reference
#      oracle has no I/O by contract (delta 5.3).  The conversion is
#      unconditional: a real 8.3 alias can put a tilde in its extension or a
#      second tilde in its base, so the decision must not depend on the
#      spelling's shape.  A host that cannot prove the long path is a typed
#      resolution error (fail closed).
#   2. Bash: the exact command text must equal an allow-bash value (plan 5.6:
#      text, not the guard's token list; the port is the narrower predicate).
#   3. fixed: deny git push and git merge regardless of the allow-list.  The
#      command is tokenised exactly like Python's shlex.split(posix=False): a
#      quote opens only at token start and its closing quote ends the token, so
#      adjacent quoted and unquoted runs stay separate tokens.  A command with
#      an unterminated quote has no reading and is denied (fail closed), never
#      skipped.
#
# The .env protect-path is the recorded four-pattern subset from delta 4.3,
# matched on the final component after Windows folding (trailing space/dot
# stripped, NTFS stream cut) and case folding, then compared ordinally; the
# culture-aware PowerShell operators are never used on a name or a path.  No
# commit, merge, installer or network action is performed; the script only
# reads its line file, the shared protected-path floor and stdin.
#
# Rule 1 also applies the built-in protected-path floor from
# tools/aegis_guard/default-denied-paths.txt, the same single list the JSON
# guard loads and the sh port reads (see Read-ProtectedFloor).

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$VersionToken = 'aegis-policy-line/1'
$ProtectedConstants = @('.aegis/', '.claude/settings*.json', '.env')
$MaxStdinBytes = 8 * 1024 * 1024
$PathKeys = @('path', 'file_path', 'notebook_path')
$script:ActivePolicyComparablePath = ''
$script:ActivePolicyIdentityUnavailable = $false
$script:ProtectedFloor = $null
$WindowsSuffixes = @('.exe', '.cmd', '.bat', '.com', '.ps1')
$ScriptArguments = @($args)
# N2: 7.3 made ConvertFrom-Json -AsHashtable key lookup ordinal.  Keep the
# #Requires floor at 7.0 and refuse 7.0-7.2 with the JSON contract (exit 2)
# instead of a #Requires failure (exit 1).
$MinimumPowerShellVersion = [version]'7.3'

# ---------------------------------------------------------------------------
# Ordinal string comparison
#
# PowerShell's -eq, -ne, -ceq, -cne and -like are culture-aware even in their
# case-sensitive forms: they ignore zero-width (U+200B) and bidi formatting
# (U+202E) characters.  That made this port accept a policy version line with a
# trailing U+200B (lenient parse), and treat "<U+202E>.env" or
# "sett<U+0130>ngs.json" as a protected name (false denies) where the sh oracle
# uses byte-exact tests and allows.  Every argument token, policy line, path
# component, identity and event/tool name below is compared with
# StringComparison.Ordinal; do not reintroduce -eq, -ceq, -ne, -cne, -like,
# -contains or -notcontains for strings.
# ---------------------------------------------------------------------------

function Test-OrdinalEquals([string]$Left, [string]$Right) {
    return [string]::Equals($Left, $Right, [StringComparison]::Ordinal)
}

function Test-OrdinalContains($Value, $Set) {
    foreach ($item in $Set) {
        if ([string]::Equals([string]$item, [string]$Value, [StringComparison]::Ordinal)) {
            return $true
        }
    }
    return $false
}

function Write-ErrorObject([string]$Message) {
    $line = ([ordered]@{ error = $Message } | ConvertTo-Json -Compress)
    [Console]::Error.Write($line + "`n")
    exit 2
}

function Write-DecisionObject([string]$Decision, [string]$Reason, [string]$Digest) {
    $line = ([ordered]@{
        decision = $Decision
        reason = $Reason
        policy_sha256 = $Digest
    } | ConvertTo-Json -Compress)
    [Console]::Out.Write($line + "`n")
    if ([string]::Equals($Decision, 'allow', [StringComparison]::Ordinal)) { exit 0 }
    exit 2
}

# ---------------------------------------------------------------------------
# N2: PowerShell 7.3 startup gate
#
# ConvertFrom-Json -AsHashtable returns a key table whose lookup is
# case-insensitive on PowerShell 7.0-7.2 (ordinal from 7.3).  In 7.0-7.2 a
# JSON key such as FILE_PATH can be read as file_path, and a case-variant
# duplicate can shadow the real value, which is a fail-open path for rule 1.
# #Requires -Version 7.3 would exit 1, outside the port's 0/2 contract, so the
# floor stays 7.0 and this gate refuses an older host with the JSON error
# object at exit 2.  Invoke-GuardPort's -Version parameter is the documented
# test hook; production passes no argument, so the real host version is read.
# ---------------------------------------------------------------------------

function Test-SupportedPowerShellVersion {
    param([version]$Version = $PSVersionTable.PSVersion)
    return -not ($Version -lt $MinimumPowerShellVersion)
}

function Assert-SupportedPowerShellVersion {
    param([version]$Version = $PSVersionTable.PSVersion)
    if (-not (Test-SupportedPowerShellVersion -Version $Version)) {
        Write-ErrorObject ("aegis_guard: PowerShell 7.3 or newer is required (found " +
            $Version.ToString() + ')')
    }
}

# N3: the raw-byte NUL check in Read-HookPayload cannot see a JSON escape.
# ConvertFrom-Json turns \u0000 into U+0000 after that check, and the decoded
# text is what every rule consumes.  A tool_name such as "Bash<U+0000>" is not
# "Bash", so rule 2/3 are skipped for a command-carrying payload; the sh port
# rejects the same input.  Walk dictionaries and arrays recursively and reject
# a NUL in any decoded key or string value, so every field (tool_name, cwd,
# command, path keys, and any unrecognised field) is covered by one check.
function Test-ContainsNul {
    param($Value)
    if ($null -eq $Value) { return $false }
    if ($Value -is [string]) {
        return $Value.IndexOf([char]0) -ge 0
    }
    if ($Value -is [System.Collections.IDictionary]) {
        foreach ($key in $Value.Keys) {
            if (Test-ContainsNul ([string]$key)) { return $true }
            if (Test-ContainsNul $Value[$key]) { return $true }
        }
        return $false
    }
    if ($Value -is [System.Collections.IEnumerable]) {
        foreach ($item in $Value) {
            if (Test-ContainsNul $item) { return $true }
        }
    }
    return $false
}

# ---------------------------------------------------------------------------
# argv: --lines <path> and --repo <path> are required; anything else is 2.
# ---------------------------------------------------------------------------

function Read-Arguments {
    $result = [ordered]@{ lines = $null; repo = $null }
    $argv = $script:ScriptArguments
    $index = 0
    while ($index -lt $argv.Count) {
        $token = [string]$argv[$index]
        if ([string]::Equals($token, '--lines', [StringComparison]::Ordinal)) {
            if ($index + 1 -ge $argv.Count) {
                Write-ErrorObject 'aegis_guard: --lines requires a path'
            }
            $result['lines'] = [string]$argv[$index + 1]
            $index += 2
        }
        elseif ([string]::Equals($token, '--repo', [StringComparison]::Ordinal)) {
            if ($index + 1 -ge $argv.Count) {
                Write-ErrorObject 'aegis_guard: --repo requires a path'
            }
            $result['repo'] = [string]$argv[$index + 1]
            $index += 2
        }
        elseif ($token.StartsWith('--lines=', [StringComparison]::Ordinal)) {
            $result['lines'] = $token.Substring(8)
            $index += 1
        }
        elseif ($token.StartsWith('--repo=', [StringComparison]::Ordinal)) {
            $result['repo'] = $token.Substring(7)
            $index += 1
        }
        else {
            Write-ErrorObject ("aegis_guard: unknown argument: " + $token)
        }
    }
    if ([string]::IsNullOrEmpty($result['lines'])) {
        Write-ErrorObject 'aegis_guard: --lines is required'
    }
    if ([string]::IsNullOrEmpty($result['repo'])) {
        Write-ErrorObject 'aegis_guard: --repo is required'
    }
    return $result
}

# ---------------------------------------------------------------------------
# stdin: one UTF-8 JSON object, read once, capped at 8 MiB.
# ---------------------------------------------------------------------------

function Read-HookPayload {
    $stream = [Console]::OpenStandardInput()
    $buffer = New-Object byte[] 81920
    $memory = New-Object System.IO.MemoryStream
    $total = 0
    while (($read = $stream.Read($buffer, 0, $buffer.Length)) -gt 0) {
        $total += $read
        if ($total -gt $MaxStdinBytes) {
            Write-ErrorObject 'aegis_guard: hook input is too large'
        }
        $memory.Write($buffer, 0, $read)
    }
    $bytes = $memory.ToArray()
    if ($bytes.Length -eq 0) {
        Write-ErrorObject 'aegis_guard: hook input is empty'
    }
    $utf8 = New-Object System.Text.UTF8Encoding($false, $true)
    try {
        $text = $utf8.GetString($bytes)
    }
    catch [System.Text.DecoderFallbackException] {
        Write-ErrorObject 'aegis_guard: hook input is not valid UTF-8'
    }
    if ($text.IndexOf([char]0) -ge 0) {
        Write-ErrorObject 'aegis_guard: NUL is not allowed in hook input'
    }
    if ($text.Trim().Length -eq 0) {
        Write-ErrorObject 'aegis_guard: hook input is empty'
    }
    try {
        # -NoEnumerate keeps a JSON array root an array.  Without it, a
        # single-element array is unwrapped to its element and passes the
        # object check below (T9 clause 5).  Object values parse normally.
        $payload = $text | ConvertFrom-Json -AsHashtable -NoEnumerate
    }
    catch {
        Write-ErrorObject ("aegis_guard: hook input is not valid JSON: " + $_.Exception.Message)
    }
    if (-not ($payload -is [System.Collections.IDictionary])) {
        Write-ErrorObject 'aegis_guard: hook input must be a JSON object'
    }
    if (Test-ContainsNul $payload) {
        Write-ErrorObject 'aegis_guard: NUL is not allowed in hook input'
    }
    return $payload
}

# ---------------------------------------------------------------------------
# line-file reader and G1-G11 parser.  Error fragments match the vectors.
# ---------------------------------------------------------------------------

function Get-LineNumber([string]$Text, [int]$Offset) {
    if ($Offset -le 0) { return 1 }
    return $Text.Substring(0, $Offset).Split("`n").Count
}

function Find-ForbiddenCodepoint([string]$Value) {
    foreach ($character in $Value.ToCharArray()) {
        $codepoint = [int]$character
        if ($codepoint -le 0x1F -or $codepoint -eq 0x7F -or
            $codepoint -eq 0x85 -or $codepoint -eq 0x2028 -or
            $codepoint -eq 0x2029) {
            return $codepoint
        }
    }
    return -1
}

function Read-LinePolicy([string]$Path) {
    if ([System.IO.Directory]::Exists($Path)) {
        Write-ErrorObject ("aegis_guard: line policy is not a file: " + $Path)
    }
    if (-not [System.IO.File]::Exists($Path)) {
        Write-ErrorObject ("aegis_guard: line policy not found: " + $Path)
    }
    try {
        $bytes = [System.IO.File]::ReadAllBytes($Path)
    }
    catch {
        Write-ErrorObject ("aegis_guard: line policy unreadable: " + $Path)
    }
    if ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and
        $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) {
        Write-ErrorObject 'aegis_guard: a UTF-8 BOM is not allowed in a line file'
    }
    if ($bytes.Length -eq 0) {
        Write-ErrorObject 'aegis_guard: line policy is an empty file'
    }
    $utf8 = New-Object System.Text.UTF8Encoding($false, $true)
    try {
        $text = $utf8.GetString($bytes)
    }
    catch [System.Text.DecoderFallbackException] {
        Write-ErrorObject 'aegis_guard: line policy is not valid UTF-8'
    }
    $nul = $text.IndexOf([char]0)
    if ($nul -ge 0) {
        Write-ErrorObject ("aegis_guard: NUL is not allowed in a line file (line " +
            (Get-LineNumber $text $nul) + ')')
    }
    $carriage = $text.IndexOf("`r")
    if ($carriage -ge 0) {
        Write-ErrorObject ("aegis_guard: CR is not allowed in a line file (line " +
            (Get-LineNumber $text $carriage) + ')')
    }
    if (-not $text.EndsWith("`n")) {
        Write-ErrorObject 'aegis_guard: line file is missing final LF'
    }
    $lines = $text.Substring(0, $text.Length - 1).Split("`n")
    $protected = New-Object 'System.Collections.Generic.List[string]'
    $allow = New-Object 'System.Collections.Generic.List[string]'
    for ($index = 0; $index -lt $lines.Length; $index++) {
        $line = [string]$lines[$index]
        $number = $index + 1
        if ($number -eq 1) {
            if ([string]::Equals($line, $VersionToken, [StringComparison]::Ordinal)) { continue }
            if ($line.StartsWith('aegis-policy-line/', [StringComparison]::Ordinal)) {
                Write-ErrorObject ("aegis_guard: unsupported version (line " + $number + ')')
            }
            Write-ErrorObject ("aegis_guard: missing version token (line " + $number + ')')
        }
        if ($line.Length -eq 0) {
            Write-ErrorObject ("aegis_guard: blank line at line " + $number)
        }
        if ($line.StartsWith('#', [StringComparison]::Ordinal)) { continue }
        if ([string]::Equals($line, $VersionToken, [StringComparison]::Ordinal)) {
            Write-ErrorObject ("aegis_guard: duplicate version line (line " + $number + ')')
        }
        $delimiter = $line.IndexOf(' ')
        if ($delimiter -lt 0) {
            Write-ErrorObject ("aegis_guard: directive without value (line " + $number + ')')
        }
        $name = $line.Substring(0, $delimiter)
        $value = $line.Substring($delimiter + 1)
        if (-not (Test-OrdinalEquals $name 'protect-path') -and
            -not (Test-OrdinalEquals $name 'allow-bash')) {
            Write-ErrorObject ("aegis_guard: unknown directive: '" + $name + "' (line " + $number + ')')
        }
        $codepoint = Find-ForbiddenCodepoint $value
        if ($codepoint -ge 0) {
            Write-ErrorObject ("aegis_guard: control character U+{0:X4} in a value (line {1})" -f $codepoint, $number)
        }
        if (Test-OrdinalEquals $name 'protect-path') {
            if (-not (Test-OrdinalContains $value $ProtectedConstants)) {
                Write-ErrorObject ("aegis_guard: unknown protect-path value: '" + $value + "' (line " + $number + ')')
            }
            if (Test-OrdinalContains $value $protected) {
                Write-ErrorObject ("aegis_guard: duplicate protect-path value: '" + $value + "' (line " + $number + ')')
            }
            $protected.Add($value)
        }
        else {
            if ($value.Length -eq 0) {
                Write-ErrorObject ("aegis_guard: allow-bash with empty value (line " + $number + ')')
            }
            $allow.Add($value)
        }
    }
    foreach ($constant in $ProtectedConstants) {
        if (-not (Test-OrdinalContains $constant $protected)) {
            Write-ErrorObject ("aegis_guard: missing protect-path line: " + $constant)
        }
    }
    $digest = [System.Convert]::ToHexString(
        [System.Security.Cryptography.SHA256]::HashData($bytes)).ToLowerInvariant()
    return [pscustomobject]@{
        bytes = $bytes
        sha256 = $digest
        allow = $allow
        protected = $protected
    }
}

# ---------------------------------------------------------------------------
# host path resolution (no oracle can do this; delta 5.3)
# ---------------------------------------------------------------------------

function Resolve-HostPath([string]$Path) {
    if ($IsWindows -and (Test-DriveRelativeSpelling $Path)) {
        Write-ErrorObject ("aegis_guard: drive-relative path is not supported: " + $Path)
    }
    $full = [System.IO.Path]::GetFullPath($Path)
    $root = [System.IO.Path]::GetPathRoot($full)
    if ([string]::IsNullOrEmpty($root)) { return $full }
    $rest = $full.Substring($root.Length)
    $separators = [char[]]@([System.IO.Path]::DirectorySeparatorChar, [System.IO.Path]::AltDirectorySeparatorChar)
    $parts = @($rest.Split($separators) | Where-Object { $_.Length -gt 0 })
    $accumulated = $root
    foreach ($part in $parts) {
        $candidate = [System.IO.Path]::Combine($accumulated, $part)
        $attributes = $null
        try {
            $attributes = [System.IO.File]::GetAttributes($candidate)
        }
        catch [System.IO.FileNotFoundException] {
            $attributes = $null
        }
        catch [System.IO.DirectoryNotFoundException] {
            $attributes = $null
        }
        catch {
            # A loop, permission failure, or other resolution error must not
            # leave an unresolved spelling in place; only "does not exist" may
            # continue to the lexical remainder.
            Write-ErrorObject ("aegis_guard: cannot resolve path component: " + $candidate)
        }
        if ($null -ne $attributes -and
            (($attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0)) {
            try {
                $item = Get-Item -LiteralPath $candidate -Force
                $target = $item.ResolveLinkTarget($true)
                if ($null -eq $target) {
                    Write-ErrorObject ("aegis_guard: cannot resolve reparse point: " + $candidate)
                }
                $candidate = [System.IO.Path]::GetFullPath($target.FullName)
            }
            catch {
                # A reparse point that cannot be resolved must fail closed; an
                # unresolved junction/symlink spelling is not a physical path.
                Write-ErrorObject ("aegis_guard: cannot resolve reparse point: " + $candidate)
            }
        }
        $accumulated = $candidate
    }
    $proven = ConvertTo-ProvenLongPath $accumulated
    if ($null -eq $proven) {
        Write-ErrorObject ("aegis_guard: cannot prove long path: " + $accumulated)
    }
    return $proven
}

# ---------------------------------------------------------------------------
# host long-name expansion (GetLongPathNameW)
#
# Rule 1 must compare the long spelling, never the spelling's shape.  A real
# NTFS 8.3 alias can put a tilde in its 1-3 character extension (ENV~1.~~X) or
# a second tilde in its short base (ENVA~B~1.C); neither is inside a fixed
# "8.3-shaped" grammar, so an expansion decided by that grammar leaves the
# protected file readable through its alias.  Every component of every target
# is therefore converted through the host long-name API unconditionally.  The
# API is the proof: an existing component that cannot be converted, or a
# returned component that still matches the short-name shape, is a typed
# resolution error, so the guard fails closed instead of comparing a spelling
# it cannot prove long.
# ---------------------------------------------------------------------------

$script:HostLongPathMethod = $null
$script:HostLongPathMember = @'
[DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
public static extern uint GetLongPathNameW(string lpszShortPath, System.Text.StringBuilder lpszLongPath, uint cchBuffer);
[DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
public static extern uint GetShortPathNameW(string lpszLongPath, System.Text.StringBuilder lpszShortPath, uint cchBuffer);
'@

function Initialize-HostLongPathApi {
    if ($null -ne $script:HostLongPathMethod) { return $script:HostLongPathMethod }
    $existing = 'AegisGuard.HostLongPath' -as [type]
    if ($null -ne $existing) {
        $script:HostLongPathMethod = $existing
        return $script:HostLongPathMethod
    }
    try {
        $script:HostLongPathMethod = Add-Type -Namespace AegisGuard -Name HostLongPath `
            -MemberDefinition $script:HostLongPathMember -PassThru -ErrorAction Stop
    }
    catch {
        $script:HostLongPathMethod = $null
    }
    return $script:HostLongPathMethod
}

function ConvertTo-HostLongPath([string]$Path) {
    $method = Initialize-HostLongPathApi
    if ($null -eq $method) { return $null }
    $buffer = New-Object System.Text.StringBuilder 32768
    $length = $method::GetLongPathNameW($Path, $buffer, 32768)
    if ($length -eq 0) { return $null }
    if ($length -ge 32768) {
        $buffer = New-Object System.Text.StringBuilder ([int]$length + 1)
        $length = $method::GetLongPathNameW($Path, $buffer, [int]$length + 1)
        if ($length -eq 0) { return $null }
    }
    return $buffer.ToString(0, [int]$length)
}

function ConvertTo-HostShortPath([string]$Path) {
    $method = Initialize-HostLongPathApi
    if ($null -eq $method) { return $null }
    $buffer = New-Object System.Text.StringBuilder 32768
    $length = $method::GetShortPathNameW($Path, $buffer, 32768)
    if ($length -eq 0) { return $null }
    if ($length -ge 32768) {
        $buffer = New-Object System.Text.StringBuilder ([int]$length + 1)
        $length = $method::GetShortPathNameW($Path, $buffer, [int]$length + 1)
        if ($length -eq 0) { return $null }
    }
    return $buffer.ToString(0, [int]$length)
}

function Test-HostLongFixedPoint([string]$LongPath) {
    # Proof that the spelling is the host's long form: its short form must
    # convert back to exactly the same long spelling.  A long name is a fixed
    # point (including a genuine 8.3-valid literal name, whose short form is
    # itself); a spelling that still contains a short component converts back
    # to a different long spelling and is refused.  No shape grammar is used.
    $short = ConvertTo-HostShortPath $LongPath
    if ($null -eq $short) { return $false }
    $round = ConvertTo-HostLongPath $short
    if ($null -eq $round) { return $false }
    return [string]::Equals($round, $LongPath, [StringComparison]::OrdinalIgnoreCase)
}

function ConvertTo-ProvenLongPath([string]$Path) {
    # Every existing component must convert through GetLongPathNameW and pass
    # the host short/long fixed-point proof.  A component that does not exist has
    # no alias; its Windows-normalised spelling is the name a Write would
    # create, and it is carried through literally.  POSIX hosts have no 8.3
    # namespace and no GetLongPathNameW, so their normalisation is unchanged.
    if (-not $IsWindows) { return [System.IO.Path]::GetFullPath($Path) }
    $normalized = [System.IO.Path]::GetFullPath($Path)
    $root = [System.IO.Path]::GetPathRoot($normalized)
    if ([string]::IsNullOrEmpty($root)) { return $null }
    $rest = $normalized.Substring($root.Length)
    $separators = [char[]]@([System.IO.Path]::DirectorySeparatorChar, [System.IO.Path]::AltDirectorySeparatorChar)
    $parts = @($rest.Split($separators) | Where-Object { $_.Length -gt 0 })
    $expanded = $root
    $missing = $false
    foreach ($part in $parts) {
        $leaf = Strip-AlternateDataStream ([string]$part)
        $leaf = $leaf.TrimEnd([char[]]@(' ', '.'))
        if ($leaf.Length -eq 0 -or
            [string]::Equals($leaf, '..', [StringComparison]::Ordinal)) {
            return $null
        }
        if (-not $missing) {
            $candidate = [System.IO.Path]::Combine($expanded, $leaf)
            if ([System.IO.File]::Exists($candidate) -or
                [System.IO.Directory]::Exists($candidate)) {
                $long = ConvertTo-HostLongPath $candidate
                if ($null -eq $long) { return $null }
                if (-not (Test-HostLongFixedPoint $long)) { return $null }
                $expanded = $long
                continue
            }
            $missing = $true
        }
        $expanded = [System.IO.Path]::Combine($expanded, $leaf)
    }
    return [System.IO.Path]::GetFullPath($expanded)
}

function Strip-AlternateDataStream([string]$Part) {
    for ($index = 0; $index -lt $Part.Length; $index++) {
        if ($Part[$index] -ne ':') { continue }
        if ($index -eq 1 -and $Part[0] -match '[A-Za-z]') { continue }
        return $Part.Substring(0, $index)
    }
    return $Part
}

function ConvertTo-ComparablePath([string]$Path) {
    # Normalise a Windows spelling for comparison with the active policy:
    # remove the \\?\ and \\.\ prefixes, strip a default/named stream from
    # the final component, trim the Windows-insignificant trailing dots/spaces,
    # and expand 8.3 short names through Get-Item's long FullName.  A path that
    # does not exist is returned in its normalised lexical form.
    if ([string]::IsNullOrEmpty($Path)) { return '' }
    $value = $Path
    $changed = $true
    while ($changed) {
        $changed = $false
        if ($value.StartsWith('\\?\UNC\', [StringComparison]::OrdinalIgnoreCase)) {
            $value = '\\' + $value.Substring(8)
            $changed = $true
        }
        elseif ($value.StartsWith('\\?\', [StringComparison]::OrdinalIgnoreCase)) {
            $value = $value.Substring(4)
            $changed = $true
        }
        elseif ($value.StartsWith('\\.\', [StringComparison]::OrdinalIgnoreCase)) {
            $value = $value.Substring(4)
            $changed = $true
        }
    }
    try {
        $full = [System.IO.Path]::GetFullPath($value)
    }
    catch {
        return $value
    }
    $root = [System.IO.Path]::GetPathRoot($full)
    if ([string]::IsNullOrEmpty($root)) { return $full }
    $rest = $full.Substring($root.Length)
    $separators = [char[]]@([System.IO.Path]::DirectorySeparatorChar, [System.IO.Path]::AltDirectorySeparatorChar)
    $parts = @($rest.Split($separators) | Where-Object { $_.Length -gt 0 })
    if ($parts.Length -eq 0) { return [System.IO.Path]::GetFullPath($root) }
    $leaf = Strip-AlternateDataStream ([string]$parts[$parts.Length - 1])
    $leaf = $leaf.TrimEnd([char[]]@(' ', '.'))
    if ($leaf.Length -eq 0) { $leaf = [string]$parts[$parts.Length - 1] }
    $parts[$parts.Length - 1] = $leaf
    $joined = $parts -join [string][System.IO.Path]::DirectorySeparatorChar
    $normalized = [System.IO.Path]::Combine($root, $joined)
    try {
        $item = Get-Item -LiteralPath $normalized -Force -ErrorAction Stop
        if ($null -ne $item) {
            return [System.IO.Path]::GetFullPath($item.FullName)
        }
    }
    catch {
        # Non-existent target: the normalised lexical path is the best name.
    }
    return $normalized
}

# ---------------------------------------------------------------------------
# Unicode case folding (B2): str.casefold(), not ToLowerInvariant().
#
# The oracle folds with Python's str.casefold().  ToLowerInvariant() differs for
# a small set of code points, so a path the oracle denies can be allowed here.
# The protected constants are pure ASCII, so only a CaseFolding mapping whose
# output is entirely ASCII can change a folded component into an ASCII
# protected name.  Every such mapping is listed below: U+00DF/U+1E9E -> "ss",
# U+017F -> "s", and the six Latin ligatures.  Every other differing mapping
# (e.g. U+0130 or the Greek iota forms) leaves a non-ASCII code point or an
# ASCII letter followed by a combining mark, so an ordinal comparison cannot
# match the ASCII protected names.  The table is therefore complete for this
# fold, not a general-purpose Unicode casefold.
#
# This table fixes only the fold.  It does not make the comparison safe: a
# culture-aware operator ignores zero-width (U+200B) and bidi formatting
# (U+202E) characters without changing the folded text.  The earlier port used
# -eq/-ceq/-like here, so "sett<U+0130>ngs.json" matched "settings*.json" and
# "<U+202E>.env" compared equal to ".env" (false denies the sh oracle does not
# make), and "aegis-policy-line/1<U+200B>" parsed as the version line.  That
# defect was in the operator, not this table.  All comparisons after
# ConvertTo-CaseFold are ordinal; keep them that way.
# ---------------------------------------------------------------------------

$CaseFoldExpansions = [ordered]@{
    ([string][char]0x00DF) = 'ss'   # LATIN SMALL LETTER SHARP S
    ([string][char]0x1E9E) = 'ss'   # LATIN CAPITAL LETTER SHARP S
    ([string][char]0x017F) = 's'    # LATIN SMALL LETTER LONG S
    ([string][char]0xFB00) = 'ff'   # LATIN SMALL LIGATURE FF
    ([string][char]0xFB01) = 'fi'   # LATIN SMALL LIGATURE FI
    ([string][char]0xFB02) = 'fl'   # LATIN SMALL LIGATURE FL
    ([string][char]0xFB03) = 'ffi'  # LATIN SMALL LIGATURE FFI
    ([string][char]0xFB04) = 'ffl'  # LATIN SMALL LIGATURE FFL
    ([string][char]0xFB05) = 'st'   # LATIN SMALL LIGATURE LONG S T
    ([string][char]0xFB06) = 'st'   # LATIN SMALL LIGATURE ST
}

function ConvertTo-CaseFold([string]$Value) {
    $folded = $Value.ToLowerInvariant()
    foreach ($key in $CaseFoldExpansions.Keys) {
        $folded = $folded.Replace([string]$key, [string]$CaseFoldExpansions[$key])
    }
    return $folded
}

function Test-DriveRelativeSpelling([string]$Value) {
    # F2: a drive-relative spelling (C:, C:name, C:..\name) is resolved by the
    # host against a per-drive process current directory, not the payload cwd.
    # After folding backslashes to forward slashes the class is exactly
    # ^[A-Za-z]:($|[^/]).  Reject the whole class before any host resolution,
    # so the drive colon is never stripped as an ADS colon and the spelling is
    # never resolved against the payload cwd.
    if ($null -eq $Value -or $Value.Length -lt 2) { return $false }
    $folded = $Value.Replace([char]92, [char]47)
    return ($folded -match '^[A-Za-z]:($|[^/])')
}

function Get-TargetParts([string]$Raw, [string]$Cwd, [string]$Repo) {
    if ([System.IO.Path]::IsPathRooted($Raw)) {
        $candidate = $Raw
    }
    else {
        $candidate = [System.IO.Path]::Combine($Cwd, $Raw)
    }
    $target = Resolve-HostPath $candidate
    $relative = [System.IO.Path]::GetRelativePath($Repo, $target)
    $outside = [System.IO.Path]::IsPathRooted($relative)
    if (-not $outside) {
        if ([string]::Equals($relative, '..', [StringComparison]::Ordinal) -or
            $relative.StartsWith('..' + [System.IO.Path]::DirectorySeparatorChar, [StringComparison]::Ordinal) -or
            $relative.StartsWith('../', [StringComparison]::Ordinal)) {
            $outside = $true
        }
    }
    $text = if ($outside) { $target } else { $relative }
    $text = $text.Replace([char]92, [char]47)
    $rawParts = @($text.Split('/') | Where-Object {
        $_.Length -gt 0 -and -not [string]::Equals($_, '.', [StringComparison]::Ordinal)
    })
    $parts = New-Object 'System.Collections.Generic.List[string]'
    for ($index = 0; $index -lt $rawParts.Length; $index++) {
        $part = [string]$rawParts[$index]
        if ([string]::Equals($part, '..', [StringComparison]::Ordinal)) {
            if ($parts.Count -gt 0) { $parts.RemoveAt($parts.Count - 1) }
            continue
        }
        if ($index -eq $rawParts.Length - 1) {
            $part = Strip-AlternateDataStream $part
        }
        $folded = $part -replace '[ .]+$', ''
        if ($folded.Length -eq 0 -or
            [string]::Equals($folded, '..', [StringComparison]::Ordinal)) {
            return [pscustomobject]@{
                ambiguous = $true
                parts = @()
            }
        }
        $parts.Add((ConvertTo-CaseFold $folded))
    }
    return [pscustomobject]@{
        ambiguous = $false
        parts = @($parts)
        target = $target
    }
}

function Get-FileIdentity([string]$Path) {
    # Host file identity for an existing file.  Two names for the same object,
    # including a hard link, return the same value.  $null means the identity
    # could not be established; callers must treat that as fail-closed for the
    # active policy and for any existing target they cannot identify.
    if (-not [System.IO.File]::Exists($Path)) { return $null }
    $identity = $null
    if ($IsWindows) {
        # Windows: the volume/file ID fsutil reports.  fsutil consumes a
        # redirected stdin handle, so the caller runs this only after the hook
        # payload has been read.
        try {
            $output = & fsutil file queryfileid $Path 2>$null
            if ($LASTEXITCODE -eq 0) {
                foreach ($line in @($output)) {
                    if ([string]$line -match '(0x[0-9A-Fa-f]+)') {
                        $identity = $Matches[1].ToLowerInvariant()
                        break
                    }
                }
            }
        }
        catch {
            $identity = $null
        }
    }
    else {
        # POSIX: GNU stat dev:inode.  Try the BSD spelling too so macOS can
        # still supply an identity.  Validate the shape so GNU stat -f output
        # (filesystem data) cannot be mistaken for an identity.
        try {
            $output = & stat -c '%d:%i' $Path 2>$null
            $text = (@($output) -join '').Trim()
            if ($LASTEXITCODE -ne 0 -or $text -notmatch '^[0-9]+:[0-9]+$') {
                $output = & stat -f '%d:%i' $Path 2>$null
                $text = (@($output) -join '').Trim()
            }
            if ($LASTEXITCODE -eq 0 -and $text -match '^[0-9]+:[0-9]+$') {
                $identity = $text
            }
        }
        catch {
            $identity = $null
        }
    }
    return $identity
}

function Read-ProtectedFloor {
    # The built-in floor is one list shared with the JSON guard and the sh
    # port: tools/aegis_guard/default-denied-paths.txt beside the guard module.
    # A missing, unreadable, empty or unrecognised list is an error (exit 2),
    # never an empty floor: an empty floor would allow every credential path.
    $directory = $PSScriptRoot
    if ([string]::IsNullOrEmpty($directory)) {
        throw 'cannot locate the protected-path floor: the script directory is unknown'
    }
    $path = [System.IO.Path]::GetFullPath(
        (Join-Path $directory '../aegis_guard/default-denied-paths.txt'))
    if (-not [System.IO.File]::Exists($path)) {
        throw ("protected-path floor not found: {0}" -f $path)
    }
    $text = [System.IO.File]::ReadAllText($path, [System.Text.Encoding]::UTF8)
    $entries = New-Object 'System.Collections.Generic.List[object]'
    $count = 0
    foreach ($line in $text.Split("`n")) {
        $entry = $line
        if ($entry.EndsWith("`r", [StringComparison]::Ordinal)) {
            $entry = $entry.Substring(0, $entry.Length - 1)
        }
        if ($entry.Length -eq 0 -or
            $entry.StartsWith('#', [StringComparison]::Ordinal)) {
            continue
        }
        if ($entry.Contains("`r")) {
            throw ("protected-path floor has an interior CR: {0}" -f $path)
        }
        foreach ($character in [char[]]@(' ', "`t", '|', '(', ')', '\', '"', "'", '[', ']')) {
            if ($entry.Contains([string]$character)) {
                throw ("unsupported protected-path floor entry: {0}" -f $entry)
            }
        }
        if ($entry -cmatch '[A-Z]') {
            throw ("protected-path floor entries must be lowercase: {0}" -f $entry)
        }
        $kind = ''
        $value = ''
        if ($entry.StartsWith('**/', [StringComparison]::Ordinal)) {
            $rest = $entry.Substring(3)
            if ($rest.EndsWith('/**', [StringComparison]::Ordinal)) {
                $value = $rest.Substring(0, $rest.Length - 3)
                $kind = 'component'
            }
            else {
                $value = $rest
                $kind = 'final'
            }
            if ($value.Length -eq 0 -or $value.Contains('/')) {
                throw ("unsupported protected-path floor entry: {0}" -f $entry)
            }
        }
        elseif ($entry.Contains('/')) {
            throw ("unsupported protected-path floor entry: {0}" -f $entry)
        }
        else {
            $value = $entry
            $kind = 'component'
        }
        $wildcard = [System.Management.Automation.WildcardPattern]::new(
            $value,
            ([System.Management.Automation.WildcardOptions]::IgnoreCase -bor
                [System.Management.Automation.WildcardOptions]::CultureInvariant))
        $entries.Add([pscustomobject]@{
            kind = $kind
            text = $value
            wildcard = $wildcard
        })
        $count++
    }
    if ($count -eq 0) {
        throw ("protected-path floor is empty: {0}" -f $path)
    }
    return [pscustomobject]@{
        # ToArray, not @($list): this host's @() rejects a generic List[object]
        # with "Argument types do not match".
        entries = $entries.ToArray()
        source = $path
    }
}

function Get-ProtectedProblem([string]$Raw, [string]$Key, [string]$Cwd, [string]$Repo) {
    if (Test-DriveRelativeSpelling $Raw) {
        Write-ErrorObject ("aegis_guard: drive-relative path is not supported for {0}: {1}" -f $Key, $Raw)
    }
    $resolved = Get-TargetParts $Raw $Cwd $Repo
    if ($resolved.ambiguous) {
        return ("ambiguous path component for {0}: {1}" -f $Key, $Raw)
    }
    $parts = @($resolved.parts)
    if ($parts.Length -eq 0) { return $null }
    $final = [string]$parts[$parts.Length - 1]
    foreach ($part in $parts) {
        if ([string]::Equals($part, '.aegis', [StringComparison]::Ordinal)) {
            return ("protected path '.aegis/' for {0}: {1}" -f $Key, $Raw)
        }
    }
    if ($parts.Length -gt 1 -and
        [string]::Equals($parts[$parts.Length - 2], '.claude', [StringComparison]::Ordinal) -and
        $final.StartsWith('settings', [StringComparison]::Ordinal) -and
        $final.EndsWith('.json', [StringComparison]::Ordinal)) {
        return ("protected path '.claude/settings*.json' for {0}: {1}" -f $Key, $Raw)
    }
    if ([string]::Equals($final, '.env', [StringComparison]::Ordinal) -or
        [string]::Equals($final, '.envrc', [StringComparison]::Ordinal) -or
        $final.StartsWith('.env.', [StringComparison]::Ordinal) -or
        $final.StartsWith('.envrc.', [StringComparison]::Ordinal)) {
        return ("protected path '.env' for {0}: {1}" -f $Key, $Raw)
    }
    if ($null -eq $script:ProtectedFloor) {
        # Fail closed: a floor that was not loaded is not an empty floor.
        return ("protected-path floor unavailable for {0}: {1}" -f $Key, $Raw)
    }
    # The floor is matched in list order, the same order the JSON guard uses,
    # so the reason names the same first-matching pattern.
    foreach ($entry in $script:ProtectedFloor.entries) {
        if ([string]::Equals($entry.kind, 'final', [StringComparison]::Ordinal)) {
            if ($entry.wildcard.IsMatch($final)) {
                return ("protected path '**/{0}' for {1}: {2}" -f $entry.text, $Key, $Raw)
            }
            continue
        }
        foreach ($part in $parts) {
            if ($entry.wildcard.IsMatch([string]$part)) {
                return ("protected path '**/{0}/**' for {1}: {2}" -f $entry.text, $Key, $Raw)
            }
        }
    }
    # F3: the active line policy is authorization data.  Protect the file the
    # port actually read by resolved path and by host file identity, so a
    # --lines location outside the fixed protected names (config/policy.lines)
    # and a hard link to it are both denied.
    $target = [string]$resolved.target
    $targetComparable = ConvertTo-ComparablePath $target
    if ($script:ActivePolicyComparablePath.Length -gt 0 -and
        [StringComparer]::OrdinalIgnoreCase.Equals($targetComparable, $script:ActivePolicyComparablePath)) {
        return ("protected path 'active line policy' for {0}: {1}" -f $Key, $Raw)
    }
    if ([System.IO.File]::Exists($targetComparable)) {
        $identity = Get-FileIdentity $targetComparable
        if ($null -eq $identity) {
            # Do not let an identity failure skip the comparison: an existing
            # target that cannot be identified might be the active policy by a
            # hard link, so this is fail-closed and names the argument.
            return ("active line policy identity could not be checked for {0}: {1}" -f $Key, $Raw)
        }
        if ([string]::Equals($identity, $script:ActivePolicyIdentity, [StringComparison]::Ordinal)) {
            return ("protected path 'active line policy' for {0}: {1}" -f $Key, $Raw)
        }
    }
    return $null
}

# ---------------------------------------------------------------------------
# rule 3: fixed git push / git merge, regardless of the allow-list.
#
# The tokenisation reproduces Python's shlex.split(posix=False), the oracle's
# rule-3 reading (line_policy._command_tokens):
#   * ' ', tab, CR and LF separate tokens;
#   * a quote opens a quoted token only when it is the token's first character;
#     the matching quote is part of the token and ENDS it, so "git"push is the
#     two tokens "git" and push, and "git""push" is "git" then "push";
#   * a quote after the first character of a token is literal, as is every
#     backslash (non-POSIX shlex does not process escapes);
#   * an unterminated quote is the only unparseable input; it is denied below,
#     never skipped (fail closed).
# ---------------------------------------------------------------------------

function Test-ShellWhitespace([char]$Character) {
    return ($Character -eq [char]0x20 -or $Character -eq [char]0x09 -or
        $Character -eq [char]0x0D -or $Character -eq [char]0x0A)
}

function Get-TokenBasename([string]$Token) {
    # Mirrors line_policy._command_tokens + _token_basename: strip one matching
    # pair of surrounding quotes, strip whitespace, take the final path
    # component, strip quotes again, then fold and drop a Windows suffix.
    $value = $Token.Trim()
    if ($value.Length -ge 2 -and $value[0] -eq $value[$value.Length - 1] -and
        ($value[0] -eq [char]0x27 -or $value[0] -eq [char]0x22)) {
        $value = $value.Substring(1, $value.Length - 2)
    }
    $normalized = $value.Replace([char]92, [char]47).Trim()
    $slash = $normalized.LastIndexOf('/')
    if ($slash -ge 0) { $normalized = $normalized.Substring($slash + 1) }
    $base = $normalized.Trim([char[]]@([char]0x27, [char]0x22))
    $base = $base.TrimStart([char[]]@('(', '{', '&', '!'))
    $lower = ConvertTo-CaseFold $base
    foreach ($suffix in $WindowsSuffixes) {
        if ($lower.EndsWith($suffix, [StringComparison]::Ordinal)) {
            return $lower.Substring(0, $lower.Length - $suffix.Length)
        }
    }
    return $lower
}

function Split-CommandTokens([string]$Command) {
    # shlex.split(posix=False) semantics; see the rule-3 comment above.
    # Returns {ok, reason, tokens}.  ok=$false means the command has no single
    # consistent reading (an unterminated quote); the caller must deny rather
    # than skip rule 3, because skipping is what B1 exploited.
    $tokens = New-Object 'System.Collections.Generic.List[string]'
    $index = 0
    $length = $Command.Length
    $singleQuote = [char]0x27
    $doubleQuote = [char]0x22
    while ($index -lt $length) {
        $character = $Command[$index]
        if (Test-ShellWhitespace $character) {
            $index++
            continue
        }
        if ($character -eq $singleQuote -or $character -eq $doubleQuote) {
            # A quoted token starts only at token start and ends at the
            # matching quote; the following run is a new token.
            $quote = $character
            $start = $index
            $index++
            while ($index -lt $length -and $Command[$index] -ne $quote) {
                $index++
            }
            if ($index -ge $length) {
                $label = if ($quote -eq $singleQuote) { 'single' } else { 'double' }
                return [pscustomobject]@{
                    ok = $false
                    reason = ('unbalanced ' + $label + ' quote')
                    tokens = @()
                }
            }
            $index++
            $tokens.Add($Command.Substring($start, $index - $start))
            continue
        }
        $start = $index
        while ($index -lt $length -and -not (Test-ShellWhitespace $Command[$index])) {
            $index++
        }
        $tokens.Add($Command.Substring($start, $index - $start))
    }
    return [pscustomobject]@{
        ok = $true
        reason = ''
        tokens = @($tokens)
    }
}

function Get-FixedGitSubcommand([string]$Command) {
    $parsed = Split-CommandTokens $Command
    if (-not $parsed.ok) {
        return [pscustomobject]@{
            ok = $false
            reason = $parsed.reason
            subcommand = $null
        }
    }
    $names = New-Object 'System.Collections.Generic.List[string]'
    foreach ($token in $parsed.tokens) { $names.Add((Get-TokenBasename $token)) }
    for ($index = 0; $index -lt $names.Count; $index++) {
        if (-not [string]::Equals($names[$index], 'git', [StringComparison]::Ordinal)) { continue }
        for ($following = $index + 1; $following -lt $names.Count; $following++) {
            if ([string]::Equals($names[$following], 'push', [StringComparison]::Ordinal) -or
                [string]::Equals($names[$following], 'merge', [StringComparison]::Ordinal)) {
                return [pscustomobject]@{
                    ok = $true
                    reason = ''
                    subcommand = $names[$following]
                }
            }
        }
    }
    return [pscustomobject]@{
        ok = $true
        reason = ''
        subcommand = $null
    }
}

# ---------------------------------------------------------------------------
# one PreToolUse decision
# ---------------------------------------------------------------------------

function Invoke-GuardPort {
    param([version]$Version = $PSVersionTable.PSVersion)
    Assert-SupportedPowerShellVersion -Version $Version
    $arguments = Read-Arguments
    if ($IsWindows -and (Test-DriveRelativeSpelling $arguments['lines'])) {
        Write-ErrorObject ("aegis_guard: drive-relative line policy path is not supported: " + $arguments['lines'])
    }
    $policy = Read-LinePolicy $arguments['lines']
    try {
        $script:ProtectedFloor = Read-ProtectedFloor
    }
    catch {
        Write-ErrorObject ("aegis_guard: " + $_.Exception.Message)
    }
    try {
        $repo = Resolve-HostPath $arguments['repo']
    }
    catch {
        Write-ErrorObject ("aegis_guard: cannot resolve repository: " + $arguments['repo'])
    }
    if (-not [System.IO.Directory]::Exists($repo)) {
        Write-ErrorObject ("aegis_guard: repository not found: " + $arguments['repo'])
    }
    # Read stdin before any external helper: fsutil, used for file identity,
    # consumes a redirected stdin handle.  No tool argument is checked before
    # the active policy's resolved path and identity are recorded, so
    # Get-ProtectedProblem can protect this exact object.
    $payload = Read-HookPayload
    try {
        $script:ActivePolicyPath = Resolve-HostPath $arguments['lines']
    }
    catch {
        Write-ErrorObject ("aegis_guard: cannot resolve line policy: " + $arguments['lines'])
    }
    $script:ActivePolicyIdentity = Get-FileIdentity $script:ActivePolicyPath
    if ($null -eq $script:ActivePolicyIdentity) {
        # Retry once for a transient helper failure before treating identity as
        # unavailable.  Identity is only consulted for path keys, so its
        # absence must not refuse a command that carries no path.
        $script:ActivePolicyIdentity = Get-FileIdentity $script:ActivePolicyPath
    }
    $script:ActivePolicyIdentityUnavailable = ($null -eq $script:ActivePolicyIdentity)
    $script:ActivePolicyComparablePath = ConvertTo-ComparablePath $script:ActivePolicyPath

    $event = $null
    if ($payload.ContainsKey('hook_event_name')) { $event = $payload['hook_event_name'] }
    if (-not ($event -is [string]) -or $event.Length -eq 0) {
        Write-ErrorObject "aegis_guard: hook input field 'hook_event_name' is required"
    }
    if (-not (Test-OrdinalEquals $event 'PreToolUse') -and
        -not (Test-OrdinalEquals $event 'preToolUse') -and
        -not (Test-OrdinalEquals $event 'BeforeTool')) {
        Write-ErrorObject ("aegis_guard: unsupported hook event: " + $event)
    }

    $tool = $null
    if ($payload.ContainsKey('tool_name')) { $tool = $payload['tool_name'] }
    if (-not ($tool -is [string]) -or $tool.Trim().Length -eq 0) {
        Write-ErrorObject "aegis_guard: hook input field 'tool_name' must be a non-empty string"
    }
    $toolInput = $null
    if ($payload.ContainsKey('tool_input')) { $toolInput = $payload['tool_input'] }
    if (-not ($toolInput -is [System.Collections.IDictionary])) {
        Write-ErrorObject "aegis_guard: hook input field 'tool_input' must be a JSON object"
    }

    $cwdRaw = $null
    if ($payload.ContainsKey('cwd')) { $cwdRaw = $payload['cwd'] }
    if ($null -ne $cwdRaw -and -not ($cwdRaw -is [string])) {
        Write-ErrorObject "aegis_guard: hook input field 'cwd' must be a string or null"
    }
    if ([string]::IsNullOrEmpty($cwdRaw)) {
        $cwd = $repo
    }
    elseif (Test-DriveRelativeSpelling $cwdRaw) {
        Write-ErrorObject ("aegis_guard: drive-relative payload cwd is not supported: " + $cwdRaw)
    }
    elseif ([System.IO.Path]::IsPathRooted($cwdRaw)) {
        $cwd = Resolve-HostPath $cwdRaw
    }
    else {
        $cwd = Resolve-HostPath ([System.IO.Path]::Combine($repo, $cwdRaw))
    }

    if ($script:ActivePolicyIdentityUnavailable) {
        $hasPathKey = $false
        foreach ($key in $PathKeys) {
            if ($toolInput.ContainsKey($key)) { $hasPathKey = $true; break }
        }
        if ($hasPathKey) {
            # The active policy is authorization data and a path decision cannot
            # rule out a hard-link alias without its identity.  Refuse only
            # decisions that actually consult a path.
            Write-ErrorObject ("aegis_guard: cannot establish line-policy file identity: " + $arguments['lines'])
        }
    }

    foreach ($key in $PathKeys) {
        if (-not $toolInput.ContainsKey($key)) { continue }
        $raw = $toolInput[$key]
        if (-not ($raw -is [string]) -or $raw.Length -eq 0) {
            Write-DecisionObject 'deny' ("argument '{0}' must be a non-empty string" -f $key) $policy.sha256
        }
        $codepoint = Find-ForbiddenCodepoint $raw
        if ($codepoint -ge 0) {
            Write-ErrorObject ("aegis_guard: argument '{0}' must not contain control character U+{1:X4}" -f $key, $codepoint)
        }
        $problem = Get-ProtectedProblem $raw $key $cwd $repo
        if ($null -ne $problem) {
            Write-DecisionObject 'deny' $problem $policy.sha256
        }
    }

    if (Test-OrdinalEquals $tool 'Bash') {
        $hasCommand = $toolInput.ContainsKey('command')
        # Assign directly from the hashtable index. An if-expression used as the
        # value enumerates a one-element array through the pipeline and unwraps
        # it to a string, which would let ["git status"] take the string branch
        # that the sh port denies as an array. Keep the raw value so the type
        # check below sees System.Object[] and refuses it.
        $command = $null
        if ($hasCommand) { $command = $toolInput['command'] }
        if ($null -eq $command) {
            Write-DecisionObject 'deny' 'Bash requires a command in the line-file allow list' $policy.sha256
        }
        if (-not ($command -is [string])) {
            Write-DecisionObject 'deny' 'Bash command must be a string' $policy.sha256
        }
        $rule3 = Get-FixedGitSubcommand $command
        if (-not $rule3.ok) {
            Write-DecisionObject 'deny' (
                "fixed rule could not be checked safely: " + $rule3.reason) $policy.sha256
        }
        if ($null -ne $rule3.subcommand) {
            Write-DecisionObject 'deny' (
                "fixed rule rejected: git " + $rule3.subcommand) $policy.sha256
        }
        if (-not (Test-OrdinalContains $command $policy.allow)) {
            Write-DecisionObject 'deny' 'Bash command is not on the line-file allow list' $policy.sha256
        }
    }

    Write-DecisionObject 'allow' 'allowed by the line policy' $policy.sha256
}

# Dot-sourcing is the documented test seam: it defines the functions without
# invoking the port.  A normal run ($MyInvocation.InvocationName is the script
# path) always invokes the port.
if ($MyInvocation.InvocationName -ne '.') {
    try {
        Invoke-GuardPort
    }
    catch {
        Write-ErrorObject ("aegis_guard: unexpected error: " + $_.Exception.Message)
    }
}
