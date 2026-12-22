#!/bin/sh
# aegis_guard.sh -- WS3 Stage C, phase C5: the POSIX sh hook port.
#
# Contract (plan 8.6): one hook JSON object on stdin, capped at 8 MiB;
# --lines/--repo on argv; PreToolUse (and its aliases preToolUse/BeforeTool)
# only.  A decision is exactly one JSON object {decision, reason,
# policy_sha256} and one LF on stdout.  An error is exactly one JSON object
# {"error": "..."} and one LF on stderr.  The process exits 0 for allow and 2
# for every block (deny, malformed input, bad line file, unsupported event,
# usage).  No other exit code is emitted.
#
# Rules 1-3 are the line policy's rules (plan 3):
#   1. protect-path on the RESOLVED target: this port uses the host realpath so
#      symlinked prefixes are seen, because the reference oracle has no I/O by
#      contract (delta 5.3).
#   2. Bash: the exact command text must equal an allow-bash value (plan 5.6:
#      text, not the guard's token list; the port is the narrower predicate).
#   3. fixed: deny git push and git merge regardless of the allow-list.
#
# Rule 1 also applies the built-in protected-path floor from
# tools/aegis_guard/default-denied-paths.txt, the same single list the JSON
# guard loads and the ps1 port reads.
#
# No commit, merge, installer, network or repository file-writing action is
# performed.  The script reads stdin, the line file and the shared floor,
# spools the input and line file into a
# private per-invocation temporary directory, and removes that directory on
# exit; it spawns only POSIX text tools.

LC_ALL=C
export LC_ALL
set -u
set -f
umask 077

VERSION_TOKEN='aegis-policy-line/1'
MAX_STDIN_BYTES=8388608
TAB=$(printf '\t')

# Windows/MSYS host classification shared by the early argv guard and resolve_path.
# The marker is independent of uname and cygpath; a POSIX-layer shell that ships
# cygpath is a Windows environment too.
rp_host_is_windows() {
    case "$(uname -s 2>/dev/null || :)" in
        MINGW*|MSYS*|CYGWIN*) return 0 ;;
    esac
    if [ "${OS:-}" = "Windows_NT" ]; then
        return 0
    fi
    command -v cygpath >/dev/null 2>&1
}

# Strict UTF-8 validation with a byte state machine.  od is POSIX and always
# present; iconv is optional, and glibc's conversion accepts obsolete five-byte
# forms, overlongs and UTF-8-encoded surrogates, so it cannot be the validator.
# The state (need, lo, hi) carries across od's output lines; failure is recorded
# in bad and returned from END because an exit in the main block is overridden
# by END in awk.
utf8_valid() {
    od -An -v -tu1 "$1" 2>/dev/null | awk '
    BEGIN { need = 0; lo = 128; hi = 191; bad = 0 }
    {
        for (i = 1; i <= NF; i++) {
            b = $i + 0
            if (bad) continue
            if (need == 0) {
                if (b <= 127) continue
                else if (b >= 194 && b <= 223) { need = 1; lo = 128; hi = 191 }
                else if (b == 224) { need = 2; lo = 160; hi = 191 }
                else if (b >= 225 && b <= 236) { need = 2; lo = 128; hi = 191 }
                else if (b == 237) { need = 2; lo = 128; hi = 159 }
                else if (b >= 238 && b <= 239) { need = 2; lo = 128; hi = 191 }
                else if (b == 240) { need = 3; lo = 144; hi = 191 }
                else if (b >= 241 && b <= 243) { need = 3; lo = 128; hi = 191 }
                else if (b == 244) { need = 3; lo = 128; hi = 143 }
                else bad = 1
            } else {
                if (b < lo || b > hi) bad = 1
                else { need--; lo = 128; hi = 191 }
            }
        }
    }
    END { exit(bad || need != 0 ? 1 : 0) }
    '
}

# ---------------------------------------------------------------------------
# output helpers
# ---------------------------------------------------------------------------

json_escape() {
    AEGIS_TEXT=$1 LC_ALL=C awk '
        BEGIN {
            s = ENVIRON["AEGIS_TEXT"]
            for (i = 1; i < 256; i++) ord[sprintf("%c", i)] = i
            out = ""
            for (i = 1; i <= length(s); i++) {
                c = substr(s, i, 1)
                n = ord[c]
                if (c == "\\") out = out "\\\\"
                else if (c == "\"") out = out "\\\""
                else if (n < 32 || n == 127) out = out sprintf("\\u%04x", n)
                else out = out c
            }
            printf "%s", out
        }'
}

write_error() {
    escaped=$(json_escape "$1")
    printf '{"error":"%s"}\n' "$escaped" >&2
    exit 2
}

write_decision() {
    decision=$1
    reason=$2
    digest=$3
    escaped=$(json_escape "$reason")
    printf '{"decision":"%s","reason":"%s","policy_sha256":"%s"}\n' \
        "$decision" "$escaped" "$digest"
    if [ "$decision" = "allow" ]; then
        exit 0
    fi
    exit 2
}

deny() {
    write_decision deny "$1" "$SHA"
}

# ---------------------------------------------------------------------------
# argv
# ---------------------------------------------------------------------------

LINES_PATH=''
REPO_PATH=''
while [ $# -gt 0 ]; do
    case "$1" in
        --lines)
            if [ $# -lt 2 ]; then write_error 'aegis_guard: --lines requires a path'; fi
            LINES_PATH=$2
            shift 2
            ;;
        --repo)
            if [ $# -lt 2 ]; then write_error 'aegis_guard: --repo requires a path'; fi
            REPO_PATH=$2
            shift 2
            ;;
        --lines=*)
            LINES_PATH=${1#--lines=}
            shift
            ;;
        --repo=*)
            REPO_PATH=${1#--repo=}
            shift
            ;;
        *)
            write_error "aegis_guard: unknown argument: $1"
            ;;
    esac
done
if [ -z "$LINES_PATH" ]; then write_error 'aegis_guard: --lines is required'; fi
if [ -z "$REPO_PATH" ]; then write_error 'aegis_guard: --repo is required'; fi

# The Windows host test controls both the early drive-relative argument guard
# and the path resolver.  It must run before the line policy is spooled: a
# drive-relative --lines names a per-drive process directory this guard cannot
# bind, and on Git/MSYS it is otherwise read or rejected under the wrong name.
RP_WINDOWS_HOST=0
if rp_host_is_windows; then
    RP_WINDOWS_HOST=1
fi
if [ "$RP_WINDOWS_HOST" -eq 1 ]; then
    rp_early_lines=$(printf '%s' "$LINES_PATH" | tr '\\' '/') || {
        write_error 'aegis_guard: cannot normalise the line policy path'
    }
    case "$rp_early_lines" in
        [A-Za-z]:|[A-Za-z]:[!/]*)
            write_error "aegis_guard: drive-relative line policy path is not supported: $LINES_PATH"
            ;;
    esac
fi

# ---------------------------------------------------------------------------
# stdin: one UTF-8 JSON object, read once, capped at 8 MiB
# ---------------------------------------------------------------------------

# A private spool directory is created once per invocation.  stdin and the line
# policy are each copied into it byte-for-byte, and every later validation and
# parse reads those snapshots.  This is what makes the size cap count raw bytes
# (not bytes after a shell command substitution has already deleted NUL), makes
# a raw NUL a blocking error instead of a silently deleted byte, and derives
# policy_sha256 from exactly the bytes that were parsed.  It is removed on every
# exit path.
AEGIS_TMP=''
cleanup_aegis_tmp() {
    if [ -n "$AEGIS_TMP" ] && [ -d "$AEGIS_TMP" ]; then
        rm -rf "$AEGIS_TMP"
    fi
}
AEGIS_TMP=$(mktemp -d "${TMPDIR:-/tmp}/aegis_guard.XXXXXX" 2>/dev/null) || {
    write_error 'aegis_guard: no secure temporary directory is available'
}
trap cleanup_aegis_tmp 0 1 2 15
PAYLOAD_FILE=$AEGIS_TMP/stdin.json

# noclobber makes this an exclusive create: the 0700 mktemp directory already
# limits access, and set -C additionally refuses a same-user pre-planted file or
# symlink in the window between mktemp -d and the write.
if ! ( set -C; head -c $((MAX_STDIN_BYTES + 1)) > "$PAYLOAD_FILE" ) 2>/dev/null; then
    write_error 'aegis_guard: cannot create private stdin spool'
fi
payload_bytes=$(wc -c < "$PAYLOAD_FILE" | tr -d ' \t')
case "$payload_bytes" in
    ''|*[!0-9]*) write_error 'aegis_guard: hook input could not be read' ;;
esac
if [ "$payload_bytes" -gt "$MAX_STDIN_BYTES" ]; then
    write_error 'aegis_guard: hook input is too large'
fi
if [ "$payload_bytes" -eq 0 ]; then
    write_error 'aegis_guard: hook input is empty'
fi
if od -An -v -tu1 "$PAYLOAD_FILE" | awk '
    { for (i = 1; i <= NF; i++) if ($i == 0) { found = 1; exit } }
    END { exit(found ? 0 : 1) }'; then
    write_error 'aegis_guard: NUL is not allowed in hook input'
fi
payload=$(cat "$PAYLOAD_FILE")
if [ -z "$(printf '%s' "$payload" | tr -d '[:space:]')" ]; then
    write_error 'aegis_guard: hook input is empty'
fi
if ! utf8_valid "$PAYLOAD_FILE"; then
    write_error 'aegis_guard: hook input is not valid UTF-8'
fi

