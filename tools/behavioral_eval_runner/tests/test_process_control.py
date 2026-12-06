"""Timeout and process-tree emergency-kill controls (area 21).

Tests spawn their own controlled synthetic child processes only; no real
user file, no unrestricted traversal, no network, no unrelated process.
"""

from __future__ import annotations

import math
import os
import subprocess
import sys
import time
import types
import unittest
from unittest import mock

from tools.behavioral_eval_runner.errors import ProcessControlError
from tools.behavioral_eval_runner.process_control import (
    SessionWatchdog,
    SupervisedProcess,
    TimeoutController,
    kill_process_tree,
    popen_isolation_kwargs,
    spawn_supervised,
)

#: A synthetic child that spawns ONE grandchild, reports its pid, then sleeps.
_CHILD_WITH_GRANDCHILD = (
    "import subprocess, sys, time\n"
    "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])\n"
    "print(p.pid, flush=True)\n"
    "time.sleep(120)\n"
)


def _pid_running_windows(pid: int) -> bool:
    completed = subprocess.run(
        ["tasklist", "/FI", f"PID eq {pid}", "/NH"],
        shell=False,
        capture_output=True,
        timeout=30,
    )
    return str(pid) in completed.stdout.decode("utf-8", "replace")


class TestTimeoutController(unittest.TestCase):
    def test_deadline_semantics(self) -> None:
        controller = TimeoutController(0.2)
        self.assertFalse(controller.expired())
        self.assertGreater(controller.remaining(), 0.0)
        time.sleep(0.25)
        self.assertTrue(controller.expired())
        self.assertEqual(controller.remaining(), 0.0)

    def test_invalid_limit_rejected(self) -> None:
        # E7: bool, NaN, ±inf, zero, negative, and non-numeric all rejected.
        for bad in (0, -1, "5", True, False, math.nan, math.inf, -math.inf):
            with self.assertRaises(ProcessControlError):
                TimeoutController(bad)  # type: ignore[arg-type]


class TestProcessTreeKill(unittest.TestCase):
    def test_invalid_pid_rejected(self) -> None:
        for bad in (0, -5, True, "123"):
            with self.assertRaises(ProcessControlError):
                kill_process_tree(bad)  # type: ignore[arg-type]

    def test_watchdog_kills_synthetic_child_tree(self) -> None:
        # E8: give the child its own process group on POSIX so the emergency
        # killpg cannot reach the runner's / test harness's own group. §7: the
        # watchdog is driven from a creation-bound SupervisedProcess.
        supervised = spawn_supervised(
            [sys.executable, "-c", _CHILD_WITH_GRANDCHILD],
            shell=False,
            stdout=subprocess.PIPE,
        )
        process = supervised.process
        try:
            assert process.stdout is not None
            grandchild_pid = int(process.stdout.readline().decode("ascii").strip())
            watchdog = SessionWatchdog(timeout_seconds=0.5)
            result = watchdog.supervise(supervised)
            self.assertEqual(result.outcome, "TIMEOUT_KILLED")
            self.assertIsNotNone(result.kill_result, "the watchdog must fire on expiry")
            assert result.kill_result is not None
            self.assertTrue(result.kill_result.succeeded, result.kill_result.detail)
            self.assertIsNotNone(process.poll(), "child must be terminated")
            if sys.platform == "win32":
                deadline = time.monotonic() + 10
                while time.monotonic() < deadline:
                    if not _pid_running_windows(grandchild_pid):
                        break
                    time.sleep(0.2)
                self.assertFalse(
                    _pid_running_windows(grandchild_pid),
                    "the emergency kill must cover the WHOLE process tree, "
                    "not just the session process",
                )
        finally:
            if process.poll() is None:  # pragma: no cover - cleanup guard
                kill_process_tree(process.pid)
            if process.stdout is not None:
                process.stdout.close()

    def test_watchdog_returns_none_when_process_finishes(self) -> None:
        supervised = spawn_supervised([sys.executable, "-c", "pass"], shell=False)
        watchdog = SessionWatchdog(timeout_seconds=30)
        result = watchdog.supervise(supervised)
        self.assertEqual(result.outcome, "LEADER_COMPLETED")
        self.assertIsNone(result.kill_result)
        self.assertEqual(supervised.process.poll(), 0)

    def test_supervise_rejects_raw_popen(self) -> None:
        # §7.A: a raw Popen relies on late group discovery and must be refused.
        process = subprocess.Popen([sys.executable, "-c", "pass"], shell=False)
        process.wait()
        watchdog = SessionWatchdog(timeout_seconds=30)
        with self.assertRaises(ProcessControlError):
            watchdog.supervise(process)  # type: ignore[arg-type]


_LINUX_PROC_READY = sys.platform == "linux" and os.path.isdir("/proc")


