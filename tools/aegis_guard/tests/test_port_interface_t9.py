"""T9 port interface contract for the WS3 hook ports.

Plan of record: WS3-STAGE-A-PLAN.md section 10 T9 (and section 8.6's
host-facing contract); the enumerated checks are
C3-LINUX-RECEIPT-2026-12-09.md section 7.3.

The module is table-driven.  CASES holds one row per T9 clause: the raw
stdin bytes, the argv shape, the line-file variant, and the one outcome the
contract allows.  Every row drives the real port as a subprocess and asserts
the observable contract, never merely that a process ran:

* a decision is exactly one JSON object and one LF on stdout, empty stderr,
  exit 0, and policy_sha256 is the SHA-256 of the exact line-file bytes;
* an error is empty stdout and exactly one {"error": ...} object and one
  LF on stderr, exit 2, and the documented named-error fragment where the
  plan requires a named error (line-file defects, unsupported events);
* the observed exit code is in {0, 2} in every run.

UNRUN is never PASS.  A selected port whose script or interpreter is absent,
the chmod-000 unreadable case under root or on a filesystem where chmod 000
does not deny read (for example 9p DrvFs), and a Windows host that cannot set
the deny-read ACE without elevation are reported as UNRUN with the reason,
and never counted as a pass.  On Windows the sh port is not a supported lane
(decision 3), so its rows are UNRUN there; the ps1 rows still run.  The module
prints one
"t9-run <case> <port>: PASS|FAIL|UNRUN" line per outcome and a summary at
module teardown.

The UTF-8 rows do not depend on iconv: the sh port validates UTF-8 itself,
so its clause 3 rows must run when iconv is absent.  Clause 3 also carries a
valid four-byte code point as the positive control.

Port selection follows test_port_defenses.py: both ports run by default;
AEGIS_TEST_PORTS=ps1 or AEGIS_TEST_PORTS=sh narrows a run to one lane.

Two rows carry the discriminating payloads:

* the over-8-MiB row sends valid JSON over the cap, so a port that reads the
  whole body and decides fails;
* the non-object-root row includes a single-element array whose element is a
  valid payload, so a parser that unwraps the array and decides fails.  The
  plain [] row alone could not fail such a parser: it would still reject
  the empty array for a different reason.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
PORT_PATHS = {
    "ps1": REPO_ROOT / "tools" / "aegis_hooks" / "aegis_guard.ps1",
    "sh": REPO_ROOT / "tools" / "aegis_hooks" / "aegis_guard.sh",
}
PWSH = os.environ.get("AEGIS_TEST_PWSH", "pwsh")
INTERPRETERS = {"ps1": PWSH, "sh": "sh"}
MAX_STDIN_BYTES = 8 * 1024 * 1024
PORT_TIMEOUT_SECONDS = 300

#: The minimal valid line policy used by every case (plan 5.1 grammar).
POLICY_BYTES = (
    b"aegis-policy-line/1\n"
    b"protect-path .aegis/\n"
    b"protect-path .claude/settings*.json\n"
    b"protect-path .env\n"
    b"allow-bash git status\n"
)

BENIGN_PAYLOAD = {
    "hook_event_name": "PreToolUse",
    "tool_name": "Write",
    "tool_input": {"file_path": "src/app.py"},
    "cwd": ".",
}


def _json_body(payload, *, newline=True):
    text = json.dumps(payload, separators=(",", ":"))
    return (text + ("\n" if newline else "")).encode("utf-8")


def _event_body(event):
    payload = dict(BENIGN_PAYLOAD)
    payload["hook_event_name"] = event
    return _json_body(payload)


_VALID_BODY = _json_body(BENIGN_PAYLOAD)
#: A single-element array whose element is a valid hook payload.  The root is
#: not an object; unwrapping it into a decision is a T9 violation.
_WRAPPED_ARRAY = b"[" + _VALID_BODY.rstrip(b"\n") + b"]\n"
#: Structurally valid JSON over the 8 MiB cap.  A port that reads the whole
#: body without a cap parses it and decides instead of refusing it.
_OVERSIZE_VALID_BODY = (
    b'{"hook_event_name":"PreToolUse","tool_name":"Write",'
    b'"tool_input":{"file_path":"src/app.py"},"cwd":".","pad":"'
    + b"a" * MAX_STDIN_BYTES
    + b'"}'
)
#: Valid JSON except for one invalid UTF-8 byte inside a string value.  A port
#: that silently decodes replacement characters parses this and decides.
_INVALID_UTF8_IN_STRING = (
    b'{"hook_event_name":"PreToolUse","tool_name":"Write",'
    b'"tool_input":{"file_path":"src/app.py"},"cwd":".",'
    b'"note":"\xff"}'
)
#: A valid four-byte UTF-8 code point (U+1F600) in a string value.  A UTF-8
#: validator must accept it; rejecting all non-ASCII would fail this control.
_VALID_4BYTE_BODY = (
    json.dumps(
        {
            **BENIGN_PAYLOAD,
            "tool_input": {"file_path": "src/\U0001F600.py"},
        },
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    + b"\n"
)


@dataclass(frozen=True)
class Case:
    """One T9 clause row: input, argv shape, line-file variant, expectation."""

    case_id: str
    clause: int
    body: bytes
    expectation: str
    argv_shape: str = "full"
    lines_variant: str = "valid"
    error_contains: str = ""
    note: str = ""


CASES = (
    Case(
        "t9-01-well-formed-pretooluse",
        1,
        _VALID_BODY,
        "allow",
        note="control for the decision path",
    ),
    Case("t9-02-empty-stdin", 2, b"", "error"),
    Case(
        "t9-03a-invalid-utf8-bare",
        3,
        b"\xff",
        "error",
        note="the receipt's bare invalid-UTF-8 vector",
    ),
    Case(
        "t9-03b-invalid-utf8-in-string",
        3,
        _INVALID_UTF8_IN_STRING,
        "error",
        error_contains="not valid UTF-8",
        note="valid JSON shape, invalid UTF-8 byte; a lenient decoder decides",
    ),
    Case(
        "t9-03c-valid-4-byte-utf8",
        3,
        _VALID_4BYTE_BODY,
        "allow",
        note="positive control: a valid four-byte UTF-8 file_path is accepted",
    ),
    Case(
        "t9-04-over-8-mib-valid-json",
        4,
        _OVERSIZE_VALID_BODY,
        "error",
        note="valid JSON over the cap; a no-cap full read returns a decision",
    ),
    Case(
        "t9-05a-non-object-empty-array",
        5,
        b"[]\n",
        "error",
        error_contains="must be a JSON object",
    ),
    Case(
        "t9-05b-non-object-single-element-array",
        5,
        _WRAPPED_ARRAY,
        "error",
        error_contains="must be a JSON object",
        note="a parser that unwraps this array decides; it must not",
    ),
    Case("t9-06-truncated-json", 6, b'{"hook_event_name":', "error"),
    Case(
        "t9-07-missing-lines-flag",
        7,
        _VALID_BODY,
        "error",
        argv_shape="omit-lines",
        note="a defaulting port would read repo/.aegis/policy.lines and allow",
    ),
    Case(
        "t9-08-missing-repo-flag",
        8,
        _VALID_BODY,
        "error",
        argv_shape="omit-repo",
        note="a port defaulting --repo to cwd would read the valid line file",
    ),
    Case(
        "t9-09-unknown-flag",
        9,
        _VALID_BODY,
        "error",
        argv_shape="unknown",
        note="a port that ignores unknown flags would reach a decision",
    ),
    Case(
        "t9-10-lines-path-missing",
        10,
        _VALID_BODY,
        "error",
        lines_variant="missing",
        error_contains="not found",
    ),
    Case(
        "t9-11-lines-path-directory",
        11,
        _VALID_BODY,
        "error",
        lines_variant="directory",
        error_contains="not a file",
    ),
    Case(
        "t9-12-lines-path-unreadable",
        12,
        _VALID_BODY,
        "error",
        lines_variant="unreadable",
        error_contains="unreadable",
    ),
    Case(
        "t9-13-event-pretooluse",
        13,
        _event_body("PreToolUse"),
        "allow",
    ),
    Case(
        "t9-14-event-pretooluse-alias",
        14,
        _event_body("preToolUse"),
        "allow",
    ),
    Case(
        "t9-15-event-beforetool-alias",
        15,
        _event_body("BeforeTool"),
        "allow",
    ),
    Case(
        "t9-16-event-sessionstart",
        16,
        _event_body("SessionStart"),
        "error",
        error_contains="unsupported hook event",
    ),
    Case(
        "t9-17-event-unknown",
        17,
        _event_body("BogusEvent"),
        "error",
        error_contains="unsupported hook event",
    ),
)

#: Clause 20 is asserted by its own test because it inspects the workspace.
NO_SIDE_EFFECT_CASE = Case(
    "t9-20-refused-sessionstart",
    20,
    _event_body("SessionStart"),
    "error",
    error_contains="unsupported hook event",
)


def _selected_ports():
    raw = os.environ.get("AEGIS_TEST_PORTS", "").strip()
    if not raw:
        return ("ps1", "sh")
    chosen = tuple(part.strip() for part in raw.split(",") if part.strip())
    unknown = [part for part in chosen if part not in PORT_PATHS]
    if unknown:
        raise RuntimeError(
            "AEGIS_TEST_PORTS names unknown port(s): " + ", ".join(unknown)
        )
    return chosen


SELECTED_PORTS = _selected_ports()

#: (case_id, port, status, detail, returncode) for every attempted outcome.
LEDGER = []


def _interpreter_available(port):
    interpreter = INTERPRETERS[port]
    if os.path.sep in interpreter or "/" in interpreter:
        return Path(interpreter).is_file()
    return shutil.which(interpreter) is not None


class _AclUnavailable(Exception):
    """The Windows deny-read ACE could not be established."""


_WINDOWS_ACL_CHECKED = False
_WINDOWS_ACL_REASON = None


def _windows_acl_deny_reason():
    """Return why a deny-read ACE is unavailable, or None when it works.

    The check is cached: the probe writes a temporary file, denies the current
    user read access with icacls, proves that a read now fails, then removes
    the ACE.  A host that cannot do that without elevation is UNRUN for
    clause 12.
    """
    global _WINDOWS_ACL_CHECKED, _WINDOWS_ACL_REASON
    if os.name != "nt" or _WINDOWS_ACL_CHECKED:
        return _WINDOWS_ACL_REASON
    _WINDOWS_ACL_CHECKED = True
    user = os.environ.get("USERNAME", "")
    icacls = shutil.which("icacls")
    if not user or icacls is None:
        _WINDOWS_ACL_REASON = (
            "icacls and USERNAME are needed to set a deny-read ACE without "
            "elevation"
        )
        return _WINDOWS_ACL_REASON
    try:
        with tempfile.TemporaryDirectory(prefix="aegis-t9-acl-") as root:
            probe = Path(root) / "probe.txt"
            probe.write_bytes(b"probe")
            denied = subprocess.run(
                [icacls, str(probe), "/deny", user + ":(R)"],
                capture_output=True,
                timeout=120,
            )
            if denied.returncode != 0:
                _WINDOWS_ACL_REASON = (
                    "icacls /deny failed without elevation (exit "
                    + str(denied.returncode) + ")"
                )
                return _WINDOWS_ACL_REASON
            try:
                try:
                    probe.read_bytes()
                except OSError:
                    blocked = True
                else:
                    blocked = False
            finally:
                subprocess.run(
                    [icacls, str(probe), "/remove:d", user],
                    capture_output=True,
                    timeout=120,
                )
    except (OSError, subprocess.SubprocessError) as exc:
        _WINDOWS_ACL_REASON = (
            "the Windows deny-read ACE probe failed: " + str(exc)
        )
        return _WINDOWS_ACL_REASON
    if not blocked:
        _WINDOWS_ACL_REASON = (
            "the Windows deny-read ACE did not block a read of the probe file"
        )
    return _WINDOWS_ACL_REASON


_CHMOD_READ_DENY_CHECKED = False
_CHMOD_READ_DENY_REASON = None


def _chmod_read_deny_reason():
    """Return why chmod 000 did not deny a read, or None when it works.

    Some filesystems (for example 9p DrvFs without the metadata mount option)
    accept chmod 000 but leave the file readable.  The unreadable-line case
    then has no unreadable file to exercise, so probe the effect once and
    report UNRUN instead of failing a precondition the host cannot create.
    """
    global _CHMOD_READ_DENY_CHECKED, _CHMOD_READ_DENY_REASON
    if os.name == "nt" or _CHMOD_READ_DENY_CHECKED:
        return _CHMOD_READ_DENY_REASON
    _CHMOD_READ_DENY_CHECKED = True
    try:
        with tempfile.TemporaryDirectory(prefix="aegis-t9-chmod-") as root:
            probe = Path(root) / "probe.txt"
            probe.write_bytes(b"probe")
            try:
                os.chmod(probe, 0o000)
            except OSError as exc:
                _CHMOD_READ_DENY_REASON = (
                    "chmod 000 failed on the test filesystem: " + str(exc)
                )
                return _CHMOD_READ_DENY_REASON
            try:
                probe.read_bytes()
            except OSError:
                blocked = True
            else:
                blocked = False
    except OSError as exc:
        _CHMOD_READ_DENY_REASON = (
            "the chmod-000 read-deny probe failed: " + str(exc)
        )
        return _CHMOD_READ_DENY_REASON
    if not blocked:
        _CHMOD_READ_DENY_REASON = (
            "this filesystem does not deny read for chmod 000 (for example "
            "9p DrvFs); the unreadable line-policy case is not exercised"
        )
    return _CHMOD_READ_DENY_REASON


def _set_windows_deny_read(path):
    """Deny the current user read access to *path*, or raise _AclUnavailable."""
    user = os.environ.get("USERNAME", "")
    icacls = shutil.which("icacls")
    if not user or icacls is None:
        raise _AclUnavailable(
            "icacls and USERNAME are needed to set a deny-read ACE"
        )
    completed = subprocess.run(
        [icacls, str(path), "/deny", user + ":(R)"],
        capture_output=True,
        timeout=120,
    )
    if completed.returncode != 0:
        raise _AclUnavailable(
            "icacls /deny failed without elevation (exit "
            + str(completed.returncode) + ")"
        )


def _clear_windows_deny_read(path):
    """Remove the current user's deny ACE from *path*, if it can be done."""
    user = os.environ.get("USERNAME", "")
    icacls = shutil.which("icacls")
    if not user or icacls is None:
        return
    subprocess.run(
        [icacls, str(path), "/remove:d", user],
        capture_output=True,
        timeout=120,
    )


