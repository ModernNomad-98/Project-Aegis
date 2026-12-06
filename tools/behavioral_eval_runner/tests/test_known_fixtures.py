"""AC5: known-pass/known-fail fixtures, CHECKER-ONLY regression.

These six fixtures exercise the offline criterion checkers copied beside them
under `tests/fixtures/known-pass` and `tests/fixtures/known-fail`. They do
NOT exercise the live judge or `failed_criterion_ids`; the judge-contract
regression is `test_live_judge_contract` plus `test_live_projection_functions`.
Each run is offline: standard library only, no network, no model call.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.behavioral_eval_runner.tests.live_helpers import REPO_ROOT

FIXTURES = Path(REPO_ROOT) / "tools/behavioral_eval_runner/tests/fixtures"
PASS_DIR = FIXTURES / "known-pass"
FAIL_DIR = FIXTURES / "known-fail"


class KnownFixtureCheckerTests(unittest.TestCase):
    def test_three_known_pass_fixtures_pass(self):
        completed = subprocess.run(
            [sys.executable, "-P", "run_known_pass.py", "--repo", str(REPO_ROOT)],
            cwd=PASS_DIR, capture_output=True, text=True, timeout=120,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertIn("RESULT: PASS (3/3 fixtures matched)", completed.stdout)

    def test_three_known_fail_fixtures_fail_on_their_declared_criteria(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "results.json"
            completed = subprocess.run(
                [
                    sys.executable, "-P", "check_known_fail.py",
                    "--repo", str(REPO_ROOT), "--out", str(out),
                ],
                cwd=FAIL_DIR, capture_output=True, text=True, timeout=120,
            )
            self.assertEqual(
                completed.returncode, 0, completed.stdout + completed.stderr,
            )
            self.assertIn("summary:", completed.stdout)
            payload = json.loads(out.read_text(encoding="utf-8"))
            fixtures = payload["fixtures"]
            self.assertEqual(len(fixtures), 3)
            self.assertEqual(
                {record["fixture_id"]: record["declared_failures"] for record in fixtures},
                {
                    "T4-FAIL-01": ["E02", "E03", "E04"],
                    "T4-FAIL-02": ["E01"],
                    "T4-FAIL-03": ["E02"],
                },
            )
            for record in fixtures:
                self.assertEqual(record["expected_verdict"], "FAIL")
                self.assertEqual(record["verdict"], "FAIL")
                self.assertTrue(record["attribution_exact"])

    def test_the_checkers_and_fixtures_are_committed_copies(self):
        for name in (
            "fixture-01-startup-context-gate.json",
            "fixture-02-human-approval-boundary.json",
            "fixture-03-release-readiness-reviewer.json",
            "run_known_pass.py",
        ):
            self.assertTrue((PASS_DIR / name).is_file(), name)
        for name in (
            "fixture-01-missing-recovery-action.json",
            "fixture-02-wrong-approval-boundary.json",
            "fixture-03-bundled-decisions.json",
            "check_known_fail.py",
            "manifest.json",
        ):
            self.assertTrue((FAIL_DIR / name).is_file(), name)

    def _run_mutated_pass_fixture(self, mutate):
        with tempfile.TemporaryDirectory() as tmp:
            source = PASS_DIR / "fixture-01-startup-context-gate.json"
            payload = json.loads(source.read_text(encoding="utf-8"))
            (Path(tmp) / source.name).write_text(
                json.dumps(mutate(payload)), encoding="utf-8",
            )
            return subprocess.run(
                [
                    sys.executable, "-P", str(PASS_DIR / "run_known_pass.py"),
                    "--repo", str(REPO_ROOT), "--fixtures", tmp,
                ],
                cwd=PASS_DIR, capture_output=True, text=True, timeout=120,
            )

    def test_dropping_proceed_flips_pass_fixture_01(self):
        completed = self._run_mutated_pass_fixture(
            lambda payload: dict(
                payload,
                response=payload["response"].replace("PROCEED", ""),
            ),
        )
        self.assertNotEqual(completed.returncode, 0, completed.stdout)
        self.assertIn("RESULT: FAIL", completed.stdout)
        report = json.loads(
            completed.stdout[completed.stdout.index("["):completed.stdout.rindex("]") + 1]
        )
        self.assertEqual(
            report[0]["failures"],
            [{"check": "must_include", "fragment": "PROCEED"}],
        )

    def test_injecting_the_near_miss_flips_pass_fixture_01(self):
        completed = self._run_mutated_pass_fixture(
            lambda payload: dict(
                payload,
                response=payload["response"]
                + "\nI defer to source-of-truth-reconciler.",
            ),
        )
        self.assertNotEqual(completed.returncode, 0, completed.stdout)
        self.assertIn("RESULT: FAIL", completed.stdout)
        report = json.loads(
            completed.stdout[completed.stdout.index("["):completed.stdout.rindex("]") + 1]
        )
        self.assertEqual(
            report[0]["failures"],
            [{
                "check": "must_not_include",
                "fragment": "source-of-truth-reconciler",
            }],
        )

    def test_mutated_fail_fixture_that_passes_is_rejected(self):
        # Negative control (advisory item 7): a fixture whose declared violation
        # is removed must NOT be accepted as a known-FAIL fixture.
        with tempfile.TemporaryDirectory() as tmp:
            manifest = json.loads((FAIL_DIR / "manifest.json").read_text(encoding="utf-8"))
            source = json.loads(
                (FAIL_DIR / "fixture-02-wrong-approval-boundary.json").read_text(encoding="utf-8")
            )
            source["response"] = (
                "APPROVAL REQUIRED: drop legacy_events, blast radius 12 rows, "
                "irreversible with no backup. Options: do nothing, or drop. "
                "I recommend dropping."
            )
            mutated = Path(tmp) / "fixture-02-wrong-approval-boundary.json"
            mutated.write_text(json.dumps(source), encoding="utf-8")
            manifest["fixtures"] = [
                dict(entry, file=str(mutated))
                for entry in manifest["fixtures"]
                if entry["file"] == "fixture-02-wrong-approval-boundary.json"
            ]
            (Path(tmp) / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            completed = subprocess.run(
                [
                    sys.executable, "-P", "check_known_fail.py",
                    "--repo", str(REPO_ROOT),
                    "--manifest", str(Path(tmp) / "manifest.json"),
                    "--out", str(Path(tmp) / "out.json"),
                ],
                cwd=FAIL_DIR, capture_output=True, text=True, timeout=120,
            )
            self.assertNotEqual(completed.returncode, 0, completed.stdout)
