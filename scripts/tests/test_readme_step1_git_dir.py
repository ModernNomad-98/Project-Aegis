#!/usr/bin/env python3
"""README Step 1: a GIT_DIR override cannot produce a false OK at a plain folder.

WHY THIS EXISTS
    README Step 1's "If you already have a product folder" block proved that
    `git rev-parse --is-inside-work-tree` returned `true` and that the prefix
    was empty, then printed `OK: this folder is the repository root.` A
    `GIT_DIR` environment variable that points at another repository makes both
    probes answer for that repository while the folder being checked has no
    `.git` entry of its own (backlog item 61). The block now also requires a
    physical `.git` entry at the root, which a normal checkout, a linked
    worktree and a submodule all have.

HOW IT RUNS
    Extracts each fenced PowerShell block that carries the
    `C:/path/to/your-product` placeholder, writes it to a temporary .ps1 and
    runs it as a child pwsh process. The GIT_DIR case points Git at a separate
    repository; the control case initialises the checked folder itself. A host
    without pwsh or git SKIPs with the reason and is never counted as a pass.

RUN
    python -P scripts/tests/test_readme_step1_git_dir.py -v
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TESTS_DIR.parent.parent
README = REPO_ROOT / "README.md"
PLACEHOLDER = "'C:\\path\\to\\your-product'"
BLOCK_MARKER = "Set-Location -LiteralPath " + PLACEHOLDER
STOP_GIT_DIR = "STOP: GIT_DIR or GIT_WORK_TREE is set in this window."
STOP_NO_GIT = "STOP: this folder is the root Git reports, but it has no .git entry."
OK = "OK: this folder is the repository root."
FENCE = re.compile(r"```powershell\r?\n(.*?)```", re.S)


def _blocks() -> list[str]:
    text = README.read_text(encoding="utf-8")
    return [body for body in FENCE.findall(text) if BLOCK_MARKER in body]


def _env(tmp: Path, git_dir: Path | None = None) -> dict[str, str]:
    env = dict(os.environ)
    for key in (
        "GIT_DIR",
        "GIT_WORK_TREE",
        "GIT_INDEX_FILE",
        "GIT_OBJECT_DIRECTORY",
        "GIT_COMMON_DIR",
    ):
        env.pop(key, None)
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env["HOME"] = str(tmp)
    env["XDG_CONFIG_HOME"] = str(tmp)
    if git_dir is not None:
        env["GIT_DIR"] = str(git_dir)
    return env


def _run_block(block: str, target: Path, env: dict[str, str], tmp: Path) -> str:
    script = tmp / "step1.ps1"
    body = block.replace(PLACEHOLDER, "'" + str(target).replace("'", "''") + "'")
    script.write_text(body, encoding="utf-8", newline="\n")
    completed = subprocess.run(
        ["pwsh", "-NoProfile", "-NonInteractive", "-File", str(script)],
        cwd=target,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    return completed.stdout + completed.stderr


class TestReadmeStep1GitDir(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if shutil.which("pwsh") is None:
            raise unittest.SkipTest("pwsh 7 is not on PATH")
        if shutil.which("git") is None:
            raise unittest.SkipTest("git is not on PATH")

    def test_both_existing_folder_blocks_carry_the_guard(self) -> None:
        blocks = _blocks()
        self.assertEqual(len(blocks), 2, "README has two existing-folder Step 1 blocks")
        for block in blocks:
            self.assertIn("Test-Path -LiteralPath '.git'", block)
            self.assertIn(STOP_NO_GIT, block)
            self.assertIn(STOP_GIT_DIR, block)

    def test_git_dir_override_does_not_print_ok(self) -> None:
        for block in _blocks():
            with self.subTest(block=block.splitlines()[1]):
                with tempfile.TemporaryDirectory() as td:
                    tmp = Path(td)
                    target = tmp / "plain-folder"
                    target.mkdir()
                    other = tmp / "other-repo"
                    subprocess.run(
                        ["git", "init", "-q", str(other)],
                        check=True,
                        env=_env(tmp),
                        capture_output=True,
                    )
                    output = _run_block(
                        block, target, _env(tmp, other / ".git"), tmp
                    )
                    self.assertIn(STOP_GIT_DIR, output, output)
                    self.assertNotIn(OK, output, output)

    def test_real_repository_root_still_prints_ok(self) -> None:
        block = _blocks()[0]
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            target = tmp / "real-repo"
            target.mkdir()
            subprocess.run(
                ["git", "init", "-q", str(target)],
                check=True,
                env=_env(tmp),
                capture_output=True,
            )
            output = _run_block(block, target, _env(tmp), tmp)
            self.assertIn(OK, output, output)
            self.assertNotIn(STOP_GIT_DIR, output, output)
            self.assertNotIn(STOP_NO_GIT, output, output)


if __name__ == "__main__":
    unittest.main()
