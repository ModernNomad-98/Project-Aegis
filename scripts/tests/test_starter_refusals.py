#!/usr/bin/env python3
"""Executable starter-refusal tests: exit 40, exit 21 and exit 30.

WHY THIS EXISTS
    Three refusals in the published starter procedure had no executable test:
    P1 refuses a target that carries all four source-package landmarks (exit
    40), P5 refuses a pinned source that is missing a packaged reference (exit
    21), and P7 refuses an installed skill directory that holds eval material
    such as an empty evals/ directory (exit 30). The procedure is published
    prose, so a later edit could disarm any of the three without a test
    noticing. This module re-proves all three by running the published blocks
    as the guide says to run them.

HOW IT RUNS
    It reuses the extraction, pinned-source and child-pwsh helpers in
    scripts/tests/test_validator.py, loaded by path because python -P leaves
    this script's directory off sys.path (a plain sibling import would look for
    a module named test_validator only on the remaining sys.path). Every
    published block is written to a temporary .ps1 file and run as a child pwsh
    process through subprocess, never dot-sourced. The P1 block runs with cwd
    set to the target, because it probes its four landmarks through relative
    paths. The section 7.1 harness runs the P2 gate from an explicit -ModeGate
    path, with Git isolated by the helper's environment, against fixtures built
    in the system temporary directory. The pinned source is a detached worktree
    of commit 191dbcd / tree 675dd8, removed in a finally block.

        test_missing_sh_exits_1               7.1 harness  -> exit 1
        test_source_library_exits_40          P1 block      -> exit 40
        test_missing_source_reference_exits_21 7.1 harness  -> exit 21
        test_empty_evals_directory_exits_30   7.1 harness   -> exit 30

    Each test asserts the exit code, that the output names the code, and the
    observable state of the fixture after the refusal.

    WS4 adds six methods: the two shipped install scripts equal their published
    page blocks plus one LF; the harness's step-0 role check refuses the source
    library (exit 40) and, in a separate method, the ambiguous 1-3 landmark
    workspace (exit 40), both before the mode gate; sh is discovered when -Sh is omitted; -Verify is read-only;
    and the install record states both commits while a manifest revision that is
    not an ancestor of the pin is refused at 31.

    The P2 child-argv hardening adds two methods: the P2 child process receives
    a fixed authorization marker instead of the owner's exact words (a static
    guard over both the committed file and its published block), and an empty or
    whitespace-only authorization still refuses at exit 43 with no "P2:
    accepted". Both are additive; no existing method or assertion is edited.

UNRUN
    Interruption is UNRUN from this module, for this reason. Exit 32 is not
    executed either, but it is **proved unreachable** by corpus closure in
    TestSiblingClosure below; the paragraph that follows records the proof.

    32: its Stop-Step exists in the published harness's P8 sibling check
    (section 7.1), but it is unreachable: the aggregate gate and the pin checks
    fail first for every fixture (a missing file or an extra file -> 30 at the
    P8 closure check, a modified byte -> 31 at the aggregate check).

    interruption: the real K1 (kill at the 40/41 boundary, rerun 0), K1b (the
    same kill, then a divergent partial; rerun 31) and K2 (kill during the P9
    record write; no record, rerun 0) runs are external suspend-then-kill runs
    on the earlier 39->41 transition, recorded at
    docs/evidence/consumer-readiness/local-starter-transition-current-head-v1.md:104-106;
    this module has no abort-after-row-N executor, so it cannot drive them.

RUN
    python -P scripts/tests/test_starter_refusals.py
    python -P scripts/tests/test_starter_refusals.py -v
    python -P scripts/tests/test_starter_refusals.py <TestCase.test_name>

    The starter procedure is Windows PowerShell 7 specific, as the guide says.
    A test whose host tool is absent prints SKIP with the reason and is
    recorded as skipped, never as a pass.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TESTS_DIR.parent.parent
STARTER_DOC = REPO_ROOT / "docs" / "consumer-starter-package.md"
ROUTE_B_CARD = REPO_ROOT / "docs" / "consumer-route-b-card.md"
VALIDATOR_TESTS = TESTS_DIR / "test_validator.py"

# The Route B card's three receipt representations and the install record line
# they must all agree on: the console P9 line, the saved record line, and the
# three read-only Select-String checks the card tells a reader to run against
# that saved line. The card is a checklist for a non-technical reader, so its
# numbers and its labels have to track the harness and the written record.
CARD_P9_LINE = re.compile(
    r"P9: rows=(\d+) serialized_bytes=(\d+) aggregate=([0-9a-f]{64})")
CARD_RECORD_LINE = re.compile(
    r"^[ \t]*`?- Rows: (\d+); serialized bytes: (\d+); aggregate: ([0-9a-f]{64})`?[ \t]*$",
    re.M)
CARD_RECORD_CHECKS = re.compile(
    r"Select-String -LiteralPath \$record -SimpleMatch '([^']+)'")
RECORD_RECEIPT = re.compile(
    r"^- Rows: (\d+); serialized bytes: (\d+); aggregate: ([0-9a-f]{64})$",
    re.M)

P1_HEADING = "### P1 "
P2_HEADING = "### P2 "
HARNESS_HEADING = "### 7.1 "
# One of the 21 installed skill directories in the 57-file package; P7 scans
# every one of them for eval material.
EVALS_SKILL = "project-orchestrator"
# P5 refuses this reference when the pinned source no longer carries it.
MISSING_REFERENCE = (
    ".claude/skills/scoped-approval-register/references/register-format.md")
OWNER_AUTHORIZATION = "I will make my own commits."


def _load_by_path(path: Path, module_name: str):
    """Load a file as a module; the starter helpers are not importable names."""
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# Do not leave __pycache__ beside the helper scripts. Running the helper as a
# module is the only way to reuse it under -P, and this suite is often run
# against a clean worktree.
sys.dont_write_bytecode = True
helper = _load_by_path(VALIDATOR_TESTS, "aegis_test_validator")


def _skip(reason: str) -> None:
    """Print the reason, then raise unittest's skip signal (never a pass)."""
    print(f"SKIP: {reason}", file=sys.stderr)
    raise unittest.SkipTest(reason)


def _files(root: Path) -> list[str]:
    """Return sorted path|kind|sha256 entries for every entry under root.

    A name-only list would let an in-place rewrite of a landmark pass as
    "nothing written"; the digest pins content as well as presence.
    """
    entries = []
    for item in root.rglob("*"):
        rel = item.relative_to(root).as_posix()
        if item.is_dir():
            entries.append(rel + "|dir|-")
        elif item.is_file():
            digest = hashlib.sha256(item.read_bytes()).hexdigest()
            entries.append(rel + "|file|" + digest)
        else:
            entries.append(rel + "|other|-")
    return sorted(entries)


def _remove_pinned_worktree(source: Path) -> None:
    """Remove the pinned worktree even when its index was left modified."""
    for args in (("worktree", "remove", "--force", str(source)),
                 ("worktree", "prune")):
        subprocess.run(
            ["git", "-C", str(REPO_ROOT)] + list(args),
            capture_output=True, text=True, encoding="utf-8",
            errors="replace",
        )