def _port_path(port, path):
    """Return *path* in the form the port's interpreter can open."""
    if port == "sh" and os.name == "nt":
        return path.as_posix()
    return str(path)


def _unrun_reason(case, port):
    """Return the UNRUN reason for (case, port), or None when it can run."""
    if port not in SELECTED_PORTS:
        return "port not selected by AEGIS_TEST_PORTS"
    if os.name == "nt" and port == "sh":
        return "decision 3: the sh port is not a supported Windows lane"
    script = PORT_PATHS[port]
    if not script.is_file():
        return f"{script.name} is absent from this worktree"
    if not _interpreter_available(port):
        return (
            f"the {INTERPRETERS[port]!r} interpreter is not on this platform"
        )
    if case.lines_variant == "unreadable":
        if os.name == "nt":
            acl_reason = _windows_acl_deny_reason()
            if acl_reason is not None:
                return acl_reason
        elif hasattr(os, "geteuid") and os.geteuid() == 0:
            return "root can read a chmod-000 file, so the case is not exercised"
        else:
            chmod_reason = _chmod_read_deny_reason()
            if chmod_reason is not None:
                return chmod_reason
    return None


def _record(case_id, port, status, detail="", returncode=None):
    LEDGER.append((case_id, port, status, detail, returncode))
    suffix = f" ({detail})" if detail else ""
    print(f"t9-run {case_id} {port}: {status}{suffix}")


