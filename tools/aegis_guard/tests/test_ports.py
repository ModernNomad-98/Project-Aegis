"""Stage C, phase C1 - shared conformance vector set and runner skeleton.

This file is the single data source for the line-policy conformance exercise.  It
contains:

* the 69 base records required by plan T1/T2/T3 - 39 rule vectors (A+B+C,
  including the five B1-R1 quote-concatenation vectors), 25 file-level
  fail-closed vectors (T3), and 5 projection vectors;
* the 19 D-C1 comparison rows and the 6 F-1 rows, under the MONITOR-corrected
  C-4 baseline: the correct port uses the guard's recorded four-pattern env
  subset, NOT a blanket '.env*' prefix;
* six explicit expectation columns per record (D4):
  {'python', 'adapter', 'floor', 'reference', 'ps1', 'sh'} - 'reference',
  'ps1' and 'sh' are the AUTHORITATIVE port expectation for PR-1; 'python',
  'adapter' and 'floor' are the Python guard's comparison data;
* the adapter-policy and built-in-floor guard columns are recorded separately,
  including the three base rows where they differ (adapter deny / floor allow);
* a reference runner (parse + decide in process), a port runner (stdin payload
  plus --lines/--repo), and a guard-column runner (PYTHONPATH plus -P, F-2);
* two B1 declared-divergence records (an 8.3 short name and a junction path)
  that the oracle cannot resolve without I/O, so the ports are UNRUN and must
  deny them by realpath/stat themselves;
* the B3 rule vector p1-ambiguous-component, whose six columns are all deny:
  a component that folds empty or to '..' but is not exactly '..' is rejected
  rather than dropped, so a following '..' cannot pop the protected parent.

C4/C5 add the two hook ports.  The port runner now executes the ps1 column
with ``pwsh -NoProfile -NonInteractive -File`` and the sh column with ``sh`` when
that interpreter is present; each vector's outcome is recorded in
``PORT_RUN_RESULTS`` as PASS, FAIL, UNRUN (with a reason) or N/A, so an absent
interpreter is recorded as UNRUN rather than silently passing.  The reference
oracle is unchanged and remains authoritative.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

VERSION = "aegis-policy-line/1"
PROTECTED = (".aegis/", ".claude/settings*.json", ".env")
HOOK_EVENT = "PreToolUse"

#: tools/aegis_claude/cli.py:76-92 at d67eb137 (verbatim 15 entries).
ADAPTER_DENIED_PATHS = (
    "**/.aegis/**",
    "**/.claude/settings.json",
    "**/.claude/settings.local.json",
    "**/.git/**",
    "**/.env*",
    "**/.envrc*",
    "**/.ssh/**",
    "**/.aws/**",
    "**/.gnupg/**",
    "**/.git-credentials",
    "**/id_rsa*",
    "**/*.pem",
    "**/*.key",
    "**/secrets/**",
    "**/credentials*",
)

PORT_PATHS = {
    "ps1": REPO_ROOT / "tools" / "aegis_hooks" / "aegis_guard.ps1",
    "sh": REPO_ROOT / "tools" / "aegis_hooks" / "aegis_guard.sh",
}

FAMILY_AMENDMENT = {
    "id": "C-4-A",
    "proposal": "protect-path .env means final component starts with '.env' (prefix)",
    "status": "proposed-pending-design-owner-approval",
    "part_of_pr1": False,
}


def _load_line_policy():
    try:
        return importlib.import_module("tools.aegis_guard.line_policy")
    except ModuleNotFoundError as exc:
        if exc.name in ("tools.aegis_guard.line_policy", "tools.aegis_guard"):
            raise unittest.SkipTest(
                "C1 fail-before: tools.aegis_guard.line_policy is absent "
                f"({exc.name}); phase C2 implements it"
            ) from None
        raise


def _decision(
    vector_id,
    rule,
    tool,
    args,
    allow,
    reference,
    ps1,
    sh,
    *,
    python="n/a",
    adapter="n/a",
    floor="n/a",
    guard_reason=None,
    t1=True,
    divergence=None,
    note="",
    payload_hex=None,
):
    """Build one decision record with the six explicit D4 expectation columns.

    'reference', 'ps1' and 'sh' are the authoritative port expectation for
    PR-1.  'python', 'adapter' and 'floor' are the Python guard's answer on the
    vector's policy, on the adapter-shipped policy and on the built-in floor;
    they are comparison data, never the port contract.
    """

    return {
        "id": vector_id,
        "rule": rule,
        "tool": tool,
        "args": args,
        "cwd": ".",
        "allow": list(allow),
        "lines": f"fixtures/lines/{vector_id}.lines",
        "policy": f"fixtures/policies/{vector_id}.json",
        "expect": {
            "python": python,
            "adapter": adapter,
            "floor": floor,
            "reference": reference,
            "ps1": ps1,
            "sh": sh,
        },
        "guard_reason": guard_reason,
        "t1": t1,
        "divergence": divergence,
        "note": note,
        "execution": "decision",
        "data_hex": None,
        "payload_hex": payload_hex,
        "io": None,
        "entries": None,
        "comparison": {},
        "amendment": None,
        "error_contains": None,
    }


def _file_vector(
    vector_id,
    case,
    data,
    *,
    expect=("error", "error", "error"),
    io=None,
    error_contains=None,
    note="",
    tool="Read",
    args=None,
):
    return {
        "id": vector_id,
        "rule": "T3-file-level",
        "tool": tool,
        "args": dict(args) if args is not None else {"file_path": "src/app.py"},
        "cwd": ".",
        "allow": [],
        "lines": f"fixtures/lines/{vector_id}.lines",
        "policy": None,
        "expect": {
            "python": "n/a",
            "adapter": "n/a",
            "floor": "n/a",
            "reference": expect[0],
            "ps1": expect[1],
            "sh": expect[2],
        },
        "guard_reason": "guard reads no line file",
        "t1": False,
        "divergence": None,
        "note": note or case,
        "execution": "io" if io else "parse",
        "data_hex": data.hex() if data is not None else None,
        "io": io,
        "entries": None,
        "comparison": {},
        "amendment": None,
        "error_contains": error_contains,
    }


def _projection_vector(vector_id, label, char, codepoint):
    return {
        "id": vector_id,
        "rule": "T3-projection",
        "tool": "Bash",
        "args": {"command": "ok"},
        "cwd": ".",
        "allow": [],
        "lines": None,
        "policy": None,
        "expect": {
            "python": "n/a",
            "adapter": "n/a",
            "floor": "n/a",
            "reference": "error",
            "ps1": "n/a",
            "sh": "n/a",
        },
        "guard_reason": "render-only case; no line file is read",
        "t1": False,
        "divergence": None,
        "note": f"render refuses {label} in an entry",
        "execution": "projection",
        "data_hex": None,
        "io": None,
        "entries": ["ok", "bad" + char + "value"],
        "codepoint": codepoint,
        "comparison": {},
        "amendment": None,
        "error_contains": None,
    }


# --- Group A: rule 2 (Bash text), 14 vectors ---------------------------------

T1_GROUP_A = [
    _decision("r2-exact", "2.1-bash-text", "Bash", {"command": "npm run build"},
              ["npm run build"], "allow", "allow", "allow",
              python="allow", adapter="allow", floor="allow", note="identical text"),
    _decision("r2-one-char", "2.1-bash-text", "Bash", {"command": "npm run buil"},
              ["npm run build"], "deny", "deny", "deny", python="deny", adapter="deny", floor="deny"),
    _decision("r2-trailing-space", "2.1-bash-text", "Bash", {"command": "ls "},
              ["ls"], "deny", "deny", "deny", python="allow", adapter="allow", floor="allow",
              divergence="rule2-token-vs-text", note="token-equal, text differs"),
    _decision("r2-two-internal-spaces", "2.1-bash-text", "Bash", {"command": "ls  -la"},
              ["ls -la"], "deny", "deny", "deny", python="allow", adapter="allow", floor="allow",
              divergence="rule2-token-vs-text", note="two internal spaces"),
    _decision("r2-leading-space-entry", "2.1-bash-text", "Bash", {"command": "ls"},
              [" ls"], "deny", "deny", "deny", python="allow", adapter="allow", floor="allow",
              divergence="rule2-token-vs-text", note="entry begins with a space"),
    _decision("r2-quoted-entry", "2.1-bash-text", "Bash", {"command": "echo a"},
              ['echo "a"'], "deny", "deny", "deny", python="allow", adapter="allow", floor="allow",
              divergence="rule2-token-vs-text", note="guard strips quotes"),
    _decision("r2-identical-ls", "2.1-bash-text", "Bash", {"command": "ls -la"},
              ["ls -la"], "allow", "allow", "allow", python="allow", adapter="allow", floor="allow"),
    _decision("r2-embedded-hash", "2.1-bash-text", "Bash", {"command": "echo a#b"},
              ["echo a#b"], "allow", "allow", "allow", python="allow", adapter="allow", floor="allow",
              note="# is literal outside column 1"),
    _decision("r2-unlisted", "2.1-bash-text", "Bash", {"command": "rm -rf build"},
              ["ls"], "deny", "deny", "deny", python="deny", adapter="deny", floor="deny"),
    _decision("r2-empty-list", "2.1-bash-text", "Bash", {"command": "ls"},
              [], "deny", "deny", "deny", python="deny", adapter="deny", floor="deny"),
    _decision("r2-bash-no-command", "2.1-bash-text", "Bash", {},
              ["ls"], "deny", "deny", "deny", python="deny", adapter="deny", floor="deny",
              note="Bash requires a command"),
    _decision("r2-tab-between-tokens", "2.1-bash-text", "Bash", {"command": "ls\t-la"},
              ["ls -la"], "deny", "deny", "deny", python="allow", adapter="allow", floor="allow",
              divergence="rule2-token-vs-text", note="tab tokenises like a space"),
    _decision("r2-trailing-newline", "2.1-bash-text", "Bash", {"command": "ls\n"},
              ["ls"], "deny", "deny", "deny", python="deny", adapter="deny", floor="deny",
              note="B3: command text ends in LF; the text comparison must not strip it "
                   "(the guard also denies the command separator)"),
    _decision("r2-duplicate-json-key", "2.1-bash-text", "Bash", {"command": "ls"},
              ["ls"], "allow", "allow", "allow", python="allow", adapter="allow", floor="allow",
              t1=False,
              payload_hex=(
                  "7b22686f6f6b5f6576656e745f6e616d65223a22507265546f6f6c557365222c"
                  "22746f6f6c5f6e616d65223a2242617368222c22746f6f6c5f696e707574223a"
                  "7b22636f6d6d616e64223a22726d202d7266206275696c64222c22636f6d6d61"
                  "6e64223a226c73227d2c22637764223a222e227d0a"
              ),
              note="duplicate JSON keys: the last 'command' (ls) wins; "
                   "first-wins would deny the unlisted 'rm -rf build'"),
]

# --- Group B: rule 1 (protected paths), 11 vectors ---------------------------

T1_GROUP_B = [
    _decision("p1-write-aegis", "2.1-protected-path", "Write",
              {"file_path": ".aegis/policy.json"}, ["npm run build"],
              "deny", "deny", "deny", python="deny", adapter="deny", floor="allow"),
    _decision("p1-read-env", "2.1-protected-path", "Read",
              {"file_path": ".env"}, ["npm run build"],
              "deny", "deny", "deny", python="deny", adapter="deny", floor="deny"),
    _decision("p1-edit-settings-local", "2.1-protected-path", "Edit",
              {"file_path": ".claude/settings.local.json"}, ["npm run build"],
              "deny", "deny", "deny", python="deny", adapter="deny", floor="allow"),
    _decision("p1-read-source", "2.1-protected-path", "Read",
              {"file_path": "src/app.py"}, ["npm run build"],
              "allow", "allow", "allow", python="allow", adapter="allow", floor="allow"),
    _decision("p1-read-nested-aegis", "2.1-protected-path", "Read",
              {"file_path": "sub/.aegis/policy.json"}, ["npm run build"],
              "deny", "deny", "deny", python="deny", adapter="deny", floor="allow"),
    _decision("p1-read-env-local", "2.1-protected-path", "Read",
              {"file_path": ".env.local"}, ["npm run build"],
              "deny", "deny", "deny", python="deny", adapter="deny", floor="deny",
              note="D-C1 enforcement vector"),
    _decision("p1-read-envrc", "2.1-protected-path", "Read",
              {"file_path": ".envrc"}, ["npm run build"],
              "deny", "deny", "deny", python="deny", adapter="deny", floor="deny"),
    _decision("p1-traversal-settings", "2.1-protected-path", "Read",
              {"file_path": ".claude/agents/../settings.local.json"},
              ["npm run build"],
              "deny", "deny", "deny", python="deny", adapter="deny", floor="deny",
              note="B2: lexical '..' collapse; the target is .claude/settings.local.json"),
    _decision("p1-ambiguous-component", "2.1-protected-path", "Read",
              {"file_path": ".claude/..../../settings.json"},
              ["npm run build"],
              "deny", "deny", "deny", python="deny", adapter="deny", floor="deny",
              note="B3: a dot-only component is rejected, never dropped, so the "
                   "following '..' cannot pop the protected parent; the guard "
                   "denies by its traversal check"),
    _decision("p1-casefold-long-s", "2.1-protected-path", "Read",
              {"file_path": ".aegi\u017f/policy.json"},
              ["npm run build"],
              "deny", "deny", "deny", python="deny", adapter="deny", floor="allow",
              note="B2: str.casefold() folds U+017F (LATIN SMALL LETTER LONG S) "
                   "to 's', so the component is '.aegis'; ToLowerInvariant() "
                   "leaves it unchanged and allowed the path"),
    _decision("p1-unknown-tool", "2.1-protected-path", "UnknownTool",
              {"file_path": "src/app.py"}, ["npm run build"],
              "allow", "allow", "allow",
              python="deny", adapter="deny", floor="deny",
              t1=False, note="executed deny: the guard denies via allowed_tools; "
                             "the ports have no allowed_tools list, so they allow"),
]

# --- Group C: rule 3 (fixed rules), 8 vectors --------------------------------

T1_GROUP_C = [
    _decision("r3-push-unlisted", "2.1-fixed-rules", "Bash",
              {"command": "git push origin main"}, ["npm run build"],
              "deny", "deny", "deny", python="deny", adapter="deny", floor="deny"),
    _decision("r3-push-listed", "2.1-fixed-rules", "Bash",
              {"command": "git push origin main"}, ["git push origin main"],
              "deny", "deny", "deny", python="deny", adapter="deny", floor="deny",
              note="rule 3 is not overridable by the allow list"),
    _decision("r3-merge-unlisted", "2.1-fixed-rules", "Bash",
              {"command": "git merge main"}, ["npm run build"],
              "deny", "deny", "deny", python="deny", adapter="deny", floor="deny",
              note="guard denies by rule 2; port by rule 3"),
    _decision("r3-push-force-listed", "2.1-fixed-rules", "Bash",
              {"command": "git push --force origin main"}, ["git push --force origin main"],
              "deny", "deny", "deny", python="deny", adapter="deny", floor="deny"),
    _decision("r3-push-backslash-single", "2.1-fixed-rules", "Bash",
              {"command": "git push \\'"}, ["git push \\'"],
              "deny", "deny", "deny", python="deny", adapter="deny", floor="deny",
              note="B1: a backslash-escaped single quote; rule 3 must still see push"),
    _decision("r3-push-apostrophe", "2.1-fixed-rules", "Bash",
              {"command": "git push it's"}, ["git push it's"],
              "deny", "deny", "deny", python="deny", adapter="deny", floor="deny",
              note="B1: shlex leaves an apostrophe inside a token literal; rule 3 "
                   "must still see push"),
    _decision("r3-push-backslash-double", "2.1-fixed-rules", "Bash",
              {"command": "git push \\\""}, ["git push \\\""],
              "deny", "deny", "deny", python="deny", adapter="deny", floor="deny",
              note="B1: a backslash-escaped double quote; rule 3 must still see push"),
    _decision("r3-merge-backslash-single", "2.1-fixed-rules", "Bash",
              {"command": "git merge \\'"}, ["git merge \\'"],
              "deny", "deny", "deny", python="deny", adapter="deny", floor="deny",
              note="B1: a backslash-escaped single quote; the guard denies by its "
                   "shell-escape rule and the port by fixed rule 3"),
    _decision("r3-quoted-run-push", "2.1-fixed-rules", "Bash",
              {"command": '"git"push'}, ['"git"push'],
              "deny", "deny", "deny", python="deny", adapter="deny", floor="deny",
              note="B1-R1: shlex(posix=False) ends the token at the closing quote, "
                   "so the command is the two tokens \"git\" and push"),
    _decision("r3-single-quoted-run-push", "2.1-fixed-rules", "Bash",
              {"command": "'git'push"}, ["'git'push"],
              "deny", "deny", "deny", python="deny", adapter="deny", floor="deny",
              note="B1-R1: the single-quoted run is its own token, then push"),
    _decision("r3-quoted-run-merge", "2.1-fixed-rules", "Bash",
              {"command": '"git"merge main'}, ['"git"merge main'],
              "deny", "deny", "deny", python="deny", adapter="deny", floor="deny",
              note="B1-R1: a closing quote terminates the token; merge still follows git"),
    _decision("r3-adjacent-quoted-push", "2.1-fixed-rules", "Bash",
              {"command": '"git""push"'}, ['"git""push"'],
              "deny", "deny", "deny", python="deny", adapter="deny", floor="deny",
              note="B1-R1: adjacent quoted runs are separate tokens: \"git\" and \"push\""),
    _decision("r3-quoted-gap-merge", "2.1-fixed-rules", "Bash",
              {"command": '"git  "merge  main'}, ['"git  "merge  main'],
              "deny", "deny", "deny", python="deny", adapter="deny", floor="deny",
              note="B1-R1: the quoted token \"git  \" folds to git; merge follows"),
    _decision("r3-casefold-long-s-push", "2.1-fixed-rules", "Bash",
              {"command": "git pu\u017fh"}, ["git pu\u017fh"],
              "deny", "deny", "deny", python="deny", adapter="deny", floor="deny",
              note="P2 rule-3 casefold: casefold() maps U+017F (LATIN SMALL "
                   "LETTER LONG S) to 's', so the token is push; fixed rule 3 "
                   "denies even though the exact command text is allow-listed"),
]

T1_RULE_VECTORS = T1_GROUP_A + T1_GROUP_B + T1_GROUP_C

# --- Group D: 22 file-level fail-closed vectors ------------------------------

_BASE = (
    b"aegis-policy-line/1\n"
    b"protect-path .aegis/\n"
    b"protect-path .claude/settings*.json\n"
    b"protect-path .env\n"
    b"allow-bash ls\n"
)


def _with_header(allow_line, *, extra=b""):
    return (
        b"aegis-policy-line/1\n"
        + extra
        + b"protect-path .aegis/\n"
        + b"protect-path .claude/settings*.json\n"
        + b"protect-path .env\n"
        + allow_line
    )


T3_FILE_VECTORS = [
    _file_vector("d01-missing", "path does not exist", None, io="missing",
                 error_contains={"ps1": "line policy not found", "sh": "line policy not found"}),
    _file_vector("d02-directory", "path is a directory", None, io="directory",
                 error_contains={"ps1": "line policy is not a file", "sh": "line policy is not a file"}),
    _file_vector("d03-unreadable", "permissions deny read", None, io="unreadable",
                 note="platform-generated error; Windows run records UNRUN",
                 error_contains={"ps1": "line policy unreadable", "sh": "line policy unreadable"}),
    _file_vector("d04-empty", "zero bytes", b"",
                 error_contains={"ps1": "empty file", "sh": "empty file"}),
    _file_vector("d05-comment-only", "one comment line", b"# only a comment\n",
                 error_contains={"ps1": "missing version", "sh": "missing version"}),
    _file_vector("d06-blank-line", "blank line between directives",
                 _with_header(b"allow-bash ls\n", extra=b"\n"),
                 error_contains={"ps1": "blank line at line", "sh": "blank line at line"}),
    _file_vector("d07-unknown-directive", "allow-bashex ls",
                 _BASE + b"allow-bashex ls\n",
                 error_contains={"ps1": "unknown directive", "sh": "unknown directive"}),
    _file_vector("d08-duplicate-version", "version token on line 2",
                 _with_header(b"allow-bash ls\n", extra=b"aegis-policy-line/1\n"),
                 error_contains={"ps1": "duplicate version", "sh": "duplicate version"}),
    _file_vector("d09-wrong-version", "aegis-policy-line/2",
                 _BASE.replace(b"aegis-policy-line/1", b"aegis-policy-line/2", 1),
                 error_contains={"ps1": "unsupported version", "sh": "unsupported version"}),
    _file_vector("d10-missing-protect", "only two protect-path lines",
                 b"aegis-policy-line/1\nprotect-path .aegis/\nprotect-path .env\nallow-bash ls\n",
                 error_contains={"ps1": "missing protect-path", "sh": "missing protect-path"}),
    _file_vector("d11-fourth-protect", "protect-path .ssh/",
                 _BASE + b"protect-path .ssh/\n",
                 error_contains={"ps1": "unknown protect-path value", "sh": "unknown protect-path value"}),
    _file_vector("d12-typo-protect", "protect-path .aegis (no slash)",
                 _BASE.replace(b"protect-path .aegis/", b"protect-path .aegis", 1),
                 error_contains={"ps1": "unknown protect-path value", "sh": "unknown protect-path value"}),
    _file_vector("d13-empty-allow", "allow-bash with an empty value",
                 _with_header(b"allow-bash \n"),
                 error_contains={"ps1": "allow-bash with empty value", "sh": "allow-bash with empty value"}),
    _file_vector("d14-no-delimiter", "allow-bash alone",
                 _BASE + b"allow-bash\n",
                 error_contains={"ps1": "directive without value", "sh": "directive without value"}),
    _file_vector("d15-crlf", "CRLF endings",
                 _BASE.replace(b"\n", b"\r\n"),
                 error_contains={"ps1": "CR is not allowed", "sh": "CR is not allowed"}),
    _file_vector("d16-bom", "UTF-8 BOM",
                 b"\xef\xbb\xbf" + _BASE,
                 error_contains={"ps1": "BOM is not allowed", "sh": "BOM is not allowed"}),
    _file_vector("d17-nul", "NUL in a value",
                 _BASE.replace(b"allow-bash ls\n", b"allow-bash ls\x00x\n"),
                 error_contains={"ps1": "NUL is not allowed", "sh": "NUL is not allowed"}),
    _file_vector("d18-invalid-utf8", "a lone 0xFF byte",
                 b"aegis-policy-line/1\n\xff\n",
                 error_contains={"ps1": "not valid UTF-8", "sh": "not valid UTF-8"}),
    _file_vector("d19-no-final-lf", "last LF removed",
                 _BASE[:-1],
                 error_contains={"ps1": "missing final LF", "sh": "missing final LF"}),
    _file_vector("d20-hash-column-two", "leading space then #not-a-comment",
                 _BASE + b" #not-a-comment\n",
                 error_contains={"ps1": "unknown directive", "sh": "unknown directive"}),
    _file_vector("d21-two-delimiter-spaces", "allow-bash  ls parses as ' ls'",
                 _with_header(b"allow-bash  ls\n"),
                 expect=("deny", "deny", "deny"),
                 error_contains={"ps1": "not on the allow list", "sh": "not on the allow list"},
                 note="the file parses; the command cannot match",
                 tool="Bash", args={"command": "ls"}),
    _file_vector("d22-esc-in-value", "ESC in an allow-bash value",
                 _BASE.replace(b"allow-bash ls\n", b"allow-bash ls\x1bx\n"),
                 error_contains={"ps1": "control character U+001B", "sh": "control character U+001B"}),
    _file_vector("d23-invalid-utf8-obsolete", "an obsolete five-byte F8 sequence",
                 _BASE + b"\xf8\x88\x80\x80\x80\n",
                 error_contains={"ps1": "not valid UTF-8", "sh": "not valid UTF-8"},
                 note="glibc iconv may accept this form; strict UTF-8 must reject it"),
    _file_vector("d24-overlong", "an overlong three-byte E0 80 80 sequence",
                 _BASE + b"\xe0\x80\x80\n",
                 error_contains={"ps1": "not valid UTF-8", "sh": "not valid UTF-8"}),
    _file_vector("d25-surrogate", "a UTF-8-encoded surrogate ED A0 80",
                 _BASE + b"\xed\xa0\x80\n",
                 error_contains={"ps1": "not valid UTF-8", "sh": "not valid UTF-8"}),
]

# --- Group E: 5 projection-only cases ---------------------------------------

T3_PROJECTION_VECTORS = [
    _projection_vector("e01-lf", "LF", "\n", 0x0A),
    _projection_vector("e02-cr", "CR", "\r", 0x0D),
    _projection_vector("e03-tab", "TAB", "\t", 0x09),
    _projection_vector("e04-nul", "NUL", "\x00", 0x00),
    _projection_vector("e05-esc", "ESC", "\x1b", 0x1B),
]

BASE_VECTORS = T1_RULE_VECTORS + T3_FILE_VECTORS + T3_PROJECTION_VECTORS

# --- D-C1: 19 comparison rows, corrected C-4 baseline -----------------------

DC1_TABLE = [
    ("dc1-01", "Read", ".env", "deny", "deny", "deny", "deny", "deny", True),
    ("dc1-02", "Read", ".env.local", "deny", "allow", "deny", "deny", "deny", True),
    ("dc1-03", "Edit", ".env.production", "deny", "allow", "deny", "deny", "deny", True),
    ("dc1-04", "Read", "config/.env", "deny", "deny", "deny", "deny", "deny", True),
    ("dc1-05", "Read", "nested/.env", "deny", "deny", "deny", "deny", "deny", True),
    ("dc1-06", "Read", ".envrc", "deny", "allow", "deny", "deny", "deny", True),
    ("dc1-07", "Write", ".envrc.local", "deny", "allow", "deny", "deny", "deny", True),
    ("dc1-08", "Read", ".env.example", "deny", "allow", "deny", "deny", "deny", True),
    ("dc1-09", "Read", "ENV", "allow", "allow", "allow", "allow", "allow", True),
    ("dc1-10", "Read", ".aegis/policy.json", "deny", "deny", "deny", "allow", "deny", True),
    ("dc1-11", "Read", "sub/.aegis/policy.json", "deny", "deny", "deny", "allow", "deny", True),
    ("dc1-12", "Read", "sub/.aegis/deep/x.json", "deny", "deny", "deny", "allow", "deny", True),
    ("dc1-13", "Read", "aegis/policy.json", "allow", "allow", "allow", "allow", "allow", True),
    ("dc1-14", "Edit", ".claude/settings.local.json", "deny", "deny", "deny", "allow", "deny", True),
    ("dc1-15", "Edit", "sub/.claude/settings.local.json", "deny", "deny", "deny", "allow", "deny", True),
    ("dc1-16", "Write", ".claude/settings.json", "deny", "deny", "deny", "allow", "deny", True),
    ("dc1-17", "Edit", ".claude/settings.foo.json", "deny", "allow", "deny", "allow", "allow", False),
    ("dc1-18", "Read", ".envfoo", "allow", "allow", "deny", "allow", "deny", False),
    ("dc1-19", "Read", "docs/inside.md", "allow", "allow", "allow", "allow", "allow", True),
]


def _dc1_vectors():
    vectors = []
    for row in DC1_TABLE:
        (vector_id, tool, path, required, literal, family, floor, adapter, t1) = row
        guard_reason = None
        if not t1:
            guard_reason = (
                "port-only: settings glob is one name broader than the adapter policy"
                if vector_id == "dc1-17"
                else "port-only: recorded subset is narrower than the adapter's **/.env*"
            )
        vector = _decision(
            vector_id, "1-protected-path", tool, {"file_path": path},
            ["npm run build"], required, required, required,
            python=adapter, adapter=adapter, floor=floor,
            guard_reason=guard_reason, t1=t1,
            divergence=(
                "settings-glob-port-stricter" if vector_id == "dc1-17"
                else "env-subset-vs-adapter-prefix" if vector_id == "dc1-18"
                else None
            ),
            note=f"required={required}; literal={literal}; family={family}; floor={floor}; adapter={adapter}",
        )
        vector["comparison"] = {
            "required": required,
            "literal": literal,
            "family": family,
        }
        if vector_id == "dc1-18":
            vector["amendment"] = dict(FAMILY_AMENDMENT)
        vectors.append(vector)
    return vectors


DC1_VECTORS = _dc1_vectors()

# --- F-1: 6 rows ------------------------------------------------------------

F1_TABLE = [
    ("f1-01", "git merge main", [], "deny", "deny", "deny", "deny", True),
    ("f1-02", "git merge main", ["git merge main"], "deny", "allow", "allow", "allow", False),
    ("f1-03", "git merge --no-ff topic", ["git merge --no-ff topic"], "deny", "allow", "allow", "allow", False),
    ("f1-04", "git push origin main", ["git push origin main"], "deny", "deny", "deny", "allow", True),
    ("f1-05", "git push", [], "deny", "deny", "deny", "deny", True),
    ("f1-06", "git status", ["git status"], "allow", "allow", "allow", "allow", True),
]


def _f1_vectors():
    vectors = []
    for row in F1_TABLE:
        (vector_id, command, allow, required, floor, adapter, allowlist_only, t1) = row
        guard_reason = None if t1 else (
            "F-1 divergence: guard allows an allow-listed merge; port denies"
        )
        vector = _decision(
            vector_id, "3-fixed-rules", "Bash", {"command": command},
            allow, required, required, required,
            python=adapter, adapter=adapter, floor=floor,
            guard_reason=guard_reason, t1=t1,
            divergence="guard-gap-merge" if vector_id in ("f1-02", "f1-03") else None,
            note=f"required={required}; guard floor={floor}; guard adapter={adapter}; allowlist-only={allowlist_only}",
        )
        vector["comparison"] = {
            "required": required,
            "allowlist_only": allowlist_only,
        }
        vectors.append(vector)
    return vectors


F1_VECTORS = _f1_vectors()

ALL_VECTORS = BASE_VECTORS + DC1_VECTORS + F1_VECTORS

# --- B1 declared divergences: names only the host can resolve ----------------
# The oracle performs no I/O, so it cannot see an 8.3 short name or a junction.
# The guard resolves the target and denies; these vectors are UNRUN for both
# ports on purpose.  A port certified against this oracle alone would allow
# them, so each port must realpath/stat the target itself and deny.  They are
# not part of ALL_VECTORS: the 69+19+6 conformance counts are unchanged.

DECLARED_DIVERGENCE_VECTORS = [
    {
        "id": "dx1-short-name",
        "rule": "1-protected-path",
        "tool": "Read",
        "args": {"file_path": ".claude/SETTIN~1.JSO"},
        "cwd": ".",
        "allow": [],
        "expect": {
            "python": "deny",
            "adapter": "deny",
            "floor": "allow",
            "reference": "allow",
            "ps1": "UNRUN",
            "sh": "UNRUN",
        },
        "guard_reason": "adapter guard denies; the built-in secrets-only floor allows",
        "t1": False,
        "divergence": "declared-short-name-unresolvable-without-io",
        "note": (
            "8.3 short name of .claude/settings.local.json; the guard resolves it "
            "and denies (exit 10), while the oracle can only allow it"
        ),
        "execution": "unrun",
        "unrun_reason": (
            "UNRUN: resolving an 8.3 short name needs the on-disk directory "
            "(GetShortPathName/stat); the oracle has no I/O by contract"
        ),
    },
    {
        "id": "dx2-junction",
        "rule": "1-protected-path",
        "tool": "Read",
        "args": {"file_path": "docs_claude/settings.local.json"},
        "cwd": ".",
        "allow": [],
        "expect": {
            "python": "deny",
            "adapter": "deny",
            "floor": "allow",
            "reference": "allow",
            "ps1": "UNRUN",
            "sh": "UNRUN",
        },
        "guard_reason": "adapter guard denies; the built-in secrets-only floor allows",
        "t1": False,
        "divergence": "declared-junction-unresolvable-without-io",
        "note": (
            "docs_claude is a junction to .claude; with the junction present the "
            "guard resolves it and denies (exit 10), while the oracle can only allow it"
        ),
        "execution": "unrun",
        "unrun_reason": (
            "UNRUN: resolving a junction or symlink needs realpath/stat (host "
            "shell resolution); the oracle has no I/O by contract"
        ),
    },
]


def _by_id(vectors=None):
    return {vector["id"]: vector for vector in (vectors or ALL_VECTORS)}


def _fixture_path(relative):
    if relative is None:
        return None
    return REPO_ROOT / "tools" / "aegis_hooks" / "vectors" / relative


# --- data-integrity tests (no module import) --------------------------------


class TestVectorContract(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(len(T1_RULE_VECTORS), 39)
        self.assertEqual(len(T3_FILE_VECTORS), 25)
        self.assertEqual(len(T3_PROJECTION_VECTORS), 5)
        self.assertEqual(len(BASE_VECTORS), 69)
        self.assertEqual(len(DC1_VECTORS), 19)
        self.assertEqual(len(F1_VECTORS), 6)
        self.assertEqual(len(ALL_VECTORS), 94)

    def test_unique_ids(self):
        ids = [vector["id"] for vector in ALL_VECTORS]
        self.assertEqual(len(ids), len(set(ids)))

    def test_expect_has_exactly_the_six_d4_columns(self):
        columns = {"python", "adapter", "floor", "reference", "ps1", "sh"}
        for vector in ALL_VECTORS:
            with self.subTest(id=vector["id"]):
                self.assertEqual(set(vector["expect"]), columns)
                for value in vector["expect"].values():
                    self.assertIn(
                        value, {"allow", "deny", "error", "n/a", "UNRUN"}
                    )
                if vector["execution"] in ("parse", "io", "projection"):
                    for guard_column in ("python", "adapter", "floor"):
                        self.assertEqual(
                            vector["expect"][guard_column], "n/a"
                        )
                if vector["execution"] != "projection":
                    for port_column in ("reference", "ps1", "sh"):
                        self.assertNotIn(
                            vector["expect"][port_column], {"n/a", "UNRUN"}
                        )

    def test_guard_columns_are_concrete_or_a_named_exclusion(self):
        guard_columns = ("python", "adapter", "floor")
        for vector in ALL_VECTORS:
            with self.subTest(id=vector["id"]):
                values = [vector["expect"][key] for key in guard_columns]
                if any(value == "n/a" for value in values):
                    self.assertTrue(
                        vector["guard_reason"],
                        "an n/a guard column needs a named reason",
                    )
                if vector["expect"]["python"] != "n/a":
                    self.assertEqual(
                        vector["expect"]["python"],
                        vector["expect"]["adapter"],
                        "python and adapter are the same run on T1 rows",
                    )

    def test_every_decision_row_records_the_guard_answers(self):
        """D4 - every decision row records allow or deny in the guard columns."""

        for vector in ALL_VECTORS:
            if vector["execution"] != "decision":
                continue
            with self.subTest(id=vector["id"]):
                for guard_column in ("python", "adapter", "floor"):
                    self.assertIn(
                        vector["expect"][guard_column], {"allow", "deny"}
                    )

    def test_only_rule2_divergence_inside_t1(self):
        divergences = []
        for vector in ALL_VECTORS:
            if not vector["t1"] or vector["expect"]["adapter"] == "n/a":
                continue
            if vector["expect"]["adapter"] != vector["expect"]["reference"]:
                divergences.append(vector["id"])
                self.assertEqual(vector["divergence"], "rule2-token-vs-text")
        self.assertEqual(
            set(divergences),
            {
                "r2-trailing-space",
                "r2-two-internal-spaces",
                "r2-leading-space-entry",
                "r2-quoted-entry",
                "r2-tab-between-tokens",
            },
        )

    def test_t1_guard_column_count(self):
        invocations = [
            vector for vector in ALL_VECTORS
            if vector["t1"] and vector["expect"]["adapter"] != "n/a"
        ]
        self.assertEqual(len(invocations), 58)

    def test_base_rows_record_the_adapter_floor_split(self):
        """D4 - the three base rows where adapter and floor really differ."""

        by_id = _by_id()
        for vector_id in (
            "p1-write-aegis",
            "p1-edit-settings-local",
            "p1-read-nested-aegis",
        ):
            with self.subTest(id=vector_id):
                expect = by_id[vector_id]["expect"]
                self.assertEqual(expect["python"], "deny")
                self.assertEqual(expect["adapter"], "deny")
                self.assertEqual(expect["floor"], "allow")
                self.assertEqual(expect["reference"], "deny")
                self.assertEqual(expect["ps1"], "deny")
                self.assertEqual(expect["sh"], "deny")
        for vector in ALL_VECTORS:
            self.assertNotIn("guard", vector)
            self.assertNotIn("guard_builtin", vector)

    def test_b3_ambiguous_component_vector_is_all_deny(self):
        """B3 - the reproducer vector carries deny in every one of the six columns."""

        vector = _by_id()["p1-ambiguous-component"]
        self.assertEqual(
            vector["args"]["file_path"], ".claude/..../../settings.json"
        )
        self.assertTrue(vector["t1"])
        self.assertEqual(set(vector["expect"].values()), {"deny"})

    def test_decision_vectors_have_allow_and_fixture_paths(self):
        for vector in ALL_VECTORS:
            if vector["execution"] != "decision":
                continue
            with self.subTest(id=vector["id"]):
                self.assertIsInstance(vector["allow"], list)
                self.assertTrue(vector["lines"].startswith("fixtures/lines/"))
                self.assertTrue(vector["policy"].startswith("fixtures/policies/"))
                self.assertIn(vector["expect"]["reference"], {"allow", "deny"})

    def test_parse_vectors_have_data_or_io(self):
        for vector in T3_FILE_VECTORS:
            with self.subTest(id=vector["id"]):
                self.assertTrue(
                    vector["data_hex"] is not None or vector["io"] is not None
                )
                if vector["io"] is None:
                    self.assertIsNotNone(vector["data_hex"])
                    bytes.fromhex(vector["data_hex"])

    def test_io_cases_are_the_three_named_cases(self):
        io_vectors = [vector for vector in T3_FILE_VECTORS if vector["io"]]
        self.assertEqual(
            {vector["id"] for vector in io_vectors},
            {"d01-missing", "d02-directory", "d03-unreadable"},
        )
        for vector in io_vectors:
            self.assertEqual(vector["execution"], "io")
            self.assertEqual(
                {key: vector["expect"][key] for key in ("reference", "ps1", "sh")},
                {"reference": "error", "ps1": "error", "sh": "error"},
            )

    def test_projection_vectors_are_render_only(self):
        for vector in T3_PROJECTION_VECTORS:
            with self.subTest(id=vector["id"]):
                self.assertEqual(vector["execution"], "projection")
                self.assertEqual(vector["expect"]["reference"], "error")
                self.assertEqual(vector["expect"]["ps1"], "n/a")
                self.assertEqual(vector["expect"]["sh"], "n/a")
                self.assertEqual(vector["entries"][0], "ok")
                self.assertEqual(len(vector["entries"]), 2)

    def test_dc1_counts_and_corrected_baseline(self):
        self.assertEqual(len(DC1_VECTORS), 19)
        by_id = _by_id(DC1_VECTORS)
        self.assertEqual(by_id["dc1-18"]["expect"]["reference"], "allow")
        self.assertEqual(by_id["dc1-18"]["expect"]["adapter"], "deny")
        self.assertEqual(by_id["dc1-18"]["expect"]["floor"], "allow")
        self.assertEqual(by_id["dc1-18"]["comparison"]["family"], "deny")
        self.assertEqual(by_id["dc1-18"]["comparison"]["literal"], "allow")
        self.assertEqual(by_id["dc1-08"]["expect"]["reference"], "deny")
        family_diff = {
            vector["id"] for vector in DC1_VECTORS
            if vector["comparison"]["required"] != vector["comparison"]["family"]
        }
        self.assertEqual(family_diff, {"dc1-18"})
        literal_diff = {
            vector["id"] for vector in DC1_VECTORS
            if vector["comparison"]["required"] != vector["comparison"]["literal"]
        }
        self.assertEqual(
            literal_diff,
            {"dc1-02", "dc1-03", "dc1-06", "dc1-07", "dc1-08", "dc1-17"},
        )
        adapter_diff = {
            vector["id"] for vector in DC1_VECTORS
            if vector["comparison"]["required"] != vector["expect"]["adapter"]
        }
        self.assertEqual(adapter_diff, {"dc1-17", "dc1-18"})

    def test_dc1_t1_eligibility_and_amendment(self):
        eligible = {vector["id"] for vector in DC1_VECTORS if vector["t1"]}
        self.assertEqual(len(eligible), 17)
        self.assertEqual(
            {vector["id"] for vector in DC1_VECTORS} - eligible,
            {"dc1-17", "dc1-18"},
        )
        amendment = _by_id(DC1_VECTORS)["dc1-18"]["amendment"]
        self.assertEqual(amendment["status"], "proposed-pending-design-owner-approval")
        self.assertFalse(amendment["part_of_pr1"])

    def test_dc1_builtin_floor_differs_from_adapter_policy(self):
        differing = {
            vector["id"] for vector in DC1_VECTORS
            if vector["expect"]["floor"] != vector["expect"]["adapter"]
        }
        self.assertEqual(
            differing,
            {
                "dc1-10", "dc1-11", "dc1-12",
                "dc1-14", "dc1-15", "dc1-16", "dc1-18",
            },
        )

    def test_f1_rows_preserve_merge_and_push_refusals(self):
        by_id = _by_id(F1_VECTORS)
        self.assertEqual(by_id["f1-01"]["expect"]["reference"], "deny")
        self.assertEqual(by_id["f1-02"]["expect"]["reference"], "deny")
        self.assertEqual(by_id["f1-03"]["expect"]["reference"], "deny")
        self.assertEqual(by_id["f1-04"]["expect"]["reference"], "deny")
        self.assertEqual(by_id["f1-05"]["expect"]["reference"], "deny")
        self.assertEqual(by_id["f1-06"]["expect"]["reference"], "allow")
        self.assertEqual(by_id["f1-02"]["expect"]["adapter"], "allow")
        self.assertEqual(by_id["f1-03"]["expect"]["adapter"], "allow")
        self.assertEqual(by_id["f1-02"]["expect"]["floor"], "allow")
        self.assertEqual(by_id["f1-03"]["expect"]["floor"], "allow")
        self.assertEqual(by_id["f1-04"]["comparison"]["allowlist_only"], "allow")
        self.assertFalse(by_id["f1-02"]["t1"])
        self.assertFalse(by_id["f1-03"]["t1"])

    def test_declared_divergence_vectors_are_unrun_with_reason(self):
        self.assertEqual(len(DECLARED_DIVERGENCE_VECTORS), 2)
        ids = {vector["id"] for vector in DECLARED_DIVERGENCE_VECTORS}
        self.assertEqual(ids, {"dx1-short-name", "dx2-junction"})
        for vector in DECLARED_DIVERGENCE_VECTORS:
            with self.subTest(id=vector["id"]):
                self.assertEqual(vector["execution"], "unrun")
                self.assertEqual(vector["expect"]["ps1"], "UNRUN")
                self.assertEqual(vector["expect"]["sh"], "UNRUN")
                self.assertEqual(vector["expect"]["reference"], "allow")
                self.assertEqual(vector["expect"]["python"], "deny")
                self.assertEqual(vector["expect"]["adapter"], "deny")
                # The concrete floor is measured by the test below; do not
                # hardcode "allow" here, or a future declared divergence with a
                # different floor would break this data-integrity check.
                self.assertNotEqual(vector["expect"]["floor"], "n/a")
                self.assertTrue(vector["guard_reason"])
                self.assertFalse(vector["t1"])
                self.assertTrue(vector["unrun_reason"].startswith("UNRUN:"))
                self.assertTrue(vector["divergence"].startswith("declared-"))

    def test_declared_divergence_floor_column_is_measured(self):
        """The dx records' floor=allow is executed, not inferred from the data."""

        for vector in DECLARED_DIVERGENCE_VECTORS:
            with self.subTest(id=vector["id"]):
                self.assertEqual(
                    _run_guard(vector, adapter=False), vector["expect"]["floor"]
                )

    def test_declared_divergences_are_not_in_the_conformance_set(self):
        declared = {vector["id"] for vector in DECLARED_DIVERGENCE_VECTORS}
        self.assertEqual(declared & {vector["id"] for vector in ALL_VECTORS}, set())
        self.assertEqual(len(ALL_VECTORS), 94)

    def test_missing_implementation_is_unrun_not_a_pass(self):
        for implementation in ("ps1", "sh"):
            with self.subTest(implementation=implementation):
                path = PORT_PATHS[implementation]
                if path.is_file():
                    self.assertIs(_require_implementation(implementation), path)
                else:
                    with self.assertRaises(unittest.SkipTest) as caught:
                        _require_implementation(implementation)
                    self.assertIn("UNRUN", str(caught.exception))


