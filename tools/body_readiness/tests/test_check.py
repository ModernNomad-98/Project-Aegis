"""Tests for the narrow body-readiness check."""

import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
CHECK_PATH = Path(__file__).resolve().parents[1] / "check.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures"

spec = importlib.util.spec_from_file_location("body_readiness_check", CHECK_PATH)
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def run_cli(body_name, comments_name="comments-1244.json"):
    command = [sys.executable, str(CHECK_PATH), "--body", str(FIXTURES / body_name), "--repo", str(REPO)]
    if comments_name:
        command += ["--comments-file", str(FIXTURES / comments_name)]
    result = subprocess.run(command, capture_output=True, text=True, cwd=str(REPO))
    return result.returncode, result.stdout


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True).stdout.strip()


class BodyReadinessTests(unittest.TestCase):
    def test_collapsed_body_reports_two_detached_and_one_source(self):
        code, out = run_cli("collapsed-body.md")
        self.assertEqual(1, code)
        self.assertIn("detached Row source record at body line 44", out)
        self.assertIn("detached Row source record at body line 48", out)
        self.assertIn("no recognised source form at body line 44", out)
        self.assertIn("Stage 5 audit report authored by pf08i-impl-auditor", out)
        self.assertEqual(3, out.count("at body line"))

    def test_free_text_source_fails_with_clean_structure(self):
        code, out = run_cli("free-text-source.md")
        self.assertEqual(1, code)
        self.assertIn("no recognised source form", out)
        self.assertNotIn("detached", out)

    def test_corrected_body_passes_with_comments(self):
        code, out = run_cli("corrected-body.md")
        self.assertEqual(0, code)
        self.assertIn("BODY READINESS: OK", out)

    def test_issuecomment_without_comments_file_fails(self):
        code, out = run_cli("corrected-body.md", comments_name=None)
        self.assertEqual(1, code)
        self.assertIn("issuecomment-7293844354 is not supplied", out)

    def test_compatibility_controls_pass(self):
        for name in ("row42.md", "span13.md", "named-dots.md", "grouped.md", "two-table.md",
                     "fenced-and-indented.md", "owed-note.md"):
            with self.subTest(name=name):
                code, out = run_cli(name)
                self.assertEqual(0, code, out)

    def test_surplus_record_is_detached(self):
        code, out = run_cli("surplus-record.md")
        self.assertEqual(1, code)
        self.assertIn("detached Row source record", out)

    def test_tree_and_blob_tokens_fail(self):
        tree = git("rev-parse", "HEAD^{tree}")
        blob = git("rev-parse", "HEAD:README.md")
        for token in (tree, blob):
            body = ("<!-- bound-field: skills -->\n\n| Skill | Stage / agent | How applied | Result / evidence |\n"
                    "| --- | --- | --- | --- |\n| skill-1 | S | a | ok |\n\n"
                    "<!-- Row source: agent=a; stage=S; round=1; row=1; target=unknown; "
                    "source=at " + token + "; binding=b -->\n<!-- bound-field: end -->\n")
            findings = check.inspect(body, REPO, {})
            self.assertTrue(any("is not a commit" in f for f in findings), findings)

    def test_head_token_is_not_a_hex_object_id(self):
        body = ("<!-- bound-field: skills -->\n\n| Skill | Stage / agent | How applied | Result / evidence |\n"
                "| --- | --- | --- | --- |\n| skill-1 | S | a | ok |\n\n"
                "<!-- Row source: agent=a; stage=S; round=1; row=1; target=unknown; "
                "source=at HEAD; binding=b -->\n<!-- bound-field: end -->\n")
        findings = check.inspect(body, REPO, {})
        self.assertTrue(any("no recognised source form" in f for f in findings), findings)

    def test_retained_capture_digest_passes(self):
        code, out = run_cli("capture-digest.md")
        self.assertEqual(0, code, out)
        self.assertIn("BODY READINESS: OK", out)

    def test_named_stage_reference_passes(self):
        body = ("<!-- bound-field: skills -->\n\n| Skill | Stage / agent | How applied | Result / evidence |\n"
                "| --- | --- | --- | --- |\n| skill-1 | S | a | ok |\n\n"
                "<!-- Row source: agent=a; stage=S; round=1; row=1; target=unknown; "
                "source=SD-C comment; binding=b -->\n<!-- bound-field: end -->\n")
        self.assertEqual([], check.inspect(body, REPO, {}))


    def test_capture_requires_a_locator_and_full_digest(self):
        digest = "b" * 64
        for source in ("sha256:" + digest, "sha256:" + digest[1:], "sha256:" + digest + "0",
                       "sha256:" + ("z" * 64) + " locator x"):
            body = ("<!-- bound-field: skills -->\n\n| Skill | Stage / agent | How applied | Result / evidence |\n"
                    "| --- | --- | --- | --- |\n| skill-1 | S | a | ok |\n\n"
                    "<!-- Row source: agent=a; stage=S; round=1; row=1; target=unknown; source=" + source
                    + "; binding=b -->\n<!-- bound-field: end -->\n")
            findings = check.inspect(body, REPO, {})
            self.assertTrue(any("no recognised source form" in f for f in findings), source)

    def test_any_recognised_form_resolves(self):
        digest = "c" * 64
        body = ("<!-- bound-field: skills -->\n\n| Skill | Stage / agent | How applied | Result / evidence |\n"
                "| --- | --- | --- | --- |\n| skill-1 | S | a | ok |\n\n"
                "<!-- Row source: agent=a; stage=S; round=1; row=1; target=unknown; "
                "source=at deadbeef sha256:" + digest + " locator x; binding=b -->\n<!-- bound-field: end -->\n")
        self.assertEqual([], check.inspect(body, REPO, {}))

    def test_duplicate_text_reports_the_real_record_line(self):
        code, out = run_cli("duplicate-text.md")
        self.assertEqual(1, code)
        self.assertIn("at body line 13", out)
        self.assertNotIn("at body line 8", out)


if __name__ == "__main__":
    unittest.main()