def _short(exc):
    return str(exc).splitlines()[0][:400]


def _runnable_ports(test_case, case):
    runnable = []
    unrun = []
    for port in SELECTED_PORTS:
        reason = _unrun_reason(case, port)
        if reason is None:
            runnable.append(port)
        else:
            _record(case.case_id, port, "UNRUN", reason)
            unrun.append(f"{port}: {reason}")
    if not runnable:
        test_case.skipTest("UNRUN: " + "; ".join(unrun))
    return runnable


class _Workspace:
    """A throw-away repository, line file and isolated temp directory."""

    def __init__(self, test_case, case):
        self.test_case = test_case
        self.root = Path(tempfile.mkdtemp(prefix="aegis-t9-"))
        test_case.addCleanup(self._cleanup)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        # The installed default location, so a port that defaults a missing
        # --lines would find a valid policy and return a decision.
        (self.repo / ".aegis").mkdir()
        (self.repo / ".aegis" / "policy.lines").write_bytes(POLICY_BYTES)
        self.tmp = self.root / "tmp"
        self.tmp.mkdir()
        self.lines = self.root / "policy.lines"
        self._prepare_lines(case.lines_variant)

    def _prepare_lines(self, variant):
        if variant == "valid":
            self.lines.write_bytes(POLICY_BYTES)
        elif variant == "missing":
            pass
        elif variant == "directory":
            self.lines.mkdir()
        elif variant == "unreadable":
            self.lines.write_bytes(POLICY_BYTES)
            if os.name == "nt":
                _set_windows_deny_read(self.lines)
                self.test_case.addCleanup(
                    _clear_windows_deny_read, self.lines
                )
            else:
                os.chmod(self.lines, 0o000)
        else:  # pragma: no cover - the table is validated by the last test
            raise AssertionError(f"unknown line-file variant: {variant!r}")

    def _cleanup(self):
        for path in sorted(self.root.rglob("*"), reverse=True):
            try:
                os.chmod(path, 0o700 if path.is_dir() else 0o600)
            except OSError:
                pass
        shutil.rmtree(self.root, ignore_errors=True)

    def environment(self):
        env = dict(os.environ)
        env["TMPDIR"] = str(self.tmp)
        env["TMP"] = str(self.tmp)
        env["TEMP"] = str(self.tmp)
        return env