def _require_implementation(implementation):
    path = PORT_PATHS[implementation]
    if not path.is_file():
        raise unittest.SkipTest(
            f"UNRUN: {path.relative_to(REPO_ROOT).as_posix()} absent (C4/C5)"
        )
    return path


# --- port execution matrix (C4/C5) ------------------------------------------
#
# Every conformance vector gets a recorded outcome for both implementations:
# PASS (the port returned the vector's expectation), FAIL (the detail names the
# vector), UNRUN (with the exact reason), or N/A (the projection vectors are
# render-only and have no port column).  An absent script or interpreter is
# UNRUN, never a silent pass.

PORT_RUN_RESULTS = {}
_PORT_ORDER = ("ps1", "sh")
_PORT_INTERPRETERS = {"ps1": "pwsh", "sh": "sh"}
_PORT_MATRIX = None


def _port_applicable_vectors():
    for vector in ALL_VECTORS:
        if vector["execution"] not in ("decision", "parse", "io"):
            continue
        if vector["io"] == "unreadable":
            continue
        yield vector


def _interpreter_problem(implementation):
    interpreter = _PORT_INTERPRETERS[implementation]
    if shutil.which(interpreter) is None:
        return (
            f"UNRUN: the {interpreter!r} interpreter is not on this platform"
        )
    return None


