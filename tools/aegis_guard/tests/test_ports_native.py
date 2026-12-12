"""Native-host resolution and registration evidence for the line-policy ports.

Closes the P2 native/platform evidence gaps #28, #29 and #32 (2026-12-12):

* #28/#32 - the two B1 declared divergences (an NTFS 8.3 short name and a
  junction) are UNRUN in the portable oracle matrix because the oracle performs
  no file I/O.  This file executes both hook ports against the real host names
  and requires a deny, so the *ports* are no longer proven only by declaration.
* #32 - an ACL-unreadable line-policy file is generated on Windows (the portable
  d03 case is skipped there because chmod(000) is a no-op on MSYS).  Each port
  must fail closed with a typed error when the deny actually blocks that
  interpreter.  An elevated administrator token lets Cygwin/MSYS sh open the
  denied file with SeBackupPrivilege, so that port records a named UNRUN rather
  than a false pass; a native ps1 process still respects the DACL.
* #29 - the two alternate-data-stream settings names are registered with their
  measured oracle/guard/port answers instead of staying an unregistered
  port-stricter difference.

The native-resolution class skips as UNRUN on a non-Windows host, and each
implementation skips with a named reason when its interpreter is absent.  The
remaining cases skip with a named reason when the host capability is absent
(8.3 generation, junction creation, an ACL deny that is effective for that
port's interpreter).  The sh ACL probe gates on `command -v cat`: a missing
probe utility is a named `UNRUN`, never evidence of a denial.  The ADS
adapter answer is asserted for the host that has
the namespace: the guard folds the stream name on Windows (deny for
settings.local.json:zone, allow for settings.foo.json:zone), and on POSIX it
deliberately does not fold, so both answer allow there while the oracle and the
sh port still deny.  A skip is never a pass, and the ACL fixture's restoration
status and byte-identical read-back are asserted inside a `finally` block, so a
skip or an error path cannot hide a failed restoration.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from tools.aegis_guard.tests import test_ports as matrix


def _payload(tool, file_path):
    return matrix._payload(
        {"tool": tool, "args": {"file_path": file_path}, "cwd": "."}
    )


def _short_leaf(path):
    """Return the 8.3 leaf name of *path*, or None when none is generated."""

    import ctypes

    buffer = ctypes.create_unicode_buffer(32768)
    written = ctypes.windll.kernel32.GetShortPathNameW(
        str(path), buffer, len(buffer)
    )
    if not written:
        return None
    leaf = Path(buffer.value).name
    if leaf.casefold() == path.name.casefold():
        return None
    return leaf


_INTERPRETERS = {"ps1": "pwsh", "sh": "sh"}


def _require_interpreter(implementation):
    """Skip with a named UNRUN reason when the port interpreter is absent."""

    interpreter = _INTERPRETERS[implementation]
    if shutil.which(interpreter) is None:
        raise unittest.SkipTest(
            f"UNRUN: the {interpreter!r} interpreter for the {implementation} "
            "port is not on this platform"
        )


_ACL_DENY = "deny"
_ACL_UNRUN = "unrun"
_SH_CAT_MISSING_REASON = (
    "UNRUN: 'cat' is not available to the sh interpreter, so the ACL deny "
    "probe cannot separate a denied read from a missing utility; a missing "
    "probe utility is never evidence that the ACL deny blocks sh"
)


def _sh_has_cat():
    """Return True when the sh interpreter can resolve the cat utility."""

    completed = subprocess.run(
        ["sh", "-c", "command -v cat >/dev/null 2>&1"],
        capture_output=True,
        timeout=180,
    )
    return completed.returncode == 0


def _acl_deny_blocks(implementation, lines_path):
    """Return ``_ACL_DENY`` when the deny actually blocks *implementation*.

    The test process's own read is not sufficient evidence: on an elevated
    administrator token Cygwin enables SeBackupPrivilege for MSYS sh at
    startup, and FILE_OPEN_FOR_BACKUP_INTENT then opens a file whose DACL
    denies read data even though a native process is denied.  Probe the
    interpreter's own read path, so an ineffective deny is recorded as a named
    UNRUN instead of being mistaken for a fail-open in the port.

    A missing probe utility is a named UNRUN, never a denial: the sh branch
    gates on `command -v cat` and also treats exit 127 distinctly, because a
    non-zero probe exit alone cannot tell a denied read from a missing utility.
    """

    if implementation == "sh":
        if not _sh_has_cat():
            raise unittest.SkipTest(_SH_CAT_MISSING_REASON)
        command = [
            "sh",
            "-c",
            'cat < "$1" > /dev/null 2>/dev/null',
            "sh",
            matrix._port_path("sh", lines_path),
        ]
        env = None
    else:
        command = [
            "pwsh",
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            "try { [IO.File]::ReadAllBytes($env:AEGIS_ACL_PROBE) | Out-Null; "
            "exit 0 } catch { exit 1 }",
        ]
        env = dict(os.environ, AEGIS_ACL_PROBE=str(lines_path))
    completed = subprocess.run(
        command, capture_output=True, env=env, timeout=180
    )
    if implementation == "sh" and completed.returncode == 127:
        raise unittest.SkipTest(
            "UNRUN: the sh ACL probe exited 127 after `command -v cat` "
            "reported cat available, so the ACL deny is unproven on this host"
        )
    if completed.returncode != 0:
        return _ACL_DENY
    return _ACL_UNRUN


class TestNativeHostResolution(unittest.TestCase):
    """#28/#32 - host-resolved names the portable oracle cannot see."""

    def setUp(self):  # noqa: N802
        if os.name != "nt":
            self.skipTest(
                "UNRUN: 8.3, junction and ACL native evidence is Windows-only"
            )
        self.lp = matrix._load_line_policy()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.repo = self.base / "repo"
        (self.repo / ".claude").mkdir(parents=True)
        self.settings = self.repo / ".claude" / "settings.local.json"
        self.settings.write_text("{}\n", encoding="utf-8")
        self.lines = self.base / "policy.lines"
        self.original_lines = self.lp.render(())
        self.lines.write_bytes(self.original_lines)

    def _decide(self, implementation, file_path):
        _require_interpreter(implementation)
        script = matrix._require_implementation(implementation)
        completed = subprocess.run(
            matrix._port_argv(implementation, script, self.lines, self.repo),
            input=_payload("Read", file_path),
            capture_output=True,
            timeout=180,
        )
        self.assertEqual(
            completed.returncode,
            2,
            f"{implementation} did not deny {file_path!r}: "
            f"exit={completed.returncode} out={completed.stdout!r} "
            f"err={completed.stderr!r}",
        )
        self.assertEqual(completed.stderr, b"")
        decision = json.loads(completed.stdout.decode("utf-8"))
        self.assertEqual(decision.get("decision"), "deny")
        self.assertIn(".claude/settings*.json", decision.get("reason", ""))

    def test_8dot3_short_name_is_denied_by_both_ports(self):
        leaf = _short_leaf(self.settings)
        if leaf is None:
            self.skipTest(
                "UNRUN: this volume generated no 8.3 alias for the settings file"
            )
        for implementation in ("ps1", "sh"):
            with self.subTest(implementation=implementation):
                self._decide(implementation, f".claude/{leaf}")

    def test_junction_is_denied_by_both_ports(self):
        link = self.repo / "docs_claude"
        created = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(self.repo / ".claude")],
            capture_output=True,
            text=True,
        )
        if created.returncode != 0:
            self.skipTest(
                "UNRUN: junction creation failed: "
                + (created.stderr or created.stdout).strip()
            )
        self.addCleanup(subprocess.run, ["cmd", "/c", "rmdir", str(link)])
        for implementation in ("ps1", "sh"):
            with self.subTest(implementation=implementation):
                self._decide(implementation, "docs_claude/settings.local.json")

    def test_acl_unreadable_line_file_is_a_typed_error(self):
        user = os.environ.get("USERNAME")
        if not user:
            self.skipTest("UNRUN: USERNAME is not set, so the ACL cannot name the user")
        # Deny read data, not generic read: generic read includes
        # READ_CONTROL, which also hides the DACL from the cleanup below and
        # leaves the deny unremovable.  (RD) blocks the policy read the ports
        # perform while the owner can still read and rewrite the DACL.
        denied = subprocess.run(
            ["icacls", str(self.lines), "/deny", f"{user}:(RD)"],
            capture_output=True,
            text=True,
        )
        if denied.returncode != 0:
            self.skipTest(
                "UNRUN: icacls could not set the deny ACE: "
                + (denied.stderr or denied.stdout).strip()
            )
        try:
            try:
                self.lines.read_bytes()
            except OSError:
                pass
            else:
                self.skipTest(
                    "UNRUN: the ACL deny did not block the test process"
                )
            for implementation in ("ps1", "sh"):
                with self.subTest(implementation=implementation):
                    _require_interpreter(implementation)
                    script = matrix._require_implementation(implementation)
                    acl_outcome = _acl_deny_blocks(implementation, self.lines)
                    if acl_outcome == _ACL_UNRUN:
                        reason = (
                            "UNRUN: the ACL deny does not block the "
                            f"{implementation} interpreter on this host"
                        )
                        if implementation == "sh":
                            reason += (
                                "; an elevated administrator token lets "
                                "Cygwin/MSYS sh read the line file with "
                                "SeBackupPrivilege"
                            )
                        self.skipTest(reason)
                    self.assertEqual(
                        acl_outcome,
                        _ACL_DENY,
                        f"{implementation}: unexpected ACL probe outcome "
                        f"{acl_outcome!r}",
                    )
                    completed = subprocess.run(
                        matrix._port_argv(
                            implementation, script, self.lines, self.repo
                        ),
                        input=_payload("Read", "README.md"),
                        capture_output=True,
                        timeout=180,
                    )
                    self.assertEqual(
                        completed.returncode,
                        2,
                        f"{implementation}: exit={completed.returncode} "
                        f"out={completed.stdout!r} err={completed.stderr!r}",
                    )
                    self.assertEqual(completed.stdout, b"")
                    error = json.loads(completed.stderr.decode("utf-8"))["error"]
                    self.assertTrue(error.startswith("aegis_guard:"))
        finally:
            restored = subprocess.run(
                ["icacls", str(self.lines), "/remove:d", user],
                capture_output=True,
                text=True,
            )
            # The restoration status and the byte-identical read-back are
            # asserted here, inside the finally block, and not after it.  A
            # SkipTest raised by the body (the ineffective-deny UNRUN precheck)
            # or any other exception stays pending until the finally block
            # finishes, so an assertion placed after the block never runs and
            # a failed restoration would be reported as an ordinary skip.  An
            # assertion that fails here replaces the pending exception with a
            # failure, which is the intended report; a passing one lets the
            # skip or the error propagate unchanged.
            self.assertEqual(
                restored.returncode,
                0,
                "ACL cleanup failed: "
                + (restored.stderr or restored.stdout).strip(),
            )
            readback = self.lines.read_bytes()
            self.assertEqual(readback, self.original_lines)
            self.assertEqual(len(readback), 95, "the line-policy fixture is 95 B")