JSON_AWK='
function fail(msg) { print "E:" msg; failed = 1; exit 1 }
function utf8(cp) {
    if (cp == 0) { has_nul = 1; return "?" }
    if (cp < 128) return sprintf("%c", cp)
    if (cp < 2048) return sprintf("%c%c", 192 + int(cp / 64), 128 + cp % 64)
    if (cp < 65536) return sprintf("%c%c%c", 224 + int(cp / 4096), 128 + int(cp / 64) % 64, 128 + cp % 64)
    if (cp < 1114112) return sprintf("%c%c%c%c", 240 + int(cp / 262144), 128 + int(cp / 4096) % 64, 128 + int(cp / 64) % 64, 128 + cp % 64)
    return "?"
}
function hex4(   i, ch, cp, d) {
    cp = 0
    for (i = 0; i < 4; i++) {
        pos++
        ch = tolower(substr(s, pos, 1))
        d = index("0123456789abcdef", ch) - 1
        if (d < 0) fail("invalid unicode escape")
        cp = cp * 16 + d
    }
    return cp
}
function skipws(   c) {
    while (pos <= n) {
        c = substr(s, pos, 1)
        if (c == " " || c == "\t" || c == "\n" || c == "\r") pos++
        else break
    }
}
# The recognised payload paths are derived from the structural key chain, not
# from a flattened dotted string.  A JSON key that literally contains dots (for
# example "tool_input.command" at the envelope root) is therefore only a key;
# it can never stand in for a nested field.  LEVEL is the depth of the value
# being parsed (root object = 0, its fields = 1, tool_input fields = 2), and
# KEY[1..LEVEL] is the actual key chain.  An array is stored as kind "array"
# at its own recognised path; IGNORED is non-zero while its elements are
# parsed, so no element can update a recognised field no matter how deeply it
# is nested.
function recognized(level,   first, second) {
    if (level == 1) {
        first = KEY[1]
        if (first == "hook_event_name" || first == "tool_name" ||
            first == "cwd" || first == "tool_input") return first
        return ""
    }
    if (level == 2) {
        first = KEY[1]
        second = KEY[2]
        if (first != "tool_input") return ""
        if (second == "path" || second == "file_path" ||
            second == "notebook_path" || second == "command")
            return "tool_input." second
        return ""
    }
    return ""
}
function store(kind, value,   path, k, n, doomed, i) {
    if (IGNORED > 0) return
    path = recognized(LEVEL)
    if (path == "") return
    # Structural last-wins: a duplicate key replaces the whole earlier value,
    # so entries recorded below this path describe a value that no longer
    # exists and must not survive the reassignment.  Collect the doomed keys
    # first: deleting an element while its array is being traversed is not
    # portable across POSIX awk implementations.
    n = 0
    for (k in K) {
        if (index(k, path ".") == 1) doomed[++n] = k
    }
    for (i = 1; i <= n; i++) {
        delete K[doomed[i]]
        delete V[doomed[i]]
    }
    K[path] = kind
    V[path] = value
}
function parse_string(   out, c, e, cp, lo, save, code) {
    pos++
    out = ""
    while (pos <= n) {
        c = substr(s, pos, 1)
        if (c == "\"") { pos++; g_str = out; return }
        if (c == "\\") {
            pos++
            if (pos > n) fail("unterminated string")
            e = substr(s, pos, 1)
            if (e == "\"") out = out "\""
            else if (e == "\\") out = out "\\"
            else if (e == "/") out = out "/"
            else if (e == "b") out = out sprintf("%c", 8)
            else if (e == "f") out = out sprintf("%c", 12)
            else if (e == "n") out = out sprintf("%c", 10)
            else if (e == "r") out = out sprintf("%c", 13)
            else if (e == "t") out = out sprintf("%c", 9)
            else if (e == "u") {
                cp = hex4()
                if (cp >= 55296 && cp <= 56319) {
                    save = pos
                    if (substr(s, pos + 1, 2) == "\\u") {
                        pos += 2
                        lo = hex4()
                        if (lo >= 56320 && lo <= 57343) {
                            cp = 65536 + (cp - 55296) * 1024 + (lo - 56320)
                        } else {
                            pos = save
                            cp = 65533
                        }
                    } else {
                        cp = 65533
                    }
                } else if (cp >= 56320 && cp <= 57343) {
                    cp = 65533
                }
                out = out utf8(cp)
            }
            else fail("invalid escape")
            pos++
            continue
        }
        code = ORD[c]
        if (code < 32) fail("raw control character in a string")
        out = out c
        pos++
    }
    fail("unterminated string")
}
function parse_number(   c) {
    if (substr(s, pos, 1) == "-") pos++
    c = substr(s, pos, 1)
    if (c == "0") pos++
    else if (c ~ /[1-9]/) { while (substr(s, pos, 1) ~ /[0-9]/) pos++ }
    else fail("invalid number")
    if (substr(s, pos, 1) == ".") {
        pos++
        if (substr(s, pos, 1) !~ /[0-9]/) fail("invalid number")
        while (substr(s, pos, 1) ~ /[0-9]/) pos++
    }
    c = substr(s, pos, 1)
    if (c == "e" || c == "E") {
        pos++
        c = substr(s, pos, 1)
        if (c == "+" || c == "-") pos++
        if (substr(s, pos, 1) !~ /[0-9]/) fail("invalid number")
        while (substr(s, pos, 1) ~ /[0-9]/) pos++
    }
}
function expect_lit(lit,   i) {
    for (i = 1; i <= length(lit); i++) {
        if (substr(s, pos, 1) != substr(lit, i, 1)) fail("invalid literal")
        pos++
    }
}
function parse_array(level,   c) {
    pos++
    LEVEL = level
    # A recognized array-valued field has kind "array", it is not absent.
    # Record the array before suppressing element stores, so the shell type
    # checks see the array (and a later array replaces an earlier string)
    # instead of leaving a protected value looking missing.
    store("array", "")
    IGNORED++
    skipws()
    if (substr(s, pos, 1) == "]") { IGNORED--; pos++; return }
    while (1) {
        # Elements are structural noise: parse each one in its own scope and
        # suppress every store until the array is complete.  The parser stays
        # total: every element is still read and validated.
        parse_value(level + 1)
        skipws()
        c = substr(s, pos, 1)
        if (c == ",") { pos++; continue }
        if (c == "]") { IGNORED--; pos++; return }
        IGNORED--
        fail("expected a comma or a closing bracket")
    }
}
function parse_object(level,   c, key) {
    pos++
    LEVEL = level
    store("object", "")
    skipws()
    if (substr(s, pos, 1) == "}") { pos++; return }
    while (1) {
        skipws()
        if (substr(s, pos, 1) != "\"") fail("object key must be a string")
        parse_string()
        key = g_str
        skipws()
        if (substr(s, pos, 1) != ":") fail("expected a colon")
        pos++
        KEY[level + 1] = key
        parse_value(level + 1)
        skipws()
        c = substr(s, pos, 1)
        if (c == ",") { pos++; continue }
        if (c == "}") { pos++; return }
        fail("expected a comma or a closing brace")
    }
}
function parse_value(level,   c) {
    skipws()
    if (pos > n) fail("unexpected end of input")
    c = substr(s, pos, 1)
    LEVEL = level
    if (c == "\"") { parse_string(); store("string", g_str); return }
    if (c == "{") { parse_object(level); return }
    if (c == "[") { parse_array(level); return }
    if (c == "t") { expect_lit("true"); store("bool", ""); return }
    if (c == "f") { expect_lit("false"); store("bool", ""); return }
    if (c == "n") { expect_lit("null"); store("null", ""); return }
    if (c == "-" || c ~ /[0-9]/) { parse_number(); store("number", ""); return }
    fail("unexpected character")
}
function shell_escape(v,   out, i, c, code) {
    out = ""
    for (i = 1; i <= length(v); i++) {
        c = substr(v, i, 1)
        code = ORD[c]
        if (c == "\\") out = out "\\\\"
        else if (code == 10) out = out "\\n"
        else if (code == 13) out = out "\\r"
        else if (code == 9) out = out "\\t"
        else if (code < 32 || code == 127) out = out "\\0" sprintf("%03o", code)
        else out = out c
    }
    return out
}
function emit(path,   k, v) {
    if (!(path in K)) return
    k = K[path]
    if (k == "string") v = V[path]
    else v = ""
    printf "K:%s\t%s\t%s\n", path, k, shell_escape(v)
}
BEGIN {
    for (i = 1; i < 256; i++) ORD[sprintf("%c", i)] = i
    pos = 1
    n = 0
    failed = 0
    has_nul = 0
    LEVEL = 0
    IGNORED = 0
}
{ s = s $0 "\n" }
END {
    if (failed) exit 1
    n = length(s)
    skipws()
    if (pos > n) fail("hook input is empty")
    if (substr(s, pos, 1) != "{") fail("hook input must be a JSON object")
    parse_value(0)
    skipws()
    if (pos <= n) fail("trailing data after the JSON object")
    if (has_nul) fail("NUL is not allowed in hook input")
    emit("hook_event_name")
    emit("tool_name")
    emit("cwd")
    emit("tool_input")
    emit("tool_input.path")
    emit("tool_input.file_path")
    emit("tool_input.notebook_path")
    emit("tool_input.command")
    exit 0
}
'

json_out=$(printf '%s\n' "$payload" | awk "$JSON_AWK")
json_rc=$?
if [ "$json_rc" -ne 0 ]; then
    case "$json_out" in
        E:*) write_error "aegis_guard: ${json_out#E:}" ;;
        *) write_error 'aegis_guard: hook input is not valid JSON' ;;
    esac