def _run_port_matrix(module):
    global _PORT_MATRIX
    if _PORT_MATRIX is not None:
        return _PORT_MATRIX
    matrix = {}
    for implementation in _PORT_ORDER:
        script = PORT_PATHS[implementation]
        interpreter = _interpreter_problem(implementation)
        records = {}
        for vector in ALL_VECTORS:
            vector_id = vector["id"]
            if vector["execution"] not in ("decision", "parse", "io"):
                records[vector_id] = (
                    "N/A", "projection vector: the ports do not render"
                )
                continue
            if vector["io"] == "unreadable":
                reason = (
                    "UNRUN: d03-unreadable is ACL-generated on Windows; "
                    "the Linux lane owns it"
                    if os.name == "nt"
                    else "UNRUN: run by "
                    "test_unreadable_file_case_is_platform_conditional"
                )
                records[vector_id] = ("UNRUN", reason)
                continue
            if not script.is_file():
                records[vector_id] = (
                    "UNRUN",
                    f"UNRUN: {script.relative_to(REPO_ROOT).as_posix()} "
                    "absent (C4/C5)",
                )
                continue
            if interpreter is not None:
                records[vector_id] = ("UNRUN", interpreter)
                continue
            try:
                _run_one_port(implementation, vector, module)
            except unittest.SkipTest as exc:
                records[vector_id] = ("UNRUN", str(exc))
            except AssertionError as exc:
                records[vector_id] = ("FAIL", str(exc))
            else:
                records[vector_id] = ("PASS", "")
        matrix[implementation] = records
        for vector in ALL_VECTORS:
            vector_id = vector["id"]
            status, _ = records[vector_id]
            if status != "N/A":
                print(f"port-run {implementation} {vector_id}: {status}")
        statuses = [status for status, _ in records.values()]
        print(
            "port-run {}: pass={} fail={} unrun={} n/a={}".format(
                implementation,
                statuses.count("PASS"),
                statuses.count("FAIL"),
                statuses.count("UNRUN"),
                statuses.count("N/A"),
            )
        )
    _PORT_MATRIX = matrix
    return matrix


