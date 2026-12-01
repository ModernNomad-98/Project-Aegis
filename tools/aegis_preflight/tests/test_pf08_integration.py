"""End-to-end test: PF-08 composes with the real evidence-reuse validator.

The unit tests in this suite replace the subprocess runner, so they prove how
PF-08 reads a result, not that the caller, the subprocess, the repository
selection, the record and the response work together. This test uses the real
subprocess and the real validator against a throwaway repository with real
commits.

What it proves: with the code root set to the subject repository, a correctly
bound reuse record passes PF-08, and the same record with one affected path
that disagrees with the repository delta blocks with RU-13_DELTA_MISMATCH.

What it does not prove: the CLI path. The CLI never supplies code_root, so the
repository PF-08 validates there is the tool checkout; selecting another
repository with --repo-root would need a production change.

Two pieces of plumbing are deliberate:

* PYTHONPATH is prepended with the project root because the validator runs with
  cwd set to the throwaway repository, where the tools package does not exist.
* The subject repository carries docs/conformance/requirements.v1.json. The CLI
  loads its requirement catalog from the repository it validates and fails
  closed without it (RU-10_INCOMPLETE_DECISION), so the fixture must supply the
  id the record cites.

The reuse fixture builders live in another tool's test module, which has its own
top-level _fixtures.py. Both test directories are plain directories, so a normal
import binds whichever _fixtures loads first. This module therefore loads the
reuse files under unique names and rebinds the builder's fixtures attribute
before use; the guard in setUp fails loudly if that ever stops working.
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import stat
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
EVIDENCE_TESTS = REPO_ROOT / "tools" / "aegis_evidence_reuse" / "tests"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(EVIDENCE_TESTS) not in sys.path:
    sys.path.insert(0, str(EVIDENCE_TESTS))

from tools.aegis_preflight import checks, models  # noqa: E402


def load_unique(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def clear_and_remove(root: Path) -> None:
    for current, _dirs, files in os.walk(root):
        for name in files:
            target = Path(current) / name
            try:
                os.chmod(target, stat.S_IWRITE)
            except OSError:
                pass
    shutil.rmtree(root, ignore_errors=True)


class Pf08IntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self._old_pythonpath = os.environ.get("PYTHONPATH")
        os.environ["PYTHONPATH"] = str(REPO_ROOT) + os.pathsep + (self._old_pythonpath or "")

        self.reuse = load_unique("pf08_reuse_fixtures", EVIDENCE_TESTS / "_fixtures.py")
        self.dependency = load_unique("pf08_reuse_dependency", EVIDENCE_TESTS / "test_dependency.py")
        self.dependency.fixtures = self.reuse

        self.assertIn(
            os.path.join("aegis_evidence_reuse", "tests", "_fixtures.py"),
            self.dependency.fixtures.__file__,
            "the reuse fixture module was shadowed by another test module's _fixtures.py",
        )

        case = self.dependency.DependencyTests()
        case.setUp()
        self.addCleanup(clear_and_remove, case.repo.root)
        self.case = case
        self.assertEqual(case.case["case_id"], "valid-docs-only")

        repo = case.repo
        catalog = repo.root / "docs" / "conformance"
        catalog.mkdir(parents=True)
        (catalog / "requirements.v1.json").write_text(
            json.dumps({"requirements": [{"requirement_id": "MG1"}]}), encoding="utf-8"
        )
        self.dependency.git(repo.root, "add", "-A")
        self.dependency.git(repo.root, "commit", "-m", "requirement catalog")
        repo.source = self.dependency.git(repo.root, "rev-parse", "HEAD")

        self.target = repo.commit({"docs/a.md": "two\n"})
        self.work = repo.root / "_pf08"
        self.work.mkdir()

    def tearDown(self) -> None:
        if self._old_pythonpath is None:
            os.environ.pop("PYTHONPATH", None)
        else:
            os.environ["PYTHONPATH"] = self._old_pythonpath

    def run_pf08(self, record: dict, evidence: list, name: str) -> dict:
        record_path = self.work / ("record-" + name + ".json")
        record_path.write_text(json.dumps(record), encoding="utf-8")
        document = {
            "subject": {"candidate": {"head_sha": self.target}, "change_id": 42},
            "inputs": {"reuse_decisions": [record_path.name], "evidence": evidence},
        }
        bundle_path = self.work / ("bundle-" + name + ".json")
        bundle_path.write_text(json.dumps(document), encoding="utf-8")
        context = checks.Context(
            bundle=models.Bundle(path=bundle_path, document=document),
            repo_root=self.case.repo.root,
            fixture_mode=True,
            code_root=self.case.repo.root,
        )
        return checks.check_pf08(context)

    def test_valid_record_passes_through_the_real_validator(self) -> None:
        record, evidence = self.case.build(self.target, files=("docs/a.md",))
        result = self.run_pf08(record, evidence, "valid")
        self.assertEqual("PASS", result["status"], result["message"])
        self.assertEqual("OK", result["reason_code"])
        self.assertIn("1 reuse decision(s) validated VALID", result["message"])
        self.assertNotIn("nothing to reuse", result["message"])

    def test_false_affected_path_blocks(self) -> None:
        record, evidence = self.case.build(
            self.target, files=("docs/a.md",), extra_inputs=("docs/other.md",)
        )
        result = self.run_pf08(record, evidence, "false-claim")
        self.assertEqual("BLOCKED", result["status"], result["message"])
        self.assertEqual("PF08_REUSE_NOT_VALID", result["reason_code"])
        self.assertIn("RU-13_DELTA_MISMATCH", result["message"])


if __name__ == "__main__":
    unittest.main()