fi

EVENT_KIND=missing; EVENT_VAL=''
TOOL_KIND=missing; TOOL_VAL=''
CWD_KIND=missing; CWD_VAL=''
TI_KIND=missing
K_PATH_KIND=missing; K_PATH_VAL=''
K_FILE_KIND=missing; K_FILE_VAL=''
K_NOTE_KIND=missing; K_NOTE_VAL=''
CMD_KIND=missing; CMD_VAL=''

while IFS= read -r record; do
    [ -z "$record" ] && continue
    record=${record#K:}
    key=${record%%"$TAB"*}
    rest=${record#*"$TAB"}
    kind=${rest%%"$TAB"*}
    esc=${rest#*"$TAB"}
    # B3: a bare command substitution strips every trailing LF, so a command
    # ending in one compared equal to one without it.  Append a non-LF sentinel
    # before the substitution and remove exactly that sentinel afterwards.
    cmp=$(printf '%b.' "$esc")
    value=${cmp%.}
    case "$key" in
        hook_event_name) EVENT_KIND=$kind; EVENT_VAL=$value ;;
        tool_name) TOOL_KIND=$kind; TOOL_VAL=$value ;;
        cwd) CWD_KIND=$kind; CWD_VAL=$value ;;
        tool_input) TI_KIND=$kind ;;
        tool_input.path) K_PATH_KIND=$kind; K_PATH_VAL=$value ;;
        tool_input.file_path) K_FILE_KIND=$kind; K_FILE_VAL=$value ;;
        tool_input.notebook_path) K_NOTE_KIND=$kind; K_NOTE_VAL=$value ;;
        tool_input.command) CMD_KIND=$kind; CMD_VAL=$value ;;
    esac
done <<AEGIS_JSON_RECORDS
$json_out
AEGIS_JSON_RECORDS

if [ "$EVENT_KIND" != "string" ] || [ -z "$EVENT_VAL" ]; then
    write_error "aegis_guard: hook input field 'hook_event_name' is required"
fi
case "$EVENT_VAL" in
    PreToolUse|preToolUse|BeforeTool) ;;
    *) write_error "aegis_guard: unsupported hook event: $EVENT_VAL" ;;
esac
if [ "$TOOL_KIND" != "string" ]; then
    write_error "aegis_guard: hook input field 'tool_name' must be a non-empty string"
fi
case "$TOOL_VAL" in
    *[![:space:]]*) ;;
    *) write_error "aegis_guard: hook input field 'tool_name' must be a non-empty string" ;;
esac
if [ "$TI_KIND" != "object" ]; then
    write_error "aegis_guard: hook input field 'tool_input' must be a JSON object"
fi
if [ "$CWD_KIND" != "missing" ] && [ "$CWD_KIND" != "null" ] && [ "$CWD_KIND" != "string" ]; then
    write_error "aegis_guard: hook input field 'cwd' must be a string or null"
fi

# ---------------------------------------------------------------------------
# line file: byte checks first, then the G1-G11 parser
# ---------------------------------------------------------------------------

if [ -d "$LINES_PATH" ]; then
    write_error "aegis_guard: line policy is not a file: $LINES_PATH"
fi
if [ ! -e "$LINES_PATH" ]; then
    write_error "aegis_guard: line policy not found: $LINES_PATH"
fi
if [ ! -r "$LINES_PATH" ]; then
    write_error "aegis_guard: line policy unreadable: $LINES_PATH"
fi
if [ ! -s "$LINES_PATH" ]; then
    write_error 'aegis_guard: line policy is an empty file'
fi

# Snapshot the line policy once.  Every validation, parse and digest below reads
# this one byte-identical copy, so a file swapped between opens cannot produce a
# decision from one content and a policy_sha256 from another.
POLICY_FILE=$AEGIS_TMP/policy.lines
if ! ( set -C; cat < "$LINES_PATH" > "$POLICY_FILE" ) 2>/dev/null; then
    write_error "aegis_guard: cannot create private line-policy spool: $LINES_PATH"
fi
if [ ! -s "$POLICY_FILE" ]; then
    write_error 'aegis_guard: line policy is an empty file'
fi

bom=$(head -c 3 "$POLICY_FILE" | od -An -tx1 | tr -d ' \n')
if [ "$bom" = "efbbbf" ]; then
    write_error 'aegis_guard: a UTF-8 BOM is not allowed in a line file'
fi
if ! utf8_valid "$POLICY_FILE"; then
    write_error 'aegis_guard: line policy is not valid UTF-8'
fi
byte_flags=$(od -An -v -tu1 "$POLICY_FILE" | awk '
    { for (i = 1; i <= NF; i++) { if ($i == 0) nul = 1; if ($i == 13) cr = 1 } }
    END { if (nul) printf "N"; if (cr) printf "C" }')
case "$byte_flags" in
    *N*) write_error 'aegis_guard: NUL is not allowed in a line file' ;;
esac
case "$byte_flags" in
    *C*) write_error 'aegis_guard: CR is not allowed in a line file' ;;
esac
last_byte=$(tail -c 1 "$POLICY_FILE" | od -An -tu1 | tr -d ' \n')
if [ "$last_byte" != "10" ]; then
    write_error 'aegis_guard: line file is missing final LF'
fi

LINE_AWK='
function fail(msg) { print "E:" msg; failed = 1; exit 1 }
function control_codepoint(value,   i, c, code) {
    for (i = 1; i <= length(value); i++) {
        c = substr(value, i, 1)
        code = ORD[c]
        if (code < 32 || code == 127) return code
    }
    if (index(value, sprintf("%c%c", 194, 133))) return 133
    if (index(value, sprintf("%c%c%c", 226, 128, 168))) return 8232
    if (index(value, sprintf("%c%c%c", 226, 128, 169))) return 8233
    return -1
}
BEGIN {
    for (i = 1; i < 256; i++) ORD[sprintf("%c", i)] = i
    allowcount = 0
    failed = 0
    seen[".aegis/"] = 0
    seen[".claude/settings*.json"] = 0
    seen[".env"] = 0
    version = "aegis-policy-line/1"
}
NR == 1 {
    if ($0 == version) next
    if (substr($0, 1, 1) == "#") fail("missing version token (line 1)")
    if (index($0, "aegis-policy-line/") == 1) fail("unsupported version (line 1)")
    fail("missing version token (line 1)")
}
NR > 1 {
    line = $0
    if (line == "") fail("blank line at line " NR)
    if (substr(line, 1, 1) == "#") next
    if (line == version) fail("duplicate version line " NR)
    delimiter = index(line, " ")
    if (delimiter == 0) fail("directive without value (line " NR ")")
    name = substr(line, 1, delimiter - 1)
    value = substr(line, delimiter + 1)
    if (name != "protect-path" && name != "allow-bash") fail("unknown directive: " name " (line " NR ")")
    codepoint = control_codepoint(value)
    if (codepoint >= 0) {
        fail(sprintf("control character U+%04X in a value (line %d)", codepoint, NR))
    }
    if (name == "protect-path") {
        if (!(value in seen)) fail("unknown protect-path value: " value " (line " NR ")")
        if (seen[value]) fail("duplicate protect-path value: " value " (line " NR ")")
        seen[value] = 1
        next
    }
    if (value == "") fail("allow-bash with empty value (line " NR ")")
    allow[++allowcount] = value
}
END {
    if (failed) exit 1
    if (!seen[".aegis/"]) fail("missing protect-path line: .aegis/")
    if (!seen[".claude/settings*.json"]) fail("missing protect-path line: .claude/settings*.json")
    if (!seen[".env"]) fail("missing protect-path line: .env")
    for (i = 1; i <= allowcount; i++) printf "A:%s\n", allow[i]
}
'

line_out=$(awk "$LINE_AWK" "$POLICY_FILE")
line_rc=$?
if [ "$line_rc" -ne 0 ]; then
    case "$line_out" in
        E:*) write_error "aegis_guard: ${line_out#E:}" ;;
        *) write_error 'aegis_guard: line policy could not be parsed' ;;
    esac
fi
ALLOW_LIST=''
if [ -n "$line_out" ]; then
    ALLOW_LIST=$(printf '%s\n' "$line_out" | sed 's/^A://')
fi

# Physical resolution is mandatory: rule 1 protects the resolved target, so a
# spelling that was not resolved (or could not be) must never reach check_path.
# resolve_path sets RP_RESOLVED and returns non-zero when physical resolution is
# unavailable or the resolver does not produce an absolute path; the callers
# turn that into the port's typed blocking error.  It deliberately has no
# lexical fallback.
# realpath(1) is not portable: GNU coreutils has -e/-m, while macOS and
# FreeBSD accept only -q.  Detect the GNU spelling once.  The BSD fallback uses
# plain realpath for existing paths (it follows symlinks) and cd + pwd -P on the
# deepest existing ancestor for a path that does not exist yet.
REALPATH_GNU=0
if command -v realpath >/dev/null 2>&1; then
    if realpath -e -- / >/dev/null 2>&1 &&
        realpath -m -- "/.aegis_guard_probe_$$" >/dev/null 2>&1; then
        REALPATH_GNU=1
    fi
