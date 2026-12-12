#!/usr/bin/env python3
"""Executable test for the README's existing-product Step 1 blocks.

WHY THIS EXISTS
    README.md tells a reader who already has a product folder to prove the
    folder is the repository root, in two places: under "Start here" and under
    "How to use this". Both blocks are published prose, so a later edit could
    disarm either proof without a test noticing. Two false-OK vectors were
    reproduced at 65f7243a: a window with GIT_DIR pointing at a different real
    repository, and a git program that reports a work tree and an empty prefix
    for a folder that holds no .git entry. Both blocks printed
    "OK: this folder is the repository root." for a folder that is not the
    repository root. This module runs the published blocks and pins the stops
    that close those vectors.

WHAT IT CHECKS
    - exactly two existing-folder blocks are published (the third fenced
      powershell block that mentions the placeholder is the copy block, which
      does not carry the Set-Location placeholder line);
    - both blocks stop before Set-Location when GIT_DIR or GIT_WORK_TREE is
      set, including when the target folder cannot be opened at all (a guard
      placed after Set-Location would print the folder stop instead);
    - both blocks refuse a folder that Git reports as the root while it holds
      no .git entry, using an independent lying-git shim;
    - a normal git init root, a linked worktree (.git is a file) and a
      git init --separate-git-dir checkout still print OK, so the .git
      requirement is not a blanket false stop;
    - both "If the block stops" lists name both new stops with their next
      action, and the literals in the blocks, the lists and this test agree.

HOW IT RUNS
    Each block is extracted from README.md (never from a copy), dedented by its
    fence indentation, has its placeholder Set-Location path replaced with a
    temporary fixture path, is written to a temporary .ps1 file and is run as a
    child pwsh process. Negative output is asserted as well as the stop literal.

RUN
    python -P scripts/tests/test_readme_step1_git_dir.py
    python -P scripts/tests/test_readme_step1_git_dir.py -v

UNRUN
    These blocks are the Windows PowerShell 7 text the README publishes. No
    macOS or Linux PowerShell run and no browser render of the README was made.
    A host without pwsh 7 or git prints SKIP with the reason and is recorded as
    skipped, never as a pass.
"""
from __future__ import annotations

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
README = REPO_ROOT / "README.md"

FENCE = chr(96) * 3
PLACEHOLDER = "Set-Location -LiteralPath 'C:\\path\\to\\your-product'"
STOP_GIT_DIR = "STOP: GIT_DIR or GIT_WORK_TREE is set in this window."
STOP_NO_DOT_GIT = (
    "STOP: this folder is the root Git reports, but it has no .git entry.")
STOP_NOT_OPENED = "STOP: this folder cannot be opened."
STOP_OK = "OK: this folder is the repository root."
STOP_LIST_OPENER = "**If the block stops:**"
NEW_ONE_HEADING = "**If you are starting a new one:**"


def _skip(reason: str) -> None:
    """Print the reason, then raise unittest's skip signal (never a pass)."""
    print("SKIP: " + reason, file=sys.stderr)
    raise unittest.SkipTest(reason)


def _fenced_powershell(text: str) -> list[str]:
    """Return every powershell fenced block, dedented by its fence indent."""
    blocks = []
    current = None
    indent = ""
    is_powershell = False
    for line in text.split("\n"):
        stripped = line.lstrip(" ")
        if stripped.startswith(FENCE):
            if current is None:
                indent = line[:len(line) - len(stripped)]
                current = []
                is_powershell = stripped.strip() == FENCE + "powershell"
            else:
                if is_powershell:
                    blocks.append("\n".join(
                        (item[len(indent):] if item.startswith(indent) else item)
                        for item in current))
                current = None
        elif current is not None:
            current.append(line)
    return blocks


def _existing_folder_blocks(text: str) -> list[str]:
    """The Step 1 blocks are the ones carrying the Set-Location placeholder."""
    return [block for block in _fenced_powershell(text)
            if PLACEHOLDER in block]


def _stop_lists(text: str) -> list[str]:
    """Return each "If the block stops" list, bounded by the next section."""
    lists = []
    for match in re.finditer(re.escape(STOP_LIST_OPENER), text):
        start = match.end()
        end = text.find(NEW_ONE_HEADING, start)
        if end == -1:
            raise AssertionError("no section follows a stop list")
        lists.append(text[start:end])
    return lists


def _ps_literal(value: Path | str) -> str:
    """Render a path as a single-quoted PowerShell literal."""
    return "'" + str(value).replace("'", "''") + "'"


def _render(block: str, target: Path) -> str:
    """Bind the block's placeholder to a fixture path."""
    return block.replace(
        PLACEHOLDER, "Set-Location -LiteralPath " + _ps_literal(target))


def _run_ps(pwsh: str, body: str, scripts: Path, tag: str, cwd: Path,
            env) -> subprocess.CompletedProcess:
    path = scripts / (tag + ".ps1")
    path.write_text(body + "\n", encoding="utf-8", newline="\n")
    return subprocess.run(
        [pwsh, "-NoProfile", "-File", str(path)],
        cwd=str(cwd), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=300)