class TestPosixZombieGroups(unittest.TestCase):
    """D5: only an all-zombie Linux group is clean; every other case fails closed."""

    @staticmethod
    def _exited_process(pid: int = 777):
        # A fake leader that supervise() sees as completed; it is not the real
        # process whose group is being classified.
        return types.SimpleNamespace(
            pid=pid, poll=lambda: 0, wait=lambda timeout=None: 0
        )

    def _watchdog(self) -> SessionWatchdog:
        watchdog = SessionWatchdog(timeout_seconds=30)
        watchdog._verify_attempts = 3
        watchdog._verify_interval = 0.0
        return watchdog

    def _assert_fails_closed(self, watchdog, supervised) -> None:
        with self.assertRaises(ProcessControlError):
            watchdog.supervise(supervised)
        self.assertIsNotNone(watchdog.last_cleanup)
        assert watchdog.last_cleanup is not None
        self.assertEqual(watchdog.last_cleanup.verification, "FAILED_NONEMPTY")
        self.assertFalse(watchdog.last_cleanup.is_confirmed_clean)

    @unittest.skipUnless(_LINUX_PROC_READY, "requires Linux with /proc")
    def test_linux_zombie_only_group_reports_distinct_result(self) -> None:
        # A real child exits unreaped in its own new process group, so the group
        # holds only a zombie. The fake leader keeps supervise() from reaping it.
        zombie = subprocess.Popen(  # noqa: S603 - test-owned synthetic child
            [sys.executable, "-c", "pass"], start_new_session=True
        )
        try:
            # WNOWAIT leaves the exited child waitable (a zombie) for the test.
            os.waitid(os.P_PID, zombie.pid, os.WEXITED | os.WNOWAIT)
            watchdog = self._watchdog()
            supervised = SupervisedProcess(
                process=self._exited_process(zombie.pid),
                session_pgid=zombie.pid,
                isolated=True,
            )
            result = watchdog.supervise(supervised)
            cleanup = result.cleanup
            self.assertEqual(cleanup.verification, "VERIFIED_EMPTY_ZOMBIES")
            self.assertTrue(cleanup.is_confirmed_clean)
            self.assertTrue(result.verified_clean)
            self.assertTrue(result.baseline_eligible)
            self.assertIn("all 1 enumerated member", cleanup.detail)
        finally:
            zombie.wait(timeout=30)

    @unittest.skipUnless(_LINUX_PROC_READY, "requires Linux with /proc")
    def test_linux_live_member_still_fails_closed(self) -> None:
        # A real, still-running child is the group member. The kill is mocked so
        # the classification must see a non-zombie state and fail closed.
        live = subprocess.Popen(  # noqa: S603 - test-owned synthetic child
            [sys.executable, "-c", "import time; time.sleep(120)"],
            start_new_session=True,
        )
        try:
            watchdog = self._watchdog()
            supervised = SupervisedProcess(
                process=self._exited_process(live.pid),
                session_pgid=live.pid,
                isolated=True,
            )
            with mock.patch.object(watchdog, "_posix_kill_group", return_value=None):
                self._assert_fails_closed(watchdog, supervised)
        finally:
            live.kill()
            live.wait(timeout=30)

    def test_still_answering_but_not_enumerable_fails_closed(self) -> None:
        # Empty /proc enumeration: the group answered, so no member found is a
        # contradiction; it is never clean (F-01).
        with self.subTest(case="empty enumeration"):
            watchdog = self._watchdog()
            supervised = SupervisedProcess(
                process=self._exited_process(4321), session_pgid=4321, isolated=True
            )
            with (
                mock.patch.object(sys, "platform", "linux"),
                mock.patch.object(watchdog, "_posix_kill_group", return_value=None),
                mock.patch.object(watchdog, "_posix_group_alive", return_value=True),
                mock.patch.object(watchdog, "_linux_group_members", return_value=[]),
            ):
                self._assert_fails_closed(watchdog, supervised)
            self.assertIn("never clean", watchdog.last_cleanup.detail)

        # EPERM probe: members exist that this process cannot signal. Even an
        # all-zombie enumeration must not clear them (N-02 / SPECS row 2).
        with self.subTest(case="EPERM probe"):
            watchdog = self._watchdog()
            supervised = SupervisedProcess(
                process=self._exited_process(4322), session_pgid=4322, isolated=True
            )

            def _denied(pgid: int) -> bool:
                watchdog._posix_probe_denied = True
                return True

            with (
                mock.patch.object(sys, "platform", "linux"),
                mock.patch.object(watchdog, "_posix_kill_group", return_value=None),
                mock.patch.object(watchdog, "_posix_group_alive", side_effect=_denied),
                mock.patch.object(
                    watchdog, "_linux_group_members", return_value=[(9001, "Z")]
                ),
            ):
                self._assert_fails_closed(watchdog, supervised)
            self.assertIn("EPERM", watchdog.last_cleanup.detail)

    def test_unreadable_proc_fails_closed(self) -> None:
        watchdog = self._watchdog()
        supervised = SupervisedProcess(
            process=self._exited_process(4323), session_pgid=4323, isolated=True
        )
        with (
            mock.patch.object(sys, "platform", "linux"),
            mock.patch.object(watchdog, "_posix_kill_group", return_value=None),
            mock.patch.object(watchdog, "_posix_group_alive", return_value=True),
            mock.patch.object(watchdog, "_linux_group_members", return_value=None),
        ):
            self._assert_fails_closed(watchdog, supervised)
        self.assertIn("unreadable", watchdog.last_cleanup.detail)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