fi
RP_RESOLVED=''
# Windows 8.3 short names: MSYS realpath preserves the short spelling, so
# ".claude/SETTIN~1.JSO" would be compared literally and the protected file's
# alias would be allowed.  The class is not limited to one alias shape: a real
# NTFS alias can carry a tilde in its 1-3 character extension (ENV~1.~~X) or a
# second tilde in its short base (ENVA~B~1.C), and neither is inside a fixed
# "8.3-shaped" grammar.  The decision must therefore not depend on the
# spelling's shape at all.  On a Windows/MSYS host every path is converted
# through cygpath -w -l unconditionally before the protected comparison, and
# the returned long spelling is what is compared.  The host test runs first, so
# a pure POSIX host spawns neither cygpath nor the proof tools.
#
# A missing, failing or non-expanding cygpath is a resolution failure (fail
# closed), and so is a result that still looks like a short alias and therefore
# cannot be proven long.  The request spelling is never compared literally.
# RP_WINDOWS_HOST is classified once before the early argv guard; the same
# value is used here and by every later host-resolution branch.  The early
# classification is independent of uname and cygpath for the same fail-closed
# reason: a minimal MSYS shell whose PATH lacks both is still Windows.
# Windows names the same object with or without a trailing dot or space on a
# component, and an alternate-data-stream suffix (`:name`) on the final
# component does not change the file.  Normalise those before the host
# conversion so a spelling trick cannot skip it.  Sets RP_SPELLING; a missing
# tr/awk is a resolution failure (fail closed).
rp_normalize_spelling() {
    RP_SPELLING=''
    if ! command -v awk >/dev/null 2>&1; then
        return 1
    fi
    rp_norm=$(printf '%s\n' "$1" | awk '
        {
            gsub(/\\/, "/", $0)
            n = split($0, part, "/")
            out = ""
            for (i = 1; i <= n; i++) {
                name = part[i]
                # Traversal components are navigation, not names whose
                # trailing dots are insignificant.  Deleting "." or ".."
                # rewrote config/../config/policy.lines into a different
                # path before the host resolved it.
                if (name != "" && name != "." && name != "..") {
                    if (i == n) sub(/:.*$/, "", name)
                    folded = name
                    sub(/[ .]+$/, "", folded)
                    # A non-empty component Windows folds to nothing (for
                    # example "...." or " ") names no safe comparison target.
                    # Fail closed: dropping it would let a following ".."
                    # pop a component still in the path.  An empty component
                    # is only a repeated separator and stays empty.
                    if (folded == "" || folded == "..") exit 2
                    name = folded
                }
                out = out (i > 1 ? "/" : "") name
            }
            print out
        }') || return 1
    RP_SPELLING=$rp_norm
    return 0
}
# A non-Windows shell can still name files on a Windows-backed filesystem:
# WSL (and other 9p hosts) expose a Windows drive through a POSIX mount such
# as /mnt/c.  The NTFS 8.3 names resolve there, but there is no cygpath and
# uname is Linux, so RP_WINDOWS_HOST is 0 and the host long-name conversion
# above never runs.  Letting such a spelling fall through to the literal
# comparison allows an 8.3 alias of a protected file (for example ENV~1 for
# .env).  Classify the mount the path is actually on and never silently skip
# expansion: when no host long-name API is available, rp_prove_long_spelling
# below fails closed on any component whose 8.3 status cannot be disproved.
RP_WINMOUNT=0
rp_windows_mount() {
    RP_WINMOUNT=0
    # A Windows/MSYS/Cygwin host already takes the cygpath path in
    # resolve_path, so only a POSIX-classified shell needs this extra probe.
    [ "$RP_WINDOWS_HOST" -eq 0 ] || return 0
    command -v stat >/dev/null 2>&1 || return 0
    rp_wm_probe=$1
    [ -n "$rp_wm_probe" ] || return 0
    # Anchor a relative spelling and back up to the deepest existing
    # component: a mount is a property of the filesystem the existing ancestor
    # lives on, and a write target that does not exist yet shares it.
    case "$rp_wm_probe" in
        /*) ;;
        *) rp_wm_probe=$PWD/$rp_wm_probe ;;
    esac
    while [ ! -e "$rp_wm_probe" ] && [ ! -L "$rp_wm_probe" ]; do
        rp_wm_leaf=${rp_wm_probe##*/}
        rp_wm_parent=${rp_wm_probe%/*}
        if [ -z "$rp_wm_leaf" ] || [ -z "$rp_wm_parent" ] ||
            [ "$rp_wm_parent" = "$rp_wm_probe" ]; then
            return 0
        fi
        rp_wm_probe=$rp_wm_parent
    done
    rp_wm_type=$(stat -f -c '%T' -- "$rp_wm_probe" 2>/dev/null) || return 0
    rp_wm_type=$(printf '%s' "$rp_wm_type" | tr '[:upper:]' '[:lower:]')
    case "$rp_wm_type" in
        v9fs|9p|drvfs|*9p*|*drvfs*) RP_WINMOUNT=1 ;;
    esac
    return 0
}
# True when NAME is a real directory entry of PARENT, not merely a spelling
# the filesystem resolves to one of them.  On DrvFs, readdir returns the long
# names only: an 8.3 alias opens the file but is not a member of this set,
# while a genuine long name that happens to contain '~' is.  This is why a
# character-shape test is not the decision here.  Globbing is disabled for
# the whole port, so re-enable it only inside this subshell, with the verified
# parent quoted; the final comparison is literal string equality.
rp_has_exact_entry() {
    rp_he_parent=$1
    rp_he_name=$2
    [ -n "$rp_he_name" ] || return 1
    case "$rp_he_name" in
        .|..) return 1 ;;
    esac
    # Drop a trailing slash (but keep root as the empty prefix) so the
    # patterns below enumerate the directory rather than an odd "//" spelling.
    case "$rp_he_parent" in
        /) rp_he_parent='' ;;
        */) rp_he_parent=${rp_he_parent%/} ;;
    esac
    (
        set +f
        for rp_he_entry in "$rp_he_parent"/* "$rp_he_parent"/.[!.]* "$rp_he_parent"/..?*; do
            [ -e "$rp_he_entry" ] || [ -L "$rp_he_entry" ] || continue
            if [ "${rp_he_entry##*/}" = "$rp_he_name" ]; then
                exit 0
            fi
        done
        exit 1
    )
}
# Fail-closed long-name proof for a Windows-backed mount whose host has no
# long-name expansion tool.  A component with no tilde cannot be an 8.3 short
# name, because a generated NTFS alias always carries one (the same property
# rp_expand_long relies on).  Every component with a tilde must be a real
# directory entry of its parent; an alias spelling is not, so an unprovable
# spelling is a resolution failure rather than a literal comparison.  The
# proof deliberately does not depend on the alias's shape: ENV~1, ENV~1.LOC,
# ENV~1.~~X and a base-multitilde form are all refused by the same check.
rp_prove_long_spelling() {
    rp_pls_path=$1
    case "$rp_pls_path" in
        /*) ;;
        *) return 1 ;;
    esac
    rp_pls_rest=${rp_pls_path#/}
    rp_pls_prefix=''
    while [ -n "$rp_pls_rest" ]; do
        rp_pls_comp=${rp_pls_rest%%/*}
        case "$rp_pls_rest" in
            */*) rp_pls_rest=${rp_pls_rest#*/} ;;
            *) rp_pls_rest='' ;;
        esac
        [ -n "$rp_pls_comp" ] || continue
        rp_pls_prefix=$rp_pls_prefix/$rp_pls_comp
        case "$rp_pls_comp" in
            *~*)
                rp_pls_parent=${rp_pls_prefix%/*}
                [ -n "$rp_pls_parent" ] || rp_pls_parent=/
                if ! rp_has_exact_entry "$rp_pls_parent" "$rp_pls_comp"; then
                    return 1
                fi
                ;;
        esac
    done
    return 0
}
# rp_expand_long sets RP_EXPANDED from cygpath's host long-name conversion and
# proves the returned spelling.  The proof is the host round trip: the short
# form of the returned long spelling is converted back to a long form, and the
# two long spellings must be identical.  A long spelling is a fixed point; a
# spelling that still contains a short component is not, so both class-A alias
# shapes are refused without any shape grammar.  A missing or failing cygpath,
# a failed proof, or a path that does not exist fails closed: a non-existent
# component has no alias, but it still has to be appended to a proven existing
# prefix, never compared on its own.
rp_expand_long() {
    RP_EXPANDED=''
    command -v cygpath >/dev/null 2>&1 || return 1
    # Fold separators and reject drive-relative spellings before the ADS rule
    # in rp_normalize_spelling can consume the drive colon (C:foo / C: would
    # otherwise become C and resolve as a different file in the process cwd).
    rp_folded=$(printf '%s' "$1" | tr '\\' '/') || return 1
    case "$rp_folded" in
        [A-Za-z]:|[A-Za-z]:[!/]*) return 1 ;;
    esac
    if ! rp_normalize_spelling "$1"; then
        return 1
    fi
    [ -n "$RP_SPELLING" ] || return 1
    # A drive-relative spelling names a per-drive process directory this guard
    # cannot bind; reject it here for callers that did not reject it earlier.
    case "$RP_SPELLING" in
        [A-Za-z]:|[A-Za-z]:[!/]*) return 1 ;;
    esac
    rp_probe=$RP_SPELLING
    rp_remainder=''
    while [ ! -e "$rp_probe" ] && [ ! -L "$rp_probe" ]; do
        rp_leaf=${rp_probe##*/}
        rp_parent=${rp_probe%/*}
        # A drive-absolute path's parent stops at the drive root.  "C:" is the
        # per-drive process directory, not the root; keep the separator so an
        # existing C:/ can be proven and the missing remainder appended to it.
        # The F2 drive-relative class is rejected above, before this walk.
        case "$rp_parent" in
            [A-Za-z]:) rp_parent=$rp_parent/ ;;
        esac
        if [ -z "$rp_leaf" ] || [ -z "$rp_parent" ] || [ "$rp_parent" = "$rp_probe" ]; then
            return 1
        fi
        rp_remainder=$rp_leaf${rp_remainder:+/$rp_remainder}
        rp_probe=$rp_parent
    done
    # cygpath converts absolute spellings only; a relative probe would be
    # returned unchanged and could never be proven.  Anchor it to the process
    # working directory before asking the host to expand it.
    rp_probe_abs=$rp_probe
    case "$rp_probe_abs" in
        /*|[A-Za-z]:/*) ;;
        *) rp_probe_abs=$PWD/$rp_probe_abs ;;
    esac
    rp_win=$(cygpath -w -l -- "$rp_probe_abs" 2>/dev/null) || return 1
    [ -n "$rp_win" ] || return 1
    # A cygpath that exits 0 and returns its argument unchanged has not
    # converted the spelling.  Input/output equality is not proof of a long
    # name: the unchanged argument can still be a short alias, and a round
    # trip that only feeds that same value back to the fake proves nothing.
    [ "$rp_win" != "$rp_probe_abs" ] || return 1
    # A component with no tilde cannot be an 8.3 alias, so it is already long.
    # A component with a tilde is proven by the host round trip below; that is
    # the only place a short spelling can survive, and the proof never depends
    # on the spelling's shape.
    case "$rp_win" in
        *~*)
            rp_short=$(cygpath -w -s -- "$rp_win" 2>/dev/null) || return 1
            [ -n "$rp_short" ] || return 1
            rp_round=$(cygpath -w -l -- "$rp_short" 2>/dev/null) || return 1
            [ -n "$rp_round" ] || return 1
            rp_win_fold=$(printf '%s' "$rp_win" | tr '[:upper:]' '[:lower:]') || return 1
            rp_round_fold=$(printf '%s' "$rp_round" | tr '[:upper:]' '[:lower:]') || return 1
            [ "$rp_win_fold" = "$rp_round_fold" ] || return 1
            ;;
    esac
    rp_unix=$(cygpath -u -- "$rp_win" 2>/dev/null) || return 1
    [ -n "$rp_unix" ] || return 1
    if [ -n "$rp_remainder" ]; then
        RP_EXPANDED=$rp_unix/$rp_remainder
    else
        RP_EXPANDED=$rp_unix
    fi
    return 0
}
resolve_path() {
    RP_RESOLVED=''
    if [ "$#" -ne 1 ]; then
        # The callers pass exactly one path; silently dropping extra arguments
        # could hide the path that is actually resolved.
        return 1
    fi
    rp_input=$1
    if [ "$RP_WINDOWS_HOST" -eq 1 ]; then
        # Unconditional: the shape of the spelling never decides.  Every path
        # is converted through the host long-name API, and a path the host
        # cannot prove long is a typed resolution failure, not a literal
        # comparison.
        if ! rp_expand_long "$rp_input"; then
            return 1
        fi
        rp_input=$RP_EXPANDED
    else
        # A POSIX host can still name a Windows-backed target (WSL 9p/DrvFs).
        # Classify the request's mount, but never normalize the POSIX request
        # spelling: a trailing dot, trailing space or "::DATA" is part of the
        # name on POSIX, so rewriting it can check a different object than the
        # caller opens.  The resolved path is classified and proved below.
        rp_windows_mount "$rp_input"
    fi
    set -- "$rp_input"
    if ! command -v realpath >/dev/null 2>&1; then
        return 1
    fi
    if [ "$REALPATH_GNU" -eq 1 ]; then
        if [ -e "$1" ] || [ -L "$1" ]; then
            # Existing target: strict physical resolution.  GNU realpath -e
            # fails on a symlink loop; realpath -m can return rc 0 with the
            # unresolved spelling, which must never be trusted.
            if ! RP_RESOLVED=$(realpath -e -- "$1" 2>/dev/null); then
                RP_RESOLVED=''
                return 1
            fi
        else
            # Non-existent target (a Write may create it).  Verify the deepest
            # existing ancestor physically, then let -m resolve the remainder.
            rp_probe=$1
            case "$rp_probe" in
                /*) ;;
                [A-Za-z]:/*) ;;
                *) rp_probe=$PWD/$rp_probe ;;
            esac
            while [ ! -e "$rp_probe" ] && [ ! -L "$rp_probe" ]; do
                case "$rp_probe" in
                    */*)
                        rp_parent=${rp_probe%/*}
                        if [ -z "$rp_parent" ]; then rp_parent=/; fi
                        ;;
                    *) rp_parent='' ;;
                esac
                if [ -z "$rp_parent" ] || [ "$rp_parent" = "$rp_probe" ]; then
                    rp_parent=''
                    break
                fi
                rp_probe=$rp_parent
            done
            case "$rp_probe" in
                [A-Za-z]:|[A-Za-z]:/) rp_probe='' ;;
            esac
            if [ -n "$rp_probe" ]; then
                if ! realpath -e -- "$rp_probe" >/dev/null 2>&1; then
                    RP_RESOLVED=''
                    return 1
                fi
            fi
            if ! RP_RESOLVED=$(realpath -m -- "$1" 2>/dev/null); then
                RP_RESOLVED=''
                return 1
            fi
        fi
    elif [ -e "$1" ] || [ -L "$1" ]; then
        # BSD/macOS: plain realpath resolves an existing path and follows
        # symlinks; it fails on a loop or a broken link, which is the desired
        # fail-closed answer.
        if ! RP_RESOLVED=$(realpath "$1" 2>/dev/null); then
            RP_RESOLVED=''
            return 1
        fi
    else
        # BSD/macOS: resolve the deepest existing ancestor physically and keep
        # the remaining lexical suffix.  cd fails on a loop/broken ancestor.
        rp_abs=$1
        case "$rp_abs" in
            /*) ;;
            *) rp_abs=$PWD/$rp_abs ;;
        esac
        rp_probe=$rp_abs
        while [ ! -e "$rp_probe" ] && [ ! -L "$rp_probe" ]; do
            case "$rp_probe" in
                */*)
                    rp_parent=${rp_probe%/*}
                    if [ -z "$rp_parent" ]; then rp_parent=/; fi
                    ;;
                *) rp_parent='' ;;
            esac
            if [ -z "$rp_parent" ] || [ "$rp_parent" = "$rp_probe" ]; then
                rp_parent=''
                break
            fi
            rp_probe=$rp_parent
        done
        if [ -z "$rp_probe" ]; then
            RP_RESOLVED=''
            return 1
        fi
        if ! rp_ancestor=$(cd "$rp_probe" 2>/dev/null && pwd -P); then
            RP_RESOLVED=''
            return 1
        fi
        rp_remainder=${rp_abs#"$rp_probe"}
        rp_remainder=${rp_remainder#/}
        if [ -n "$rp_remainder" ]; then
            RP_RESOLVED=$rp_ancestor/$rp_remainder
        else
            RP_RESOLVED=$rp_ancestor
        fi
    fi
    case "$RP_RESOLVED" in
        /*) ;;
        [A-Za-z]:/*) ;;
        *) RP_RESOLVED=''; return 1 ;;
    esac
    if [ "$RP_WINDOWS_HOST" -eq 0 ]; then
        # A path that starts on an ordinary filesystem can resolve through a
        # symlink onto a Windows-backed mount (for example ext4 -> /mnt/c).
        # Classify the physically resolved mount as well as the original
        # spelling: the proof below must not be skipped because only the
        # request's pre-resolution mount was non-9p.  Keep the original
        # classification in its own variable; rp_windows_mount rewrites
        # RP_WINMOUNT.
        rp_winmount_input=$RP_WINMOUNT
        rp_windows_mount "$RP_RESOLVED"
        rp_winmount_resolved=$RP_WINMOUNT
        RP_WINMOUNT=$rp_winmount_input
        if [ "$rp_winmount_input" -eq 1 ] || [ "$rp_winmount_resolved" -eq 1 ]; then
            # The Windows-backed mount could still name an 8.3 alias after
            # realpath (realpath does not canonicalise a short name).  Refuse
            # any spelling whose long-name status cannot be proven; ordinary
            # paths, including genuine long names that contain a tilde, still
            # resolve.
            if ! rp_prove_long_spelling "$RP_RESOLVED"; then
                RP_RESOLVED=''
                return 1
            fi
        fi
    fi
    return 0
}
resolve_required() {
    if ! resolve_path "$1"; then
        write_error "aegis_guard: cannot resolve path: $1"
    fi
}

resolve_required "$REPO_PATH"
REPO_REAL=$RP_RESOLVED
if [ ! -d "$REPO_REAL" ]; then
    write_error "aegis_guard: repository not found: $REPO_PATH"
fi
if [ "$CWD_KIND" = "missing" ] || [ "$CWD_KIND" = "null" ] || [ -z "$CWD_VAL" ]; then
    CWD_REAL=$REPO_REAL
else
    # The oracle folds Windows separators before matching, and a Windows host
    # resolves cwd in that folded form.  On a POSIX host a backslash is an
    # ordinary name character, so the raw cwd spelling is what the caller uses
    # and must be resolved; the fold remains for the F2 check below.
    CWD_SPELLING=$(printf '%s' "$CWD_VAL" | tr '\\' '/')
    # F2: a drive-relative payload cwd names a per-drive process directory the
    # payload cannot bind.  Reject it before it is joined to the repository or
    # compared as a rooted path.
    case "$CWD_SPELLING" in
        [A-Za-z]:|[A-Za-z]:[!/]*)
            write_error "aegis_guard: drive-relative payload cwd is not supported: $CWD_VAL"
            ;;
    esac
    cwd_resolve=$CWD_SPELLING
    if [ "$RP_WINDOWS_HOST" -eq 0 ]; then
        cwd_resolve=$CWD_VAL
    fi
    # On POSIX a spelling such as C:/caller is a relative name under the
    # repository, not drive-absolute; only a leading slash is absolute.  A
    # Windows host keeps the drive-absolute arm.  F2 above already rejected
    # C: and C:name on both hosts.
    case "$cwd_resolve" in
        /*) resolve_required "$cwd_resolve"; CWD_REAL=$RP_RESOLVED ;;
        [A-Za-z]:/*)
            if [ "$RP_WINDOWS_HOST" -eq 1 ]; then
                resolve_required "$cwd_resolve"; CWD_REAL=$RP_RESOLVED
            else
                resolve_required "$REPO_REAL/$cwd_resolve"; CWD_REAL=$RP_RESOLVED
            fi
            ;;
        *) resolve_required "$REPO_REAL/$cwd_resolve"; CWD_REAL=$RP_RESOLVED ;;
    esac
fi

# The active line policy is authorization data.  Resolve the file the port is
# actually reading, and record its host file identity, so rule 1 can protect
# that exact object even when --lines lives outside the fixed protected-name
# patterns (for example config/policy.lines).  A path-only match is not enough:
# a hard link has a different spelling and the same file identity.
#
# The identity probe is lazy: only a path check consults the identity, so a
# request that carries no path must still be decided when stat is unavailable
# (review finding N4; the ps1 port behaves the same way).  The probe runs on
# the first check_path call and records its answer here; check_path turns an
# unavailable record into the typed identity error below.
resolve_required "$LINES_PATH"
LINES_REAL=$RP_RESOLVED
PATH_IDENTITY=''
LINES_IDENTITY=''
LINES_IDENTITY_STATE=0  # 0 not probed, 1 available, 2 unavailable
path_identity() {
    PATH_IDENTITY=''
    if ! command -v stat >/dev/null 2>&1; then
        return 1
    fi
    pi_value=$(stat -c '%d:%i' "$1" 2>/dev/null)
    case "$pi_value" in
        ''|*[!0-9:]*) pi_value='' ;;
    esac
    if [ -z "$pi_value" ]; then
        # BSD/macOS stat spelling; GNU stat -f prints filesystem data, which
        # the numeric pattern above rejects, so this branch cannot confuse the
        # two.
        pi_value=$(stat -f '%d:%i' "$1" 2>/dev/null)
        case "$pi_value" in
            ''|*[!0-9:]*) pi_value='' ;;
        esac
    fi
    if [ -z "$pi_value" ]; then
        return 1
    fi
    PATH_IDENTITY=$pi_value
    return 0
}
ensure_line_identity() {
    if [ "$LINES_IDENTITY_STATE" -ne 0 ]; then
        return 0
    fi
    if path_identity "$LINES_REAL"; then
        LINES_IDENTITY=$PATH_IDENTITY
        LINES_IDENTITY_STATE=1
    else
        LINES_IDENTITY_STATE=2
    fi
    return 0
}

# Hash through stdin, not by filename: GNU coreutils prefixes the output with a
# backslash when the filename needs escaping (a Windows spelling such as
# C:\repo\policy.lines), which would make $1 a 65-character string and turn
# every Windows invocation into a spurious "line policy unreadable" error.
if command -v sha256sum >/dev/null 2>&1; then
    SHA=$(sha256sum < "$POLICY_FILE" 2>/dev/null | awk '{print $1}')
elif command -v shasum >/dev/null 2>&1; then
    SHA=$(shasum -a 256 < "$POLICY_FILE" 2>/dev/null | awk '{print $1}')
elif command -v openssl >/dev/null 2>&1; then
    SHA=$(openssl dgst -sha256 < "$POLICY_FILE" 2>/dev/null | awk '{print $NF}')
else
    write_error 'aegis_guard: no SHA-256 tool is available for the line file'
fi
if [ ${#SHA} -ne 64 ]; then
    write_error "aegis_guard: line policy unreadable: $LINES_PATH"
fi

# ---------------------------------------------------------------------------
# the built-in protected-path floor
#
# One list is shared with the JSON guard and the ps1 port:
# tools/aegis_guard/default-denied-paths.txt, beside the guard module.  The
# ports are registered by path from the Aegis tree, so that module is a sibling
# of this script's directory.  The list is parsed once before the rules run
# and applied to the same folded components as the fixed protect-path
# constants.  A missing, unreadable, empty or unrecognised list is a typed
# error, never an empty floor: an empty floor would allow every credential
# path again.
# ---------------------------------------------------------------------------

FLOOR_STATE=0
FLOOR_ERROR=''
FLOOR_ENTRIES=''
FLOOR_CR=$(printf '\r')

load_floor() {
    if [ "$FLOOR_STATE" -ne 0 ]; then
        return 0
    fi
    FLOOR_STATE=2
    floor_dir=$0
    # Git for Windows gives the script a Windows spelling (C:\\...), so
    # normalise the separator before taking the directory component.
    case "$floor_dir" in
        *\\*) floor_dir=$(printf '%s' "$floor_dir" | tr '\\' '/') || {
            FLOOR_ERROR='aegis_guard: cannot normalise the protected-path floor directory'
            return 0
        } ;;
    esac
    case "$floor_dir" in
        */*) floor_dir=${floor_dir%/*} ;;
        *) floor_dir=. ;;
    esac
    if ! floor_dir=$(CDPATH= cd -- "$floor_dir" 2>/dev/null && pwd -P); then
        FLOOR_ERROR='aegis_guard: cannot locate the protected-path floor'
        return 0
    fi
    floor_path=$floor_dir/../aegis_guard/default-denied-paths.txt
    if [ ! -f "$floor_path" ] || [ ! -r "$floor_path" ]; then
        FLOOR_ERROR="aegis_guard: protected-path floor not found: $floor_path"
        return 0
    fi
    floor_count=0
    while IFS= read -r floor_line || [ -n "$floor_line" ]; do
        case "$floor_line" in
            *"$FLOOR_CR"*) floor_line=${floor_line%"$FLOOR_CR"} ;;
        esac
        case "$floor_line" in
            ''|'#'*) continue ;;
            *"$FLOOR_CR"*)
                FLOOR_ERROR='aegis_guard: protected-path floor has an interior CR'
                return 0
                ;;
            *[!A-Za-z0-9._/*?-]*)
                FLOOR_ERROR="aegis_guard: unsupported protected-path floor entry: $floor_line"
                return 0
                ;;
            *[A-Z]*)
                FLOOR_ERROR="aegis_guard: protected-path floor entries must be lowercase: $floor_line"
                return 0
                ;;
        esac
        case "$floor_line" in
            '**/'*'/**')
                floor_value=${floor_line#'**/'}
                floor_value=${floor_value%'/**'}
                case "$floor_value" in
                    ''|*/*)
                        FLOOR_ERROR="aegis_guard: unsupported protected-path floor entry: $floor_line"
                        return 0
                        ;;
                esac
                FLOOR_ENTRIES=$FLOOR_ENTRIES"C:$floor_value"
                FLOOR_ENTRIES=$FLOOR_ENTRIES'
'
                ;;
            '**/'*)
                floor_value=${floor_line#'**/'}
                case "$floor_value" in
                    ''|*/*)
                        FLOOR_ERROR="aegis_guard: unsupported protected-path floor entry: $floor_line"
                        return 0
                        ;;
                esac
                FLOOR_ENTRIES=$FLOOR_ENTRIES"F:$floor_value"
                FLOOR_ENTRIES=$FLOOR_ENTRIES'
'
                ;;
            */*)
                FLOOR_ERROR="aegis_guard: unsupported protected-path floor entry: $floor_line"
                return 0
                ;;
            *)
                FLOOR_ENTRIES=$FLOOR_ENTRIES"C:$floor_line"
                FLOOR_ENTRIES=$FLOOR_ENTRIES'