class TestShippedFiles(unittest.TestCase):
    """AR-1: each committed script is its published block plus one trailing LF."""

    @classmethod
    def setUpClass(cls):
        if not STARTER_DOC.is_file():
            raise AssertionError(
                f"the starter package page is missing: {STARTER_DOC}")
        cls.page = STARTER_DOC.read_text(encoding="utf-8")

    def test_files_equal_their_published_blocks(self):
        """AR-1/AR-2: file = block + LF, and the published row recomputes."""
        pairs = (
            ("scripts/consumer-install/install-mode.ps1", P2_HEADING, 0),
            ("scripts/consumer-install/install-starter.ps1", HARNESS_HEADING, 1),
        )
        rows = {}
        for line in self.page.split("\n"):
            stripped = line.strip()
            if not stripped.startswith("|"):
                continue
            cells = [cell.strip() for cell in stripped.strip("|").split("|")]
            if (len(cells) == 5 and cells[1].startswith(
                    "scripts/consumer-install/")
                    and cells[0].endswith(".ps1")):
                rows[cells[0]] = cells
        self.assertEqual(
            {"install-mode.ps1", "install-starter.ps1"}, set(rows),
            f"the published identity table rows are {sorted(rows)}")
        for rel, heading, ordinal in pairs:
            path = REPO_ROOT / rel
            self.assertTrue(path.is_file(), f"the shipped file is missing: {rel}")
            data = path.read_bytes()
            expected = helper._starter_fenced_block(
                self.page, heading, ordinal) + "\n"
            self.assertEqual(
                expected.encode("utf-8"), data,
                f"{rel} is not its page block body plus one LF")
            name = rel.rsplit("/", 1)[1]
            cells = rows[name]
            self.assertEqual(rel, cells[1],
                             f"{name} row names the wrong repository path")
            self.assertEqual(len(data), int(cells[2]),
                             f"{name} published bytes do not match the file")
            self.assertEqual(data.count(b"\n"), int(cells[3]),
                             f"{name} published LF count does not match the file")
            self.assertEqual(hashlib.sha256(data).hexdigest(), cells[4],
                             f"{name} published sha256 does not match the file")


