#!/usr/bin/env python3
"""Self-test for scripts/ci/check_prohibited_identifiers.py (CP-09).

The checker is exercised as a subprocess against a temporary git repository and
a temporary config. Fixtures are synthetic only: every prohibited literal
starts with SYNTHETIC and every address ends with example.invalid (see the
fixture README).

Run from the repository root:
    python -P scripts/tests/test_check_prohibited_identifiers.py -v

The cases prove the acceptance criteria: fail-closed exits, dirty commit and
PR detection, clean paths, NFKC/case/zero-width variants, near-miss controls,
byte-identical --json output, the in-work-tree config refusal, and the
synthetic fixture conventions. They also pin the five Stage D behavioural
defects: an attached number context, a non-UTF-8 log encoding, a path literal
with a trailing separator, a redirected work-tree root, and config-path
redaction.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[2]
CHECKER = REPO_ROOT / "scripts" / "ci" / "check_prohibited_identifiers.py"
FIXTURES = (
    REPO_ROOT / "scripts" / "tests" / "fixtures" / "prohibited-identifiers"
)
CONFIG_FIXTURE = FIXTURES / "config.json"
CHECKER_MODULE_NAME = "cp09_checker_under_test"
CLEAN_AUTHOR = ("Synthetic Clean Author", "clean.author@example.invalid")
ADDRESS_RE = re.compile(
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*"
)


def load_checker_module():
    """Import the checker in-process for unit-level root assertions."""
    spec = importlib.util.spec_from_file_location(CHECKER_MODULE_NAME, CHECKER)
    module = importlib.util.module_from_spec(spec)
    sys.modules[CHECKER_MODULE_NAME] = module
    spec.loader.exec_module(module)
    return module


def read_fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def load_fixture(name: str):
    return json.loads(read_fixture(name))


def load_config_entries() -> list[dict]:
    return load_fixture("config.json")["entries"]


def config_values() -> list[str]:
    return [value for entry in load_config_entries() for value in entry["values"]]


CONFIG_VALUES = config_values()


def fixture_normalize(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", text)
    return "".join(
        char for char in normalized
        if unicodedata.category(char) != "Cf"
    ).casefold()


def run_checker(
    arguments: list[str],
    stdin_bytes: bytes | None = None,
    env: dict[str, str] | None = None,
):
    return subprocess.run(
        [sys.executable, "-P", str(CHECKER), *arguments],
        cwd=str(REPO_ROOT),
        input=stdin_bytes if stdin_bytes is not None else b"",
        capture_output=True,
        env=env,
    )


def checker_args(
    repo: Path,
    rev_range: str,
    config: Path,
    pr_metadata: str | Path | None = None,
    extra: tuple[str, ...] = (),
) -> list[str]:
    arguments = [
        "--repo", str(repo),
        "--range", rev_range,
        "--config", str(config),
    ]
    if pr_metadata is not None:
        arguments.extend(["--pr-metadata", str(pr_metadata)])
    arguments.extend(extra)
    return arguments


def decode(raw: bytes) -> str:
    return raw.decode("utf-8", "replace")


class RepoTestCase(unittest.TestCase):
    """A temporary repository with a temp config outside it."""

    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory(prefix="aegis-cp09-")
        self.addCleanup(self._temporary.cleanup)
        self.root = Path(self._temporary.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.config = self.root / "config.json"
        shutil.copyfile(CONFIG_FIXTURE, self.config)
        self._commit_number = 0
        self.git("init", "-q")
        self.git("symbolic-ref", "HEAD", "refs/heads/main")
        self.git("config", "user.name", CLEAN_AUTHOR[0])
        self.git("config", "user.email", CLEAN_AUTHOR[1])
        self.git("config", "commit.gpgsign", "false")

    def git(self, *arguments: str, env=None) -> subprocess.CompletedProcess:
        result = subprocess.run(
            ["git", "-C", str(self.repo), *arguments],
            capture_output=True,
            env=env,
        )
        if result.returncode != 0:
            self.fail(
                "git " + " ".join(arguments) + " failed: "
                + decode(result.stderr)
            )
        return result

    def commit(
        self,
        message: str,
        author: tuple[str, str] | None = None,
        committer: tuple[str, str] | None = None,
        content: str | None = None,
        message_encoding: str | None = None,
    ) -> str:
        author = author or CLEAN_AUTHOR
        committer = committer or author
        self._commit_number += 1
        (self.repo / "file.txt").write_text(
            content if content is not None else "content " + str(self._commit_number),
            encoding="utf-8",
        )
        self.git("add", "file.txt")
        env = os.environ.copy()
        for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR"):
            env.pop(key, None)
        env.update({
            "GIT_AUTHOR_NAME": author[0],
            "GIT_AUTHOR_EMAIL": author[1],
            "GIT_COMMITTER_NAME": committer[0],
            "GIT_COMMITTER_EMAIL": committer[1],
        })
        if message_encoding is None:
            self.git("commit", "-q", "--no-gpg-sign", "-m", message, env=env)
        else:
            message_path = self.root / (
                "commit-message-" + str(self._commit_number) + ".txt"
            )
            message_path.write_bytes(message.encode(message_encoding))
            self.git(
                "commit", "-q", "--no-gpg-sign", "-F", str(message_path),
                env=env,
            )
        return decode(self.git("rev-parse", "HEAD").stdout).strip()

    def write_config(self, name: str, entries: list[dict]) -> Path:
        path = self.root / name
        path.write_text(
            json.dumps({
                "schema": "aegis.prohibited-identifiers/1",
                "entries": entries,
            }),
            encoding="utf-8",
        )
        return path

    def base(self) -> str:
        return self.commit("Synthetic clean base commit", content="base")

    def clean_commit(self) -> str:
        author = load_fixture("commit-clean-author.json")
        return self.commit(
            read_fixture("commit-clean-message.txt"),
            author=(author["name"], author["email"]),
        )

    def dirty_commit(self) -> str:
        author = load_fixture("commit-dirty-author.json")
        return self.commit(
            read_fixture("commit-dirty-message.txt"),
            author=(author["name"], author["email"]),
            committer=(author["name"], author["email"]),
        )

    def assert_no_config_value(self, result, label: str = "output") -> None:
        combined = (decode(result.stdout) + "\n" + decode(result.stderr)).casefold()
        for value in CONFIG_VALUES:
            self.assertNotIn(
                value.casefold(), combined,
                "a configured fixture value leaked into " + label,
            )

    def clean_ok_line(self, commits: int, fields: int) -> str:
        return (
            "prohibited-identifiers: OK commits=" + str(commits)
            + " fields=" + str(fields)
            + " classes=" + str(len(load_config_entries())) + "\n"
        )


class ConfigAndRangeTests(RepoTestCase):
    def test_config_and_range_missing_config_is_refused(self):
        base = self.base()
        head = self.clean_commit()
        result = run_checker(checker_args(
            self.repo, base + ".." + head, self.root / "absent.json"))
        self.assertEqual(2, result.returncode, decode(result.stderr))
        self.assertEqual("", decode(result.stdout))

    def test_config_and_range_malformed_config_is_refused(self):
        base = self.base()
        head = self.clean_commit()
        valid = load_fixture("config.json")

        wrong_schema = json.loads(json.dumps(valid))
        wrong_schema["schema"] = "aegis.prohibited-identifiers/0"
        unknown_kind = json.loads(json.dumps(valid))
        unknown_kind["entries"][0]["kind"] = "regex"

        cases = {
            "not-json": "{",
            "wrong-schema": json.dumps(wrong_schema),
            "unknown-kind": json.dumps(unknown_kind),
        }
        for label, text in cases.items():
            with self.subTest(case=label):
                self.config.write_text(text, encoding="utf-8")
                result = run_checker(checker_args(
                    self.repo, base + ".." + head, self.config))
                self.assertEqual(2, result.returncode, decode(result.stderr))
                self.assertEqual("", decode(result.stdout))

    def test_config_and_range_empty_range_is_refused(self):
        head = self.clean_commit()
        result = run_checker(checker_args(
            self.repo, head + ".." + head, self.config))
        self.assertEqual(2, result.returncode, decode(result.stderr))
        self.assertIn("empty", decode(result.stderr))

    def test_config_and_range_unresolvable_range_is_refused(self):
        head = self.clean_commit()
        result = run_checker(checker_args(
            self.repo, "not-a-synthetic-revision.." + head, self.config))
        self.assertEqual(2, result.returncode, decode(result.stderr))
        self.assertEqual("", decode(result.stdout))

    def test_config_and_range_missing_argument_is_usage(self):
        result = run_checker([
            "--repo", str(self.repo), "--config", str(self.config),
        ])
        self.assertEqual(2, result.returncode, decode(result.stderr))


class InRepoConfigTests(RepoTestCase):
    def test_in_repo_config_refused(self):
        base = self.base()
        head = self.clean_commit()
        inside = self.repo / "prohibited-identifiers.json"
        shutil.copyfile(CONFIG_FIXTURE, inside)
        result = run_checker(checker_args(
            self.repo, base + ".." + head, inside))
        self.assertEqual(2, result.returncode, decode(result.stderr))
        self.assertIn("work tree", decode(result.stderr))
        self.assertEqual("", decode(result.stdout))

    def test_in_repo_config_allowed_with_self_test(self):
        base = self.base()
        head = self.clean_commit()
        inside = self.repo / "prohibited-identifiers.json"
        shutil.copyfile(CONFIG_FIXTURE, inside)
        clean = run_checker(checker_args(
            self.repo, base + ".." + head, inside, extra=("--self-test",)))
        self.assertEqual(0, clean.returncode, decode(clean.stderr))
        self.assertEqual(self.clean_ok_line(1, 5), decode(clean.stdout))

        dirty = self.dirty_commit()
        detected = run_checker(checker_args(
            self.repo, head + ".." + dirty, inside, extra=("--self-test",)))
        self.assertEqual(1, detected.returncode, decode(detected.stderr))
        self.assertIn("FAIL class=consumer-product field=message",
                      decode(detected.stdout))


class DirtyCommitTests(RepoTestCase):
    def test_dirty_commit_is_detected_and_masked(self):
        base = self.base()
        dirty = self.dirty_commit()
        result = run_checker(checker_args(
            self.repo, base + ".." + dirty, self.config))
        self.assertEqual(1, result.returncode, decode(result.stderr))
        text = decode(result.stdout)
        expected = (
            "FAIL class=consumer-product field=message",
            "FAIL class=consumer-pr field=message",
            "FAIL class=personal-name field=message",
            "FAIL class=personal-name field=author_name",
            "FAIL class=personal-name field=committer_name",
            "FAIL class=private-contact field=message",
            "FAIL class=private-contact field=author_email",
            "FAIL class=private-contact field=committer_email",
        )
        for fragment in expected:
            self.assertIn(fragment, text)
        self.assertIn("item=" + dirty[:12], text)
        self.assertIn("FAILED: ", text)
        self.assertIn(" finding(s) in 1 item(s)", text)
        self.assertEqual("", decode(result.stderr))
        self.assert_no_config_value(result)

    def test_dirty_commit_json_is_masked(self):
        base = self.base()
        dirty = self.dirty_commit()
        result = run_checker(checker_args(
            self.repo, base + ".." + dirty, self.config, extra=("--json",)))
        self.assertEqual(1, result.returncode, decode(result.stderr))
        payload = json.loads(decode(result.stdout))
        self.assertEqual("failed", payload["status"])
        self.assertTrue(payload["findings"])
        self.assert_no_config_value(result, "JSON output")

    def test_dirty_commit_explain_is_stderr_only(self):
        base = self.base()
        dirty = self.dirty_commit()
        result = run_checker(checker_args(
            self.repo, base + ".." + dirty, self.config,
            extra=("--explain",)))
        self.assertEqual(1, result.returncode, decode(result.stderr))
        stdout = decode(result.stdout).casefold()
        for value in CONFIG_VALUES:
            self.assertNotIn(value.casefold(), stdout,
                             "a configured value leaked into stdout")
        self.assertIn("EXPLAIN class=", decode(result.stderr))
        self.assertIn("SYNTHETIC-PRODUCT-OMEGA", decode(result.stderr))


class CleanCommitTests(RepoTestCase):
    def test_clean_commit_is_ok(self):
        base = self.base()
        clean = self.clean_commit()
        result = run_checker(checker_args(
            self.repo, base + ".." + clean, self.config))
        self.assertEqual(0, result.returncode, decode(result.stderr))
        self.assertEqual(self.clean_ok_line(1, 5), decode(result.stdout))
        self.assertEqual("", decode(result.stderr))


class PrMetadataTests(RepoTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.base_sha = self.base()
        self.head_sha = self.clean_commit()
        self.rev_range = self.base_sha + ".." + self.head_sha

    def test_pr_metadata_dirty_reports_four_fields(self):
        result = run_checker(checker_args(
            self.repo, self.rev_range, self.config,
            pr_metadata=FIXTURES / "pr-dirty.json"))
        self.assertEqual(1, result.returncode, decode(result.stderr))
        text = decode(result.stdout)
        for field in ("title", "body", "head_ref", "author"):
            self.assertIn("field=" + field, text)
        self.assertIn("FAIL class=consumer-product field=title", text)
        self.assertIn("FAIL class=consumer-pr field=head_ref", text)
        self.assertIn("FAIL class=private-contact field=author", text)
        self.assertIn("item=pr", text)
        self.assert_no_config_value(result)

    def test_pr_metadata_dirty_from_stdin(self):
        data = (FIXTURES / "pr-dirty.json").read_bytes()
        result = run_checker(
            checker_args(self.repo, self.rev_range, self.config,
                         pr_metadata="-"),
            stdin_bytes=data,
        )
        self.assertEqual(1, result.returncode, decode(result.stderr))
        text = decode(result.stdout)
        for field in ("title", "body", "head_ref", "author"):
            self.assertIn("field=" + field, text)
        self.assert_no_config_value(result)

    def test_pr_metadata_clean_is_ok(self):
        result = run_checker(checker_args(
            self.repo, self.rev_range, self.config,
            pr_metadata=FIXTURES / "pr-clean.json"))
        self.assertEqual(0, result.returncode, decode(result.stderr))
        self.assertEqual(self.clean_ok_line(1, 9), decode(result.stdout))
        self.assertEqual("", decode(result.stderr))


class VariantsAndNearMissTests(RepoTestCase):
    def test_variants_and_near_miss_variants_are_detected(self):
        base = self.base()
        messages = load_fixture("commit-variant-messages.json")["messages"]
        self.assertEqual(3, len(messages))
        for index, message in enumerate(messages):
            with self.subTest(variant=index):
                branch = "variant-" + str(index)
                self.git("checkout", "-q", "-b", branch, base)
                commit = self.commit(message, content="variant " + str(index))
                result = run_checker(checker_args(
                    self.repo, base + ".." + commit, self.config))
                self.assertEqual(1, result.returncode, decode(result.stderr))
                self.assertIn(
                    "FAIL class=consumer-product field=message",
                    decode(result.stdout),
                )
                self.assert_no_config_value(result)
                self.git("checkout", "-q", "main")

    def test_variants_and_near_miss_controls_are_clean(self):
        base = self.base()
        message = (
            "Add synthetic near-miss controls\n\n"
            "The product SYNTHETIC-PRODUCT-OMEGAX is suffixed, not exact.\n"
            "#99998 is a different public number.\n"
            "99999 appears bare in this line.\n"
            "The synthetic person Synthetic Person Alphas is plural.\n"
        )
        commit = self.commit(message)
        result = run_checker(checker_args(
            self.repo, base + ".." + commit, self.config))
        self.assertEqual(0, result.returncode, decode(result.stderr))
        self.assertEqual(self.clean_ok_line(1, 5), decode(result.stdout))
        self.assertEqual("", decode(result.stderr))


class DeterminismTests(RepoTestCase):
    def test_determinism_json_is_byte_identical(self):
        base = self.base()
        dirty = self.dirty_commit()
        pr_path = self.root / "pr-dirty.json"
        shutil.copyfile(FIXTURES / "pr-dirty.json", pr_path)
        arguments = checker_args(
            self.repo, base + ".." + dirty, self.config,
            pr_metadata=pr_path, extra=("--json",))

        first = run_checker(arguments)
        second = run_checker(arguments)
        self.assertEqual(1, first.returncode, decode(first.stderr))
        self.assertEqual(1, second.returncode, decode(second.stderr))
        self.assertEqual(first.stdout, second.stdout)
        self.assertEqual(first.stderr, second.stderr)

        payload = json.loads(decode(first.stdout))
        self.assertEqual(sorted(payload), list(payload))
        findings = payload["findings"]
        self.assertEqual(
            sorted(findings, key=lambda item: (item["class"], item["field"],
                                               item["item"])),
            findings,
        )
        for forbidden in ("timestamp", "time", "generated", "range", "config"):
            self.assertNotIn(forbidden, payload)
        self.assert_no_config_value(first, "JSON output")


class AttachedNumberContextTests(RepoTestCase):
    """A number attached to its context is a finding; a bare one is not."""

    ATTACHED_MESSAGES = {
        "attached-pr": "See PR99999 in the synthetic context.",
        "spaced-pr": "See PR 99999 in the synthetic context.",
        "annotated-pr": "See PR: 99999 in the synthetic context.",
        "attached-pull": "See pull/99999 in the synthetic context.",
        "attached-pull-request": (
            "See pull request99999 in the synthetic context."
        ),
        "spaced-pull-request": (
            "See pull request 99999 in the synthetic context."
        ),
        "hash": "See #99999 in the synthetic context.",
        "github-url": (
            "See https://example.invalid/pull/99999 in the synthetic "
            "context."
        ),
    }

    def test_attached_number_contexts_are_detected(self):
        base = self.base()
        for label, message in self.ATTACHED_MESSAGES.items():
            with self.subTest(case=label):
                self.git("checkout", "-q", "-B", "number-" + label, base)
                commit = self.commit(message)
                result = run_checker(checker_args(
                    self.repo, base + ".." + commit, self.config))
                self.assertEqual(1, result.returncode, decode(result.stderr))
                self.assertIn(
                    "FAIL class=consumer-pr field=message",
                    decode(result.stdout),
                )
                self.assertEqual("", decode(result.stderr))
                self.assert_no_config_value(result)

    def test_bare_or_suffixed_numbers_remain_clean(self):
        base = self.base()
        cases = {
            "bare": "See 99999 in the synthetic context.",
            "longer": "See 199999 in the synthetic context.",
            "suffixed": "See PR999990 in the synthetic context.",
        }
        for label, message in cases.items():
            with self.subTest(case=label):
                self.git("checkout", "-q", "-B", "bare-" + label, base)
                commit = self.commit(message)
                result = run_checker(checker_args(
                    self.repo, base + ".." + commit, self.config))
                self.assertEqual(0, result.returncode, decode(result.stderr))
                self.assertEqual(
                    self.clean_ok_line(1, 5), decode(result.stdout))


class LogEncodingTests(RepoTestCase):
    def test_non_utf8_log_encoding_does_not_hide_a_variant(self):
        variant = "SYNTH\u00c9TIC-PRODUCT-OMEGA"
        payload = load_fixture("config.json")
        payload["entries"][0]["values"] = [variant]
        config = self.write_config(
            "config-encoding.json", payload["entries"])
        base = self.base()
        head = self.commit(
            "Add " + variant + " synthetic preview",
            message_encoding="utf-8",
        )
        for encoding in ("UTF-8", "ISO-8859-1"):
            with self.subTest(encoding=encoding):
                self.git("config", "i18n.logOutputEncoding", encoding)
                result = run_checker(checker_args(
                    self.repo, base + ".." + head, config))
                self.assertEqual(1, result.returncode, decode(result.stderr))
                self.assertIn(
                    "FAIL class=consumer-product field=message",
                    decode(result.stdout),
                )
                combined = (
                    decode(result.stdout) + "\n" + decode(result.stderr)
                ).casefold()
                self.assertNotIn(variant.casefold(), combined)


class PathLiteralTests(RepoTestCase):
    def test_path_literal_with_trailing_separator_is_detected(self):
        cases = {
            "forward-with-file": (
                "/synthetic/private/",
                "See /synthetic/private/file here.",
            ),
            "forward-trailing": (
                "/synthetic/private/",
                "See /synthetic/private/ here.",
            ),
            "backslash-with-file": (
                "C:\\Synthetic\\Private\\",
                "See C:\\Synthetic\\Private\\file.txt here.",
            ),
            "backslash-trailing": (
                "C:\\Synthetic\\Private\\",
                "See C:\\Synthetic\\Private\\ here.",
            ),
        }
        base = self.base()
        for label, (configured, message) in cases.items():
            with self.subTest(case=label):
                config = self.write_config(
                    "config-" + label + ".json",
                    [{
                        "id": "consumer-product",
                        "kind": "literal",
                        "values": [configured],
                    }],
                )
                self.git("checkout", "-q", "-B", "path-" + label, base)
                commit = self.commit(message)
                result = run_checker(checker_args(
                    self.repo, base + ".." + commit, config))
                self.assertEqual(1, result.returncode, decode(result.stderr))
                self.assertIn(
                    "FAIL class=consumer-product field=message",
                    decode(result.stdout),
                )

    def test_path_literal_trailing_separator_keeps_a_token_boundary(self):
        base = self.base()
        config = self.write_config(
            "config-path-boundary.json",
            [{
                "id": "consumer-product",
                "kind": "literal",
                "values": ["/synthetic/private/"],
            }],
        )
        commit = self.commit("See /synthetic/private2/file here.")
        result = run_checker(checker_args(
            self.repo, base + ".." + commit, config))
        self.assertEqual(0, result.returncode, decode(result.stderr))
        self.assertEqual(
            "prohibited-identifiers: OK commits=1 fields=5 classes=1\n",
            decode(result.stdout),
        )


class WorkTreeRootTests(RepoTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.base_sha = self.base()
        self.head_sha = self.clean_commit()
        self.rev_range = self.base_sha + ".." + self.head_sha
        self.inside = self.repo / "prohibited-identifiers.json"
        shutil.copyfile(CONFIG_FIXTURE, self.inside)

    def git_environment(self, **overrides: str) -> dict[str, str]:
        env = os.environ.copy()
        for key in (
            "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE",
            "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
            "GIT_COMMON_DIR",
        ):
            env.pop(key, None)
        env.update(overrides)
        return env

    def test_git_work_tree_redirect_does_not_bypass_the_refusal(self):
        outside = self.root / "elsewhere"
        outside.mkdir()
        result = run_checker(
            checker_args(self.repo, self.rev_range, self.inside),
            env=self.git_environment(GIT_WORK_TREE=str(outside)),
        )
        self.assertEqual(2, result.returncode, decode(result.stdout))
        self.assertIn("work tree", decode(result.stderr))
        self.assertEqual("", decode(result.stdout))

    def test_git_dir_and_work_tree_redirect_do_not_bypass_the_refusal(self):
        outside = self.root / "redirected"
        outside.mkdir()
        result = run_checker(
            checker_args(self.repo, self.rev_range, self.inside),
            env=self.git_environment(
                GIT_DIR=str(self.repo / ".git"),
                GIT_WORK_TREE=str(outside),
            ),
        )
        self.assertEqual(2, result.returncode, decode(result.stdout))
        self.assertIn("work tree", decode(result.stderr))
        self.assertEqual("", decode(result.stdout))


class WorkTreeRootUnitTests(unittest.TestCase):
    def test_work_tree_root_preserves_a_trailing_space(self):
        module = load_checker_module()
        fake = subprocess.CompletedProcess(
            args=("git", "rev-parse", "--show-toplevel"),
            returncode=0,
            stdout=b"/tmp/synthetic repo \n",
            stderr=b"",
        )
        with mock.patch.object(module, "_git", return_value=fake):
            root = module._work_tree_root(Path("."))
        self.assertTrue(
            os.path.normcase(str(root)).endswith(
                os.path.normcase("synthetic repo ")
            ),
            "a legitimate trailing space was removed from the root",
        )


class ConfigRedactionTests(RepoTestCase):
    def test_config_error_does_not_echo_the_absolute_path(self):
        base = self.base()
        head = self.clean_commit()
        personal = self.root / "Synthetic Person Alpha"
        personal.mkdir()
        missing = personal / "config.json"
        result = run_checker(checker_args(
            self.repo, base + ".." + head, missing))
        self.assertEqual(2, result.returncode, decode(result.stderr))
        self.assertEqual("", decode(result.stdout))
        self.assertEqual(
            "prohibited-identifiers: ERROR config not found: <config>\n",
            decode(result.stderr),
        )
        combined = (decode(result.stdout) + decode(result.stderr)).casefold()
        self.assertNotIn("synthetic person alpha", combined)
        self.assertNotIn(str(personal).casefold(), combined)


class FixtureConventionsTests(unittest.TestCase):
    def test_fixture_conventions_config_values_are_synthetic(self):
        entries = load_config_entries()
        self.assertEqual(4, len(entries))
        for entry in entries:
            for value in entry["values"]:
                with self.subTest(class_id=entry["id"], value=value):
                    if entry["kind"] == "number":
                        self.assertRegex(value, r"^9[0-9]{4}$")
                    else:
                        self.assertTrue(
                            fixture_normalize(value).upper().startswith(
                                "SYNTHETIC"),
                            "fixture literal does not start with SYNTHETIC",
                        )
                    if "@" in value:
                        self.assertTrue(
                            value.casefold().endswith("example.invalid"),
                            "fixture address does not end with example.invalid",
                        )

    def test_fixture_conventions_addresses_use_example_invalid(self):
        for path in sorted(FIXTURES.rglob("*")):
            if not path.is_file() or path.suffix not in (".json", ".txt", ".md"):
                continue
            text = path.read_text(encoding="utf-8")
            for address in ADDRESS_RE.findall(text):
                with self.subTest(path=path.name):
                    self.assertTrue(
                        address.casefold().endswith("example.invalid"),
                        "fixture file contains a non-reserved address",
                    )

    def test_fixture_conventions_readme_documents_each_class(self):
        readme = read_fixture("README.md")
        for entry in load_config_entries():
            self.assertIn(entry["id"], readme)
        self.assertIn("SYNTHETIC", readme)
        self.assertIn("example.invalid", readme)
        self.assertIn("synthetic-only", readme.casefold())

    def test_fixture_conventions_dirty_and_clean_content(self):
        dirty_texts = (
            read_fixture("commit-dirty-message.txt")
            + read_fixture("commit-dirty-author.json")
            + read_fixture("pr-dirty.json")
        ).casefold()
        clean_texts = (
            read_fixture("commit-clean-message.txt")
            + read_fixture("commit-clean-author.json")
            + read_fixture("pr-clean.json")
        ).casefold()

        for entry in load_config_entries():
            values = entry["values"]
            if entry["kind"] == "number":
                self.assertIn("#" + values[0], dirty_texts)
            else:
                self.assertTrue(
                    any(value.casefold() in dirty_texts for value in values),
                    "dirty fixtures must contain at least one value for "
                    + entry["id"],
                )
            for value in values:
                self.assertNotIn(value.casefold(), clean_texts,
                                 "clean fixtures must not contain "
                                 + entry["id"] + " values")

    def test_fixture_conventions_variants_cover_the_product(self):
        messages = load_fixture("commit-variant-messages.json")["messages"]
        products = [
            value
            for entry in load_config_entries()
            if entry["id"] == "consumer-product"
            for value in entry["values"]
        ]
        for message in messages:
            normalized = fixture_normalize(message)
            self.assertTrue(
                any(fixture_normalize(product) in normalized
                    for product in products),
                "variant message does not contain a synthetic product",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