'
                ;;
        esac
        floor_count=$((floor_count + 1))
    done < "$floor_path"
    if [ "$floor_count" -eq 0 ]; then
        FLOOR_ERROR="aegis_guard: protected-path floor is empty: $floor_path"
        return 0
    fi
    FLOOR_STATE=1
    return 0
}

# The floor is mandatory: a port that cannot read its own protected-path list
# must not decide a path, so a load failure is the typed error object (exit 2)
# before any rule runs, exactly as an unreadable line policy is.
load_floor
if [ "$FLOOR_STATE" -eq 2 ]; then
    write_error "$FLOOR_ERROR"
fi

# ---------------------------------------------------------------------------
# rule 1: protect-path on the resolved target
# ---------------------------------------------------------------------------
CP_PROBLEM=''
check_path() {
    cp_key=$1
    cp_raw=$2
    CP_PROBLEM=''
    # A path decision cannot rule out a hard-link alias of the active policy
    # without its identity, so a path-bearing request fails closed here.  A
    # pathless request never reaches this point and is decided normally.
    ensure_line_identity
    if [ "$LINES_IDENTITY_STATE" -eq 2 ]; then
        write_error "aegis_guard: cannot establish line-policy file identity: $LINES_PATH"
    fi
    case "$cp_raw" in
        *[[:cntrl:]]*)
            write_error "aegis_guard: argument '$cp_key' must not contain control characters"
            ;;
    esac
    # The oracle folds "\" to "/" for its protected-name split, and a Windows
    # host also resolves the folded spelling.  On a POSIX host a backslash is
    # an ordinary name character: resolve the raw spelling, then fold it only
    # for the protected-name comparison.  A drive-absolute or UNC spelling is
    # absolute after the fold.
    cp_spelling=$(printf '%s' "$cp_raw" | tr '\\' '/')
    # F2: a drive-relative spelling (C:, C:name, C:..\name) names a target on
    # the per-drive process current directory, which the hook payload cannot
    # bind.  After the backslash fold the class is ^[A-Za-z]:($|[^/]).  Reject
    # it before joining, so the drive colon is never consumed by the ADS rule.
    case "$cp_spelling" in
        [A-Za-z]:|[A-Za-z]:[!/]*)
            write_error "aegis_guard: drive-relative path is not supported for $cp_key: $cp_raw"
            ;;
    esac
    # A component Windows folds to nothing or to ".." is ambiguous: it names
    # no safe comparison target, and dropping it would let a following ".."
    # pop a component still in the path.  Exact ".." is navigation and is
    # kept for the host resolver; ambiguous components are denied fail closed.
    cp_scan_i=0
    cp_scan_n=0
    old_ifs=$IFS
    IFS=/
    set -- $cp_spelling
    IFS=$old_ifs
    cp_scan_n=$#
    for cp_check in "$@"; do
        cp_scan_i=$((cp_scan_i + 1))
        [ -z "$cp_check" ] && continue
        [ "$cp_check" = "." ] && continue
        [ "$cp_check" = ".." ] && continue
        if [ "$cp_scan_i" -eq "$cp_scan_n" ]; then
            cp_check=${cp_check%%:*}
        fi
        cp_check_trim=$(printf '%s' "$cp_check" | sed 's/[ .]*$//')
        if [ -z "$cp_check_trim" ] || [ "$cp_check_trim" = ".." ]; then
            CP_PROBLEM="ambiguous path component for $cp_key: $cp_raw"
            return 0
        fi
    done
    cp_resolve=$cp_spelling
    if [ "$RP_WINDOWS_HOST" -eq 0 ]; then
        cp_resolve=$cp_raw
    fi
    # On POSIX a drive-form spelling such as C:/target is relative to the
    # payload cwd, not drive-absolute; a Windows host keeps the drive arm.
    case "$cp_resolve" in
        /*) cp_candidate=$cp_resolve ;;
        [A-Za-z]:/*)
            if [ "$RP_WINDOWS_HOST" -eq 1 ]; then
                cp_candidate=$cp_resolve
            else
                cp_candidate=$CWD_REAL/$cp_resolve
            fi
            ;;
        *) cp_candidate=$CWD_REAL/$cp_resolve ;;
    esac
    if ! resolve_path "$cp_candidate"; then
        write_error "aegis_guard: cannot resolve path for $cp_key: $cp_raw"
    fi
    cp_target=$RP_RESOLVED
    # Windows default-stream spelling: realpath turns "policy.lines::$DATA"
    # into ".../policy.lines::", and stat of that spelling fails.  For the
    # active-policy comparison use the base leaf the default stream names, i.e.
    # the same fold the fixed-name checks already apply to the final component.
    cp_policy_target=$cp_target
    case "$cp_policy_target" in
        */*)
            cp_policy_dir=${cp_policy_target%/*}
            cp_policy_leaf=${cp_policy_target##*/}
            cp_policy_leaf=$(printf '%s' "$cp_policy_leaf" | sed 's/[ .]*$//')
            case "$cp_policy_leaf" in
                *:*) cp_policy_leaf=${cp_policy_leaf%%:*} ;;
            esac
            cp_policy_target=$cp_policy_dir/$cp_policy_leaf
            ;;
    esac
    case "$cp_target" in
        "$REPO_REAL") cp_text='' ;;
        "$REPO_REAL"/*) cp_text=${cp_target#"$REPO_REAL"/} ;;
        *) cp_text=$cp_target ;;
    esac
    cp_match_text=$cp_text
    if [ "$RP_WINDOWS_HOST" -eq 0 ]; then
        cp_match_text=$(printf '%s' "$cp_match_text" | tr '\\' '/')
    fi
    cp_parts=''
    cp_parent=''
    cp_final=''
    cp_count=0
    old_ifs=$IFS
    IFS=/
    set -- $cp_match_text
    IFS=$old_ifs
    for cp_part in "$@"; do
        [ -z "$cp_part" ] && continue
        [ "$cp_part" = "." ] && continue
        if [ "$cp_part" = ".." ]; then
            CP_PROBLEM="ambiguous path component for $cp_key: $cp_raw"
            return 0
        fi
        cp_folded=$(printf '%s' "$cp_part" | sed 's/[ .]*$//')
        if [ -z "$cp_folded" ] || [ "$cp_folded" = ".." ]; then
            CP_PROBLEM="ambiguous path component for $cp_key: $cp_raw"
            return 0
        fi
        cp_folded=$(printf '%s' "$cp_folded" | tr '[:upper:]' '[:lower:]')
        # B2 parity: str.casefold() mappings whose output is entirely ASCII
        # (U+00DF, U+1E9E, U+017F and the six Latin ligatures).  LC_ALL=C tr
        # folds only ASCII, so these are applied explicitly; every other
        # differing casefold mapping produces a non-ASCII code point and cannot
        # match the ASCII protected constants.
        cp_folded=$(printf '%s' "$cp_folded" | sed 's/ß/ss/g; s/ẞ/ss/g; s/ſ/s/g; s/ﬀ/ff/g; s/ﬁ/fi/g; s/ﬂ/fl/g; s/ﬃ/ffi/g; s/ﬄ/ffl/g; s/ﬅ/st/g; s/ﬆ/st/g')
        cp_parent=$cp_final
        cp_final=$cp_folded
        cp_parts="$cp_parts$cp_folded
"
        cp_count=$((cp_count + 1))
    done
    if [ "$cp_count" -eq 0 ]; then return 0; fi
    case "$cp_final" in
        [A-Za-z]:*) ;;
        *:*) cp_final=${cp_final%%:*} ;;
    esac
    cp_final=$(printf '%s' "$cp_final" | sed 's/[ .]*$//')
    if [ -z "$cp_final" ] || [ "$cp_final" = ".." ]; then
        CP_PROBLEM="ambiguous path component for $cp_key: $cp_raw"
        return 0
    fi
    while IFS= read -r cp_component; do
        if [ "$cp_component" = ".aegis" ]; then
            CP_PROBLEM="protected path '.aegis/' for $cp_key: $cp_raw"
            return 0
        fi
    done <<AEGIS_PARTS_EOF
$cp_parts
AEGIS_PARTS_EOF
    if [ "$cp_final" = ".aegis" ]; then
        CP_PROBLEM="protected path '.aegis/' for $cp_key: $cp_raw"
        return 0
    fi
    if [ "$cp_parent" = ".claude" ]; then
        case "$cp_final" in
            settings*.json)
                CP_PROBLEM="protected path '.claude/settings*.json' for $cp_key: $cp_raw"
                return 0
                ;;
        esac
    fi
    case "$cp_final" in
        .env|.envrc|.env.*|.envrc.*)
            CP_PROBLEM="protected path '.env' for $cp_key: $cp_raw"
            return 0
            ;;
    esac
    # The built-in floor is the same list the JSON guard loads and the ps1 port
    # reads, matched in list order against the folded components above, so the
    # reason names the same first-matching pattern the guard names.  It was
    # loaded before the rules ran; a failed load has already stopped the port.
    while IFS= read -r cp_floor; do
        [ -n "$cp_floor" ] || continue
        cp_floor_kind=${cp_floor%%:*}
        cp_floor_value=${cp_floor#*:}
        case "$cp_floor_kind" in
            F)
                case "$cp_final" in
                    $cp_floor_value)
                        CP_PROBLEM="protected path '**/$cp_floor_value' for $cp_key: $cp_raw"
                        return 0
                        ;;
                esac
                ;;
            C)
                while IFS= read -r cp_component; do
                    [ -n "$cp_component" ] || continue
                    case "$cp_component" in
                        $cp_floor_value)
                            CP_PROBLEM="protected path '**/$cp_floor_value/**' for $cp_key: $cp_raw"
                            return 0
                            ;;
                    esac
                done <<AEGIS_FLOOR_PARTS
