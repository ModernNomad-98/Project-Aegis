"""End-to-end coherence tests: Aegis Adopt vs the starter package (E1-E11).

WHY THIS EXISTS
    Adopt and the published starter package are two first-party companions that
    each claim byte-ownership of AGENTS.md and CLAUDE.md. Before the fix, Adopt
    appended its marked block to a starter-installed tree and silently
    invalidated the package's install record, so the package's read-only
    -Verify switch then exited 31. These tests run the real published harness
    and the real Adopt CLI together: install -> adopt, with the receipt
    layouts the package documents.

HOW IT RUNS
    Windows + PowerShell 7 + the install pin 7563dc15 only, matching the
    published harness. Each class materialises the pin as a detached git
    worktree (the existing pinned-worktree technique) and installs two clean
    fixtures once: one with the ordinary v2 receipt, one without a receipt.
    Every test copies a fixture, so no test observes another's writes.

UNRUN
    A skip is UNRUN, never a pass. The class skips, naming the reason, when the
    host is not Windows, pwsh 7, a POSIX sh, git or the pin is unavailable.
    An unexpected worktree-add or other git setup failure fails the test; only
    an absent pin commit is a skip. Linux/macOS behaviour of the harness is not
    claimed. -Verify runs are recorded for the fixture they ran on; they are
    not a general promise that -Verify exits 0 after adopt, unadopt or drift.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[3]
INSTALLER = REPO_ROOT / "scripts" / "consumer-install" / "install-starter.ps1"
MODE_GATE = REPO_ROOT / "scripts" / "consumer-install" / "install-mode.ps1"
STARTER_PAGE = REPO_ROOT / "docs" / "consumer-starter-package.md"
PIN_COMMIT = "7563dc15c8bceb473ab129c534e312b9cc684ea2"
PIN_TREE = "a750ed95fee2011d51364894c0acdb8771dfe46c"
OWNER_AUTHORIZATION = "I will make my own commits."
ORDINARY = "docs/consumer-install-record.md"
V2_PATH = "docs/consumer-install-record-v2.md"
V1_HEADER = "# Consumer install record - starter package v1"
V2_HEADER = "# Consumer install record - starter package v2"
V1_IDENTITY = (
    "39 rows / 5,152 / "
    "0c885bcd07d62d244da06748e81f006c0f4f93b3fae3cc54f611c7c72218a5a7"
)
V2_HISTORICAL_IDENTITY = (
    "41 rows / 5,420 / "
    "fcff1124d9d15e7d7230fd317350e0eb3b097b453bb6b911cdc1e2485525b699"
)
CURRENT_AGGREGATE = (
    "9982777ce54bdee2a2685437196333e7a4c9c2e56486c1163f236321616b2853"
)


def _skip(reason: str):
    print("SKIP: " + reason, file=sys.stderr)
    raise unittest.SkipTest(reason)


def _run(argv, *, cwd=None, timeout=600):
    return subprocess.run(
        [str(item) for item in argv],
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
    )


def _git(args, *, cwd):
    return _run(["git", "-C", str(cwd)] + list(args))


def _require_pin_commit() -> None:
    """Skip only when the pin object is absent; fail other git errors."""
    probe = _git(["cat-file", "-e", PIN_COMMIT], cwd=REPO_ROOT)
    if probe.returncode == 0:
        return
    detail = (probe.stderr or probe.stdout).strip()[:200]
    if probe.returncode == 1:
        reason = "the pinned commit %s is not in this clone's history" % PIN_COMMIT
        if detail:
            reason += ": " + detail
        _skip(reason)
    raise AssertionError(
        "git could not check the pinned commit %s (exit %d): %s"
        % (PIN_COMMIT, probe.returncode, detail))


def _add_pinned_worktree(pin: Path) -> None:
    """Add the pinned detached worktree; any failure fails test setup."""
    added = _git(["worktree", "add", "--detach", "--force",
                  str(pin), PIN_COMMIT], cwd=REPO_ROOT)
    if added.returncode != 0:
        raise AssertionError(
            "git worktree add failed for the pinned source: %s"
            % (added.stderr or added.stdout).strip()[:200])


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _snapshot(root: Path) -> dict[str, tuple[str, str | None]]:
    entries: dict[str, tuple[str, str | None]] = {}
    for item in sorted(root.rglob("*")):
        relative = item.relative_to(root).as_posix()
        if item.is_dir():
            entries[relative] = ("dir", None)
        elif item.is_file():
            entries[relative] = ("file", _sha256(item))
        else:
            entries[relative] = ("other", None)
    return entries


def _receipt_text(header: str, rows: int, pins: dict[str, str]) -> str:
    names = list(pins)
    filler = ["docs/package-file-%03d.md" % index
              for index in range(max(rows - len(names), 0))]
    entries = names + filler
    lines = [
        header,
        "",
        "- Source: end-to-end fixture (test_starter_coherence)",
        "- Rows: %d; serialized bytes: 1; aggregate: %s" % (rows, "a" * 64),
        "",
        "| Path (consumer-relative) | Bytes | LF | SHA-256 |",
        "| --- | --- | --- | --- |",
    ]
    for index, name in enumerate(entries):
        digest = pins.get(name) or ("%064x" % (index + 1))
        lines.append("| %s | %d | %d | %s |"
                     % (name, 100 + index, 2 + index, digest))
    return "\n".join(lines) + "\n"


def _message_branch(message: str, start: str, end: str | None) -> str:
    begin = message.index(start)
    stop = message.index(end, begin + len(start)) if end else len(message)
    return message[begin:stop]


def _invocable_verify(text: str) -> bool:
    return re.search(
        r"(?m)^\s*(?:pwsh|powershell|python|\.\S*(?:ps1|cmd|exe))\b[^\n]*-Verify",
        text,
    ) is not None


def _fenced_blocks(text: str, heading: str) -> list[str]:
    start = text.index(heading)
    blocks: list[str] = []
    cursor = start
    while True:
        fence = text.find("```", cursor)
        if fence < 0:
            break
        body_start = text.find("\n", fence) + 1
        close = text.find("\n```", body_start)
        if close < 0:
            break
        blocks.append(text[body_start:close])
        cursor = close + 3
    return blocks


class StarterCoherenceTest(unittest.TestCase):
    """E1-E11: the real harness and the real Adopt CLI, coherence end to end."""

    @classmethod
    def setUpClass(cls):
        if os.name != "nt":
            _skip("the published starter harness is Windows PowerShell 7 only")
        for required in (INSTALLER, MODE_GATE, STARTER_PAGE):
            if not required.is_file():
                _skip("the published starter file is missing: %s" % required)
        cls.pwsh = shutil.which("pwsh")
        if not cls.pwsh:
            _skip("pwsh 7 is not available")
        probe = _run([cls.pwsh, "-NoProfile", "-Command",
                      "$PSVersionTable.PSVersion.Major"], cwd=REPO_ROOT)
        if probe.returncode != 0 or not probe.stdout.strip().isdigit()                 or int(probe.stdout.strip()) < 7:
            _skip("pwsh 7 is not available: " + (probe.stderr or probe.stdout))
        cls.sh = shutil.which("sh")
        if not cls.sh:
            git = shutil.which("git")
            if git:
                root = Path(git).resolve().parent.parent
                for candidate in (root / "bin" / "sh.exe",
                                  root / "usr" / "bin" / "sh.exe"):
                    if candidate.is_file():
                        cls.sh = str(candidate)
                        break
        if not cls.sh:
            _skip("a POSIX sh is required by the published harness")
        if shutil.which("git") is None:
            _skip("git is required to build the pinned source and the target")
        cls._tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls._tmp.cleanup)
        cls.root = Path(cls._tmp.name)
        _require_pin_commit()
        cls.pin = cls.root / "pinned-source"
        _add_pinned_worktree(cls.pin)
        cls.addClassCleanup(cls._remove_pin)
        head = _git(["rev-parse", "HEAD"], cwd=cls.pin).stdout.strip()
        tree = _git(["rev-parse", "HEAD^{tree}"], cwd=cls.pin).stdout.strip()
        if head != PIN_COMMIT or tree != PIN_TREE:
            raise AssertionError(
                "the pinned fixture is not at %s / %s" % (PIN_COMMIT, PIN_TREE))
        cls.installed = cls._install_fixture("class-with-receipt", record=True)
        cls.bare = cls._install_fixture("class-without-receipt", record=False)

    @classmethod
    def _remove_pin(cls):
        _git(["worktree", "remove", "--force", str(cls.pin)], cwd=REPO_ROOT)
        _git(["worktree", "prune"], cwd=REPO_ROOT)

    @classmethod
    def _new_target(cls, name: str) -> Path:
        target = (cls.root / name).resolve()
        target.mkdir()
        init = _git(["init", "-q"], cwd=target)
        if init.returncode != 0:
            raise AssertionError("git init failed: " + init.stderr)
        for key, value in (("user.name", "Aegis Test"),
                           ("user.email", "test@example.invalid"),
                           ("aegis.ownerName", "Aegis Test"),
                           ("aegis.ownerEmail", "test@example.invalid")):
            _git(["config", key, value], cwd=target)
        return target

    @classmethod
    def _install(cls, target: Path, *, record: bool, allow: bool = False,
                 verify: bool = False):
        argv = [cls.pwsh, "-NoProfile", "-File", INSTALLER,
                "-Src", cls.pin, "-Tgt", target, "-Mode", "human-only",
                "-OwnerAuthorization", OWNER_AUTHORIZATION,
                "-ModeGate", MODE_GATE, "-Sh", cls.sh]
        if record:
            argv += ["-RecordPath", str(target / ORDINARY)]
        if allow:
            argv += ["-AllowExistingRecord"]
        if verify:
            argv += ["-Verify"]
        return _run(argv, cwd=REPO_ROOT)

    @classmethod
    def _install_fixture(cls, name: str, *, record: bool) -> Path:
        target = cls._new_target(name)
        result = cls._install(target, record=record)
        if result.returncode != 0:
            raise AssertionError(
                "the fixture install failed: %s\n%s"
                % (result.returncode, (result.stderr or result.stdout)[-1200:]))
        return target

    def setUp(self) -> None:
        self._case = tempfile.TemporaryDirectory()
        self.addCleanup(self._case.cleanup)
        self.case = Path(self._case.name)

    def copy_fixture(self, name: str, *, record: bool) -> Path:
        source = self.installed if record else self.bare
        target = (self.case / name).resolve()
        shutil.copytree(source, target)
        return target

    def _verify(self, target: Path):
        return _run([self.pwsh, "-NoProfile", "-File", INSTALLER,
                     "-Src", self.pin, "-Tgt", target, "-Verify"],
                    cwd=REPO_ROOT)

    def adopt(self, target: Path):
        return _run([sys.executable, "-B", "-m", "tools.aegis_adopt", "adopt",
                     "--repo", target, "--aegis-path", REPO_ROOT],
                    cwd=REPO_ROOT)

    def unadopt(self, target: Path, *extra: str):
        return _run([sys.executable, "-B", "-m", "tools.aegis_adopt", "unadopt",
                     "--repo", target] + list(extra), cwd=REPO_ROOT)

    def assert_refusal(self, target: Path, *, receipts: tuple[str, ...]):
        result = self.adopt(target)
        code, out, err = result.returncode, result.stdout, result.stderr
        self.assertEqual(code, 1, err)
        self.assertEqual(out, "", "a refused adopt printed success output")
        self.assertIn("refusing to adopt:", err)
        self.assertNotIn("Traceback (most recent call last)", err)
        self.assertFalse((target / ".aegis").exists())
        for relative in receipts:
            self.assertTrue((target / relative).is_file(), relative)
        return err

    def assert_zero_bytes(self, target: Path, before: dict,
                          receipts: tuple[str, ...]) -> None:
        self.assertEqual(before, _snapshot(target),
                         "the refusal changed bytes in the target tree")
        for relative in receipts:
            self.assertIn(relative, before)

    # -- E1-E3: fresh install, no receipt, verifier ---------------------

    def test_install_then_adopt_refuses_and_changes_no_bytes(self) -> None:
        """E1: the fresh-install route is closed; -Verify stays read-only."""
        target = self.copy_fixture("e1", record=True)
        before = _snapshot(target)
        err = self.assert_refusal(target, receipts=(ORDINARY,))
        self.assertIn("(v2; 57 rows)", err)
        self.assertIn("AGENTS.md: receipt sha256", err)
        self.assert_zero_bytes(target, before, (ORDINARY,))
        verify = self._verify(target)
        self.assertEqual(verify.returncode, 0,
                         "the clean fixture is expected to verify: "
                         + verify.stderr[-800:])

    def test_install_without_receipt_then_adopt_still_proceeds(self) -> None:
        """E2: the guard is the receipt, not a blanket refusal."""
        target = self.copy_fixture("e2", record=False)
        self.assertFalse((target / ORDINARY).exists())
        result = self.adopt(target)
        code, out, err = result.returncode, result.stdout, result.stderr
        self.assertEqual(code, 0, err)
        self.assertIn("adopted", out)
        verify = self._verify(target)
        self.assertEqual(verify.returncode, 31,
                         "this fixture is recorded as 31: "
                         + verify.stderr[-800:])
        self.assertIn(CURRENT_AGGREGATE, verify.stderr)

    def test_manual_adopt_block_still_makes_verify_31(self) -> None:
        """E3: the verifier is not weakened."""
        target = self.copy_fixture("e3", record=False)
        self.assertEqual(self.adopt(target).returncode, 0)
        verify = self._verify(target)
        self.assertEqual(verify.returncode, 31, verify.stdout + verify.stderr)
        self.assertIn("does not match the published " + CURRENT_AGGREGATE,
                      verify.stderr)

    # -- E4-E6: unadopt, exit 22, identity -------------------------------

    def test_unadopt_removes_the_marked_block_and_reports_its_limits(self) -> None:
        """E4: recovery is bounded, not a 57-file restore."""
        target = self.copy_fixture("e4", record=False)
        self.assertEqual(self.adopt(target).returncode, 0)
        self.assertIn("AEGIS-BOOTSTRAP:BEGIN", (target / "AGENTS.md").read_text(
            encoding="utf-8"))
        planted = target / ".aegis" / "planted-unknown.txt"
        planted.write_text("unknown\n", encoding="utf-8")
        refused = self.unadopt(target)
        self.assertEqual(refused.returncode, 1, refused.stderr)
        self.assertIn("planted-unknown.txt", refused.stderr)
        planted.unlink()
        removed = self.unadopt(target)
        self.assertEqual(removed.returncode, 0, removed.stderr)
        self.assertNotIn("AEGIS-BOOTSTRAP:BEGIN",
                         (target / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertNotIn("restores all 57 files",
                         removed.stdout.lower())
        verify = self._verify(target)
        self.assertIn(verify.returncode, (0, 31),
                      "the post-unadopt -Verify result is recorded, not promised")

    def test_exit_22_still_refuses_a_reinstall_after_startup_edit(self) -> None:
        """E5: the documented exit 22 is preserved and writes nothing."""
        target = self.copy_fixture("e5", record=True)
        with (target / "AGENTS.md").open("a", encoding="utf-8") as handle:
            handle.write("starter drift\n")
        receipt = _sha256(target / ORDINARY)
        startup = (target / "AGENTS.md").read_bytes()
        result = self._install(target, record=True, allow=True)
        self.assertEqual(result.returncode, 22,
                         result.stdout + result.stderr)
        self.assertIn("startup file differs", result.stderr)
        self.assertEqual(receipt, _sha256(target / ORDINARY))
        self.assertEqual(startup, (target / "AGENTS.md").read_bytes())

    def test_published_harness_identity_and_block(self) -> None:
        """E6: the published harness is byte-exact; nothing here edits it."""
        data = INSTALLER.read_bytes()
        page = STARTER_PAGE.read_text(encoding="utf-8")
        blocks = _fenced_blocks(page, "### 7.1 ")
        self.assertGreaterEqual(len(blocks), 2,
                                "section 7.1 does not publish two blocks")
        expected = blocks[1] + "\n"
        self.assertEqual(expected.encode("utf-8"), data,
                         "install-starter.ps1 is not its published block + one LF")
        row = None
        for line in page.split("\n"):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) == 5 and cells[1] == (
                    "scripts/consumer-install/install-starter.ps1"):
                row = cells
        self.assertIsNotNone(row, "the published identity row is missing")
        self.assertEqual(int(row[2]), len(data))
        self.assertEqual(int(row[3]), data.count(b"\n"))
        self.assertEqual(row[4], _sha256(INSTALLER))
        self.assertEqual(data.count(b"\r"), 0,
                         "the published harness is LF-only")

    # -- E7-E11: documented receipt layouts ------------------------------

    def _pins(self, target: Path) -> dict[str, str]:
        return {name: _sha256(target / name)
                for name in ("AGENTS.md", "CLAUDE.md")}

    def test_documented_two_receipt_upgrade_layout_refuses_and_preserves_both_receipts(
            self) -> None:
        """E7: v1 at the ordinary path + v2 at the upgrade path refuses."""
        target = self.copy_fixture("e7", record=True)
        pins = self._pins(target)
        (target / ORDINARY).write_text(
            _receipt_text(V1_HEADER, 39, pins), encoding="utf-8")
        (target / V2_PATH).write_text(
            _receipt_text(V2_HEADER, 41, pins), encoding="utf-8")
        before = _snapshot(target)
        err = self.assert_refusal(target, receipts=(ORDINARY, V2_PATH))
        self.assertIn(ORDINARY, err)
        self.assertIn(V2_PATH, err)
        self.assertIn("(v1; 39 rows)", err)
        self.assertIn("(v2; 41 rows)", err)
        self.assert_zero_bytes(target, before, (ORDINARY, V2_PATH))

    def test_unrelated_drift_then_adopt_still_refuses(self) -> None:
        """E8: an actual -Verify failure does not change the refusal."""
        target = self.copy_fixture("e8", record=True)
        drifted = target / ".claude" / "skills" / "project-orchestrator" / "SKILL.md"
        self.assertTrue(drifted.is_file(), "the package did not install " + str(drifted))
        with drifted.open("a", encoding="utf-8") as handle:
            handle.write("unrelated drift\n")
        verify = self._verify(target)
        self.assertNotEqual(verify.returncode, 0,
                            "the drifted fixture is expected to fail -Verify")
        before = _snapshot(target)
        err = self.assert_refusal(target, receipts=(ORDINARY,))
        self.assertIn("refusing to adopt:", err)
        self.assert_zero_bytes(target, before, (ORDINARY,))

    def test_v1_only_receipt_refuses_zero_bytes_and_safe_stop_message(self) -> None:
        """E9: a v1-only receipt is a refusal with a v1 safe stop."""
        target = self.copy_fixture("e9", record=True)
        (target / ORDINARY).write_text(
            _receipt_text(V1_HEADER, 39, self._pins(target)),
            encoding="utf-8")
        before = _snapshot(target)
        err = self.assert_refusal(target, receipts=(ORDINARY,))
        self.assertIn("(v1; 39 rows)", err)
        self.assert_in_branch_a(err)
        self.assert_zero_bytes(target, before, (ORDINARY,))

    def test_historical_upgrade_receipts_refuse_zero_bytes_and_safe_stop_messages(
            self) -> None:
        """E10: the two-receipt upgrade layout safe-stops for v1 and v2-41."""
        target = self.copy_fixture("e10", record=True)
        pins = self._pins(target)
        (target / ORDINARY).write_text(
            _receipt_text(V1_HEADER, 39, pins), encoding="utf-8")
        (target / V2_PATH).write_text(
            _receipt_text(V2_HEADER, 41, pins), encoding="utf-8")
        before = _snapshot(target)
        err = self.assert_refusal(target, receipts=(ORDINARY, V2_PATH))
        self.assert_in_branch_a(err)
        branch_b = _message_branch(err, "     b. v2 historical",
                                   "     c. v2 current")
        self.assertIn(V1_IDENTITY, branch_b)
        self.assertIn(V2_HISTORICAL_IDENTITY, branch_b)
        self.assertIn("NO -Verify parameter", branch_b)
        self.assertFalse(_invocable_verify(branch_b), branch_b)
        self.assert_zero_bytes(target, before, (ORDINARY, V2_PATH))

    def test_current_57_receipt_refuses_zero_bytes_and_supported_verify_message(
            self) -> None:
        """E11: the current 57-row receipt names only supported parameters."""
        target = self.copy_fixture("e11", record=True)
        before = _snapshot(target)
        err = self.assert_refusal(target, receipts=(ORDINARY,))
        self.assertIn("(v2; 57 rows)", err)
        branch_c = _message_branch(err, "     c. v2 current, 57 rows",
                                   "     Unknown row count")
        command = [line for line in branch_c.splitlines()
                   if "-Verify" in line and line.strip().startswith("pwsh")]
        self.assertEqual(len(command), 1, branch_c)
        self.assertIn("-Src", command[0])
        self.assertIn("-Tgt", command[0])
        for unsupported in ("-Mode", "-OwnerAuthorization", "-ModeGate",
                            "-RecordPath"):
            self.assertNotIn(unsupported, command[0])
        self.assert_zero_bytes(target, before, (ORDINARY,))

    def assert_in_branch_a(self, message: str) -> None:
        branch_a = _message_branch(message, "     a. v1, 39 rows",
                                   "     b. v2 historical")
        self.assertIn(V1_IDENTITY, branch_a)
        self.assertIn("NO -Verify parameter", branch_a)
        self.assertFalse(_invocable_verify(branch_a), branch_a)


class StarterCoherenceSetupTest(unittest.TestCase):
    """Setup classification: only an absent pin skips; other errors fail."""

    @staticmethod
    def _result(returncode: int, stderr: str = ""):
        return subprocess.CompletedProcess(
            [], returncode, stdout="", stderr=stderr)

    def test_pin_probe_skips_only_when_the_object_is_absent(self) -> None:
        module = sys.modules[__name__]
        with mock.patch.object(
                module, "_git", return_value=self._result(1)) as git:
            with contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(unittest.SkipTest) as caught:
                    _require_pin_commit()
        self.assertIn("pinned commit " + PIN_COMMIT, str(caught.exception))
        self.assertEqual(git.call_args.args[0][:2], ["cat-file", "-e"])
        with mock.patch.object(
                module, "_git",
                return_value=self._result(128, "fatal: not a git repository")):
            with self.assertRaises(AssertionError):
                _require_pin_commit()
        with mock.patch.object(
                module, "_git", return_value=self._result(0)):
            self.assertIsNone(_require_pin_commit())

    def test_worktree_add_failure_is_an_error_not_a_skip(self) -> None:
        module = sys.modules[__name__]
        failed = self._result(1, "fatal: could not create work tree")
        with mock.patch.object(module, "_git", return_value=failed):
            with self.assertRaises(AssertionError) as caught:
                _add_pinned_worktree(Path("pinned-source"))
        self.assertIn("git worktree add failed", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