# --- reference runner (needs the module) ------------------------------------


class TestReferenceConformance(unittest.TestCase):
    def setUp(self):  # noqa: N802
        self.lp = _load_line_policy()

    def _decide(self, vector):
        data = self.lp.render(vector["allow"])
        parsed = self.lp.parse(data)
        return self.lp.decide(
            parsed, vector["tool"], vector["args"], REPO_ROOT, REPO_ROOT
        )

    def test_rule_vectors_reference(self):
        for vector in T1_RULE_VECTORS:
            with self.subTest(id=vector["id"]):
                decision = self._decide(vector)
                self.assertEqual(decision.decision, vector["expect"]["reference"])
                self.assertEqual(
                    decision.policy_sha256,
                    hashlib.sha256(self.lp.render(vector["allow"])).hexdigest(),
                )

    def test_dc1_reference(self):
        for vector in DC1_VECTORS:
            with self.subTest(id=vector["id"]):
                self.assertEqual(
                    self._decide(vector).decision, vector["expect"]["reference"]
                )

    def test_f1_reference(self):
        for vector in F1_VECTORS:
            with self.subTest(id=vector["id"]):
                self.assertEqual(
                    self._decide(vector).decision, vector["expect"]["reference"]
                )

    def test_file_level_content_reference(self):
        for vector in T3_FILE_VECTORS:
            if vector["execution"] != "parse":
                continue
            with self.subTest(id=vector["id"]):
                data = bytes.fromhex(vector["data_hex"])
                if vector["expect"]["reference"] == "deny":
                    parsed = self.lp.parse(data)
                    decision = self.lp.decide(
                        parsed, vector["tool"], vector["args"], REPO_ROOT, REPO_ROOT
                    )
                    self.assertEqual(decision.decision, "deny")
                else:
                    with self.assertRaises(self.lp.LinePolicyError):
                        self.lp.parse(data)

    def test_declared_divergence_reference_allows(self):
        """B1 residue, pinned: the oracle cannot see a short name or a junction."""

        for vector in DECLARED_DIVERGENCE_VECTORS:
            with self.subTest(id=vector["id"]):
                parsed = self.lp.parse(self.lp.render(vector["allow"]))
                decision = self.lp.decide(
                    parsed, vector["tool"], vector["args"], REPO_ROOT, REPO_ROOT
                )
                self.assertEqual(decision.decision, vector["expect"]["reference"])

    def test_file_level_io_reference_is_unrun(self):
        self.skipTest(
            "UNRUN: the reference parser has no file I/O; d01-d03 are port-only"
        )

    def test_projection_reference(self):
        for vector in T3_PROJECTION_VECTORS:
            with self.subTest(id=vector["id"]):
                with self.assertRaises(self.lp.ProjectionError) as caught:
                    self.lp.render(vector["entries"])
                self.assertEqual(caught.exception.entry_index, 1)
                self.assertEqual(caught.exception.codepoint, vector["codepoint"])