$cp_parts
AEGIS_FLOOR_PARTS
                ;;
        esac
    done <<AEGIS_FLOOR_ENTRIES
$FLOOR_ENTRIES
AEGIS_FLOOR_ENTRIES
    # F3: the file the port is currently treating as its authorization data is
    # protected by resolved path and (when the target exists) by host file
    # identity, not only by the fixed names above.  A hard link or a spelling
    # outside the protected-name patterns therefore cannot rewrite the active
    # policy.
    if [ "$cp_target" = "$LINES_REAL" ] || [ "$cp_policy_target" = "$LINES_REAL" ]; then
        CP_PROBLEM="protected path 'active line policy' for $cp_key: $cp_raw"
        return 0
    fi
    cp_identity=''
    if [ -e "$cp_policy_target" ] || [ -L "$cp_policy_target" ]; then
        # An existing target whose identity cannot be established might be the
        # active policy through a hard link.  A failed per-target stat must not
        # silently skip the comparison; deny and name the argument.
        if ! path_identity "$cp_policy_target"; then
            CP_PROBLEM="active line policy identity could not be checked for $cp_key: $cp_raw"
            return 0
        fi
        cp_identity=$PATH_IDENTITY
        if [ -n "$LINES_IDENTITY" ] && [ "$cp_identity" = "$LINES_IDENTITY" ]; then
            CP_PROBLEM="protected path 'active line policy' for $cp_key: $cp_raw"
            return 0
        fi
    fi
    return 0
}