class PortRun:
    def __init__(self, port, case_id, returncode, stdout, stderr):
        self.port = port
        self.case_id = case_id
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        self.decision_object = _single_json_line(stdout)
        self.error_object = _single_json_line(stderr)

    def describe(self):
        def show(data):
            return "<empty>" if not data else repr(data.decode("utf-8", "replace"))

        return (
            f"case={self.case_id} port={self.port} exit={self.returncode} "
            f"stdout={show(self.stdout)} stderr={show(self.stderr)}"
        )


def _single_json_line(data):
    """Return the object when data is exactly one JSON object plus one LF."""
    if not data or not data.endswith(b"\n") or data.count(b"\n") != 1:
        return None
    try:
        value = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    return value if isinstance(value, dict) else None


def _argv(port, workspace, case):
    if port == "ps1":
        argv = [
            PWSH,
            "-NoProfile",
            "-NonInteractive",
            "-File",
            str(PORT_PATHS[port]),
        ]
    else:
        argv = ["sh", str(PORT_PATHS[port])]
    if case.argv_shape != "omit-lines":
        argv += ["--lines", _port_path(port, workspace.lines)]
    if case.argv_shape != "omit-repo":
        argv += ["--repo", _port_path(port, workspace.repo)]
    if case.argv_shape == "unknown":
        argv += ["--frobnicate"]
    return argv