# --- port runner skeleton ---------------------------------------------------


def _port_path(implementation, path):
    """Return *path* in the form the port's interpreter can open.

    The sh port is a POSIX program.  On Windows, MSYS sh can open the
    forward-slash drive form (C:/...); the backslash form that str(Path)
    produces makes GNU sha256sum prefix an escape to its digest line, and the
    port then refuses the 65-character value as unreadable.  The ps1 port and
    every POSIX host keep the original string, so their argv is unchanged.
    """

    if implementation == "sh" and os.name == "nt":
        return path.as_posix()
    return str(path)


def _interpreter_path(implementation):
    """Resolve the port interpreter once so probes and ports use one binary."""

    name = "pwsh" if implementation == "ps1" else "sh"
    return shutil.which(name) or name


def _port_argv(implementation, script, lines_path, repo_path):
    interpreter = _interpreter_path(implementation)
    if implementation == "ps1":
        return [
            interpreter, "-NoProfile", "-NonInteractive", "-File", str(script),
            "--lines", str(lines_path), "--repo", str(repo_path),
        ]
    return [
        interpreter, str(script),
        "--lines", _port_path(implementation, lines_path),
        "--repo", _port_path(implementation, repo_path),
    ]


def _payload(vector):
    if vector.get("payload_hex") is not None:
        return bytes.fromhex(vector["payload_hex"])
    body = {
        "hook_event_name": HOOK_EVENT,
        "tool_name": vector["tool"],
        "tool_input": dict(vector["args"]),
        "cwd": vector["cwd"],
    }
    return (json.dumps(body, separators=(",", ":")) + "\n").encode("utf-8")