if [ "$K_PATH_KIND" != "missing" ]; then
    if [ "$K_PATH_KIND" != "string" ] || [ -z "$K_PATH_VAL" ]; then
        deny "argument 'path' must be a non-empty string"
    fi
    check_path path "$K_PATH_VAL"
    if [ -n "$CP_PROBLEM" ]; then deny "$CP_PROBLEM"; fi
fi
if [ "$K_FILE_KIND" != "missing" ]; then
    if [ "$K_FILE_KIND" != "string" ] || [ -z "$K_FILE_VAL" ]; then
        deny "argument 'file_path' must be a non-empty string"
    fi
    check_path file_path "$K_FILE_VAL"
    if [ -n "$CP_PROBLEM" ]; then deny "$CP_PROBLEM"; fi
fi
if [ "$K_NOTE_KIND" != "missing" ]; then
    if [ "$K_NOTE_KIND" != "string" ] || [ -z "$K_NOTE_VAL" ]; then
        deny "argument 'notebook_path' must be a non-empty string"
    fi
    check_path notebook_path "$K_NOTE_VAL"
    if [ -n "$CP_PROBLEM" ]; then deny "$CP_PROBLEM"; fi
fi

# ---------------------------------------------------------------------------
# rules 2 and 3: Bash text allow-list and the fixed git rules
# ---------------------------------------------------------------------------