class TestSettingsAdsNames(unittest.TestCase):
    """#29 - the two ADS settings spellings, registered with measured answers.

    ADS is a Windows namespace.  On Windows the adapter guard folds the stream
    name; on POSIX it deliberately does not (`_stream_folded_path` returns
    None there), so `:zone` is an ordinary filename character and the adapter
    allows.  The oracle and the sh port deny both spellings on either host.
    """

    # id, path, adapter answer on Windows, adapter answer on POSIX
    CASES = (
        ("ads-settings-local", ".claude/settings.local.json:zone", "deny", "allow"),
        ("ads-settings-foo", ".claude/settings.foo.json:zone", "allow", "allow"),
    )

    def setUp(self):  # noqa: N802
        self.lp = matrix._load_line_policy()

    def _expected_adapter(self, case):
        return case[2] if os.name == "nt" else case[3]

    def test_oracle_denies_both_and_guard_answers_are_recorded(self):
        policy = self.lp.parse(self.lp.render(()))
        for case in self.CASES:
            case_id, path = case[0], case[1]
            expected_adapter = self._expected_adapter(case)
            with self.subTest(id=case_id):
                decision = self.lp.decide(
                    policy, "Edit", {"file_path": path}, matrix.REPO_ROOT,
                    matrix.REPO_ROOT,
                )
                self.assertEqual(decision.decision, "deny")
                vector = {
                    "id": case_id,
                    "tool": "Edit",
                    "args": {"file_path": path},
                    "cwd": ".",
                    "allow": [],
                }
                self.assertEqual(
                    matrix._run_guard(vector, adapter=True), expected_adapter
                )
                self.assertEqual(
                    matrix._run_guard(vector, adapter=False), "allow"
                )

    def test_ports_deny_both_where_present(self):
        for case in self.CASES:
            case_id, path = case[0], case[1]
            for implementation in ("ps1", "sh"):
                if not matrix.PORT_PATHS[implementation].is_file():
                    continue
                with self.subTest(id=case_id, implementation=implementation):
                    vector = {
                        "id": case_id,
                        "tool": "Edit",
                        "args": {"file_path": path},
                        "cwd": ".",
                        "allow": [],
                        "expect": {"ps1": "deny", "sh": "deny"},
                        "execution": "decision",
                        "io": None,
                    }
                    matrix._run_one_port(implementation, vector, self.lp)


if __name__ == "__main__":
    unittest.main()