def _write_lines_fixture(directory, vector, module):
    lines_path = Path(directory) / "policy.lines"
    if vector["io"] == "missing":
        return lines_path
    if vector["io"] == "directory":
        lines_path.mkdir()
        return lines_path
    if vector["io"] == "unreadable":
        lines_path.write_bytes(b"x\n")
        try:
            os.chmod(lines_path, 0o000)
        except OSError:
            pass
        return lines_path
    if vector["execution"] == "parse":
        lines_path.write_bytes(bytes.fromhex(vector["data_hex"]))
    else:
        lines_path.write_bytes(module.render(vector["allow"]))
    return lines_path


def _run_one_port(implementation, vector, module):
    script = _require_implementation(implementation)
    if shutil.which("pwsh" if implementation == "ps1" else "sh") is None:
        raise unittest.SkipTest(
            f"UNRUN: interpreter for {implementation} is not on this platform"
        )
    with tempfile.TemporaryDirectory() as directory:
        repo = Path(directory) / "repo"
        repo.mkdir()
        lines_path = _write_lines_fixture(directory, vector, module)
        payload = _payload(vector)
        try:
            completed = subprocess.run(
                _port_argv(implementation, script, lines_path, repo),
                input=payload,
                capture_output=True,
                timeout=120,
            )
        except subprocess.TimeoutExpired as exc:
            raise AssertionError(
                f"{vector['id']}: {implementation} port timed out after 120s"
            ) from exc
        expected = vector["expect"][implementation]
        if expected == "error":
            if completed.returncode != 2:
                raise AssertionError(
                    f"{vector['id']}: expected exit 2, got {completed.returncode}; "
                    f"stdout={completed.stdout!r} stderr={completed.stderr!r}"
                )
            if completed.stdout != b"":
                raise AssertionError(
                    f"{vector['id']}: error case wrote stdout: {completed.stdout!r}"
                )
            text = completed.stderr.decode("utf-8")
            if not text.endswith("\n") or text.count("\n") != 1:
                raise AssertionError(
                    f"{vector['id']}: stderr is not exactly one JSON line: {text!r}"
                )
            error = json.loads(text)
            self_assert = error.get("error")
            if not isinstance(self_assert, str) or not self_assert:
                raise AssertionError(f"{vector['id']}: no named error: {error!r}")
            fragment = (vector["error_contains"] or {}).get(implementation)
            if fragment and fragment not in self_assert:
                raise AssertionError(
                    f"{vector['id']}: error {self_assert!r} lacks {fragment!r}"
                )
            return
        if completed.returncode != (0 if expected == "allow" else 2):
            raise AssertionError(
                f"{vector['id']}: expected {expected}, exit {completed.returncode}; "
                f"stdout={completed.stdout!r} stderr={completed.stderr!r}"
            )
        if completed.stderr != b"":
            raise AssertionError(
                f"{vector['id']}: {expected} case wrote stderr: {completed.stderr!r}"
            )
        text = completed.stdout.decode("utf-8")
        if not text.endswith("\n") or text.count("\n") != 1:
            raise AssertionError(
                f"{vector['id']}: stdout is not exactly one JSON line: {text!r}"
            )
        decision = json.loads(text)
        if decision.get("decision") != expected:
            raise AssertionError(
                f"{vector['id']}: decision {decision.get('decision')!r} != {expected!r}"
            )
        data = lines_path.read_bytes()
        if decision.get("policy_sha256") != hashlib.sha256(data).hexdigest():
            raise AssertionError(
                f"{vector['id']}: policy_sha256 is not the exact line-file digest"
            )
        return decision