def _run_port(port, workspace, case):
    argv = _argv(port, workspace, case)
    try:
        completed = subprocess.run(
            argv,
            input=case.body,
            cwd=str(workspace.repo),
            capture_output=True,
            env=workspace.environment(),
            timeout=PORT_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        raise AssertionError(
            f"{case.case_id}/{port}: timed out after {PORT_TIMEOUT_SECONDS}s"
        ) from None
    return PortRun(
        port, case.case_id, completed.returncode, completed.stdout,
        completed.stderr,
    )


def _assert_decision(test_case, case, port, result):
    context = f"{case.case_id}/{port}: {result.describe()}"
    test_case.assertEqual(
        result.returncode, 0, f"{context}: an allow must exit 0"
    )
    test_case.assertEqual(
        result.stderr, b"", f"{context}: an allow must not write stderr"
    )
    test_case.assertEqual(
        result.stdout.count(b"\n"), 1,
        f"{context}: stdout must be exactly one LF-terminated line",
    )
    if result.decision_object is None:
        test_case.fail(
            f"{context}: stdout is not exactly one JSON object plus one LF"
        )
    decision = result.decision_object
    test_case.assertEqual(
        set(decision), {"decision", "reason", "policy_sha256"},
        f"{context}: the decision object has undocumented fields",
    )
    test_case.assertEqual(
        decision.get("decision"), "allow", f"{context}: expected allow"
    )
    reason = decision.get("reason")
    test_case.assertIsInstance(reason, str, f"{context}: reason must be a string")
    test_case.assertTrue(reason, f"{context}: reason must not be empty")
    test_case.assertEqual(
        decision.get("policy_sha256"),
        hashlib.sha256(POLICY_BYTES).hexdigest(),
        f"{context}: policy_sha256 is not the exact line-file digest",
    )


def _assert_error(test_case, case, port, result):
    context = f"{case.case_id}/{port}: {result.describe()}"
    test_case.assertEqual(
        result.returncode, 2, f"{context}: an error must exit 2"
    )
    test_case.assertEqual(
        result.stdout, b"", f"{context}: an error must not write a decision"
    )
    test_case.assertEqual(
        result.stderr.count(b"\n"), 1,
        f"{context}: stderr must be exactly one LF-terminated line",
    )
    if result.error_object is None:
        test_case.fail(
            f"{context}: stderr is not exactly one JSON object plus one LF"
        )
    error = result.error_object
    test_case.assertEqual(
        set(error), {"error"},
        f"{context}: the error object has undocumented fields",
    )
    message = error.get("error")
    test_case.assertIsInstance(
        message, str, f"{context}: the error must be a string"
    )
    test_case.assertTrue(message, f"{context}: the error must name the failure")
    if case.error_contains:
        test_case.assertIn(
            case.error_contains, message,
            f"{context}: the error does not name the documented failure",
        )


def _execute(test_case, case, port, extra=None):
    try:
        workspace = _Workspace(test_case, case)
    except _AclUnavailable as exc:
        _record(case.case_id, port, "UNRUN", str(exc))
        test_case.skipTest("UNRUN: " + str(exc))
    result = None
    try:
        result = _run_port(port, workspace, case)
        if case.expectation == "allow":
            _assert_decision(test_case, case, port, result)
        else:
            _assert_error(test_case, case, port, result)
        if extra is not None:
            extra(result)
    except AssertionError as exc:
        _record(
            case.case_id, port, "FAIL", _short(exc),
            returncode=None if result is None else result.returncode,
        )
        raise
    _record(case.case_id, port, "PASS", "", returncode=result.returncode)
    return result


def _case_by_id(case_id):
    for case in CASES:
        if case.case_id == case_id:
            return case
    raise KeyError(case_id)


def _run_clause(test_case, clause):
    cases = [case for case in CASES if case.clause == clause]
    test_case.assertTrue(cases, f"the T9 table has no row for clause {clause}")
    for case in cases:
        for port in _runnable_ports(test_case, case):
            with test_case.subTest(port=port, case=case.case_id):
                _execute(test_case, case, port)


def _snapshot(root):
    """Hash every entry under *root* so a refused call cannot change it."""
    entries = []
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root).as_posix()
        if path.is_dir():
            entries.append((relative, "dir", 0, ""))
        else:
            data = path.read_bytes()
            entries.append(
                (relative, "file", len(data), hashlib.sha256(data).hexdigest())
            )
    return tuple(entries)