def _git(args, cwd: Path, env) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(cwd)] + list(args), env=env,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=120)


class TestReadmeStep1GitDir(unittest.TestCase):
    """Run the published existing-product Step 1 blocks as child pwsh."""

    @classmethod
    def setUpClass(cls):
        if not README.is_file():
            raise AssertionError("README.md is missing: " + str(README))
        cls.text = README.read_text(encoding="utf-8")
        cls.blocks = _existing_folder_blocks(cls.text)
        cls.lists = _stop_lists(cls.text)

    def _pwsh(self) -> str:
        pwsh = shutil.which("pwsh")
        if pwsh is None:
            _skip("pwsh 7 is not available to run the README blocks")
        return pwsh

    def _git_available(self) -> str:
        git = shutil.which("git")
        if git is None:
            _skip("git is required to build the README block fixtures")
        return git

    def _clean_env(self) -> dict:
        env = dict(os.environ)
        env.pop("GIT_DIR", None)
        env.pop("GIT_WORK_TREE", None)
        return env

    def _other_repo(self, root: Path, env) -> Path:
        """A real repository that GIT_DIR can point Git at."""
        other = root / "other-repo"
        created = subprocess.run(
            ["git", "init", "-q", str(other)], env=env, capture_output=True,
            text=True, encoding="utf-8", errors="replace", timeout=120)
        self.assertEqual(0, created.returncode,
                         "git init failed: " + created.stderr)
        return other

    def test_two_existing_folder_blocks_only(self):
        """AC-R5: exactly two such blocks, both carrying both stops."""
        self.assertEqual(
            2, len(self.blocks),
            "README publishes %d existing-folder blocks, expected 2"
            % len(self.blocks))
        # The two copies are the same code; only the fence indentation differs.
        self.assertEqual(self.blocks[0], self.blocks[1],
                         "the two existing-folder blocks have drifted apart")
        for index, block in enumerate(self.blocks, start=1):
            with self.subTest(block=index):
                self.assertIn(STOP_GIT_DIR, block,
                              "the block does not stop on GIT_DIR")
                self.assertIn(STOP_NO_DOT_GIT, block,
                              "the block does not require a .git entry")
                self.assertIn(STOP_OK, block,
                              "the block does not print the OK line")

    def test_git_dir_guard_precedes_set_location_in_source(self):
        """AC-R1/F3: the guard's source position is before Set-Location."""
        for index, block in enumerate(self.blocks, start=1):
            with self.subTest(block=index):
                guard = block.find(
                    "if ($env:GIT_DIR -or $env:GIT_WORK_TREE)")
                locate = block.find(PLACEHOLDER)
                self.assertNotEqual(-1, guard, "the GIT_DIR guard is missing")
                self.assertNotEqual(-1, locate, "the Set-Location line is missing")
                self.assertLess(
                    guard, locate,
                    "the GIT_DIR guard is not before Set-Location")

    def test_stop_lists_name_both_new_stops(self):
        """AC-R4: both prose lists document both stops and their next action."""
        self.assertEqual(
            2, len(self.lists),
            "README publishes %d \"If the block stops\" lists, expected 2"
            % len(self.lists))
        for index, text in enumerate(self.lists, start=1):
            with self.subTest(list=index):
                self.assertIn(STOP_GIT_DIR, text,
                              "the stop list does not explain the GIT_DIR stop")
                self.assertIn(STOP_NO_DOT_GIT, text,
                              "the stop list does not explain the .git stop")
                self.assertIn("then run the block again", text,
                              "the stop list gives no next action")

    def test_git_dir_override_stops_both_blocks(self):
        """AC-R1: plain folder + GIT_DIR -> the GIT_DIR stop, never OK."""
        pwsh = self._pwsh()
        self._git_available()
        with tempfile.TemporaryDirectory(prefix="aegis-item62-") as td:
            root = Path(td)
            scripts = root / "scripts"
            scripts.mkdir()
            plain = root / "plain"
            plain.mkdir()
            env = self._clean_env()
            other = self._other_repo(root, env)
            env["GIT_DIR"] = str(other / ".git")
            for index, block in enumerate(self.blocks, start=1):
                proc = _run_ps(pwsh, _render(block, plain), scripts,
                               "git-dir-%d" % index, plain, env)
                output = proc.stdout + proc.stderr
                with self.subTest(block=index):
                    self.assertIn(
                        STOP_GIT_DIR, output,
                        "the block did not stop on GIT_DIR\n"
                        "stdout: " + proc.stdout + "\nstderr: " + proc.stderr)
                    self.assertNotIn(STOP_OK, proc.stdout,
                                     "the block printed OK for a folder that is "
                                     "not the repository root")

    def test_git_dir_stop_occurs_before_set_location(self):
        """AC-R1/F3: with an unopenable target, the GIT_DIR stop still wins."""
        pwsh = self._pwsh()
        self._git_available()
        with tempfile.TemporaryDirectory(prefix="aegis-item62-") as td:
            root = Path(td)
            scripts = root / "scripts"
            scripts.mkdir()
            missing = root / "folder-that-does-not-exist"
            env = self._clean_env()
            other = self._other_repo(root, env)
            env["GIT_DIR"] = str(other / ".git")
            for index, block in enumerate(self.blocks, start=1):
                proc = _run_ps(pwsh, _render(block, missing), scripts,
                               "order-%d" % index, root, env)
                output = proc.stdout + proc.stderr
                with self.subTest(block=index):
                    self.assertIn(
                        STOP_GIT_DIR, output,
                        "the unopenable target did not reach the GIT_DIR stop\n"
                        "stdout: " + proc.stdout + "\nstderr: " + proc.stderr)
                    self.assertNotIn(
                        STOP_NOT_OPENED, proc.stdout,
                        "Set-Location ran before the GIT_DIR guard")

    def test_lying_git_without_dot_git_stops_both_blocks(self):
        """AC-R2: a git that reports a root must not prove a folder with no .git."""
        pwsh = self._pwsh()
        self._git_available()
        with tempfile.TemporaryDirectory(prefix="aegis-item62-") as td:
            root = Path(td)
            scripts = root / "scripts"
            scripts.mkdir()
            plain = root / "plain"
            plain.mkdir()
            shim = root / "shim"
            shim.mkdir()
            (shim / "git.cmd").write_text(
                "@echo off\r\n"
                "if \"%~1\"==\"--version\" (echo git version 2.99.0& exit /b 0)\r\n"
                "if \"%~2\"==\"--is-inside-work-tree\" (echo true& exit /b 0)\r\n"
                "if \"%~2\"==\"--show-prefix\" (exit /b 0)\r\n"
                "exit /b 1\r\n",
                encoding="ascii", newline="")
            env = self._clean_env()
            env["PATH"] = str(shim) + os.pathsep + env.get("PATH", "")
            for index, block in enumerate(self.blocks, start=1):
                proc = _run_ps(pwsh, _render(block, plain), scripts,
                               "lie-%d" % index, plain, env)
                output = proc.stdout + proc.stderr
                with self.subTest(block=index):
                    self.assertIn(
                        STOP_NO_DOT_GIT, output,
                        "the block accepted a root with no .git entry\n"
                        "stdout: " + proc.stdout + "\nstderr: " + proc.stderr)
                    self.assertNotIn(STOP_OK, proc.stdout,
                                     "the block printed OK for a folder with "
                                     "no .git entry")

    def test_no_false_stops_for_real_roots(self):
        """AC-R3: normal, linked-worktree and separate-git-dir roots print OK."""
        pwsh = self._pwsh()
        self._git_available()
        with tempfile.TemporaryDirectory(prefix="aegis-item62-") as td:
            root = Path(td)
            scripts = root / "scripts"
            scripts.mkdir()
            env = self._clean_env()
            env["GIT_AUTHOR_NAME"] = "Readme Fixture"
            env["GIT_AUTHOR_EMAIL"] = "readme-fixture@example.invalid"
            env["GIT_COMMITTER_NAME"] = "Readme Fixture"
            env["GIT_COMMITTER_EMAIL"] = "readme-fixture@example.invalid"

            normal = root / "normal"
            self.assertEqual(0, subprocess.run(
                ["git", "init", "-q", str(normal)], env=env,
                capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=120).returncode)
            commit = _git(["commit", "--allow-empty", "-q", "-m", "fixture"],
                          normal, env)
            self.assertEqual(0, commit.returncode,
                             "the fixture commit failed: " + commit.stderr)

            linked = root / "linked"
            added = subprocess.run(
                ["git", "-C", str(normal), "worktree", "add", "-q",
                 str(linked), "-b", "readme-fixture"],
                env=env, capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=120)
            self.assertEqual(0, added.returncode,
                             "git worktree add failed: " + added.stderr)
            self.assertTrue((linked / ".git").is_file(),
                            "a linked worktree's .git entry must be a file")

            separate = root / "separate"
            created = subprocess.run(
                ["git", "init", "-q", "--separate-git-dir",
                 str(root / "separate-git"), str(separate)],
                env=env, capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=120)
            self.assertEqual(0, created.returncode,
                             "git init --separate-git-dir failed: "
                             + created.stderr)
            self.assertTrue((separate / ".git").is_file(),
                            "a separate-git-dir checkout's .git entry must be "
                            "a file")

            for label, target in (("normal", normal), ("linked", linked),
                                  ("separate", separate)):
                for index, block in enumerate(self.blocks, start=1):
                    proc = _run_ps(pwsh, _render(block, target), scripts,
                                   "%s-%d" % (label, index), target, env)
                    output = proc.stdout + proc.stderr
                    with self.subTest(root=label, block=index):
                        self.assertIn(
                            STOP_OK, proc.stdout,
                            "a real repository root was refused\n"
                            "stdout: " + proc.stdout + "\nstderr: " + proc.stderr)
                        self.assertNotIn(STOP_GIT_DIR, output)
                        self.assertNotIn(STOP_NO_DOT_GIT, output)


if __name__ == "__main__":
    unittest.main()