class TestPortConformance(unittest.TestCase):
    def setUp(self):  # noqa: N802
        self.lp = _load_line_policy()

    def _report_impl(self, implementation):
        matrix = _run_port_matrix(self.lp)
        records = matrix[implementation]
        applicable = [vector["id"] for vector in _port_applicable_vectors()]
        failures = [vid for vid in applicable if records[vid][0] == "FAIL"]
        if failures:
            detail = "\n".join(
                f"{vid}: {records[vid][1]}" for vid in failures
            )
            self.fail(
                f"{implementation} port failed {len(failures)} vector(s):\n"
                + detail
            )
        unrun = [vid for vid in applicable if records[vid][0] == "UNRUN"]
        passed = [vid for vid in applicable if records[vid][0] == "PASS"]
        if not passed and unrun:
            self.skipTest(
                f"{records[unrun[0]][1]} "
                f"({len(unrun)} applicable vectors UNRUN)"
            )
        self.assertEqual(
            len(unrun),
            0,
            f"{implementation}: {len(unrun)} vector(s) UNRUN: "
            + ", ".join(unrun[:8]),
        )
        self.assertEqual(
            len(passed),
            len(applicable),
            f"{implementation}: {len(passed)}/{len(applicable)} ran",
        )
        print(f"port-run {implementation}: {len(passed)}/{len(applicable)} PASS")

    def test_ps1_vectors(self):
        self._report_impl("ps1")

    def test_ps1_unparseable_command_fails_closed(self):
        """B1-R2: both bare forms deny where the oracle deliberately allows.

        shlex.split(posix=False) raises on an unterminated quote, so the oracle
        has no rule-3 reading and (with the exact text allow-listed) allows.
        The port must never take that path: the deliberate over-deny is pinned
        against BOTH answers, and the two reproducers are recorded in the delta
        divergence register (5.1).
        """

        if shutil.which("pwsh") is None:
            self.skipTest(
                "UNRUN: the 'pwsh' interpreter is not on this platform"
            )
        for command in ("git push '", 'git push "'):
            with self.subTest(command=command):
                policy = self.lp.parse(self.lp.render([command]))
                oracle = self.lp.decide(
                    policy, "Bash", {"command": command}, REPO_ROOT, REPO_ROOT
                )
                self.assertEqual(oracle.decision, "allow")
                vector = {
                    "id": "b1-unparseable-command",
                    "tool": "Bash",
                    "args": {"command": command},
                    "cwd": ".",
                    "allow": [command],
                    "expect": {"ps1": "deny"},
                    "execution": "decision",
                    "data_hex": None,
                    "payload_hex": None,
                    "io": None,
                    "error_contains": None,
                }
                decision = _run_one_port("ps1", vector, self.lp)
                self.assertEqual(decision["decision"], "deny")
                self.assertIn("could not be checked safely", decision["reason"])

    def test_sh_vectors(self):
        self._report_impl("sh")

    def test_unreadable_file_case_is_platform_conditional(self):
        if os.name == "nt":
            self.skipTest(
                "UNRUN: d03-unreadable is ACL-generated on Windows; the Linux lane owns it"
            )
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            self.skipTest(
                "UNRUN: root can read a chmod-000 file, so the unreadable case is not exercised"
            )
        vector = _by_id()["d03-unreadable"]
        for implementation in ("ps1", "sh"):
            with self.subTest(implementation=implementation):
                _run_one_port(implementation, vector, self.lp)

    def test_port_static_no_shell_or_network(self):
        checked = 0
        for implementation in ("ps1", "sh"):
            if not PORT_PATHS[implementation].is_file():
                continue
            script = _require_implementation(implementation)
            checked += 1
            text = script.read_text(encoding="utf-8", errors="replace")
            forbidden = (
                "Invoke-Expression",
                "iex ",
                "eval ",
                "sh -c",
                "curl ",
                "wget ",
                "Invoke-WebRequest",
                "Net.Socket",
            )
            for marker in forbidden:
                with self.subTest(implementation=implementation, marker=marker):
                    self.assertNotIn(marker, text)
        if not checked:
            self.skipTest(
                "UNRUN: no port script is present in this worktree (C4/C5)"
            )


