#!/usr/bin/env python3
"""R4 Stage A defensive controls — offline fixtures, default-skipped.

WHY THIS EXISTS
    The R4 Stage A capability rows for hardlink, leaf-rename and interrupted
    write are NOT_RUN with no reviewed fixture. This module captures the three
    expected negatives as synthetic temporary-directory fixtures so a later,
    separately granted POSIX host run can execute them. It changes no writer.
    A current-code success where the fixture expects a refusal is a FINDING
    (the assertion is not weakened); a defect found here is remediated in a
    separate tools PR.

DEFAULT IS SKIPPED (UNRUN), NEVER PASS
    All three tests skip unless AEGIS_R4_STAGE_A_CONTROLS=1 AND the host is
    POSIX. A default CI run records the three tests as SKIPPED. The pinned VM
    run sets the gate; this repository PR does not authorize or perform it.
    No fixture JSON is committed: every fixture is a temporary directory
    created in-test.

Scope: tools-test-only. No production writer, workflow, gate or pin change.
"""
from __future__ import annotations

import hashlib
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from tools.behavioral_eval_runner.errors import EvidenceError
from tools.behavioral_eval_runner.evidence import _atomic_write_dirfd
from tools.behavioral_eval_runner import materialize
from tools.behavioral_eval_runner.materialize import (
    MaterializationError,
    ReparsePointError,
    _write_under_destination,
)
from tools.behavioral_eval_runner.process_control import spawn_supervised

REPO_ROOT = Path(__file__).resolve().parents[3]
ENV_GATE = "AEGIS_R4_STAGE_A_CONTROLS"
GATE_OPEN = os.environ.get(ENV_GATE) == "1" and os.name == "posix"
GATE_REASON = (
    "R4 Stage A controls are UNRUN off the pinned POSIX host; set "
    + ENV_GATE
    + "=1 on that host to execute them"
)

CHILD_WRITE = (
    "import sys\n"
    "from tools.behavioral_eval_runner.evidence import _atomic_write_dirfd\n"
    "_atomic_write_dirfd(sys.argv[1], 'leaf', b'x' * (64 * 1024 * 1024))\n"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@unittest.skipUnless(GATE_OPEN, GATE_REASON)
class R4StageAControls(unittest.TestCase):
    """The three R4 defensive controls, asserted as expected negatives."""

    def test_hardlink_outside_inode_refused_no_outside_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "evroot"
            outside = Path(tmp) / "outside"
            root.mkdir()
            outside.mkdir()
            inode = outside / "inode"
            pattern = bytes(range(256)) * 16  # 4 KiB
            inode.write_bytes(pattern)
            with open(inode, "rb") as handle:
                os.fsync(handle.fileno())
            before = os.stat(inode)
            digest_before = _sha256(inode)
            os.link(inode, root / "leaf")
            self.assertEqual(before.st_ino, os.stat(root / "leaf").st_ino)
            self.assertEqual(2, os.stat(root / "leaf").st_nlink)
            with self.assertRaises(EvidenceError):
                _atomic_write_dirfd(str(root), "leaf", b"ATTACK")
            after = os.stat(inode)
            self.assertEqual(before.st_ino, after.st_ino)
            self.assertEqual(2, os.stat(root / "leaf").st_nlink,
                             "the outside inode's link count changed")
            self.assertEqual(pattern, inode.read_bytes(),
                             "the outside inode's bytes changed")
            self.assertEqual(digest_before, _sha256(inode))
            self.assertEqual(before.st_ino, os.stat(root / "leaf").st_ino,
                             "the leaf is no longer the outside hardlink")
            self.assertFalse((root / ".tmp-evidence-leaf").exists(),
                             "a temp file survived a refused write")

    def test_leaf_rename_between_check_and_open_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "dest"
            outside = Path(tmp) / "outside"
            dest.mkdir()
            outside.mkdir()
            (dest / "leaf").write_bytes(b"safe")
            (outside / "inode").write_bytes(b"outside")
            trace: list[str] = []
            real_open = os.open

            def swap_hook(path, flags, *args, **kwargs):
                if (
                    os.fspath(path) == "leaf"
                    and flags & os.O_WRONLY
                    and flags & os.O_CREAT
                    and flags & os.O_EXCL
                    and not trace
                ):
                    trace.append("leaf-open")
                    os.rename(dest / "leaf", dest / "leaf.moved")
                    os.symlink(outside / "inode", dest / "leaf")
                return real_open(path, flags, *args, **kwargs)

            # materialize.os IS the os module; this is the leaf-open seam the
            # writer itself calls, and the hook is inert for every other path.
            with mock.patch.object(materialize.os, "open", swap_hook):
                with self.assertRaises((ReparsePointError, MaterializationError)):
                    _write_under_destination(str(dest), "leaf", b"ATTACK")
            self.assertTrue(trace, "the leaf-open hook never fired")
            self.assertTrue((dest / "leaf").is_symlink(),
                            "the fixture did not record the swapped leaf")
            self.assertTrue((dest / "leaf.moved").exists(),
                            "the moved original leaf is missing")
            self.assertEqual(b"outside", (outside / "inode").read_bytes(),
                             "the outside inode was written")
            self.assertEqual([], [p.name for p in outside.iterdir()
                                  if p.name != "inode"],
                             "an outside file appeared")
            self.assertEqual([], [p.name for p in dest.iterdir()
                                  if ".tmp" in p.name],
                             "a temp file survived the refused write")

    def test_interrupted_write_leaves_no_partial_or_orphan(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "evroot"
            root.mkdir()
            env = dict(os.environ)
            env["PYTHONPATH"] = str(REPO_ROOT) + (
                os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""
            )
            supervised = spawn_supervised(
                [sys.executable, "-c", CHILD_WRITE, str(root)],
                cwd=str(REPO_ROOT), env=env, start_new_session=True,
            )
            temp = root / ".tmp-evidence-leaf"
            size_before = 0
            deadline = time.monotonic() + 60
            try:
                while time.monotonic() < deadline:
                    if temp.exists() and temp.stat().st_size > size_before:
                        size_before = temp.stat().st_size
                        if size_before > 0:
                            break
                    if supervised.process.poll() is not None:
                        break
                    time.sleep(0.01)
                self.assertIsNone(supervised.process.poll(),
                                  "the child exited before it was killed")
                self.assertGreater(size_before, 0,
                                   "the child never started writing the temp")
            finally:
                if supervised.session_pgid is not None:
                    try:
                        os.killpg(supervised.session_pgid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                else:  # pragma: no cover - POSIX gate guarantees a pgid
                    supervised.process.kill()
                supervised.process.wait(timeout=30)
            self.assertEqual(-signal.SIGKILL, supervised.process.returncode,
                             "the child was expected to die by SIGKILL (raw Popen "
                             "returncode -SIGKILL), not to exit normally")
            self.assertFalse((root / "leaf").exists(),
                             "a final leaf was created by the interrupted write")
            self.assertFalse(temp.exists(),
                             "an orphan temp survived the interrupted write")
            self.assertEqual([], sorted(p.name for p in root.iterdir()),
                             "the evidence root is not empty")


if __name__ == "__main__":
    unittest.main(verbosity=2)