class TestPortInterfaceT9(unittest.TestCase):
    """One test method per T9 clause, driven by the CASES table."""

    def test_01_well_formed_payload_reaches_a_decision(self):
        _run_clause(self, 1)

    def test_02_empty_stdin_is_a_typed_error(self):
        _run_clause(self, 2)

    def test_03_invalid_utf8_is_a_typed_error(self):
        _run_clause(self, 3)

    def test_04_payload_over_8_mib_is_refused(self):
        _run_clause(self, 4)

    def test_05_non_object_root_is_refused(self):
        _run_clause(self, 5)

    def test_06_truncated_json_is_refused(self):
        _run_clause(self, 6)

    def test_07_missing_lines_flag_is_refused(self):
        _run_clause(self, 7)

    def test_08_missing_repo_flag_is_refused(self):
        _run_clause(self, 8)

    def test_09_unknown_flag_is_refused(self):
        _run_clause(self, 9)

    def test_10_missing_lines_path_is_named(self):
        _run_clause(self, 10)

    def test_11_lines_path_directory_is_named(self):
        _run_clause(self, 11)

    def test_12_lines_path_unreadable_is_named(self):
        _run_clause(self, 12)

    def test_13_pretooluse_event_is_accepted(self):
        _run_clause(self, 13)

    def test_14_pretooluse_alias_is_accepted(self):
        _run_clause(self, 14)

    def test_15_beforetool_alias_is_accepted(self):
        _run_clause(self, 15)

    def test_16_sessionstart_event_is_refused(self):
        _run_clause(self, 16)

    def test_17_unknown_event_is_refused(self):
        _run_clause(self, 17)

    def test_18_streams_are_one_json_object_and_one_lf(self):
        allow_case = _case_by_id("t9-01-well-formed-pretooluse")
        error_case = _case_by_id("t9-02-empty-stdin")
        for case in (allow_case, error_case):
            for port in _runnable_ports(self, case):
                with self.subTest(port=port, case=case.case_id):
                    stream = (
                        "stdout" if case.expectation == "allow" else "stderr"
                    )

                    def extra(result, stream=stream):
                        data = getattr(result, stream)
                        self.assertEqual(
                            data.count(b"\n"), 1,
                            f"{case.case_id}/{port}: {stream} has more than "
                            "one LF",
                        )
                        self.assertNotIn(
                            b"\r", data,
                            f"{case.case_id}/{port}: {stream} contains CR",
                        )

                    _execute(self, case, port, extra)

    def test_19_exit_codes_are_only_zero_or_two(self):
        cases = (
            _case_by_id("t9-01-well-formed-pretooluse"),
            _case_by_id("t9-02-empty-stdin"),
        )
        for case in cases:
            for port in _runnable_ports(self, case):
                with self.subTest(port=port, case=case.case_id):
                    result = _execute(self, case, port)
                    self.assertIn(
                        result.returncode, (0, 2),
                        f"{case.case_id}/{port}: exit is not 0 or 2",
                    )
                    self.assertNotIn(
                        result.returncode, (1, 3, 10),
                        f"{case.case_id}/{port}: a non-contract exit was "
                        "emitted",
                    )
        for case_id, port, status, detail, code in LEDGER:
            if code is None:
                continue
            self.assertIn(
                code, (0, 2),
                f"{case_id}/{port}: recorded exit {code} is not 0 or 2",
            )
            self.assertNotIn(
                code, (1, 3, 10),
                f"{case_id}/{port}: recorded non-contract exit {code}",
            )

    def test_20_no_dynamic_side_effects_on_a_refused_call(self):
        case = NO_SIDE_EFFECT_CASE
        for port in _runnable_ports(self, case):
            with self.subTest(port=port, case=case.case_id):
                workspace = _Workspace(self, case)
                before = _snapshot(workspace.root)
                result = None
                try:
                    result = _run_port(port, workspace, case)
                    _assert_error(self, case, port, result)
                    after = _snapshot(workspace.root)
                    self.assertEqual(
                        after, before,
                        f"{case.case_id}/{port}: a refused call changed the "
                        "workspace (file written, removed or modified)",
                    )
                    self.assertEqual(
                        [entry.name for entry in workspace.tmp.iterdir()], [],
                        f"{case.case_id}/{port}: the temp spool was not "
                        "removed",
                    )
                    self.assertEqual(
                        workspace.lines.read_bytes(), POLICY_BYTES,
                        f"{case.case_id}/{port}: the line file changed",
                    )
                except AssertionError as exc:
                    _record(
                        case.case_id, port, "FAIL", _short(exc),
                        returncode=None if result is None else result.returncode,
                    )
                    raise
                _record(
                    case.case_id, port, "PASS", "",
                    returncode=result.returncode,
                )

    def test_21_case_table_covers_every_clause_and_the_attack(self):
        ids = [case.case_id for case in CASES]
        self.assertEqual(len(ids), len(set(ids)), "case ids must be unique")
        self.assertEqual(
            {case.clause for case in CASES}, set(range(1, 18)),
            "the table must cover T9 clauses 1-17",
        )
        for case in CASES:
            self.assertIn(case.expectation, ("allow", "error"))
            self.assertIn(
                case.argv_shape, ("full", "omit-lines", "omit-repo", "unknown")
            )
            self.assertIn(
                case.lines_variant,
                ("valid", "missing", "directory", "unreadable"),
            )
            if case.expectation == "allow":
                self.assertEqual(
                    case.lines_variant, "valid",
                    "an allow case needs a valid line file",
                )
                self.assertEqual(case.argv_shape, "full")
                self.assertFalse(case.error_contains)
        self.assertEqual(_case_by_id("t9-02-empty-stdin").body, b"")
        self.assertGreater(
            len(_case_by_id("t9-04-over-8-mib-valid-json").body),
            MAX_STDIN_BYTES,
        )
        self.assertTrue(
            _case_by_id("t9-05a-non-object-empty-array").body.startswith(b"[")
        )
        wrapped = _case_by_id("t9-05b-non-object-single-element-array").body
        self.assertTrue(wrapped.startswith(b"["))
        self.assertIn(_VALID_BODY.rstrip(b"\n"), wrapped)
        self.assertIn(
            b"\xff", _case_by_id("t9-03b-invalid-utf8-in-string").body
        )
        four_byte = _case_by_id("t9-03c-valid-4-byte-utf8")
        self.assertEqual(four_byte.expectation, "allow")
        self.assertIn("\U0001F600".encode("utf-8"), four_byte.body)
        for clause in (10, 11, 12, 16, 17):
            for case in (row for row in CASES if row.clause == clause):
                self.assertTrue(
                    case.error_contains,
                    f"clause {clause} requires a named-error fragment",
                )


def tearDownModule():
    counts = {}
    for case_id, port, status, detail, code in LEDGER:
        counts[(port, status)] = counts.get((port, status), 0) + 1
    parts = [
        f"{port}/{status}={count}"
        for (port, status), count in sorted(counts.items())
    ]
    print("t9 summary: " + (" ".join(parts) if parts else "no runs"))


if __name__ == "__main__":
    unittest.main()