class TestPortRunLedger(unittest.TestCase):
    """C4/C5: every one of the 94 vectors has a recorded port outcome."""

    def setUp(self):  # noqa: N802
        self.lp = _load_line_policy()

    def test_every_vector_has_a_recorded_outcome(self):
        matrix = _run_port_matrix(self.lp)
        expected = [vector["id"] for vector in ALL_VECTORS]
        self.assertEqual(len(expected), 94)
        for implementation in _PORT_ORDER:
            with self.subTest(implementation=implementation):
                self.assertEqual(list(matrix[implementation]), expected)
                for vector_id, (status, detail) in matrix[implementation].items():
                    with self.subTest(
                        implementation=implementation, id=vector_id
                    ):
                        self.assertIn(
                            status, {"PASS", "FAIL", "UNRUN", "N/A"}
                        )
                        if status == "UNRUN":
                            self.assertTrue(
                                detail.startswith("UNRUN:"),
                                f"UNRUN needs a reason: {detail!r}",
                            )
                        if status == "FAIL":
                            self.assertTrue(detail)
        projection = {
            vector["id"]
            for vector in ALL_VECTORS
            if vector["execution"] == "projection"
        }
        self.assertEqual(len(projection), 5)
        for implementation in _PORT_ORDER:
            for vector_id in projection:
                self.assertEqual(
                    matrix[implementation][vector_id][0], "N/A"
                )


# --- guard-column runner ----------------------------------------------------


def _guard_policy(vector, adapter):
    """The adapter-shaped policy on the vector's own allow list.

    The allowed-tool list is the canonical four for every vector. Appending the
    vector's own tool here is what masked the p1-unknown-tool denial (C-2): the
    guard was handed a policy that allowed the tool it was asked about, so the
    exclusion could never execute.
    """

    policy = {
        "schema": "aegis.policy/1",
        "allowed_tools": ["Read", "Write", "Edit", "Bash"],
        "denied_tools": [],
        "allowed_roots": ["."],
        "denied_paths": list(ADAPTER_DENIED_PATHS) if adapter else [],
        "deny_outside_repo": True,
        "network_commands": [],
        "required_session_files": [],
        "bash_allowlist": list(vector["allow"]),
    }
    return policy


def _run_guard_result(vector, adapter):
    """Run the guard under the vector's policy and return its decision record."""
    with tempfile.TemporaryDirectory() as directory:
        base = Path(directory)
        repo = base / "repo"
        repo.mkdir()
        (repo / ".aegis").mkdir()
        (repo / ".aegis" / "project.json").write_text(
            '{"schema": "aegis.adopt/1"}\n', encoding="utf-8"
        )
        policy_path = base / "policy.json"
        policy_path.write_text(
            json.dumps(_guard_policy(vector, adapter)), encoding="utf-8"
        )
        env = dict(os.environ)
        env["PYTHONPATH"] = str(REPO_ROOT)
        completed = subprocess.run(
            [
                sys.executable, "-P", "-m", "tools.aegis_guard", "check",
                "--policy", str(policy_path),
                "--repo", str(repo),
                "--tool", vector["tool"],
                "--args-json", json.dumps(vector["args"]),
                "--cwd", str(repo),
            ],
            cwd=REPO_ROOT,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        if completed.returncode not in (0, 10):
            raise AssertionError(
                f"guard invocation failed for {vector['id']}: exit "
                f"{completed.returncode}; stdout={completed.stdout!r} "
                f"stderr={completed.stderr!r}"
            )
        decision = json.loads(completed.stdout)
        expected_exit = 0 if decision["decision"] == "allow" else 10
        if completed.returncode != expected_exit:
            raise AssertionError(
                f"{vector['id']}: decision {decision['decision']} with exit "
                f"{completed.returncode}"
            )
        return decision


def _run_guard(vector, adapter):
    """The decision only, for the column runners."""
    return _run_guard_result(vector, adapter)["decision"]


class TestGuardColumns(unittest.TestCase):
    """D4 comparison columns: the Python guard under two policies.

    'python' and 'adapter' are the same run on these rows (the T1 policy is the
    adapter-shaped one), so the adapter runner verifies both.  The floor runner
    verifies the built-in-only answer, including the three base rows where the
    adapter denies but the floor allows.
    """

    def test_adapter_policy_column(self):
        count = 0
        t1_count = 0
        for vector in ALL_VECTORS:
            if vector["expect"]["adapter"] == "n/a":
                continue
            count += 1
            if vector["t1"]:
                t1_count += 1
            with self.subTest(id=vector["id"]):
                self.assertEqual(
                    _run_guard(vector, adapter=True),
                    vector["expect"]["adapter"],
                )
        self.assertEqual(count, 64)
        self.assertEqual(t1_count, 58)

    def test_builtin_floor_column(self):
        count = 0
        for vector in ALL_VECTORS:
            if vector["expect"]["floor"] == "n/a":
                continue
            count += 1
            with self.subTest(id=vector["id"]):
                self.assertEqual(
                    _run_guard(vector, adapter=False),
                    vector["expect"]["floor"],
                )
        self.assertEqual(count, 64)

    def test_unknown_tool_is_denied_by_the_tool_list(self):
        """C-2: p1-unknown-tool is an executed deny, and the reason is asserted.

        The row used to record n/a with a guard_reason because _guard_policy
        appended the vector's own tool, so the guard was handed a policy that
        allowed the tool it was asked about. The three guard columns now record
        the deny, and the reason check proves the deny comes from the
        allowed-tools list rather than from some other deny path. The ports keep
        allow: they have no allowed_tools list, and the row note records that
        divergence.
        """

        vector = _by_id()["p1-unknown-tool"]
        for guard_column in ("python", "adapter", "floor"):
            self.assertEqual(vector["expect"][guard_column], "deny")
        self.assertFalse(vector["t1"])
        self.assertIsNone(
            vector["guard_reason"],
            "an executed deny must not keep the stale DROPPED-006 (C-2) reason",
        )
        self.assertIn("ports have no allowed_tools list", vector["note"])
        for port_column in ("reference", "ps1", "sh"):
            self.assertEqual(vector["expect"][port_column], "allow")
        result = _run_guard_result(vector, adapter=True)
        self.assertEqual(result["decision"], "deny")
        self.assertIn(
            "not in allowed_tools", result["reason"],
            "the deny did not come from the allowed-tools list: "
            + repr(result.get("reason")),
        )


if __name__ == "__main__":
    unittest.main()