class TestStarterRefusals(unittest.TestCase):
    """Run the published starter blocks and assert the refusal they must reach."""

    @classmethod
    def setUpClass(cls):
        if not STARTER_DOC.is_file():
            raise AssertionError(
                f"the starter package page is missing: {STARTER_DOC}")
        cls.page = STARTER_DOC.read_text(encoding="utf-8")

    def _pwsh(self) -> str:
        pwsh = helper._install_mode_pwsh()
        if pwsh is None:
            _skip("pwsh 7 is not available to run the published blocks")
        return pwsh

    def _harness_host(self) -> tuple[str, str]:
        pwsh = self._pwsh()
        if shutil.which("git") is None:
            _skip("git is required to build the pinned source and the git target")
        sh = helper._install_mode_sh()
        if sh is None:
            _skip("a POSIX sh is required by the published harness")
        return pwsh, sh

    def _published_harness(self, tmp: Path) -> tuple[Path, Path]:
        """Write the published P2 gate and 7.1 harness as child-process scripts."""
        gate_text = helper._starter_fenced_block(self.page, P2_HEADING)
        harness_text = helper._starter_fenced_block(self.page, HARNESS_HEADING, 1)
        self.assertIn("param(", gate_text, "the P2 section is not a runnable block")
        self.assertIn("Stop-Gate", gate_text, "the P2 block does not publish the gate")
        self.assertIn("$package = @(", harness_text,
                      "the 7.1 block does not publish the harness package list")
        self.assertIn("Stop-Step", harness_text,
                      "the 7.1 block does not publish the harness refusals")
        gate = tmp / "install-mode.ps1"
        gate.write_text(gate_text + "\n", encoding="utf-8", newline="\n")
        harness = tmp / "install-starter.ps1"
        harness.write_text(harness_text + "\n", encoding="utf-8", newline="\n")
        return gate, harness

    def _pinned_source(self, tmp: Path) -> Path:
        """Materialise the pinned commit as a detached worktree, or skip."""
        source, added = helper._starter_pinned_source(tmp)
        if added.returncode != 0:
            _remove_pinned_worktree(source)
            _skip(
                "the pinned commit %s is not in this clone's history: %s"
                % (helper.STARTER_PIN_COMMIT,
                   (added.stderr or added.stdout).strip()[:200]))
        return source

    def _assert_pin(self, source: Path, env) -> None:
        head = helper._install_mode_git(
            source, "rev-parse", "HEAD", env=env).stdout.strip()
        tree = helper._install_mode_git(
            source, "rev-parse", "HEAD^{tree}", env=env).stdout.strip()
        self.assertEqual(helper.STARTER_PIN_COMMIT, head,
                         "the fixture worktree is not at the pinned commit")
        self.assertEqual(helper.STARTER_PIN_TREE, tree,
                         "the fixture worktree is not at the pinned tree")

    def _run_harness(self, pwsh: str, sh: str, env, harness: Path, gate: Path,
                     source: Path, target: Path, record: Path):
        """Run the published harness as a child pwsh with an explicit gate."""
        return subprocess.run(
            [pwsh, "-NoProfile", "-File", str(harness),
             "-Src", str(source), "-Tgt", str(target), "-ModeGate", str(gate),
             "-Sh", sh, "-Mode", "human-only",
             "-OwnerAuthorization", OWNER_AUTHORIZATION,
             "-RecordPath", str(record)],
            env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=600,
        )

    def _card_check_hits(self, pwsh: str, tmp: Path, checks, record: Path,
                         tag: str) -> list[bool]:
        """Run each Route B card check against one record; one hit flag each.

        The check text is copied from the card verbatim, and the caller asserts
        it equals the published field, so a drifted card fails here instead of
        testing a private reimplementation of the reader's command.
        """
        hits = []
        for index, check in enumerate(checks):
            script = tmp / ("card-check-%s-%d.ps1" % (tag, index))
            literal = str(record).replace("'", "''")
            script.write_text(
                "$record = '" + literal + "'\n"
                "Select-String -LiteralPath $record -SimpleMatch '"
                + check.replace("'", "''") + "'\n",
                encoding="utf-8", newline="\n")
            proc = subprocess.run(
                [pwsh, "-NoProfile", "-File", str(script)],
                capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=120,
            )
            self.assertEqual(
                0, proc.returncode,
                "the card's check %d exited %d\nstderr: %s"
                % (index, proc.returncode, proc.stderr))
            hits.append(bool(proc.stdout.strip()))
        return hits

    def test_child_authorization_is_a_fixed_marker(self):
        """AC-I1: the P2 child receives a marker, never the owner's words."""
        rel = "scripts/consumer-install/install-starter.ps1"
        committed = (REPO_ROOT / rel).read_text(encoding="utf-8")
        published = helper._starter_fenced_block(self.page, HARNESS_HEADING, 1)
        for label, source in (
                ("committed file", committed),
                ("published block", published)):
            with self.subTest(source=label):
                spawns = [line for line in source.splitlines()
                          if re.search(r"&\s*\$pwshExe", line)]
                self.assertEqual(
                    1, len(spawns),
                    "the harness must have exactly one P2 child spawn: "
                    + repr(spawns))
                spawn = spawns[0]
                self.assertIn(
                    "-OwnerAuthorization $GateAuthorization", spawn,
                    "the P2 child spawn does not pass the marker variable: "
                    + spawn.strip())
                self.assertNotRegex(
                    source, r"-OwnerAuthorization\s+\$OwnerAuthorization",
                    "the owner's words are still forwarded to the P2 child")
                self.assertIn("'owner-authorization-stated'", source,
                              "the fixed marker literal is missing")
                marker_lines = [line for line in source.splitlines()
                                if "'owner-authorization-stated'" in line]
                self.assertEqual(
                    1, len(marker_lines),
                    "the marker literal must be assigned exactly once: "
                    + repr(marker_lines))
                self.assertIn("$GateAuthorization", marker_lines[0],
                              "the marker literal is not assigned to the "
                              "spawn's variable")
                self.assertIn("$OwnerAuthorization.Trim()", source,
                              "the marker is not guarded by the non-blank test")
                self.assertIn("$GateAuthorization = ''", source,
                              "a blank authorization must keep the empty value")

    def test_blank_owner_authorization_still_exits_43(self):
        """AC-I2: empty and whitespace-only authorizations still refuse at 43."""
        pwsh = self._pwsh()
        if shutil.which("git") is None:
            _skip("git is required to build the P2 gate fixture")
        with tempfile.TemporaryDirectory(prefix="aegis-item62-") as td:
            tmp = Path(td)
            env = helper._install_mode_env(tmp)
            gate, harness = self._published_harness(tmp)
            target = helper._install_mode_repo(
                tmp / "target", env,
                owner=helper.STARTER_SOLO, ident=helper.STARTER_SOLO)
            source = tmp / "empty-source"
            source.mkdir()
            for label, value in (("empty", ""), ("blank", "   ")):
                with self.subTest(authorization=label):
                    proc = subprocess.run(
                        [pwsh, "-NoProfile", "-File", str(harness),
                         "-Src", str(source), "-Tgt", str(target),
                         "-ModeGate", str(gate), "-Mode", "human-only",
                         "-OwnerAuthorization", value],
                        env=env, capture_output=True, text=True,
                        encoding="utf-8", errors="replace", timeout=300,
                    )
                    self.assertEqual(
                        43, proc.returncode,
                        "a %s authorization did not reach exit 43\n"
                        "stdout: %s\nstderr: %s"
                        % (label, proc.stdout, proc.stderr))
                    self.assertIn(
                        "owner authorization missing", proc.stderr,
                        "the gate did not name the missing authorization: "
                        + proc.stderr)
                    self.assertNotIn(
                        "P2: accepted", proc.stdout,
                        "a %s authorization was accepted" % label)

    def test_source_library_exits_40(self):
        """P1 (section 7, step 0): all four landmarks -> exit 40, no write."""
        pwsh = self._pwsh()
        block = helper._starter_fenced_block(self.page, P1_HEADING)
        self.assertIn("exit 40", block, "the published P1 block does not exit 40")
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            target = tmp / "target"
            (target / "docs").mkdir(parents=True)
            (target / "scripts").mkdir(parents=True)
            (target / "artifacts" / "audits").mkdir(parents=True)
            (target / "README.md").write_text(
                "# Project Aegis\n\nfixture\n", encoding="utf-8", newline="\n")
            (target / "docs" / "skills-catalog.md").write_text(
                "fixture\n", encoding="utf-8", newline="\n")
            (target / "scripts" / "validate-skills.py").write_text(
                "# fixture\n", encoding="utf-8", newline="\n")
            (target / "artifacts" / "audits" /
             "skill-contract-audit-baseline.json").write_text(
                "{}\n", encoding="utf-8", newline="\n")
            before = _files(target)
            self.assertEqual(4, len([e for e in before if "|file|" in e]),
                             f"the fixture must start with four files: {before}")

            script = tmp / "p1.ps1"
            script.write_text(block + "\n", encoding="utf-8", newline="\n")
            proc = subprocess.run(
                [pwsh, "-NoProfile", "-File", str(script)],
                cwd=str(target), capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=120,
            )
            output = proc.stdout + proc.stderr
            self.assertEqual(
                40, proc.returncode,
                f"P1 did not exit 40\nstdout: {proc.stdout}\nstderr: {proc.stderr}")
            self.assertIn("exit 40", output,
                          f"P1 did not name exit 40 in its output: {output!r}")
            after = _files(target)
            self.assertEqual(4, len([e for e in before if "|file|" in e]),
                             f"the target fixture is not four files: {before}")
            self.assertEqual(before, after,
                             f"P1 changed the target: {before} -> {after}")

    def test_missing_source_reference_exits_21(self):
        """7.1 harness: a deleted, assume-unchanged reference -> exit 21."""
        pwsh, sh = self._harness_host()
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            env = helper._install_mode_env(tmp)
            gate, harness = self._published_harness(tmp)
            source = self._pinned_source(tmp)
            try:
                self._assert_pin(source, env)
                reference = source / MISSING_REFERENCE
                self.assertTrue(
                    reference.is_file(),
                    f"the pinned source does not carry {MISSING_REFERENCE}")
                reference.unlink()
                hidden = helper._install_mode_git(
                    source, "update-index", "--assume-unchanged", "--",
                    MISSING_REFERENCE, env=env)
                self.assertEqual(
                    0, hidden.returncode,
                    "git update-index --assume-unchanged failed: "
                    + hidden.stderr)
                status = helper._install_mode_git(
                    source, "status", "--porcelain", env=env)
                self.assertEqual(
                    "", status.stdout.strip(),
                    "the fixture must hide the deletion from git status, "
                    "but status reported: " + status.stdout)

                target = helper._install_mode_repo(
                    tmp / "target", env,
                    owner=helper.STARTER_SOLO, ident=helper.STARTER_SOLO)
                record = target / "docs" / "consumer-install-record.md"
                proc = self._run_harness(
                    pwsh, sh, env, harness, gate, source, target, record)
                self.assertEqual(
                    21, proc.returncode,
                    "the missing reference was not refused at 21\n"
                    f"stdout: {proc.stdout}\nstderr: {proc.stderr}")
                self.assertIn("exit 21", proc.stderr,
                              f"stderr does not name exit 21: {proc.stderr!r}")
                self.assertIn("missing source file", proc.stderr,
                              f"stderr does not name the missing source file: "
                              f"{proc.stderr!r}")
                self.assertIn("register-format.md", proc.stderr,
                              f"stderr does not name the deleted reference: "
                              f"{proc.stderr!r}")
                self.assertFalse(record.exists(),
                                 "the harness wrote a record after a P5 refusal")
                self.assertEqual(
                    [], helper._install_mode_files(target),
                    "the harness wrote into the target after a P5 refusal")
            finally:
                _remove_pinned_worktree(source)

    def test_empty_evals_directory_exits_30(self):
        """P7 (section 7.1): an empty evals/ directory in a skill dir -> exit 30."""
        pwsh, sh = self._harness_host()
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            env = helper._install_mode_env(tmp)
            gate, harness = self._published_harness(tmp)
            source = self._pinned_source(tmp)
            try:
                self._assert_pin(source, env)
                target = helper._install_mode_repo(
                    tmp / "target", env,
                    owner=helper.STARTER_SOLO, ident=helper.STARTER_SOLO)
                evals_dir = (
                    target / ".claude" / "skills" / EVALS_SKILL / "evals")
                evals_dir.mkdir(parents=True)
                self.assertEqual(
                    [], list(evals_dir.iterdir()),
                    "the fixture evals directory must be empty: P5 enumerates "
                    "files only, so an empty directory passes it")

                record = target / "docs" / "consumer-install-record.md"
                proc = self._run_harness(
                    pwsh, sh, env, harness, gate, source, target, record)
                self.assertEqual(
                    30, proc.returncode,
                    "the empty evals directory was not refused at 30\n"
                    f"stdout: {proc.stdout}\nstderr: {proc.stderr}")
                self.assertIn("exit 30", proc.stderr,
                              f"stderr does not name exit 30: {proc.stderr!r}")
                self.assertIn("eval material present", proc.stderr,
                              f"stderr is not P7's eval refusal: {proc.stderr!r}")
                named = os.path.join(
                    ".claude", "skills", EVALS_SKILL, "evals")
                self.assertIn(
                    os.path.normcase(named), os.path.normcase(proc.stderr),
                    f"stderr does not name the evals directory {named}: "
                    f"{proc.stderr!r}")
                self.assertFalse(record.exists(),
                                 "the harness wrote a record after a P7 refusal")
            finally:
                _remove_pinned_worktree(source)


    def test_missing_sh_exits_1(self):
        """7.1 harness: a nonexistent -Sh -> exit 1 (prerequisite failure)."""
        pwsh = self._pwsh()
        if shutil.which("git") is None:
            _skip("git is required to build the pinned source and the git target")
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            env = helper._install_mode_env(tmp)
            gate, harness = self._published_harness(tmp)
            source = self._pinned_source(tmp)
            try:
                self._assert_pin(source, env)
                target = helper._install_mode_repo(
                    tmp / "target", env,
                    owner=helper.STARTER_SOLO, ident=helper.STARTER_SOLO)
                record = target / "docs" / "consumer-install-record.md"
                missing = tmp / "no-sh-here"
                self.assertFalse(missing.exists())
                proc = self._run_harness(
                    pwsh, str(missing), env, harness, gate, source,
                    target, record)
                self.assertEqual(
                    1, proc.returncode,
                    "the missing sh was not refused at 1\n"
                    f"stdout: {proc.stdout}\nstderr: {proc.stderr}")
                self.assertIn("exit 1", proc.stderr,
                              f"stderr does not name exit 1: {proc.stderr!r}")
                self.assertIn("no sh at", proc.stderr,
                              f"stderr is not the prerequisite refusal: {proc.stderr!r}")
                self.assertIn(
                    os.path.normcase(str(missing)),
                    os.path.normcase(proc.stderr),
                    f"stderr does not name the missing sh {missing}: "
                    f"{proc.stderr!r}")
                self.assertFalse(record.exists(),
                                 "the harness wrote a record after the exit-1 refusal")
            finally:
                _remove_pinned_worktree(source)

    def test_harness_refuses_source_library_exits_40(self):
        """7.1 harness step 0: all four landmarks -> exit 40 before the gate."""
        pwsh, sh = self._harness_host()
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            env = helper._install_mode_env(tmp)
            gate, harness = self._published_harness(tmp)
            source = self._pinned_source(tmp)
            try:
                self._assert_pin(source, env)

                library = helper._install_mode_repo(
                    tmp / "library", env,
                    owner=helper.STARTER_SOLO, ident=helper.STARTER_SOLO)
                (library / "docs").mkdir(parents=True)
                (library / "scripts").mkdir(parents=True)
                (library / "artifacts" / "audits").mkdir(parents=True)
                (library / "README.md").write_text(
                    "# Project Aegis\n\nfixture\n", encoding="utf-8",
                    newline="\n")
                (library / "docs" / "skills-catalog.md").write_text(
                    "fixture\n", encoding="utf-8", newline="\n")
                (library / "scripts" / "validate-skills.py").write_text(
                    "# fixture\n", encoding="utf-8", newline="\n")
                (library / "artifacts" / "audits" /
                 "skill-contract-audit-baseline.json").write_text(
                    "{}\n", encoding="utf-8", newline="\n")
                four_before = _files(library)
                four_record = library / "docs" / "consumer-install-record.md"
                # No -ModeGate and no -Sh are passed: if the mode gate ran
                # first this fixture would exit 43, so the 40 below proves the
                # role check runs before the gate and before sh resolution.
                four = subprocess.run(
                    [pwsh, "-NoProfile", "-File", str(harness),
                     "-Src", str(source), "-Tgt", str(library),
                     "-Mode", "human-only",
                     "-OwnerAuthorization", OWNER_AUTHORIZATION],
                    env=env, capture_output=True, text=True,
                    encoding="utf-8", errors="replace", timeout=600,
                )
                four_output = four.stdout + four.stderr
                self.assertEqual(
                    40, four.returncode,
                    "the four-landmark target was not refused at 40\n"
                    f"stdout: {four.stdout}\nstderr: {four.stderr}")
                self.assertIn(
                    "all four Project Aegis source-package landmarks",
                    four_output,
                    f"the refusal is not P1's message: {four_output!r}")
                self.assertIn("exit 40", four_output,
                              f"the refusal does not name exit 40: {four_output!r}")
                self.assertEqual(
                    four_before, _files(library),
                    "the role refusal changed the target")
                self.assertFalse(four_record.exists(),
                                 "the role refusal wrote a record")

            finally:
                _remove_pinned_worktree(source)

    def test_ambiguous_landmarks_exit_40(self):
        """7.1 harness step 0: a 1-3 landmark target is ambiguous -> exit 40."""
        pwsh, sh = self._harness_host()
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            env = helper._install_mode_env(tmp)
            gate, harness = self._published_harness(tmp)
            source = self._pinned_source(tmp)
            try:
                self._assert_pin(source, env)
                ambiguous = helper._install_mode_repo(
                    tmp / "ambiguous", env,
                    owner=helper.STARTER_SOLO, ident=helper.STARTER_SOLO)
                (ambiguous / "docs").mkdir(parents=True)
                (ambiguous / "docs" / "skills-catalog.md").write_text(
                    "fixture\n", encoding="utf-8", newline="\n")
                one_before = _files(ambiguous)
                one_record = (
                    ambiguous / "docs" / "consumer-install-record.md")
                one = self._run_harness(
                    pwsh, sh, env, harness, gate, source, ambiguous, one_record)
                one_output = one.stdout + one.stderr
                self.assertEqual(
                    40, one.returncode,
                    "the 1-3 landmark target was not refused at 40\n"
                    f"stdout: {one.stdout}\nstderr: {one.stderr}")
                self.assertIn(
                    "1 of the four Project Aegis source-package landmarks",
                    one_output,
                    f"the refusal does not name the count found: {one_output!r}")
                self.assertIn("ambiguous", one_output,
                              f"the refusal does not call it ambiguous: {one_output!r}")
                self.assertIn("docs/skills-catalog.md", one_output,
                              f"the refusal does not name the landmark found: "
                              f"{one_output!r}")
                self.assertEqual(
                    one_before, _files(ambiguous),
                    "the ambiguous refusal changed the target")
                self.assertFalse(one_record.exists(),
                                 "the ambiguous refusal wrote a record")
            finally:
                _remove_pinned_worktree(source)

    def test_sh_is_discovered_without_dash_sh(self):
        """7.1 harness: with -Sh omitted, the installed sh is discovered."""
        pwsh = self._pwsh()
        if shutil.which("git") is None:
            _skip("git is required to build the pinned source and the git target")
        if helper._install_mode_sh() is None:
            _skip("no POSIX sh is installed for discovery to find")
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            env = helper._install_mode_env(tmp)
            gate, harness = self._published_harness(tmp)
            source = self._pinned_source(tmp)
            try:
                self._assert_pin(source, env)
                target = helper._install_mode_repo(
                    tmp / "target", env,
                    owner=helper.STARTER_SOLO, ident=helper.STARTER_SOLO)
                record = target / "docs" / "consumer-install-record.md"
                # A PATH that carries git but no sh: the only candidate left is
                # the Git installation that owns git, which this host has (the
                # skip above proves it), so the run must reach P8.
                git = Path(shutil.which("git")).resolve()
                discovery_env = dict(env)
                discovery_env["PATH"] = str(git.parent)
                proc = subprocess.run(
                    [pwsh, "-NoProfile", "-File", str(harness),
                     "-Src", str(source), "-Tgt", str(target),
                     "-ModeGate", str(gate), "-Mode", "human-only",
                     "-OwnerAuthorization", OWNER_AUTHORIZATION,
                     "-RecordPath", str(record)],
                    env=discovery_env, capture_output=True, text=True,
                    encoding="utf-8", errors="replace", timeout=600,
                )
                p8 = [line for line in proc.stdout.splitlines()
                      if line.startswith("P8: ")]
                self.assertEqual(
                    0, proc.returncode,
                    "discovery did not find the installed sh\n"
                    f"stdout: {proc.stdout}\nstderr: {proc.stderr}")
                self.assertEqual(5, len(p8), proc.stdout)
                self.assertIn("P8: count_check=PASS", proc.stdout)
                self.assertTrue(record.is_file(),
                                "the discovered-sh install wrote no record")
            finally:
                _remove_pinned_worktree(source)

    def test_verify_mode_writes_nothing(self):
        """7.1 harness -Verify: five P8 lines, no write, no record."""
        pwsh, sh = self._harness_host()
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            env = helper._install_mode_env(tmp)
            gate, harness = self._published_harness(tmp)
            source = self._pinned_source(tmp)
            try:
                self._assert_pin(source, env)
                target = helper._install_mode_repo(
                    tmp / "target", env,
                    owner=helper.STARTER_SOLO, ident=helper.STARTER_SOLO)
                record = target / "docs" / "consumer-install-record.md"
                install = self._run_harness(
                    pwsh, sh, env, harness, gate, source, target, record)
                self.assertEqual(
                    0, install.returncode,
                    "the install that verify checks failed\n"
                    f"stdout: {install.stdout}\nstderr: {install.stderr}")
                self.assertTrue(record.is_file(),
                                "the install did not write its record")
                record_before = record.read_bytes()
                before = _files(target)

                verify = subprocess.run(
                    [pwsh, "-NoProfile", "-File", str(harness),
                     "-Src", str(source), "-Tgt", str(target), "-Verify"],
                    env=env, capture_output=True, text=True,
                    encoding="utf-8", errors="replace", timeout=600,
                )
                output = verify.stdout + verify.stderr
                self.assertEqual(
                    0, verify.returncode,
                    "verify did not exit 0\n"
                    f"stdout: {verify.stdout}\nstderr: {verify.stderr}")
                p8 = [line for line in verify.stdout.splitlines()
                      if line.startswith("P8: ")]
                self.assertEqual(5, len(p8), verify.stdout)
                self.assertIn("VERIFY: mode gate skipped", output)
                self.assertIn("VERIFY: read-only run complete", output)
                self.assertEqual(
                    before, _files(target),
                    "verify changed the target's bytes")
                self.assertEqual(
                    record_before, record.read_bytes(),
                    "verify changed the install record")

                refused_record = tmp / "verify-record.md"
                refused = subprocess.run(
                    [pwsh, "-NoProfile", "-File", str(harness),
                     "-Src", str(source), "-Tgt", str(target), "-Verify",
                     "-RecordPath", str(refused_record)],
                    env=env, capture_output=True, text=True,
                    encoding="utf-8", errors="replace", timeout=600,
                )
                self.assertEqual(
                    1, refused.returncode,
                    "verify accepted -RecordPath instead of refusing it\n"
                    f"stdout: {refused.stdout}\nstderr: {refused.stderr}")
                self.assertIn("verify writes no record", refused.stderr,
                              refused.stderr)
                self.assertFalse(
                    refused_record.exists(),
                    "verify wrote a record despite the refusal")

                # A junction at a package path must be refused read-only, not
                # followed: move the real directory aside and link it back, then
                # compare the inventory across the verify run.
                if sys.platform != "win32":
                    print("SKIP (sub-case): the junction fixture is Windows-only",
                          file=sys.stderr)
                else:
                    package_dir = target / "docs" / "paths"
                    real_dir = tmp / "real-paths"
                    os.rename(package_dir, real_dir)
                    created = subprocess.run(
                        ["cmd", "/c", "mklink", "/J", str(package_dir),
                         str(real_dir)],
                        capture_output=True, text=True,
                        encoding="utf-8", errors="replace", timeout=120,
                    )
                    if created.returncode != 0:
                        os.rename(real_dir, package_dir)
                        print("SKIP (sub-case): a directory junction could not "
                              "be created: "
                              + (created.stderr or created.stdout),
                              file=sys.stderr)
                    else:
                        try:
                            swapped = _files(target)
                            linked = subprocess.run(
                                [pwsh, "-NoProfile", "-File", str(harness),
                                 "-Src", str(source), "-Tgt", str(target),
                                 "-Verify"],
                                env=env, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=600,
                            )
                            self.assertEqual(
                                1, linked.returncode,
                                "verify did not refuse a junction at 1\n"
                                f"stdout: {linked.stdout}\nstderr: {linked.stderr}")
                            self.assertIn("reparse point", linked.stderr,
                                          linked.stderr)
                            self.assertIn("Junction", linked.stderr,
                                          linked.stderr)
                            self.assertIn(
                                os.path.normcase(os.path.join("docs", "paths")),
                                os.path.normcase(linked.stderr),
                                f"stderr does not name the junction: "
                                f"{linked.stderr!r}")
                            self.assertEqual(
                                swapped, _files(target),
                                "verify changed the target through the junction")
                        finally:
                            os.rmdir(package_dir)
                            os.rename(real_dir, package_dir)

                # An incomplete target is a P8 closure finding (30), not a P7
                # Get-ChildItem crash: remove one whole skill directory.
                shutil.rmtree(target / ".claude" / "skills" / EVALS_SKILL)
                after_removal = _files(target)
                incomplete = subprocess.run(
                    [pwsh, "-NoProfile", "-File", str(harness),
                     "-Src", str(source), "-Tgt", str(target), "-Verify"],
                    env=env, capture_output=True, text=True,
                    encoding="utf-8", errors="replace", timeout=600,
                )
                self.assertEqual(
                    30, incomplete.returncode,
                    "verify did not report an incomplete target at 30\n"
                    f"stdout: {incomplete.stdout}\nstderr: {incomplete.stderr}")
                self.assertIn("exit 30", incomplete.stderr,
                              incomplete.stderr)
                self.assertIn("missing", incomplete.stderr, incomplete.stderr)
                self.assertEqual(
                    after_removal, _files(target),
                    "the incomplete-target refusal changed the target")

                # R3-1: a reparse-point source path is a read-only 21, never a
                # followed hash in P8. A directory junction at tools/ keeps the
                # same bytes behind it.
                if sys.platform != "win32":
                    print("SKIP (sub-case): the source-junction fixture is "
                          "Windows-only", file=sys.stderr)
                else:
                    source_tools = source / "tools"
                    real_tools = tmp / "src-tools-real"
                    os.rename(source_tools, real_tools)
                    created = subprocess.run(
                        ["cmd", "/c", "mklink", "/J", str(source_tools),
                         str(real_tools)],
                        capture_output=True, text=True,
                        encoding="utf-8", errors="replace", timeout=120,
                    )
                    if created.returncode != 0:
                        os.rename(real_tools, source_tools)
                        print("SKIP (sub-case): a source junction could not be "
                              "created: "
                              + (created.stderr or created.stdout),
                              file=sys.stderr)
                    else:
                        try:
                            status = helper._install_mode_git(
                                source, "status", "--porcelain", env=env)
                            self.assertEqual(
                                "", status.stdout.strip(),
                                "the source-junction fixture must stay clean: "
                                + status.stdout)
                            before_src = _files(target)
                            source_link = subprocess.run(
                                [pwsh, "-NoProfile", "-File", str(harness),
                                 "-Src", str(source), "-Tgt", str(target),
                                 "-Verify"],
                                env=env, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=600,
                            )
                            self.assertEqual(
                                21, source_link.returncode,
                                "verify did not refuse a reparse source at 21\n"
                                f"stdout: {source_link.stdout}\n"
                                f"stderr: {source_link.stderr}")
                            self.assertIn("reparse-point source segment",
                                          source_link.stderr, source_link.stderr)
                            self.assertEqual(
                                before_src, _files(target),
                                "the source refusal changed the target")
                        finally:
                            os.rmdir(source_tools)
                            os.rename(real_tools, source_tools)

                # R3-1: a deleted, assume-unchanged source file is a documented
                # 21 before P8 hashes anything - never a raw Get-FileSha256 error.
                missing_source = source / MISSING_REFERENCE
                self.assertTrue(missing_source.is_file(),
                                f"the pinned source lacks {MISSING_REFERENCE}")
                missing_source.unlink()
                hidden_source = helper._install_mode_git(
                    source, "update-index", "--assume-unchanged", "--",
                    MISSING_REFERENCE, env=env)
                self.assertEqual(0, hidden_source.returncode,
                                 "git update-index --assume-unchanged failed: "
                                 + hidden_source.stderr)
                status = helper._install_mode_git(
                    source, "status", "--porcelain", env=env)
                self.assertEqual(
                    "", status.stdout.strip(),
                    "the missing-source fixture must hide the deletion")
                before_missing = _files(target)
                hidden_run = subprocess.run(
                    [pwsh, "-NoProfile", "-File", str(harness),
                     "-Src", str(source), "-Tgt", str(target), "-Verify"],
                    env=env, capture_output=True, text=True,
                    encoding="utf-8", errors="replace", timeout=600,
                )
                self.assertEqual(
                    21, hidden_run.returncode,
                    "verify did not refuse a missing source file at 21\n"
                    f"stdout: {hidden_run.stdout}\nstderr: {hidden_run.stderr}")
                self.assertIn("missing source file", hidden_run.stderr,
                              hidden_run.stderr)
                self.assertIn("exit 21", hidden_run.stderr, hidden_run.stderr)
                self.assertEqual(
                    before_missing, _files(target),
                    "the missing-source refusal changed the target")
            finally:
                _remove_pinned_worktree(source)

    def test_dangling_symbolic_link_destination_is_refused(self):
        """A dangling file symlink at a package leaf is a reparse refusal.

        Backlog item 62 recorded the file-symlink leaf as UNRUN because this
        host cannot create one without Administrator or Developer Mode. The
        test is kept so a host with that privilege proves the same attribute
        path the junction cases already prove; the refusal must be exit 23 in
        install mode and exit 1 in verify mode, with the target unchanged.
        """
        pwsh, sh = self._harness_host()
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            env = helper._install_mode_env(tmp)
            gate, harness = self._published_harness(tmp)
            source = self._pinned_source(tmp)
            try:
                self._assert_pin(source, env)
                target = helper._install_mode_repo(
                    tmp / "target", env,
                    owner=helper.STARTER_SOLO, ident=helper.STARTER_SOLO)
                record = target / "docs" / "consumer-install-record.md"
                first = self._run_harness(
                    pwsh, sh, env, harness, gate, source, target, record)
                self.assertEqual(
                    0, first.returncode,
                    "the install that the symlink case starts from failed\n"
                    f"stdout: {first.stdout}\nstderr: {first.stderr}")

                leaf = target / "docs" / "paths" / "get-audit-ready.md"
                real_leaf = tmp / "real-leaf.md"
                missing = tmp / "missing-symlink-target.md"
                self.assertFalse(
                    missing.exists(),
                    "the dangling symlink target already exists")
                os.replace(leaf, real_leaf)
                real_leaf_bytes = real_leaf.read_bytes()
                try:
                    os.symlink(missing, leaf)
                except (OSError, NotImplementedError) as exc:
                    os.replace(real_leaf, leaf)
                    _skip(
                        "UNRUN: this host cannot create a file symlink: "
                        + str(exc))
                try:
                    self.assertTrue(os.path.lexists(leaf))
                    self.assertFalse(
                        leaf.exists(), "the symlink target unexpectedly exists")
                    before = _files(target)

                    linked = self._run_harness(
                        pwsh, sh, env, harness, gate, source, target,
                        tmp / "linked-record.md")
                    self.assertEqual(
                        23, linked.returncode,
                        "install did not refuse a dangling symlink at 23\n"
                        f"stdout: {linked.stdout}\nstderr: {linked.stderr}")
                    self.assertIn("reparse point", linked.stderr)
                    self.assertIn(
                        os.path.normcase(os.path.join("docs", "paths")),
                        os.path.normcase(linked.stderr),
                        f"stderr does not name the leaf: {linked.stderr!r}")
                    self.assertEqual(
                        before, _files(target),
                        "the symlink refusal changed the target")
                    self.assertFalse(
                        (tmp / "linked-record.md").exists(),
                        "the symlink refusal wrote a record")
                    self.assertFalse(
                        missing.exists(),
                        "the symlink refusal created the dangling target")

                    verify = subprocess.run(
                        [pwsh, "-NoProfile", "-File", str(harness),
                         "-Src", str(source), "-Tgt", str(target), "-Verify"],
                        env=env, capture_output=True, text=True,
                        encoding="utf-8", errors="replace", timeout=600,
                    )
                    self.assertEqual(
                        1, verify.returncode,
                        "verify did not refuse a dangling symlink at 1\n"
                        f"stdout: {verify.stdout}\nstderr: {verify.stderr}")
                    self.assertIn("reparse point", verify.stderr)
                    self.assertEqual(
                        before, _files(target),
                        "verify changed the target through the symlink")
                    self.assertFalse(
                        missing.exists(),
                        "verify created the dangling target")
                    self.assertEqual(
                        real_leaf_bytes, real_leaf.read_bytes(),
                        "the refusal changed the real leaf behind the symlink")
                finally:
                    if os.path.lexists(leaf):
                        os.unlink(leaf)
                    os.replace(real_leaf, leaf)
            finally:
                _remove_pinned_worktree(source)

    def test_route_b_card_receipt_and_rejections(self):
        """The card and page bind to a real receipt; P8 gates the bytes.

        The Route B card tells a beginner to compare three fields of the saved
        install record: `Rows:`, `serialized bytes:` and `aggregate:`. If the
        card, the starter page, the harness or the written record drift, the
        checklist sends the reader to a false stop, so this test binds the
        card's console line, the page's saved record line and both sets of
        three read-only checks to one full install. It then changes one field
        of that saved record at a time (wrong rows, wrong serialized bytes,
        wrong aggregate) and proves exactly one card check stops matching while
        the other two still match. It also proves verify ignores a record that
        says `Rows: 56`, printing no `P9:` line. Finally it proves the harness's
        own gate: the aggregate comparison inside P8 exits 31 for each wrong
        expectation, with no `P9:` line. Verify mode is used for those three
        refusals so the valid record is never replaced; verify refuses
        `-RecordPath` and never reads the saved record.
        """
        if not ROUTE_B_CARD.is_file():
            self.fail(f"the Route B card is missing: {ROUTE_B_CARD}")
        if not STARTER_DOC.is_file():
            self.fail(f"the starter page is missing: {STARTER_DOC}")
        card = ROUTE_B_CARD.read_text(encoding="utf-8")
        page = STARTER_DOC.read_text(encoding="utf-8")
        published = (57, 7273,
                     "9982777ce54bdee2a2685437196333e7a4c9c2e56486c1163f236321616b2853")
        p9_line = CARD_P9_LINE.search(card)
        self.assertIsNotNone(
            p9_line, "the Route B card does not state the P9 console line")
        self.assertEqual(
            published,
            (int(p9_line.group(1)), int(p9_line.group(2)), p9_line.group(3)),
            "the Route B card's console P9 line is not the published one")
        record_lines = CARD_RECORD_LINE.findall(card)
        self.assertEqual(
            1, len(record_lines),
            "the Route B card must quote the saved record line exactly once")
        self.assertEqual(
            published,
            (int(record_lines[0][0]), int(record_lines[0][1]),
             record_lines[0][2]),
            "the Route B card's saved record line is not the published one")
        card_checks = CARD_RECORD_CHECKS.findall(card)
        self.assertEqual(
            ["- Rows: 57;", "serialized bytes: 7273;",
             "aggregate: " + published[2]], card_checks,
            "the Route B card must carry the three per-field read-only checks")
        for required in ("57 paths", "21 skills", "45 skill-directory",
                         "installed=57", "21/21", "36/36",
                         "P8 is the check", "P9 is the receipt",
                         "(matches the published value)",
                         "prints a matching line only when its own field matches",
                         "never opens the saved record",
                         "wrong rows, wrong serialized bytes or a wrong aggregate"):
            self.assertIn(required, card,
                          f"the Route B card no longer carries {required!r}")
        self.assertNotIn("check `rows=", card,
                         "the Route B card still carries the misleading rows= form")

        # The starter page is the normative procedure, so it must carry the
        # same record line, the same three checks and the same verify
        # statement as the card. Binding only the card is how the page's false
        # "-Verify output uses rows=" sentence passed the suite.
        page_record_lines = CARD_RECORD_LINE.findall(page)
        self.assertEqual(
            1, len(page_record_lines),
            "the starter page must quote the saved record line exactly once")
        self.assertEqual(
            published,
            (int(page_record_lines[0][0]), int(page_record_lines[0][1]),
             page_record_lines[0][2]),
            "the starter page's saved record line is not the published one")
        self.assertEqual(
            card_checks, CARD_RECORD_CHECKS.findall(page),
            "the starter page's per-field checks differ from the card's")
        page_flat = " ".join(page.split())
        for required in ("prints the five `P8:` lines and no `P9:` line",
                         "no `rows=` or `serialized_bytes=` field",
                         "prints a matching line only when its own field matches",
                         "never opens a saved record"):
            self.assertIn(required, page_flat,
                          f"the starter page no longer carries {required!r}")
        for stale in ("the `-Verify` output use `rows=`",
                      "The harness console and the `-Verify` output write",
                      "check `rows="):
            self.assertNotIn(stale, page_flat,
                             f"the starter page still carries {stale!r}")

        pwsh, sh = self._harness_host()
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            env = helper._install_mode_env(tmp)
            gate, harness = self._published_harness(tmp)
            source = self._pinned_source(tmp)
            try:
                self._assert_pin(source, env)
                target = helper._install_mode_repo(
                    tmp / "target", env,
                    owner=helper.STARTER_SOLO, ident=helper.STARTER_SOLO)
                record = target / "docs" / "consumer-install-record.md"
                install = self._run_harness(
                    pwsh, sh, env, harness, gate, source, target, record)
                self.assertEqual(
                    0, install.returncode,
                    "the install whose receipt the card describes failed\n"
                    f"stdout: {install.stdout}\nstderr: {install.stderr}")
                self.assertIn(
                    "P9: rows=57 serialized_bytes=7273 aggregate=" + published[2],
                    install.stdout, install.stdout)
                record_text = record.read_text(encoding="utf-8")
                written = RECORD_RECEIPT.search(record_text)
                self.assertIsNotNone(
                    written, "the install record lacks its Rows/serialized/aggregate line")
                record_receipt = (int(written.group(1)), int(written.group(2)),
                                   written.group(3))
                self.assertEqual(
                    published, record_receipt,
                    "the written install record is not the published receipt")
                self.assertEqual(
                    card_checks[0], "- Rows: %d;" % record_receipt[0],
                    "the card's Rows: check does not bind the saved record")
                self.assertEqual(
                    card_checks[1],
                    "serialized bytes: %d;" % record_receipt[1],
                    "the card's serialized-bytes check does not bind the saved record")
                self.assertEqual(
                    card_checks[2], "aggregate: " + record_receipt[2],
                    "the card's aggregate check does not bind the saved record")
                print(f"saved record line: {written.group(0)}", flush=True)

                # The card's three per-field checks, run against the saved
                # record. One field changes at a time, so exactly one check must
                # stop matching while the other two still match; verify is not
                # involved, because verify never opens the record.
                record_raw = record.read_bytes().decode("utf-8")
                self.assertEqual(
                    [True, True, True],
                    self._card_check_hits(pwsh, tmp, card_checks, record, "valid"),
                    "the card's checks do not accept the saved record")

                # The page's central warning: a saved record that says Rows: 56
                # still leaves verify at exit 0, because verify never opens it.
                corrupted_text, count = re.subn(
                    r"(?m)^- Rows: \d+;", "- Rows: 56;", record_raw)
                self.assertEqual(
                    1, count, "the saved record did not carry one Rows: field")
                record.write_bytes(corrupted_text.encode("utf-8"))
                corrupted_before = record.read_bytes()
                try:
                    corrupted_verify = subprocess.run(
                        [pwsh, "-NoProfile", "-File", str(harness),
                         "-Src", str(source), "-Tgt", str(target), "-Verify"],
                        env=env, capture_output=True, text=True,
                        encoding="utf-8", errors="replace", timeout=600,
                    )
                    corrupted_after = record.read_bytes()
                finally:
                    record.write_bytes(record_raw.encode("utf-8"))
                self.assertEqual(
                    0, corrupted_verify.returncode,
                    "verify did not ignore a saved record that says Rows: 56\n"
                    f"stdout: {corrupted_verify.stdout}\n"
                    f"stderr: {corrupted_verify.stderr}")
                corrupted_p8 = [
                    line for line in corrupted_verify.stdout.splitlines()
                    if line.startswith("P8: ")]
                self.assertEqual(5, len(corrupted_p8), corrupted_verify.stdout)
                self.assertNotIn("P9:", corrupted_verify.stdout,
                                 corrupted_verify.stdout)
                self.assertNotIn("rows=", corrupted_verify.stdout,
                                 corrupted_verify.stdout)
                self.assertNotIn("serialized_bytes=", corrupted_verify.stdout,
                                 corrupted_verify.stdout)
                self.assertEqual(
                    corrupted_before, corrupted_after,
                    "verify changed the saved record that says Rows: 56")

                record_fields = (
                    ("wrong rows", r"(?m)^- Rows: \d+;", "- Rows: 56;",
                     (56, 7273, published[2]), [False, True, True]),
                    ("wrong serialized bytes", r"serialized bytes: \d+;",
                     "serialized bytes: 7272;", (57, 7272, published[2]),
                     [True, False, True]),
                    ("wrong aggregate", published[2], "0" * 64,
                     (57, 7273, "0" * 64), [True, True, False]),
                )
                for index, (label, pattern, replacement, fields,
                            expected_hits) in enumerate(record_fields):
                    with self.subTest(record_case=label):
                        mutated_text, count = re.subn(
                            pattern, replacement, record_raw)
                        self.assertEqual(
                            1, count,
                            f"the saved record did not carry exactly one {label} field")
                        parsed = RECORD_RECEIPT.search(
                            mutated_text.replace("\r\n", "\n"))
                        self.assertIsNotNone(
                            parsed, "the %s fixture lost its receipt line" % label)
                        self.assertEqual(
                            fields,
                            (int(parsed.group(1)), int(parsed.group(2)),
                             parsed.group(3)),
                            f"the {label} fixture did not change exactly one field")
                        mutated_record = tmp / ("saved-record-%d.md" % index)
                        mutated_record.write_bytes(mutated_text.encode("utf-8"))
                        self.assertEqual(
                            expected_hits,
                            self._card_check_hits(
                                pwsh, tmp, card_checks, mutated_record,
                                "mutated-%d" % index),
                            f"the card's checks did not isolate {label}")
                        print(
                            "ok: saved record with %s matched %d of 3 card checks"
                            % (label, sum(expected_hits)), flush=True)

                # The harness's own gate. Each mutation changes one published
                # expectation; the installed tree and its saved record stay
                # valid, so the only reason to stop is the value the aggregate
                # comparison inside P8 computes from the installed bytes.
                harness_text = harness.read_text(encoding="utf-8")
                self.assertIn(
                    "-RecordPath is not allowed with -Verify", harness_text,
                    "the harness no longer refuses -RecordPath with -Verify")
                record_before = record.read_bytes()
                target_before = _files(target)
                cases = (
                    ("wrong rows",
                     r"(?m)^\$AggRows\s*=\s*\d+$",
                     "$AggRows   = 56",
                     "aggregate rows: 57, expected 56"),
                    ("wrong serialized bytes",
                     r"(?m)^\$AggBytes\s*=\s*\d+$",
                     "$AggBytes  = 7272",
                     "serialized bytes: 7273, expected 7272"),
                    ("wrong aggregate",
                     r"(?m)^\$AggSha\s*=\s*'[0-9a-f]{64}'$",
                     "$AggSha    = '" + "0" * 64 + "'",
                     "does not match the published"),
                )
                for index, (label, pattern, replacement, expected) in enumerate(cases):
                    with self.subTest(case=label):
                        mutated_text, count = re.subn(
                            pattern, replacement, harness_text)
                        self.assertEqual(
                            1, count,
                            f"the {label} fixture did not mutate exactly one constant")
                        mutated = tmp / ("install-starter-%d.ps1" % index)
                        mutated.write_text(mutated_text, encoding="utf-8",
                                           newline="\n")
                        verify = subprocess.run(
                            [pwsh, "-NoProfile", "-File", str(mutated),
                             "-Src", str(source), "-Tgt", str(target), "-Verify"],
                            env=env, capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=600,
                        )
                        self.assertEqual(
                            31, verify.returncode,
                            f"the {label} case was not refused at 31\n"
                            f"stdout: {verify.stdout}\nstderr: {verify.stderr}")
                        self.assertIn("exit 31", verify.stderr, verify.stderr)
                        self.assertIn(expected, verify.stderr, verify.stderr)
                        self.assertNotIn("P9:", verify.stdout, verify.stdout)
                        self.assertEqual(
                            record_before, record.read_bytes(),
                            f"the {label} refusal changed the saved record")
                        self.assertEqual(
                            target_before, _files(target),
                            f"the {label} refusal changed the installed tree")
                        print(
                            f"ok: {label} installed-byte mismatch refused at 31 "
                            f"({expected})", flush=True)
            finally:
                _remove_pinned_worktree(source)

    def test_record_states_both_commits_and_ancestry(self):
        """7.1 harness P9/E4: the record states both commits; ancestry is proved."""
        pwsh, sh = self._harness_host()
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            env = helper._install_mode_env(tmp)
            gate, harness = self._published_harness(tmp)
            source = self._pinned_source(tmp)
            try:
                self._assert_pin(source, env)
                target = helper._install_mode_repo(
                    tmp / "target", env,
                    owner=helper.STARTER_SOLO, ident=helper.STARTER_SOLO)
                # R3-2: a substituted gate is refused before it runs, at exit 1.
                tampered = tmp / "install-mode-tampered.ps1"
                tampered.write_bytes(gate.read_bytes() + b"# tampered\n")
                tampered_record = tmp / "tampered-record.md"
                refused_gate = subprocess.run(
                    [pwsh, "-NoProfile", "-File", str(harness),
                     "-Src", str(source), "-Tgt", str(target),
                     "-ModeGate", str(tampered), "-Mode", "human-only",
                     "-OwnerAuthorization", OWNER_AUTHORIZATION,
                     "-RecordPath", str(tampered_record)],
                    env=env, capture_output=True, text=True,
                    encoding="utf-8", errors="replace", timeout=600,
                )
                self.assertEqual(
                    1, refused_gate.returncode,
                    "a substituted -ModeGate was not refused at 1\n"
                    f"stdout: {refused_gate.stdout}\nstderr: {refused_gate.stderr}")
                self.assertIn("-ModeGate is not the published install-mode.ps1",
                              refused_gate.stderr, refused_gate.stderr)
                self.assertFalse(tampered_record.exists(),
                                 "the gate refusal wrote a record")

                record = target / "docs" / "consumer-install-record.md"
                install = self._run_harness(
                    pwsh, sh, env, harness, gate, source, target, record)
                self.assertEqual(
                    0, install.returncode,
                    "the install did not complete\n"
                    f"stdout: {install.stdout}\nstderr: {install.stderr}")
                record_text = record.read_text(encoding="utf-8")
                manifest = json.loads(
                    (source / "tools" / "skills-manifest.json").read_text(
                        encoding="utf-8"))
                manifest_revision = manifest["source_revision"]
                self.assertIn("Manifest source revision:", record_text)
                self.assertIn("names an earlier commit by design", record_text)
                self.assertIn(helper.STARTER_PIN_COMMIT, record_text)
                self.assertIn(manifest_revision, record_text,
                              "the record does not name the manifest revision")

                listing = helper._install_mode_git(
                    source, "rev-list", "--all", "--not", "HEAD",
                    env=env).stdout.split()
                self.assertTrue(
                    listing,
                    "the fixture has no non-ancestor commit to name")
                non_ancestor = listing[0]
                manifest_path = source / "tools" / "skills-manifest.json"
                manifest_text = manifest_path.read_text(encoding="utf-8")
                revised = re.sub(
                    r'("source_revision"\s*:\s*")[0-9a-f]{40}(")',
                    r"\g<1>" + non_ancestor + r"\g<2>",
                    manifest_text, count=1)
                self.assertNotEqual(
                    manifest_text, revised,
                    "the fixture manifest does not carry a source_revision")
                manifest_path.write_text(revised, encoding="utf-8",
                                         newline="\n")
                hidden = helper._install_mode_git(
                    source, "update-index", "--assume-unchanged", "--",
                    "tools/skills-manifest.json", env=env)
                self.assertEqual(
                    0, hidden.returncode,
                    "git update-index --assume-unchanged failed: "
                    + hidden.stderr)
                status = helper._install_mode_git(
                    source, "status", "--porcelain", env=env)
                self.assertEqual(
                    "", status.stdout.strip(),
                    "the fixture must hide the manifest edit from git status")

                before = _files(target)
                verify = subprocess.run(
                    [pwsh, "-NoProfile", "-File", str(harness),
                     "-Src", str(source), "-Tgt", str(target), "-Verify"],
                    env=env, capture_output=True, text=True,
                    encoding="utf-8", errors="replace", timeout=600,
                )
                self.assertEqual(
                    31, verify.returncode,
                    "a non-ancestor manifest revision was not refused at 31\n"
                    f"stdout: {verify.stdout}\nstderr: {verify.stderr}")
                self.assertIn("not an ancestor", verify.stderr,
                              verify.stderr)
                self.assertIn(non_ancestor, verify.stderr, verify.stderr)
                self.assertIn(helper.STARTER_PIN_COMMIT, verify.stderr,
                              verify.stderr)
                self.assertEqual(
                    before, _files(target),
                    "the ancestry refusal changed the target's bytes")
            finally:
                _remove_pinned_worktree(source)