# Rule 3 tokenisation reproduces Python's shlex.split(posix=False), the
# oracle's rule-3 reading (line_policy._command_tokens): whitespace separates
# tokens; a quote opens a quoted token only as the token's first character, and
# its matching quote ENDS the token, so "git"push is the tokens "git" and push;
# a quote after the first character is literal, and a backslash is an ordinary
# character (non-POSIX shlex does not process escapes).  An unterminated quote
# has no reading and is denied fail-closed, never skipped.
FIXED_SUBCOMMAND=''
FIXED_ERROR=''
FIXED_AWK='
function is_space(c) {
    return c == " " || c == "\t" || c == "\r" || c == "\n"
}
function trim_py_ws(t,   changed, n, k, w, L) {
    # Python str.strip() whitespace, byte-wise under LC_ALL=C: the oracle
    # strips Unicode whitespace around a token, and a token that folds to git
    # or push must do the same here (fail-closed parity, B1-R1).
    changed = 1
    while (changed) {
        changed = 0
        n = length(t)
        if (n == 0) break
        if ((substr(t, 1, 1)) in PYWS) { t = substr(t, 2); changed = 1; continue }
        if ((substr(t, n, 1)) in PYWS) { t = substr(t, 1, n - 1); changed = 1; continue }
        for (k = 1; k <= WSN; k++) {
            w = WSSEQ[k]
            L = length(w)
            if (substr(t, 1, L) == w) { t = substr(t, L + 1); changed = 1; break }
            if (n >= L && substr(t, n - L + 1, L) == w) {
                t = substr(t, 1, n - L); changed = 1; break
            }
        }
    }
    return t
}
function strip_surrounding_quotes(t,   first, last) {
    t = trim_py_ws(t)
    if (length(t) >= 2) {
        first = substr(t, 1, 1)
        last = substr(t, length(t), 1)
        if (first == last && (first == sq || first == dq)) {
            t = substr(t, 2, length(t) - 2)
        }
    }
    return t
}
function ascii_casefold(t) {
    # str.casefold() mappings whose output is entirely ASCII (U+00DF, U+1E9E,
    # U+017F and the six Latin ligatures).  LC_ALL=C tolower folds only ASCII,
    # so these are applied explicitly; every other differing casefold mapping
    # produces a non-ASCII code point and cannot match the ASCII constants.
    gsub(/ß/, "ss", t)
    gsub(/ẞ/, "ss", t)
    gsub(/ſ/, "s", t)
    gsub(/ﬀ/, "ff", t)
    gsub(/ﬁ/, "fi", t)
    gsub(/ﬂ/, "fl", t)
    gsub(/ﬃ/, "ffi", t)
    gsub(/ﬄ/, "ffl", t)
    gsub(/ﬅ/, "st", t)
    gsub(/ﬆ/, "st", t)
    return t
}
function token_basename(tok,   t, base, i, slash, lower) {
    t = strip_surrounding_quotes(tok)
    gsub(/\\/, "/", t)
    t = trim_py_ws(t)
    slash = 0
    for (i = 1; i <= length(t); i++) {
        if (substr(t, i, 1) == "/") slash = i
    }
    base = (slash ? substr(t, slash + 1) : t)
    gsub("^[" sq dq "]+", "", base)
    gsub("[" sq dq "]+$", "", base)
    sub(/^[({&!]+/, "", base)
    lower = ascii_casefold(tolower(base))
    if (lower ~ /\.exe$/) lower = substr(lower, 1, length(lower) - 4)
    else if (lower ~ /\.cmd$/) lower = substr(lower, 1, length(lower) - 4)
    else if (lower ~ /\.bat$/) lower = substr(lower, 1, length(lower) - 4)
    else if (lower ~ /\.com$/) lower = substr(lower, 1, length(lower) - 4)
    else if (lower ~ /\.ps1$/) lower = substr(lower, 1, length(lower) - 4)
    return lower
}
BEGIN {
    for (i = 9; i <= 13; i++) PYWS[sprintf("%c", i)] = 1
    for (i = 28; i <= 32; i++) PYWS[sprintf("%c", i)] = 1
    WSN = 0
    WSSEQ[++WSN] = sprintf("%c%c", 194, 133)
    WSSEQ[++WSN] = sprintf("%c%c", 194, 160)
    WSSEQ[++WSN] = sprintf("%c%c%c", 225, 154, 128)
    for (i = 0; i <= 10; i++) WSSEQ[++WSN] = sprintf("%c%c%c", 226, 128, 128 + i)
    WSSEQ[++WSN] = sprintf("%c%c%c", 226, 128, 168)
    WSSEQ[++WSN] = sprintf("%c%c%c", 226, 128, 169)
    WSSEQ[++WSN] = sprintf("%c%c%c", 226, 128, 175)
    WSSEQ[++WSN] = sprintf("%c%c%c", 226, 129, 159)
    WSSEQ[++WSN] = sprintf("%c%c%c", 227, 128, 128)
}
{ s = s $0 "\n" }
END {
    if (substr(s, length(s), 1) == "\n") s = substr(s, 1, length(s) - 1)
    n = length(s)
    i = 1
    count = 0
    # Tokenise the whole command first: shlex either returns every token or
    # raises, so an unterminated quote anywhere (even after a git push) must
    # take the fail-closed path, never a partial rule-3 read.
    while (i <= n) {
        c = substr(s, i, 1)
        if (is_space(c)) { i++; continue }
        if (c == sq || c == dq) {
            q = c
            start = i
            i++
            while (i <= n && substr(s, i, 1) != q) i++
            if (i > n) {
                print "E:unbalanced " (q == sq ? "single" : "double") " quote"
                exit 1
            }
            i++
            TOK[++count] = substr(s, start, i - start)
        } else {
            start = i
            while (i <= n && !is_space(substr(s, i, 1))) i++
            TOK[++count] = substr(s, start, i - start)
        }
    }
    seen_git = 0
    for (k = 1; k <= count; k++) {
        name = token_basename(TOK[k])
        if (seen_git && (name == "push" || name == "merge")) {
            print "D:" name
            exit 0
        }
        if (name == "git") seen_git = 1
    }
    print "A:"
}'
fixed_git_subcommand() {
    FIXED_SUBCOMMAND=''
    FIXED_ERROR=''
    fixed_out=$(printf '%s\n' "$1" | awk -v sq="'" -v dq='"' "$FIXED_AWK")
    fixed_rc=$?
    if [ "$fixed_rc" -ne 0 ]; then
        case "$fixed_out" in
            E:*) FIXED_ERROR=${fixed_out#E:} ;;
            *) FIXED_ERROR='the command could not be tokenised' ;;
        esac
        return 0
    fi
    case "$fixed_out" in
        D:push|D:merge) FIXED_SUBCOMMAND=${fixed_out#D:} ;;
        *) FIXED_SUBCOMMAND='' ;;
    esac
    return 0
}

if [ "$TOOL_VAL" = "Bash" ]; then
    if [ "$CMD_KIND" = "missing" ] || [ "$CMD_KIND" = "null" ]; then
        deny 'Bash requires a command in the line-file allow list'
    fi
    if [ "$CMD_KIND" != "string" ]; then
        deny 'Bash command must be a string'
    fi
    fixed_git_subcommand "$CMD_VAL"
    if [ -n "$FIXED_ERROR" ]; then
        deny "fixed rule could not be checked safely: $FIXED_ERROR"
    fi
    if [ -n "$FIXED_SUBCOMMAND" ]; then
        deny "fixed rule rejected: git $FIXED_SUBCOMMAND"
    fi
    allowed=0
    if [ -n "$ALLOW_LIST" ]; then
        while IFS= read -r entry; do
            if [ "$CMD_VAL" = "$entry" ]; then
                allowed=1
                break
            fi
        done <<AEGIS_ALLOW_EOF
$ALLOW_LIST
AEGIS_ALLOW_EOF
    fi
    if [ "$allowed" -ne 1 ]; then
        deny 'Bash command is not on the line-file allow list'
    fi
fi

write_decision allow 'allowed by the line policy' "$SHA"
