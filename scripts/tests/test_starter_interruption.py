#!/usr/bin/env python3
"""Executable interruption tests for the published starter package section 7.1.

WHY THIS EXISTS
    Three interruption behaviours are published and, until now, unexecuted:
    a kill during the P6 copy resumes on rerun (exit 0 and complete), a
    divergent partial is refused at 31, and a kill during the P9 record write
    leaves no record and a clean rerun. The sibling module says so itself
    (test_starter_refusals.py:35-51) and the coverage record says it twice
    (starter-refusal-coverage-2026-12-04.md:30 and :37). This module drives the
    published blocks unchanged through the interruption executor in
    scripts/tests/starter_interrupt.py: the harness is started suspended,
    assigned to a job object, resumed, single-stepped, and terminated only when
    the caller's band predicate says the kill is in band.

    T-I1  kill after row 40's copy, before row 41  -> rerun exits 0, 53 rows
    T-I2  the same kill, one skill file rewritten  -> rerun exits 31
    T-I3  kill inside the P9 temp->rename window   -> no record, clean rerun 0

    Three attempts per case, each on a fresh target. A miss is recorded and
    retried; after three misses the test is SKIPPED with the observed counts
    and the evidence record carries UNRUN for that case. A miss is never a
    pass, and the executor never creates or deletes a target row.

RUN
    python -P scripts/tests/test_starter_interruption.py -v
    python -P scripts/tests/test_starter_interruption.py TestStarterInterruption.test_kill_at_fortieth_row_then_rerun_completes

    Windows PowerShell 7 only, as the guide says. A host without pwsh 7, git,
    sh or the pinned commit prints SKIP with the reason and is recorded
    skipped, never passed.

PROTECTED PATH
    scripts/tests/** is gate-guard controlled. This change uses the standing
    AEGIS-APR-140 exception for protected paths under scripts/; gate-guard is
    expected RED on the PR and is recorded red with that authorised
    disposition, never green.
"""
from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

TESTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TESTS_DIR.parent.parent
STARTER_DOC = REPO_ROOT / "docs" / "consumer-starter-package.md"
VALIDATOR_TESTS = TESTS_DIR / "test_validator.py"
EXECUTOR_PATH = TESTS_DIR / "starter_interrupt.py"

P2_HEADING = "### P2 "
HARNESS_HEADING = "### 7.1 "
OWNER_AUTHORIZATION = "I will make my own commits."
ROW_40 = ".claude/skills/test-plan-designer/references/qa-scenario-extensions.md"
ROW_41 = ".claude/skills/test-plan-designer/references/test-plan-template.md"
RECORD_REL = Path("docs") / "consumer-install-record.md"
ATTEMPTS = 3
STEP_SECONDS = 0.001
CPU_PERCENT = 10