class TestSiblingClosure(unittest.TestCase):
    """Prove exit 32 is unreachable while the published corpus is closed.

    Exit 32 fires only when a packaged skill file references a sibling
    '../<name>/SKILL.md' that the installed target lacks. The pins verify the
    target byte-for-byte against the pinned source, so if every reference in
    the source resolves to one of the 21 packaged skills, the target cannot
    be missing any referenced sibling. This class asserts that closure, the
    ordering that makes 32 the last gate, and that the check is not vacuous.
    """

    @classmethod
    def setUpClass(cls):
        if not STARTER_DOC.is_file():
            raise AssertionError(
                f"the starter package page is missing: {STARTER_DOC}")
        page = STARTER_DOC.read_text(encoding="utf-8")
        cls.block = helper._starter_fenced_block(page, HARNESS_HEADING, 1)
        match = re.search(
            r"\$package\s*=\s*@\((.*?)\n\s*\)", cls.block, re.S)
        if match is None:
            raise AssertionError(
                "the 7.1 block does not publish the harness package list")
        cls.package = re.findall(r"'([^']+)'", match.group(1))
        cls.skill_names = sorted({
            entry.split('/')[2]
            for entry in cls.package
            if entry.startswith(".claude/skills/")
            and len(entry.split('/')) > 2
        })
        cls.skill_files = [
            entry for entry in cls.package
            if entry.startswith(".claude/skills/")
        ]
        cls.source = None
        if shutil.which("git") is None:
            _skip("git is required to materialise the pinned source")
        cls._tmp = tempfile.mkdtemp(prefix="aegis-code32-")
        source, added = helper._starter_pinned_source(Path(cls._tmp))
        if added.returncode != 0:
            _remove_pinned_worktree(source)
            _skip(
                "the pinned commit %s is not in this clone's history: %s"
                % (helper.STARTER_PIN_COMMIT,
                   (added.stderr or added.stdout).strip()[:200]))
        cls.source = source

    @classmethod
    def tearDownClass(cls):
        if getattr(cls, "source", None) is not None:
            _remove_pinned_worktree(cls.source)
        shutil.rmtree(getattr(cls, "_tmp", ""), ignore_errors=True)

    @staticmethod
    def _references(text: str) -> list[str]:
        return re.findall(r"\.\./([a-z0-9-]+)/SKILL\.md", text)

    @staticmethod
    def _closure_violations(
            references: dict[str, list[str]], available: set[str],
    ) -> list[str]:
        violations = []
        for rel, targets in sorted(references.items()):
            for target in targets:
                if target not in available:
                    violations.append(f"{rel} references {target}/SKILL.md")
        return violations

    def test_packages_twenty_one_skills_over_forty_five_files(self):
        self.assertEqual(21, len(self.skill_names), self.skill_names)
        self.assertEqual(45, len(self.skill_files), self.skill_files)

    def test_corpus_is_closed(self):
        self.assertIsNotNone(self.source)
        references: dict[str, list[str]] = {}
        for rel in self.skill_files:
            path = self.source / rel
            self.assertTrue(path.is_file(), f"the pinned source lacks {rel}")
            found = self._references(path.read_text(encoding="utf-8"))
            if found:
                references[rel] = found
        total = sum(len(items) for items in references.values())
        self.assertGreaterEqual(total, 5, references)
        self.assertEqual(
            [], self._closure_violations(references, set(self.skill_names)),
            "a packaged skill references an uninstalled sibling; exit 32 "
            "would then be reachable")

    def test_mutation_detects_a_broken_corpus(self):
        references = {
            ".claude/skills/project-orchestrator/SKILL.md":
                ["requirements-gathering-facilitator"],
        }
        available = set(self.skill_names) - {"requirements-gathering-facilitator"}
        violations = self._closure_violations(references, available)
        self.assertEqual(1, len(violations), violations)
        self.assertIn("requirements-gathering-facilitator", violations[0])

    def test_exit_32_follows_the_aggregate_and_the_pins(self):
        marker_32 = self.block.index("Stop-Step 32")
        marker_aggregate = self.block.index('Stop-Step 31 "aggregate')
        marker_pins = self.block.index('Stop-Step 31 "pin counts')
        self.assertGreater(marker_32, marker_aggregate,
                           "exit 32 precedes the aggregate gate")
        self.assertGreater(marker_32, marker_pins,
                           "exit 32 precedes the pin-count check")


if __name__ == "__main__":
    unittest.main(verbosity=2)
