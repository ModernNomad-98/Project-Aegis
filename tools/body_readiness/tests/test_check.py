"""Hermetic tests for the narrow body-readiness check.

No test may depend on this checkout's history. Every at-resolution test builds a
one-commit repository inside the test; history-free fixture sources use SD-C or a
retained capture. All git calls go through git_at(repo, ...), which records the repo
argument, and test_no_project_repo_git_calls proves the project checkout is never used.
"""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

TOOL_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[3]
CHECK_PATH = TOOL_DIR / "check.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures"

spec = importlib.util.spec_from_file_location("body_readiness_check", CHECK_PATH)
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

GIT_CALLS = []

TABLE_HEADER = "| Skill | Stage / agent | How applied | Result / evidence |"
TABLE_DELIMITER = "| --- | --- | --- | --- |"
TABLE_ROW = "| skill-1 | Stage | applied | ok |"


_FIXTURE_GIT_HOME = None
_FIXTURE_HOOKS_DIR = None


def fixture_git_home():
    """A temp HOME, empty global config and empty hooks dir for fixture git."""
    global _FIXTURE_GIT_HOME, _FIXTURE_HOOKS_DIR
    if _FIXTURE_GIT_HOME is None:
        home = make_temp_root("br-githome-")
        config = home / "gitconfig"
        config.write_text("", encoding="utf-8")
        hooks = home / "hooks"
        hooks.mkdir()
        _FIXTURE_GIT_HOME = (home, config, hooks)
        _FIXTURE_HOOKS_DIR = hooks
    return _FIXTURE_GIT_HOME


def fixture_git_env():
    """The current environment with global/system config overridden, so a
    hostile host config (sha256 object format, hooks) cannot reach fixtures."""
    home, config, _hooks = fixture_git_home()
    env = dict(os.environ)
    env.update({
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": str(config),
        "HOME": str(home),
        "USERPROFILE": str(home),
        "GIT_TERMINAL_PROMPT": "0",
    })
    return env


def git_at(repo, *args):
    """Run git against repo and record the repo argument (AC1 audit trail)."""
    GIT_CALLS.append((str(repo), args))
    _home, _config, hooks = fixture_git_home()
    command = [
        "git", "-C", str(repo),
        "-c", "init.defaultObjectFormat=sha1",
        "-c", "core.hooksPath=" + str(hooks).replace("\\", "/"),
        *args,
    ]
    result = subprocess.run(
        command, capture_output=True, text=True, env=fixture_git_env()
    )
    if result.returncode != 0:
        raise RuntimeError(
            "git failed: " + " ".join(command) + "\n" + result.stderr
        )
    return result.stdout


def make_temp_root(prefix):
    """Create a unique writable directory. tempfile.mkdtemp/TemporaryDirectory use
    0o700 directories that deny child writes on this Windows host, so use os.mkdir
    (the repository's established pattern)."""
    for base in (Path(tempfile.gettempdir()), TOOL_DIR, Path.cwd()):
        try:
            path = base / (prefix + uuid.uuid4().hex[:12])
            os.mkdir(path)
            return path
        except OSError:
            continue
    raise RuntimeError("could not create a writable temporary directory")


def run_cli_command(args):
    return subprocess.run(
        [sys.executable, "-P", str(CHECK_PATH), *args],
        capture_output=True,
        text=True,
        cwd=str(TOOL_DIR),
    )


def record(source, row="1"):
    return (
        "<!-- Row source: agent=a; stage=S; round=1; row=" + row
        + "; target=unknown; source=" + source + "; binding=b -->"
    )


def body_with_record(source, row="1", payload=None):
    lines = ["<!-- bound-field: skills -->", ""]
    lines.extend(payload if payload is not None else [TABLE_HEADER, TABLE_DELIMITER, TABLE_ROW])
    lines.extend(["", record(source, row), "<!-- bound-field: end -->"])
    return "\n".join(lines) + "\n"


def load_comments():
    return json.loads((FIXTURES / "comments-1244.json").read_text(encoding="utf-8"))


class BodyReadinessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checker = check.load_checker(check.DEFAULT_CHECKER)

    def temp_root(self, prefix="br-test-"):
        root = make_temp_root(prefix)
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        return root

    def make_fixture_repo(self):
        """A one-commit repository created inside the test. No project history."""
        root = self.temp_root("br-fixture-")
        (root / "a.txt").write_text("a\n", encoding="utf-8")
        tool_file = root / "tools" / "body_readiness" / "check.py"
        tool_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(CHECK_PATH, tool_file)
        git_at(root, "init", "-q")
        git_at(root, "add", "-A")
        git_at(
            root,
            "-c", "user.name=Fixture",
            "-c", "user.email=fixture@example.invalid",
            "-c", "commit.gpgsign=false",
            "commit", "-q", "-m", "fixture",
        )
        head = git_at(root, "rev-parse", "HEAD").strip()
        return root, head

    def run_cli(self, body_name, repo=None, comments=True, extra=None):
        if repo is None:
            repo, _head = self.make_fixture_repo()
        args = ["--body", str(FIXTURES / body_name), "--repo", str(repo)]
        if comments:
            args += ["--comments-file", str(FIXTURES / "comments-1244.json")]
        if extra:
            args += extra
        return run_cli_command(args)

    def findings(self, body, repo=None, comments=None):
        repo = repo if repo is not None else self.temp_root("br-data-")
        return check.inspect(body, repo, comments or {}, self.checker)

    # AC1 -- tests independent of project history.
    def test_at_head_resolves(self):
        repo, head = self.make_fixture_repo()
        self.assertEqual([], self.findings(body_with_record("at " + head), repo))

    def test_at_head_prefix_resolves(self):
        repo, head = self.make_fixture_repo()
        self.assertEqual(
            [], self.findings(body_with_record("at " + head[:8]), repo)
        )

    def test_tree_and_blob_tokens_fail(self):
        repo, _head = self.make_fixture_repo()
        tree = git_at(repo, "rev-parse", "HEAD^{tree}").strip()
        blob = git_at(
            repo, "rev-parse", "HEAD:tools/body_readiness/check.py"
        ).strip()
        for token in (tree, blob):
            with self.subTest(token=token):
                self.assertRegex(token, r"^[0-9a-f]{40}$")
                found = self.findings(body_with_record("at " + token), repo)
                self.assertTrue(
                    any("is not a commit" in f for f in found), found
                )
                self.assertFalse(
                    any("no recognised source form" in f for f in found), found
                )

    def test_missing_commit_token_fails(self):
        repo, _head = self.make_fixture_repo()
        token = "0" * 40
        found = self.findings(body_with_record("at " + token), repo)
        self.assertTrue(
            any("at " + token + " is not a commit" in f for f in found), found
        )

    def test_any_recognised_form_resolves(self):
        repo, head = self.make_fixture_repo()
        digest = "c" * 64
        source = "at " + head + " sha256:" + digest + " locator x"
        self.assertEqual([], self.findings(body_with_record(source), repo))

    def test_no_project_repo_git_calls(self):
        repo, head = self.make_fixture_repo()
        calls = []
        original = check._run_git

        def spy(args):
            calls.append(list(args))
            return original(args)

        check._run_git = spy
        try:
            found = self.findings(body_with_record("at " + head), repo)
        finally:
            check._run_git = original

        # Mutation E: forcing commit_exists to TOOL_ROOT must fail here, on the
        # runner seam's recorded repo argument, before any at-resolution result.
        self.assertTrue(calls, "commit_exists did not use the git runner seam")
        for args in calls:
            self.assertIn("-C", args)
            target = Path(args[args.index("-C") + 1]).resolve()
            self.assertNotEqual(check.TOOL_ROOT, target)
            self.assertNotEqual(REPO_ROOT, target)
            self.assertEqual(Path(repo).resolve(), target)
        self.assertEqual([], found)
        self.assertTrue(
            all(Path(repo).resolve() != REPO_ROOT for repo, _args in GIT_CALLS),
            GIT_CALLS,
        )
        source = Path(__file__).read_text(encoding="utf-8")
        needle = '"' + "git" + '",'
        self.assertEqual(1, source.count(needle))

    # AC2 -- any supplied issuecomment id resolves.
    def test_any_issuecomment_id_resolves_when_first_missing(self):
        body = (FIXTURES / "multi-comment.md").read_text(encoding="utf-8")
        self.assertEqual([], self.findings(body, comments=load_comments()))

    def test_any_issuecomment_id_resolves_when_second_missing(self):
        body = body_with_record(
            "PR #1244 issuecomment-7293844354 and issuecomment-222"
        )
        self.assertEqual(
            [], self.findings(body, comments={"7293844354": {}})
        )

    def test_all_issuecomment_ids_missing_fails(self):
        body = body_with_record("issuecomment-111 issuecomment-222")
        found = self.findings(body, comments={})
        self.assertTrue(
            any(
                "issuecomment-111, issuecomment-222 are not supplied" in f
                for f in found
            ),
            found,
        )

    # AC3 -- missing or unterminated skills field fails; empty passes.
    def test_missing_skills_field_fails(self):
        body = (FIXTURES / "field-missing.md").read_text(encoding="utf-8")
        found = self.findings(body)
        self.assertTrue(
            any(
                f.startswith("skills bound field not found: no whole-line ")
                for f in found
            ),
            found,
        )
        result = self.run_cli("field-missing.md")
        self.assertEqual(1, result.returncode)
        self.assertIn("skills bound field not found", result.stdout)

    def test_unterminated_skills_field_fails(self):
        body = (FIXTURES / "field-unterminated.md").read_text(encoding="utf-8")
        found = self.findings(body)
        self.assertTrue(
            any(
                "skills bound field not terminated: no "
                "<!-- bound-field: end --> after the marker at body line 1" in f
                for f in found
            ),
            found,
        )
        result = self.run_cli("field-unterminated.md")
        self.assertEqual(1, result.returncode)
        self.assertIn("skills bound field not terminated", result.stdout)

    def test_empty_skills_field_passes(self):
        body = "<!-- bound-field: skills -->\n<!-- bound-field: end -->\n"
        self.assertEqual([], self.findings(body))

    # AC4 -- records outside the bound field are examined.
    def test_record_before_skills_field_is_outside(self):
        body = (FIXTURES / "out-of-field.md").read_text(encoding="utf-8")
        found = self.findings(body)
        self.assertIn(
            "Row source record outside the skills bound field at body line 1",
            found,
        )

    def test_record_after_skills_field_is_outside(self):
        body = (FIXTURES / "out-of-field.md").read_text(encoding="utf-8")
        found = self.findings(body)
        self.assertIn(
            "Row source record outside the skills bound field at body line 13",
            found,
        )

    def test_out_of_field_source_is_still_checked(self):
        body = (FIXTURES / "out-of-field.md").read_text(encoding="utf-8")
        found = self.findings(body)
        self.assertTrue(
            any(
                f.startswith("no recognised source form at body line 13")
                for f in found
            ),
            found,
        )

    # AC5 -- attachment contract with the checker's real decision.
    def test_attachment_contract_with_checker(self):
        table = [TABLE_HEADER, TABLE_DELIMITER, TABLE_ROW]
        empty_table = table[:2]
        cases = {
            "clean": table + ["", record("SD-C", "1")],
            "unrelated comment": table + [
                "", "<!-- unrelated -->", "", record("SD-C", "1")
            ],
            "prose line": table + ["", "prose line", "", record("SD-C", "1")],
            "surplus record before the table": [
                record("SD-C", "1"), ""
            ] + table + ["", record("SD-C", "1")],
            "two tables": table + ["", record("SD-C", "1"), ""]
            + table + ["", record("SD-C", "2")],
            "empty header-only table": empty_table + ["", record("SD-C", "1")],
        }
        expected = {
            "clean": ["1"],
            "unrelated comment": ["1"],
            "prose line": [],
            "surplus record before the table": ["1"],
            "two tables": ["1", "2"],
            "empty header-only table": [],
        }
        for name, payload in cases.items():
            with self.subTest(name=name):
                captured = []
                original = self.checker._block_row_coverage

                def spy(tokens):
                    captured.extend(tokens)
                    return (0, [])

                self.checker._block_row_coverage = spy
                try:
                    self.checker._skills_field_failures(payload)
                finally:
                    self.checker._block_row_coverage = original
                indices = check._attached_payload_indices(
                    self.checker, payload
                )
                tool_tokens = [
                    self.checker._row_source_fields(payload[index])[1]
                    for index in indices
                ]
                self.assertEqual(expected[name], captured, name)
                self.assertEqual(expected[name], tool_tokens, name)

    # AC6 -- executable checker code comes from a trusted path, never --repo.
    def test_default_checker_is_tool_relative(self):
        expected = (
            CHECK_PATH.parents[2] / "scripts" / "ci" / "check_pr_body_skills.py"
        )
        self.assertEqual(expected, check.DEFAULT_CHECKER)
        self.assertTrue(check.DEFAULT_CHECKER.is_file())

    def _malicious_repo(self):
        root = self.temp_root("br-malicious-")
        target = root / "scripts" / "ci" / "check_pr_body_skills.py"
        target.parent.mkdir(parents=True, exist_ok=True)
        marker = root / "marker.txt"
        target.write_text(
            "from pathlib import Path\n"
            "Path(" + repr(str(marker)) + ").write_text('executed', encoding='utf-8')\n"
            "raise SystemExit('malicious checker must not be imported')\n",
            encoding="utf-8",
        )
        return root, target, marker

    def test_checker_never_loaded_from_repo(self):
        root, _target, marker = self._malicious_repo()
        result = self.run_cli(
            "row42.md", repo=root, comments=False
        )
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("BODY READINESS: OK", result.stdout)
        self.assertFalse(marker.exists())

    def test_checker_inside_repo_is_refused(self):
        root, target, marker = self._malicious_repo()
        result = self.run_cli(
            "row42.md",
            repo=root,
            comments=False,
            extra=["--checker", str(target)],
        )
        self.assertEqual(2, result.returncode)
        self.assertIn("refusing to load checker code from --repo", result.stderr)
        self.assertFalse(marker.exists())

    def test_repo_subdirectory_checker_is_refused(self):
        repo, _head = self.make_fixture_repo()
        target = repo / "scripts" / "ci" / "check_pr_body_skills.py"
        target.parent.mkdir(parents=True, exist_ok=True)
        marker = repo / "marker.txt"
        target.write_text(
            "from pathlib import Path\n"
            "Path(" + repr(str(marker)) + ").write_text('executed', encoding='utf-8')\n"
            "raise SystemExit('must not load')\n",
            encoding="utf-8",
        )
        subdir = repo / "sub"
        subdir.mkdir()
        result = self.run_cli(
            "row42.md",
            repo=subdir,
            comments=False,
            extra=["--checker", str(target)],
        )
        self.assertEqual(2, result.returncode)
        self.assertIn(
            "refusing to load checker code from --repo", result.stderr
        )
        self.assertFalse(marker.exists())

    def test_tool_root_subdirectory_is_allowed(self):
        result = run_cli_command([
            "--body", str(FIXTURES / "row42.md"), "--repo", str(TOOL_DIR)
        ])
        self.assertEqual(0, result.returncode, result.stderr)

    def test_missing_checker_fails_cleanly(self):
        root = self.temp_root("br-missing-")
        trusted_elsewhere = self.temp_root("br-missing-checker-")
        result = self.run_cli(
            "row42.md",
            repo=root,
            comments=False,
            extra=["--checker", str(trusted_elsewhere / "missing.py")],
        )
        self.assertEqual(2, result.returncode)
        self.assertIn("checker not found", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_unresolvable_trust_path_refuses_checker(self):
        repo = self.temp_root("br-trust-")
        original = check._resolve_trust_path

        def boom(path, label):
            raise check.TrustBoundaryError(
                "cannot resolve " + label + " path: " + str(path)
            )

        check._resolve_trust_path = boom
        err = io.StringIO()
        try:
            with contextlib.redirect_stderr(err):
                code = check.main([
                    "--body", str(FIXTURES / "row42.md"),
                    "--repo", str(repo),
                ])
        finally:
            check._resolve_trust_path = original
        self.assertEqual(2, code)
        self.assertIn("cannot resolve", err.getvalue())
        self.assertNotIn("Traceback", err.getvalue())

    def test_symlink_loop_resolution_is_refused(self):
        root = self.temp_root("br-loop-")
        loop_a = root / "a"
        loop_b = root / "b"
        try:
            os.symlink(str(loop_b), str(loop_a))
            os.symlink(str(loop_a), str(loop_b))
        except (OSError, NotImplementedError):
            self.skipTest("symlink creation unavailable")
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = check.main([
                "--body", str(FIXTURES / "row42.md"),
                "--repo", str(loop_a / "nested"),
            ])
        self.assertEqual(2, code)
        self.assertIn("cannot resolve", err.getvalue())
        self.assertNotIn("Traceback", err.getvalue())

    def test_path_is_within_uses_identity_not_prefix(self):
        root = self.temp_root("br-prefix-")
        inside = root / "repo"
        sibling = root / "repo-other"
        inside.mkdir()
        sibling.mkdir()
        (inside / "checker.py").write_text("VALUE = 1\n", encoding="utf-8")
        (sibling / "checker.py").write_text("VALUE = 1\n", encoding="utf-8")
        self.assertTrue(check._path_is_within(inside / "checker.py", inside))
        self.assertFalse(check._path_is_within(inside / "checker.py", sibling))
        self.assertFalse(
            check._path_is_within(sibling / "checker.py", inside)
        )

    def test_case_varied_checker_inside_repo_is_refused(self):
        repo = self.temp_root("BrCase-")
        target = repo / "scripts" / "ci" / "check_pr_body_skills.py"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("VALUE = 1\n", encoding="utf-8")
        variant = repo.with_name(repo.name.swapcase())
        if not variant.exists():
            self.skipTest("filesystem is case-sensitive")
        variant_checker = variant / "scripts" / "ci" / "check_pr_body_skills.py"
        result = self.run_cli(
            "row42.md",
            repo=variant,
            comments=False,
            extra=["--checker", str(variant_checker)],
        )
        self.assertEqual(2, result.returncode)
        self.assertIn(
            "refusing to load checker code from --repo", result.stderr
        )

    def test_record_inside_multiline_comment_is_ignored(self):
        root = self.temp_root("br-comment-")
        inside_field = "\n".join([
            "<!-- bound-field: skills -->",
            "",
            TABLE_HEADER,
            TABLE_DELIMITER,
            TABLE_ROW,
            "",
            "<!-- wrapper",
            record("SD-C"),
            "-->",
            "<!-- bound-field: end -->",
        ]) + "\n"
        self.assertEqual([], self.findings(inside_field, repo=root))
        outside_field = "\n".join([
            "<!-- wrapper",
            record("free text source"),
            "-->",
            "",
            "<!-- bound-field: skills -->",
            "",
            TABLE_HEADER,
            TABLE_DELIMITER,
            TABLE_ROW,
            "<!-- bound-field: end -->",
        ]) + "\n"
        self.assertEqual([], self.findings(outside_field, repo=root))

    def test_inspect_error_is_controlled_exit_2(self):
        root = self.temp_root("br-inspect-")
        body_path = root / "body.md"
        body_path.write_text(
            (FIXTURES / "row42.md").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        original = check.inspect

        def boom(*args, **kwargs):
            raise check.CheckError("simulated inspector failure")

        check.inspect = boom
        out, err = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = check.main(["--body", str(body_path), "--repo", str(root)])
        finally:
            check.inspect = original
        self.assertEqual(2, code)
        self.assertIn("simulated inspector failure", err.getvalue())
        self.assertNotIn("Traceback", err.getvalue())
        self.assertNotIn("BODY READINESS: FAIL", out.getvalue())

    def test_valid_field_without_end_is_controlled(self):
        lines = [
            "<!-- bound-field: skills -->",
            "",
            TABLE_HEADER,
            TABLE_DELIMITER,
            TABLE_ROW,
        ]
        original = self.checker._field_pairs_ok
        self.checker._field_pairs_ok = lambda _lines: {
            self.checker.SKILLS_MARKER: True
        }
        try:
            with self.assertRaises(check.CheckError) as raised:
                check._field_bounds(self.checker, lines)
        finally:
            self.checker._field_pairs_ok = original
        self.assertIn("end marker is missing", str(raised.exception))

    def test_duplicate_skills_markers_use_first_pair(self):
        body = "\n".join([
            "<!-- bound-field: skills -->",
            "",
            TABLE_HEADER,
            TABLE_DELIMITER,
            TABLE_ROW,
            "",
            record("SD-C"),
            "<!-- bound-field: end -->",
            "<!-- bound-field: skills -->",
            "<!-- bound-field: end -->",
        ]) + "\n"
        self.assertEqual([], self.findings(body))

    def test_interleaved_field_markers_fail_closed(self):
        body = "\n".join([
            "<!-- bound-field: skills -->",
            "",
            TABLE_HEADER,
            TABLE_DELIMITER,
            TABLE_ROW,
            "",
            record("SD-C"),
            "<!-- bound-field: security -->",
            "<!-- bound-field: end -->",
            "<!-- bound-field: end -->",
        ]) + "\n"
        found = self.findings(body)
        self.assertTrue(
            any("skills bound field not terminated" in f for f in found), found
        )
        self.assertTrue(
            any("outside the skills bound field" in f for f in found), found
        )

    def test_outer_comment_closing_on_record_does_not_swallow_field(self):
        body = "\n".join([
            "<!-- outer comment",
            record("SD-C"),
            "",
            "<!-- bound-field: skills -->",
            "",
            TABLE_HEADER,
            TABLE_DELIMITER,
            TABLE_ROW,
            "",
            record("SD-C"),
            "<!-- bound-field: end -->",
            "<!-- bound-field: security -->",
            "<!-- bound-field: end -->",
            "<!-- bound-field: witness -->",
            "<!-- bound-field: end -->",
        ]) + "\n"
        self.assertEqual([], self.checker.check(body, None))
        self.assertEqual([], self.findings(body))

    def test_checker_missing_private_api_is_controlled_exit_2(self):
        root = self.temp_root("br-api-")
        checker_dir = self.temp_root("br-api-checker-")
        checker_path = checker_dir / "partial_checker.py"
        checker_path.write_text("VALUE = 1\n", encoding="utf-8")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = check.main([
                "--body", str(FIXTURES / "row42.md"),
                "--repo", str(root),
                "--checker", str(checker_path),
            ])
        self.assertEqual(2, code)
        self.assertIn("checker is missing required API", err.getvalue())
        self.assertNotIn("Traceback", err.getvalue())

    # AC7 -- loader registers/restores sys.modules and preserves bytecode flag.
    def test_loader_registers_module_for_dataclass(self):
        root = self.temp_root("br-dataclass-")
        path = root / "dataclass_checker.py"
        path.write_text(
            "from __future__ import annotations\n"
            "from dataclasses import dataclass\n"
            "\n"
            "@dataclass\n"
            "class Thing:\n"
            "    value: str\n"
            "\n"
            "def make():\n"
            "    return Thing('ok')\n",
            encoding="utf-8",
        )
        module = check.load_checker(path)
        self.assertEqual("ok", module.make().value)
        self.assertNotIn("aegis_body_checker", sys.modules)

    def test_loader_restores_sys_modules(self):
        root = self.temp_root("br-modules-")
        path = root / "plain_checker.py"
        path.write_text("VALUE = 1\n", encoding="utf-8")
        sentinel = object()
        sys.modules["aegis_body_checker"] = sentinel
        self.addCleanup(sys.modules.pop, "aegis_body_checker", None)
        module = check.load_checker(path)
        self.assertEqual(1, module.VALUE)
        self.assertIs(sentinel, sys.modules["aegis_body_checker"])

        bad = root / "bad_checker.py"
        bad.write_text("raise RuntimeError('boom')\n", encoding="utf-8")
        with self.assertRaises(SystemExit) as raised:
            check.load_checker(bad)
        self.assertIn("checker could not be loaded", str(raised.exception))
        self.assertIs(sentinel, sys.modules["aegis_body_checker"])

    def test_loader_preserves_dont_write_bytecode(self):
        root = self.temp_root("br-bytecode-")
        path = root / "bytecode_checker.py"
        path.write_text("VALUE = 1\n", encoding="utf-8")
        previous = sys.dont_write_bytecode
        self.addCleanup(setattr, sys, "dont_write_bytecode", previous)
        sys.dont_write_bytecode = False
        module = check.load_checker(path)
        self.assertEqual(1, module.VALUE)
        self.assertFalse(sys.dont_write_bytecode)
        self.assertFalse((root / "__pycache__").exists())
        sys.dont_write_bytecode = True
        check.load_checker(path)
        self.assertTrue(sys.dont_write_bytecode)
        self.assertFalse((root / "__pycache__").exists())

    # AC8 -- malformed issuecomment tokens do not resolve.
    def test_malformed_issuecomment_prefix_is_not_a_token(self):
        found = self.findings(
            body_with_record("myissuecomment-123"), comments={"123": {}}
        )
        self.assertTrue(
            any("no recognised source form" in f for f in found), found
        )

    def test_malformed_issuecomment_suffix_is_not_a_token(self):
        found = self.findings(
            body_with_record("issuecomment-123abc"), comments={"123": {}}
        )
        self.assertTrue(
            any("no recognised source form" in f for f in found), found
        )

    def test_valid_issuecomment_with_punctuation_resolves(self):
        for source, comments in (
            ("issuecomment-123.", {"123": {}}),
            ("issuecomment-123, recorded", {"issuecomment-123": {}}),
        ):
            with self.subTest(source=source):
                self.assertEqual(
                    [], self.findings(body_with_record(source), comments=comments)
                )

    def test_cheap_forms_skip_git(self):
        calls = []
        original = check._run_git

        def spy(args):
            calls.append(list(args))
            raise AssertionError("git must not run when a cheap form resolves")

        check._run_git = spy
        try:
            for source in (
                "SD-C at " + "0" * 40,
                "sha256:" + "a" * 64 + " locator x at " + "0" * 40,
            ):
                with self.subTest(source=source):
                    self.assertEqual([], self.findings(body_with_record(source)))
            self.assertEqual(
                [],
                self.findings(
                    body_with_record("issuecomment-123 at " + "0" * 40),
                    comments={"123": {}},
                ),
            )
        finally:
            check._run_git = original
        self.assertEqual([], calls)

    def test_at_tokens_are_deduplicated(self):
        calls = []
        original = check._run_git

        def spy(args):
            calls.append(list(args))
            return subprocess.CompletedProcess(args, 1, "", "")

        token = "0" * 40
        check._run_git = spy
        try:
            found = self.findings(
                body_with_record("at " + token + " and at " + token)
            )
        finally:
            check._run_git = original
        self.assertEqual(1, len(calls))
        self.assertTrue(
            any("at " + token + " is not a commit" in f for f in found), found
        )

    def test_at_token_cap_reports_excess(self):
        calls = []
        original = check._run_git

        def spy(args):
            calls.append(list(args))
            return subprocess.CompletedProcess(args, 1, "", "")

        tokens = [format(index, "040x") for index in range(9)]
        source = " ".join("at " + token for token in tokens)
        check._run_git = spy
        try:
            found = self.findings(body_with_record(source))
        finally:
            check._run_git = original
        self.assertEqual([], calls)
        self.assertTrue(
            any(
                "too many distinct at tokens at body line" in f
                and "9 (maximum 8)" in f
                for f in found
            ),
            found,
        )

    def test_missing_git_binary_is_a_plain_finding(self):
        original = check._run_git

        def missing(args):
            raise FileNotFoundError("git")

        token = "0" * 40
        check._run_git = missing
        try:
            found = self.findings(body_with_record("at " + token))
        finally:
            check._run_git = original
        self.assertTrue(
            any("at " + token + " is not a commit" in f for f in found), found
        )

    def test_git_environment_strips_repository_overrides(self):
        saved = {name: os.environ.get(name) for name in check.GIT_ENV_OVERRIDES}
        for name in check.GIT_ENV_OVERRIDES:
            os.environ[name] = "decoy"
        try:
            env = check._git_environment()
        finally:
            for name, value in saved.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value
        for name in check.GIT_ENV_OVERRIDES:
            self.assertNotIn(name, env)
        self.assertEqual("0", env["GIT_TERMINAL_PROMPT"])

    def test_decoy_git_dir_does_not_resolve(self):
        candidate, _candidate_head = self.make_fixture_repo()
        decoy, _first = self.make_fixture_repo()
        (decoy / "decoy.txt").write_text("decoy\n", encoding="utf-8")
        git_at(decoy, "add", "-A")
        git_at(
            decoy,
            "-c", "user.name=Fixture",
            "-c", "user.email=fixture@example.invalid",
            "-c", "commit.gpgsign=false",
            "commit", "-q", "-m", "decoy",
        )
        decoy_head = git_at(decoy, "rev-parse", "HEAD").strip()
        saved = os.environ.get("GIT_DIR")
        os.environ["GIT_DIR"] = str(decoy / ".git")
        try:
            found = self.findings(
                body_with_record("at " + decoy_head), candidate
            )
        finally:
            if saved is None:
                os.environ.pop("GIT_DIR", None)
            else:
                os.environ["GIT_DIR"] = saved
        self.assertTrue(
            any("at " + decoy_head + " is not a commit" in f for f in found),
            found,
        )

    def test_git_timeout_is_a_plain_finding(self):
        original = check._run_git

        def timeout(args):
            raise subprocess.TimeoutExpired(cmd=args, timeout=1)

        token = "0" * 40
        check._run_git = timeout
        try:
            found = self.findings(body_with_record("at " + token))
        finally:
            check._run_git = original
        self.assertTrue(
            any("at " + token + " is not a commit" in f for f in found), found
        )

    def test_cap_applies_only_when_at_tokens_are_evaluated(self):
        calls = []
        original = check._run_git

        def spy(args):
            calls.append(list(args))
            raise AssertionError("git must not run when SD-C resolves")

        tokens = [format(index, "040x") for index in range(9)]
        source = "SD-C " + " ".join("at " + token for token in tokens)
        check._run_git = spy
        try:
            found = self.findings(body_with_record(source))
        finally:
            check._run_git = original
        self.assertEqual([], found)
        self.assertEqual([], calls)

    # AC9 -- stripped-line parsing and indentation.
    def test_indented_record_is_attached_and_parsed(self):
        body = (FIXTURES / "indented-record.md").read_text(encoding="utf-8")
        self.assertEqual([], self.findings(body))

    def test_four_space_record_is_code(self):
        record_line = record("free text source")
        body = "\n".join(
            [
                "<!-- bound-field: skills -->",
                "",
                TABLE_HEADER,
                TABLE_DELIMITER,
                TABLE_ROW,
                "",
                "    " + record_line,
                "<!-- bound-field: end -->",
            ]
        ) + "\n"
        self.assertEqual([], self.findings(body))

    # AC10 -- listed test gaps and non-brittle blob lookup.
    def test_blob_token_uses_tool_file(self):
        repo, _head = self.make_fixture_repo()
        self.assertFalse((repo / "README.md").exists())
        blob = git_at(
            repo, "rev-parse", "HEAD:tools/body_readiness/check.py"
        ).strip()
        self.assertRegex(blob, r"^[0-9a-f]{40}$")
        found = self.findings(body_with_record("at " + blob), repo)
        self.assertTrue(any("is not a commit" in f for f in found), found)

    def test_missing_source_field_is_reported(self):
        body = body_with_record("SD-C").replace("source=SD-C; ", "")
        self.assertNotIn("source=", body)
        found = self.findings(body)
        self.assertEqual(["source= missing at body line 7"], found)

    def test_duplicate_text_reports_line_13_not_8_or_11(self):
        result = self.run_cli("duplicate-text.md")
        self.assertEqual(1, result.returncode)
        self.assertIn("at body line 13", result.stdout)
        self.assertNotIn("at body line 8", result.stdout)
        self.assertNotIn("at body line 11", result.stdout)

    def test_unrelated_comment_line_mapping(self):
        body = (FIXTURES / "unrelated-comment.md").read_text(encoding="utf-8")
        self.assertEqual([], self.findings(body))
        lines = [
            "<!-- bound-field: skills -->",
            "",
            TABLE_HEADER,
            TABLE_DELIMITER,
            TABLE_ROW,
            "",
            "<!-- unrelated",
            "comment -->",
            "",
            "<!-- Row source: agent=a; stage=S; round=1; row=1; "
            "target=unknown; source=; binding=b -->",
            "<!-- bound-field: end -->",
        ]
        found = self.findings("\n".join(lines) + "\n")
        self.assertEqual(["source= missing at body line 10"], found)

    # AC11 -- README and CLI agree.
    def test_cli_rejects_pr_flag(self):
        result = self.run_cli("row42.md", extra=["--pr", "1"])
        self.assertEqual(2, result.returncode)
        self.assertIn("unrecognized arguments", result.stderr)

    def test_readme_matches_cli_surface(self):
        readme = (TOOL_DIR / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("--pr", readme)
        usage = (
            "python tools/body_readiness/check.py --body FILE "
            "[--repo PATH] [--comments-file FILE] [--checker PATH]"
        )
        self.assertIn(usage, readme)
        for flag in ("--body", "--repo", "--comments-file", "--checker"):
            self.assertIn(flag, readme)
        self.assertIn("BODY READINESS", readme)
        self.assertIn("body.sha256", readme)
        self.assertIn("not wired into ci", readme.lower())
        self.assertIn("trust root", readme.lower())
        self.assertIn("issuecomment-", readme)
        self.assertIn("stripped before attachment", readme)
        self.assertIn("repr()", readme)
        flat = " ".join(readme.split())
        self.assertIn("accepted design risk", flat.lower())
        self.assertIn("when at tokens are evaluated", flat)
        self.assertIn("exit 2 is the controlled error path", flat.lower())
        self.assertIn("too deeply nested", flat.lower())

    # Compatibility controls (owner requirement: no rule on row=).
    def test_collapsed_body_reports_two_detached_and_one_source(self):
        result = self.run_cli("collapsed-body.md")
        self.assertEqual(1, result.returncode)
        self.assertIn("detached Row source record at body line 44", result.stdout)
        self.assertIn("detached Row source record at body line 48", result.stdout)
        self.assertIn("no recognised source form at body line 44", result.stdout)
        self.assertIn(
            "Stage 5 audit report authored by pf08i-impl-auditor",
            result.stdout,
        )
        self.assertEqual(3, result.stdout.count("at body line"))

    def test_free_text_source_fails_with_clean_structure(self):
        result = self.run_cli("free-text-source.md")
        self.assertEqual(1, result.returncode)
        self.assertIn("no recognised source form", result.stdout)
        self.assertNotIn("detached", result.stdout)

    def test_corrected_body_passes_with_comments(self):
        result = self.run_cli("corrected-body.md")
        self.assertEqual(0, result.returncode, result.stdout)
        self.assertIn("BODY READINESS: OK", result.stdout)

    def test_issuecomment_without_comments_file_fails(self):
        result = self.run_cli("corrected-body.md", comments=False)
        self.assertEqual(1, result.returncode)
        self.assertIn("issuecomment-7293844354 is not supplied", result.stdout)

    def test_compatibility_controls_pass(self):
        for name in (
            "row42.md", "span13.md", "named-dots.md", "grouped.md",
            "two-table.md", "fenced-and-indented.md", "owed-note.md",
        ):
            with self.subTest(name=name):
                result = self.run_cli(name)
                self.assertEqual(0, result.returncode, result.stdout)

    def test_surplus_record_is_detached(self):
        result = self.run_cli("surplus-record.md")
        self.assertEqual(1, result.returncode)
        self.assertIn("detached Row source record", result.stdout)

    def test_retained_capture_digest_passes(self):
        result = self.run_cli("capture-digest.md")
        self.assertEqual(0, result.returncode, result.stdout)
        self.assertIn("BODY READINESS: OK", result.stdout)

    def test_named_stage_reference_passes(self):
        self.assertEqual([], self.findings(body_with_record("SD-C comment")))

    def test_capture_requires_a_locator_and_full_digest(self):
        digest = "b" * 64
        for source in (
            "sha256:" + digest,
            "sha256:" + digest[1:],
            "sha256:" + digest + "0",
            "sha256:" + ("z" * 64) + " locator x",
        ):
            with self.subTest(source=source):
                found = self.findings(body_with_record(source))
                self.assertTrue(
                    any("no recognised source form" in f for f in found), found
                )

    def test_head_token_is_not_a_hex_object_id(self):
        found = self.findings(body_with_record("at HEAD"))
        self.assertTrue(
            any("no recognised source form" in f for f in found), found
        )

    def test_source_is_repr_quoted_and_escaped(self):
        source = "\x1b[31mALERT\x1b[0m"
        root = self.temp_root("br-repr-")
        body_path = root / "body.md"
        body_path.write_text(body_with_record(source), encoding="utf-8")
        result = run_cli_command(
            ["--body", str(body_path), "--repo", str(root)]
        )
        self.assertEqual(1, result.returncode)
        self.assertIn(repr(source), result.stdout)
        self.assertNotIn("\x1b", result.stdout)
        self.assertIn("\\x1b", result.stdout)

    def test_recursion_error_in_comments_json_is_controlled(self):
        root = self.temp_root("br-json-")
        nested = root / "nested.json"
        nested.write_text("[" * 60000 + "]" * 60000, encoding="utf-8")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = check.main([
                "--body", str(FIXTURES / "row42.md"),
                "--repo", str(root),
                "--comments-file", str(nested),
            ])
        self.assertEqual(2, code)
        self.assertIn("cannot read comments file", err.getvalue())
        self.assertNotIn("Traceback", err.getvalue())

    def test_fixture_repo_ignores_hostile_global_git_config(self):
        hostile = self.temp_root("br-hostile-")
        hooks = hostile / "hooks"
        hooks.mkdir()
        marker = hostile / "hook-ran.txt"
        hook = hooks / "post-commit"
        hook.write_text(
            '#!/bin/sh\necho ran > "' + str(marker).replace("\\", "/") + '"\n',
            encoding="utf-8",
        )
        try:
            os.chmod(hook, 0o755)
        except OSError:
            pass
        config = hostile / "gitconfig"
        config.write_text(
            "[init]\n\tdefaultObjectFormat = sha256\n[core]\n\thooksPath = "
            + str(hooks).replace("\\", "/") + "\n",
            encoding="utf-8",
        )
        old = os.environ.get("GIT_CONFIG_GLOBAL")
        os.environ["GIT_CONFIG_GLOBAL"] = str(config)
        try:
            _repo, head = self.make_fixture_repo()
        finally:
            if old is None:
                os.environ.pop("GIT_CONFIG_GLOBAL", None)
            else:
                os.environ["GIT_CONFIG_GLOBAL"] = old
        self.assertRegex(head, r"^[0-9a-f]{40}$")
        self.assertFalse(marker.exists())


if __name__ == "__main__":
    unittest.main()