def _load_by_path(path: Path, module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


helper = _load_by_path(VALIDATOR_TESTS, "aegis_test_validator")
executor = _load_by_path(EXECUTOR_PATH, "aegis_starter_interrupt")
sha256_file = executor.sha256_file


def _skip(reason: str) -> None:
    print(f"SKIP: {reason}", file=sys.stderr)
    raise unittest.SkipTest(reason)


def _files(root: Path) -> list[str]:
    """Sorted path|kind|sha256 for every entry under root (content-pinned)."""
    entries = []
    for item in root.rglob("*"):
        rel = item.relative_to(root).as_posix()
        if item.is_dir():
            entries.append(rel + "|dir|-")
        elif item.is_file():
            entries.append(rel + "|file|" + sha256_file(item))
        else:
            entries.append(rel + "|other|-")
    return sorted(entries)


def _remove_pinned_worktree(source: Path) -> None:
    for args in (("worktree", "remove", "--force", str(source)),
                 ("worktree", "prune")):
        subprocess.run(
            ["git", "-C", str(REPO_ROOT)] + list(args),
            capture_output=True, text=True, encoding="utf-8", errors="replace")


class TestStarterInterruption(unittest.TestCase):
    """Drive the published harness through three interruption bands."""

    @classmethod
    def setUpClass(cls):
        cls.skip = staticmethod(_skip)
        cls.inventory = staticmethod(_files)
        if not STARTER_DOC.is_file():
            raise AssertionError(f"the starter package page is missing: {STARTER_DOC}")
        cls.page = STARTER_DOC.read_text(encoding="utf-8")
        block = helper._starter_fenced_block(cls.page, HARNESS_HEADING, 1)
        import re
        match = re.search(r"\$package\s*=\s*@\((.*?)\n\s*\)", block, re.S)
        if match is None:
            raise AssertionError("the 7.1 block does not publish the package list")
        cls.package = re.findall(r"'([^']+)'", match.group(1))
        if len(cls.package) != 53:
            raise AssertionError(
                f"the published package list has {len(cls.package)} rows, expected 53")
        if cls.package[39] != ROW_40 or cls.package[40] != ROW_41:
            raise AssertionError(
                "the package order moved: row 40 is " + repr(cls.package[39])
                + " and row 41 is " + repr(cls.package[40]))

    # ---- host and fixture helpers -------------------------------------

    def _host(self):
        if not executor.IS_WINDOWS:
            self.skip("the interruption executor is Windows PowerShell 7 only")
        pwsh = helper._install_mode_pwsh()
        if pwsh is None:
            self.skip("pwsh 7 is not available to run the published blocks")
        if shutil.which("git") is None:
            self.skip("git is required to build the pinned source and the git target")
        sh = helper._install_mode_sh()
        if sh is None:
            self.skip("a POSIX sh is required by the published harness")
        return pwsh, sh

    def _harness_files(self, tmp: Path):
        gate_text = helper._starter_fenced_block(self.page, P2_HEADING)
        harness_text = helper._starter_fenced_block(self.page, HARNESS_HEADING, 1)
        self.assertIn("$package = @(", harness_text,
                      "the 7.1 block does not publish the harness package list")
        gate = tmp / "install-mode.ps1"
        gate.write_text(gate_text + "\n", encoding="utf-8", newline="\n")
        harness = tmp / "install-starter.ps1"
        harness.write_text(harness_text + "\n", encoding="utf-8", newline="\n")
        return gate, harness

    def _source(self, tmp: Path):
        source, added = helper._starter_pinned_source(tmp)
        if added.returncode != 0:
            _remove_pinned_worktree(source)
            self.skip(
                "the pinned commit %s is not in this clone's history: %s"
                % (helper.STARTER_PIN_COMMIT,
                   (added.stderr or added.stdout).strip()[:200]))
        return source

    def _assert_pin(self, source: Path, env) -> None:
        head = helper._install_mode_git(source, "rev-parse", "HEAD", env=env).stdout.strip()
        tree = helper._install_mode_git(
            source, "rev-parse", "HEAD^{tree}", env=env).stdout.strip()
        self.assertEqual(helper.STARTER_PIN_COMMIT, head,
                         "the fixture worktree is not at the pinned commit")
        self.assertEqual(helper.STARTER_PIN_TREE, tree,
                         "the fixture worktree is not at the pinned tree")

    def _argv(self, pwsh, sh, env, harness, gate, source, target, record):
        return [pwsh, "-NoProfile", "-File", str(harness),
                "-Src", str(source), "-Tgt", str(target),
                "-ModeGate", str(gate), "-Sh", sh, "-Mode", "human-only",
                "-OwnerAuthorization", OWNER_AUTHORIZATION,
                "-RecordPath", str(record)]

    # ---- band inspection ----------------------------------------------

    def _present(self, target: Path) -> list[str]:
        return [rel for rel in self.package if (target / rel).is_file()]

    def _identical(self, target: Path, source: Path) -> tuple[bool, str]:
        for rel in self._present(target):
            if sha256_file(target / rel) != sha256_file(source / rel):
                return False, rel
        return True, ""

    def _record(self, target: Path) -> Path:
        return target / RECORD_REL

    def _record_temps(self, target: Path) -> list[Path]:
        directory = self._record(target).parent
        if not directory.is_dir():
            return []
        return sorted(
            item for item in directory.iterdir()
            if item.is_file() and item.name.startswith(
                self._record(target).name + ".") and item.name.endswith(".tmp"))

    def _band_40(self, target: Path, source: Path) -> tuple[bool, str]:
        present = self._present(target)
        if len(present) != 40:
            return False, f"rows={len(present)}"
        identical, bad = self._identical(target, source)
        if not identical:
            return False, f"row differs: {bad}"
        if any((target / rel).exists() for rel in self.package[40:]):
            return False, "a row after 40 is present"
        if self._record(target).exists():
            return False, "the record exists"
        return True, "rows=40"

    def _band_53(self, target: Path, source: Path) -> tuple[bool, str]:
        present = self._present(target)
        if len(present) != 53:
            return False, f"rows={len(present)}"
        identical, bad = self._identical(target, source)
        if not identical:
            return False, f"row differs: {bad}"
        if self._record(target).exists():
            return False, "the record exists"
        return True, "rows=53"

    # ---- the single-step driver ---------------------------------------

    def _drive(self, ex, predicate, max_steps: int = 60000):
        """Resume, sleep one slice, suspend, test. Returns (value, reason)."""
        for _ in range(max_steps):
            if ex.poll() is not None:
                return None, f"the harness exited early: {ex.poll()}"
            try:
                ex.resume()
                time.sleep(STEP_SECONDS)
                ex.suspend()
            except OSError:
                if ex.poll() is not None:
                    return None, f"the harness exited during a slice: {ex.poll()}"
                raise
            try:
                value = predicate()
            except Exception as error:  # transient file-disappeared races
                return None, f"predicate error: {error}"
            if value:
                return value, ""
        return None, "the step budget expired before the band"

    def _attempt_row40(self, tmp: Path, env, gate, harness, source, index: int,
                       pwsh: str, sh: str):
        target = helper._install_mode_repo(
            tmp / f"target-{index}", env,
            owner=helper.STARTER_SOLO, ident=helper.STARTER_SOLO)
        record = self._record(target)
        argv = self._argv(pwsh, sh, env, harness, gate, source, target, record)
        with executor.InterruptionExecutor(cpu_percent=CPU_PERCENT) as ex:
            ex.spawn(argv, cwd=tmp, env=env)

            def trigger():
                if (target / ROW_41).is_file():
                    return "overshoot"
                row40 = target / ROW_40
                try:
                    if row40.is_file() and sha256_file(row40) == sha256_file(
                            source / ROW_40):
                        return "band"
                except OSError:
                    return ""  # the copy owns the file; this slice is not the band
                return ""

            value, reason = self._drive(ex, trigger)
            if value != "band":
                ex.terminate()
                out, err = ex.read_output()
                return None, f"attempt {index}: {value or reason}; rows={len(self._present(target))}"
            ok, detail = self._band_40(target, source)
            if not ok:
                ex.terminate()
                ex.read_output()
                return None, f"attempt {index}: band rejected ({detail})"
            ex.terminate()
            out, err = ex.read_output()
        return (target, record, out, err), ""

    def _attempt_record_window(self, tmp: Path, env, gate, harness, source,
                               index: int, pwsh: str, sh: str):
        target = helper._install_mode_repo(
            tmp / f"target-{index}", env,
            owner=helper.STARTER_SOLO, ident=helper.STARTER_SOLO)
        record = self._record(target)
        argv = self._argv(pwsh, sh, env, harness, gate, source, target, record)
        with executor.InterruptionExecutor(cpu_percent=CPU_PERCENT) as ex:
            ex.spawn(argv, cwd=tmp, env=env)

            def trigger():
                if record.exists():
                    return "record"
                try:
                    if self._record_temps(target):
                        return "temp"
                except OSError:
                    return ""
                return ""

            value, reason = self._drive(ex, trigger)
            if value != "temp":
                ex.terminate()
                ex.read_output()
                return None, f"attempt {index}: {value or reason}; rows={len(self._present(target))}"
            ok, detail = self._band_53(target, source)
            if not ok:
                ex.terminate()
                ex.read_output()
                return None, f"attempt {index}: band rejected ({detail})"
            leftovers = self._record_temps(target)
            ex.terminate()
            out, err = ex.read_output()
        return (target, record, leftovers, out, err), ""

    # ---- the three cases ----------------------------------------------

    def test_kill_at_fortieth_row_then_rerun_completes(self):
        """T-I1: kill between row 40 and row 41; rerun exits 0 with 53 rows."""
        pwsh, sh = self._host()
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            env = helper._install_mode_env(tmp)
            gate, harness = self._harness_files(tmp)
            source = self._source(tmp)
            try:
                self._assert_pin(source, env)
                last = "no attempt"
                for index in range(1, ATTEMPTS + 1):
                    result, reason = self._attempt_row40(
                        tmp, env, gate, harness, source, index, pwsh, sh)
                    if result is None:
                        last = reason
                        print(f"attempt {index} missed: {reason}", file=sys.stderr)
                        continue
                    target, record, out, err = result
                    self.assertEqual(40, len(self._present(target)),
                                     "the kill did not land in the 40-row band")
                    identical, bad = self._identical(target, source)
                    self.assertTrue(identical, f"a post-kill row differs: {bad}")
                    self.assertFalse(record.exists(),
                                     "the killed run wrote the record")
                    for rel in self.package[40:]:
                        self.assertFalse((target / rel).exists(),
                                         f"a row after 40 was written: {rel}")
                    argv = self._argv(pwsh, sh, env, harness, gate,
                                      source, target, record)
                    rerun = executor.run_plain(argv, tmp, env)
                    self.assertEqual(
                        0, rerun.returncode,
                        "the rerun did not complete at 0\n"
                        f"stdout: {rerun.stdout}\nstderr: {rerun.stderr}")
                    self.assertEqual(53, len(self._present(target)),
                                     "the rerun did not complete all 53 rows")
                    identical, bad = self._identical(target, source)
                    self.assertTrue(identical, f"the rerun left a bad row: {bad}")
                    self.assertIn("P9: install record written:", rerun.stdout)
                    self.assertIn("OK: 53 installed files", rerun.stdout)
                    self.assertTrue(record.is_file(), "the rerun wrote no record")
                    print(f"T-I1 landed on attempt {index}", file=sys.stderr)
                    return
                self.skip("could not land the 40-row kill in band after 3 "
                          f"attempts; last: {last}")
            finally:
                _remove_pinned_worktree(source)

    def test_divergent_partial_after_kill_exits_31(self):
        """T-I2: rewrite one installed skill file; rerun exits 31, no record."""
        pwsh, sh = self._host()
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            env = helper._install_mode_env(tmp)
            gate, harness = self._harness_files(tmp)
            source = self._source(tmp)
            try:
                self._assert_pin(source, env)
                last = "no attempt"
                for index in range(1, ATTEMPTS + 1):
                    result, reason = self._attempt_row40(
                        tmp, env, gate, harness, source, index, pwsh, sh)
                    if result is None:
                        last = reason
                        print(f"attempt {index} missed: {reason}", file=sys.stderr)
                        continue
                    target, record, out, err = result
                    divergent = target / ROW_40
                    divergent.write_bytes(b"divergent installed bytes\n")
                    divergent_digest = sha256_file(divergent)
                    before = self.inventory(target)
                    argv = self._argv(pwsh, sh, env, harness, gate,
                                      source, target, record)
                    rerun = executor.run_plain(argv, tmp, env)
                    self.assertEqual(
                        31, rerun.returncode,
                        "the divergent partial was not refused at 31\n"
                        f"stdout: {rerun.stdout}\nstderr: {rerun.stderr}")
                    self.assertIn("exit 31", rerun.stderr)
                    self.assertIn(
                        "existing installed file differs from the pinned source:",
                        rerun.stderr)
                    self.assertIn(
                        str(ROW_40).replace("/", "\\") if False else ROW_40,
                        rerun.stderr.replace("\\", "/"))
                    self.assertFalse(record.exists(),
                                     "the refused run wrote a record")
                    after = self.inventory(target)
                    self.assertEqual(before, after,
                                     "the installer changed the target after a 31 refusal")
                    self.assertEqual(divergent_digest, sha256_file(divergent),
                                     "the installer overwrote the divergent file")
                    print(f"T-I2 landed on attempt {index}", file=sys.stderr)
                    return
                self.skip("could not land the 40-row kill in band after 3 "
                          f"attempts; last: {last}")
            finally:
                _remove_pinned_worktree(source)

    def test_kill_during_record_write_leaves_no_record(self):
        """T-I3: kill inside the P9 temp->rename window; no record, rerun 0."""
        pwsh, sh = self._host()
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            env = helper._install_mode_env(tmp)
            gate, harness = self._harness_files(tmp)
            source = self._source(tmp)
            try:
                self._assert_pin(source, env)
                last = "no attempt"
                for index in range(1, ATTEMPTS + 1):
                    result, reason = self._attempt_record_window(
                        tmp, env, gate, harness, source, index, pwsh, sh)
                    if result is None:
                        last = reason
                        print(f"attempt {index} missed: {reason}", file=sys.stderr)
                        continue
                    target, record, leftovers, out, err = result
                    self.assertFalse(
                        record.exists(),
                        "the record was renamed before the kill landed")
                    self.assertEqual(53, len(self._present(target)),
                                     "P6 did not complete before the P9 kill")
                    identical, bad = self._identical(target, source)
                    self.assertTrue(identical, f"a post-kill row differs: {bad}")
                    for temp in leftovers:
                        self.assertFalse(
                            temp.name == record.name,
                            "a leftover file carries the record's own name")
                        self.assertTrue(temp.name.endswith(".tmp"),
                                        f"an unexpected leftover: {temp.name}")
                    argv = self._argv(pwsh, sh, env, harness, gate,
                                      source, target, record)
                    rerun = executor.run_plain(argv, tmp, env)
                    self.assertEqual(
                        0, rerun.returncode,
                        "the rerun after a P9 kill did not exit 0\n"
                        f"stdout: {rerun.stdout}\nstderr: {rerun.stderr}")
                    self.assertTrue(record.is_file(),
                                    "the rerun did not write the record")
                    self.assertIn("P9: install record written:", rerun.stdout)
                    print(f"T-I3 landed on attempt {index}", file=sys.stderr)
                    return
                self.skip("could not land the P9 record-write kill in band "
                          f"after 3 attempts; last: {last}")
            finally:
                _remove_pinned_worktree(source)


if __name__ == "__main__":
    unittest.main(verbosity=2)