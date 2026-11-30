"""RU-13 dependency verification tests, over a throwaway repository."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import unittest
import uuid
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import _fixtures as fixtures  # noqa: E402
from tools.aegis_evidence_reuse import schema, validate  # noqa: E402

TMP_ROOT = Path(__file__).resolve().parent / "_test_tmp"


def git(root: Path, *args: str) -> str:
    proc = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    if proc.returncode != 0:
        raise AssertionError(proc.stderr)
    return proc.stdout.strip()


class Repo:
    def __init__(self) -> None:
        TMP_ROOT.mkdir(parents=True, exist_ok=True)
        self.root = TMP_ROOT / ("r" + uuid.uuid4().hex[:10])
        self.root.mkdir()
        git(self.root, "init", "-b", "main")
        git(self.root, "config", "user.email", "t@example.com")
        git(self.root, "config", "user.name", "t")
        git(self.root, "config", "core.autocrlf", "false")
        git(self.root, "remote", "add", "origin", "https://github.com/TestOrg/example-repo.git")
        (self.root / "README.md").write_text("one\n", encoding="utf-8")
        git(self.root, "add", ".")
        git(self.root, "commit", "-m", "one")
        self.source = git(self.root, "rev-parse", "HEAD")

    def commit(self, files: dict) -> str:
        for name, content in files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-m", "change")
        return git(self.root, "rev-parse", "HEAD")

    def tree(self, head: str) -> str:
        return git(self.root, "rev-parse", head + "^{tree}")

    def close(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)


def canonical_digest(root: Path, a: str, b: str) -> tuple:
    raw = subprocess.run(
        ["git", "-C", str(root), "-c", "core.quotePath=false", "diff", "--no-renames", "-z",
         "--name-status", a, b], capture_output=True).stdout.split(b"\x00")
    pairs, i = [], 0
    while i + 1 < len(raw):
        if raw[i]:
            pairs.append((raw[i].decode(), raw[i + 1].decode()))
        i += 2
    pairs.sort(key=lambda kv: kv[1])
    body = "".join(s + "\t" + p + "\n" for s, p in pairs)
    return pairs, hashlib.sha256(body.encode()).hexdigest()


class DependencyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = Repo()
        self.case = fixtures.load_case("valid-docs-only")

    def tearDown(self) -> None:
        self.repo.close()

    def build(self, target: str, *, files=("README.md",), class_="DOCS_TEXT_ONLY",
              count=None, digest=None, extra_inputs=(), evidence_head=None):
        record = fixtures.build_record(self.case)
        pairs, real_digest = canonical_digest(self.repo.root, self.repo.source, target)
        record["source"]["source_head"] = self.repo.source
        record["source"]["source_tree"] = self.repo.tree(self.repo.source)
        record["source"]["source_base"] = self.repo.source
        record["target"]["target_head"] = target
        record["target"]["target_tree"] = self.repo.tree(target)
        record["target"]["target_base"] = self.repo.source
        record["delta_class"] = class_
        record["affected_inputs"] = sorted([p for _s, p in pairs] + list(extra_inputs))
        record["full_diff"]["file_count"] = len(pairs) if count is None else count
        record["full_diff"]["name_only_sha256"] = real_digest if digest is None else digest
        record["full_diff"]["name_only_ref"] = "EV-1"
        record["subject"]["repo"] = {"owner": "TestOrg", "name": "example-repo"}
        evidence = [
            {"evidence_id": "EV-1", "sha256": "1" * 64, "head": self.repo.source, "kind": "docs-review"},
            {"evidence_id": "EV-2", "sha256": "2" * 64, "head": evidence_head or target, "kind": "docs-review"},
        ]
        record["source"]["evidence_ids"] = ["EV-1"]
        for check in record["target_delta_checks"]:
            check["evidence_ref"] = "EV-2"
        record["provenance"]["declared_payload_sha256"] = schema.payload_digest(record)
        record["provenance"]["declared_payload_bytes"] = schema.payload_bytes(record)
        return record, evidence

    def run_case(self, record, evidence):
        record["provenance"]["declared_payload_sha256"] = schema.payload_digest(record)
        record["provenance"]["declared_payload_bytes"] = schema.payload_bytes(record)
        return validate.validate_record(record, target_head=record["target"]["target_head"],
                                        change_id=42, evidence_records=evidence,
                                        requirement_ids={"MG1"}, repo_root=self.repo.root)

    def codes(self, result):
        return {v["code"] for v in result["violations"]}

    def test_01_valid(self):
        target = self.repo.commit({"docs/a.md": "two\n"})
        record, evidence = self.build(target, files=("docs/a.md",))
        result = self.run_case(record, evidence)
        self.assertEqual(result["effective_decision"], "VALID", result["violations"])

    def test_02_count_mismatch(self):
        target = self.repo.commit({"docs/a.md": "two\n"})
        record, evidence = self.build(target, count=7)
        self.assertIn("RU-13_COUNT_MISMATCH", self.codes(self.run_case(record, evidence)))

    def test_03_delta_mismatch(self):
        target = self.repo.commit({"docs/a.md": "two\n"})
        record, evidence = self.build(target, extra_inputs=("docs/other.md",))
        self.assertIn("RU-13_DELTA_MISMATCH", self.codes(self.run_case(record, evidence)))

    def test_04_class_mismatch(self):
        target = self.repo.commit({"docs/a.md": "two\n", "tools/x.py": "print(1)\n"})
        record, evidence = self.build(target, files=("docs/a.md", "tools/x.py"))
        self.assertIn("RU-13_CLASS_MISMATCH", self.codes(self.run_case(record, evidence)))

    def test_05_ancestry(self):
        target = self.repo.commit({"docs/a.md": "two\n"})
        record, evidence = self.build(target)
        record["source"]["source_head"], record["target"]["target_head"] = target, self.repo.source
        record["source"]["source_tree"] = self.repo.tree(target)
        record["target"]["target_tree"] = self.repo.tree(self.repo.source)
        self.assertIn("RU-13_ANCESTRY", self.codes(self.run_case(record, evidence)))

    def test_06_tree_mismatch(self):
        target = self.repo.commit({"docs/a.md": "two\n"})
        record, evidence = self.build(target)
        record["target"]["target_tree"] = self.repo.tree(self.repo.source)
        self.assertIn("RU-13_TREE_MISMATCH", self.codes(self.run_case(record, evidence)))

    def test_07_evidence_head(self):
        target = self.repo.commit({"docs/a.md": "two\n"})
        record, evidence = self.build(target, evidence_head=self.repo.source)
        self.assertIn("RU-13_EVIDENCE_UNBOUND", self.codes(self.run_case(record, evidence)))

    def test_08_digest(self):
        target = self.repo.commit({"docs/a.md": "two\n"})
        record, evidence = self.build(target, digest="0" * 64)
        self.assertIn("RU-13_DIFF_DIGEST", self.codes(self.run_case(record, evidence)))

    def test_09_object_type(self):
        target = self.repo.commit({"docs/a.md": "two\n"})
        record, evidence = self.build(target)
        record["target"]["target_head"] = self.repo.tree(target)
        self.assertIn("RU-13_OBJECT_TYPE", self.codes(self.run_case(record, evidence)))

    def test_10_repo_identity(self):
        target = self.repo.commit({"docs/a.md": "two\n"})
        record, evidence = self.build(target)
        record["subject"]["repo"]["name"] = "other-repo"
        record["provenance"]["declared_payload_sha256"] = schema.payload_digest(record)
        record["provenance"]["declared_payload_bytes"] = schema.payload_bytes(record)
        self.assertIn("RU-13_REPO_MISMATCH", self.codes(self.run_case(record, evidence)))



    def test_11_base_not_ancestor(self):
        target = self.repo.commit({"docs/a.md": "two\n"})
        record, evidence = self.build(target)
        record["source"]["source_base"] = target
        self.assertIn("RU-13_BASE_UNRESOLVED", self.codes(self.run_case(record, evidence)))

    def test_12_rename_counts_two(self):
        git(self.repo.root, "mv", "README.md", "renamed.md")
        git(self.repo.root, "commit", "-m", "rename")
        target = git(self.repo.root, "rev-parse", "HEAD")
        record, evidence = self.build(target)
        pairs, _digest = canonical_digest(self.repo.root, self.repo.source, target)
        self.assertEqual(len(pairs), 2, pairs)
        self.assertEqual(record["full_diff"]["file_count"], 2)
        result = self.run_case(record, evidence)
        self.assertEqual(result["effective_decision"], "VALID", result["violations"])

    def test_13_non_ascii_path(self):
        target = self.repo.commit({"docs/\u00fcn\u00efcode.md": "x\n"})
        record, evidence = self.build(target)
        result = self.run_case(record, evidence)
        self.assertEqual(result["effective_decision"], "VALID", result["violations"])

    def test_14_name_only_ref_unresolved(self):
        target = self.repo.commit({"docs/a.md": "two\n"})
        record, evidence = self.build(target)
        record["full_diff"]["name_only_ref"] = "does/not/exist"
        self.assertIn("RU-13_DIFF_REF", self.codes(self.run_case(record, evidence)))

    def test_16_mode_only_change(self):
        git(self.repo.root, "update-index", "--chmod=+x", "README.md")
        git(self.repo.root, "commit", "-m", "mode")
        target = git(self.repo.root, "rev-parse", "HEAD")
        pairs, _digest = canonical_digest(self.repo.root, self.repo.source, target)
        if not pairs:
            self.skipTest("this filesystem does not record file-mode changes")
        record, evidence = self.build(target)
        result = self.run_case(record, evidence)
        self.assertEqual(result["effective_decision"], "VALID", result["violations"])

    def test_15_owner_mismatch(self):
        target = self.repo.commit({"docs/a.md": "two\n"})
        record, evidence = self.build(target)
        record["subject"]["repo"]["owner"] = "SomeoneElse"
        self.assertIn("RU-13_REPO_MISMATCH", self.codes(self.run_case(record, evidence)))


if __name__ == "__main__":
    unittest.main()
