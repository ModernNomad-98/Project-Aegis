"""A kept reservation is counted until an attested settlement record closes it.

Offline: GitHub is the in-memory fake already used by the allowance-history
tests, and every settlement record is a temporary file. Only
`test_committed_settlement_records_are_valid` reads the committed folder.
"""

from __future__ import annotations

import ast
import json
import re
import tempfile
import textwrap
import unittest
from pathlib import Path

import yaml

from tools.behavioral_eval_runner.live import workflow_runtime
from tools.behavioral_eval_runner.tests.live_helpers import REPO_ROOT
from tools.behavioral_eval_runner.tests.test_live_workflow_runtime import (
    FakeGH,
    artifact,
    page,
    run,
)

WORKFLOW = Path(REPO_ROOT) / ".github/workflows/eval-run.yml"
STATE_NAME = "ber-shared-allowance-state"
TRIAL = "eval-run.yml"
SMOKE = "eval-smoke.yml"


def _state(run_id, held, *, status=None, identity=None):
    return {
        "schema": "ber-reservation-state/1.0.0",
        "status": status or ("CANCELLED" if held else "TRUE_UP"),
        "allowance_id": "pilot-a-recovery-20261031",
        "workflow_run_id": str(run_id),
        "identity": identity or f"ber-{run_id}-case-a1",
        "outstanding_reservations_cents": held,
        "ledger_spend_cents": 3_000,
        "smoke_spend_cents": 18,
        "ceiling_cents": 6_000,
    }


def _record(run_id, held, uncounted, **overrides):
    record = {
        "schema": "ber-reservation-settlement/1.0.0",
        "status": "ATTESTED",
        "workflow": TRIAL,
        "run_id": str(run_id),
        "state_identity": f"ber-{run_id}-case-a1",
        "state_status": "CANCELLED",
        "held_cents": held,
        "uncounted_spend_cents": uncounted,
        "evidence_ref": "synthetic provider usage line",
        "attested_by": "synthetic owner",
        "attested_on": "2027-01-02",
        "attestation_ref": "synthetic attestation",
        "limitations": [],
    }
    record.update(overrides)
    return record


def _draft(run_id, held, **overrides):
    fields = {"attested_by": "", "attested_on": "", "attestation_ref": ""}
    fields.update(overrides)
    return _record(run_id, held, 0, status="PENDING", **fields)


class ReservationHoldTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self._folders = 0

    def _records(self, *records):
        self._folders += 1
        folder = self.tmp / f"records-{self._folders}"
        folder.mkdir()
        for index, record in enumerate(records):
            (folder / f"{index}.json").write_text(
                json.dumps(record), encoding="utf-8"
            )
        return folder

    def _collect(self, trial=(), smoke=(), records=(), unlisted=()):
        """Collect over ended runs given as states; `unlisted` runs have none."""
        artifacts, payloads = {}, {}
        for state in (*trial, *smoke):
            run_id = state["workflow_run_id"]
            artifacts[run_id] = [artifact(STATE_NAME)]
            payloads[(run_id, STATE_NAME)] = ("allowance-state.json", state)
        for run_id in unlisted:
            artifacts[str(run_id)] = []
        fake = FakeGH(
            {
                "trial": [page(
                    [run(int(s["workflow_run_id"])) for s in trial]
                    + [run(run_id) for run_id in unlisted]
                )],
                "smoke": [page([run(int(s["workflow_run_id"])) for s in smoke])],
            },
            artifacts, payloads,
        )
        return workflow_runtime.collect_latest_allowance_state(
            gh=fake, repository="o/r", work_dir=self.tmp / "work",
            settlement_records_dir=self._records(*records),
        )

    def _held(self, **kwargs):
        state = self._collect(**kwargs)
        self.assertEqual(workflow_runtime.validate_state(state), state)
        return state["outstanding_reservations_cents"]

    def test_later_run_state_does_not_replace_kept_trial_reservation(self):
        kept = _state(100, 2_982)
        with self.subTest("a later smoke run settles its own reservation"):
            later = _state(101, 0, identity="eval-smoke-admission")
            self.assertEqual(self._held(trial=[kept], smoke=[later]), 2_982)
        with self.subTest("a later admitted trial run settles its own reservation"):
            self.assertEqual(self._held(trial=[kept, _state(102, 0)]), 2_982)

    def test_two_kept_reservations_are_both_counted(self):
        smoke = _state(101, 200, status="RESERVED", identity="eval-smoke-admission")
        self.assertEqual(
            self._held(trial=[_state(100, 2_982)], smoke=[smoke]), 3_182,
        )

    def test_waiting_rerun_keeps_its_first_attempts_hold_counted(self):
        # A re-run waits for the shared lock while another run is admitted.
        waiting = {**run(100, attempt=2, conclusion=None), "status": "queued"}
        fake = FakeGH(
            {"trial": [page([waiting])], "smoke": [page([])]},
            {"100": [artifact(STATE_NAME)]},
            {("100", STATE_NAME): ("allowance-state.json", _state(100, 2_982))},
        )
        state = workflow_runtime.collect_latest_allowance_state(
            gh=fake, repository="o/r", work_dir=self.tmp / "work",
            settlement_records_dir=self._records(),
        )
        self.assertIsNotNone(state)
        self.assertEqual(state["outstanding_reservations_cents"], 2_982)

    def test_attested_settlement_replaces_hold_with_uncounted_spend(self):
        kept, settled = _state(100, 2_982), _record(100, 2_982, 37)
        with self.subTest("the state is still listed"):
            self.assertEqual(self._held(trial=[kept], records=[settled]), 37)
        with self.subTest("the state is no longer listed"):
            self.assertEqual(self._held(unlisted=[100], records=[settled]), 37)
        with self.subTest("another hold is not released"):
            self.assertEqual(
                self._held(trial=[kept, _state(103, 500)], records=[settled]), 537,
            )
        with self.subTest("a draft releases nothing"):
            draft = _draft(100, 2_982)
            self.assertEqual(self._held(trial=[kept], records=[draft]), 2_982)
            self.assertEqual(self._held(unlisted=[100], records=[draft]), 2_982)

    def test_invalid_or_mismatched_settlement_record_refuses(self):
        good = _record(100, 2_982, 37)
        missing = {k: v for k, v in good.items() if k != "evidence_ref"}
        bad = {
            "another run's hold": [_record(101, 2_982, 37)],
            "another identity": [{**good, "state_identity": "ber-100-case-a2"}],
            "another status": [{**good, "state_status": "RESERVED"}],
            "another amount": [{**good, "held_cents": 2_981}],
            "another workflow": [{**good, "workflow": SMOKE}],
            "cost above the hold": [{**good, "uncounted_spend_cents": 2_983}],
            "negative cost": [{**good, "uncounted_spend_cents": -1}],
            "cost is not whole cents": [{**good, "uncounted_spend_cents": 0.5}],
            "holds nothing": [{**good, "held_cents": 0, "uncounted_spend_cents": 0}],
            "settled status": [{**good, "state_status": "TRUE_UP"}],
            "unknown workflow": [{**good, "workflow": "other.yml"}],
            "unknown schema": [{**good, "schema": "ber-reservation-settlement/2.0.0"}],
            "unknown status": [{**good, "status": "APPROVED"}],
            "run id is not a run id": [{**good, "run_id": "run-100"}],
            "unknown field": [{**good, "note": "x"}],
            "missing field": [missing],
            "attested with no attestation": [{**good, "attestation_ref": " "}],
            "draft carrying an attestation": [_draft(100, 2_982, attested_by="x")],
            "limitations is not a list": [{**good, "limitations": "none"}],
            "not an object": [[good]],
            "two records for one run": [good, good],
        }
        trial = [_state(100, 2_982), _state(101, 0)]
        self.assertEqual(self._held(trial=trial, records=[good]), 37)
        for label, records in bad.items():
            with self.subTest(label), self.assertRaises(ValueError):
                self._collect(trial=trial, records=records)
        with self.subTest("unreadable file"):
            folder = self._records()
            (folder / "100.json").write_text("{", encoding="utf-8")
            with self.assertRaises(ValueError):
                workflow_runtime.load_settlement_records(folder)

    def test_no_state_and_no_record_returns_none(self):
        self.assertIsNone(self._collect())
        self.assertIsNone(self._collect(unlisted=[100]))

    def test_trial_state_uploads_keep_the_resume_record_retention(self):
        retention = {}
        workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
        for job in workflow["jobs"].values():
            for step in job["steps"]:
                if str(step.get("uses", "")).startswith("actions/upload-artifact@"):
                    options = step["with"]
                    retention[options["name"]] = options.get("retention-days")
        resume = retention["ber-resume-manifest"]
        self.assertEqual(
            {name: retention[name] for name in workflow_runtime.TRIAL_ARTIFACT_NAMES},
            dict.fromkeys(workflow_runtime.TRIAL_ARTIFACT_NAMES, resume),
        )
        self.assertEqual(
            {name: retention[name] for name in workflow_runtime.STATE_ARTIFACT_NAMES},
            dict.fromkeys(workflow_runtime.STATE_ARTIFACT_NAMES, resume),
        )

    def test_committed_settlement_records_are_valid(self):
        folder = workflow_runtime.SETTLEMENT_RECORDS_DIR
        names = {path.name for path in folder.iterdir()} - {"README.md"}
        records = workflow_runtime.load_settlement_records()
        self.assertEqual(names, {run_id + ".json" for run_id in records})

    def test_resume_merge_carries_settlement_fields(self):
        text = WORKFLOW.read_text(encoding="utf-8")
        merges = []
        for block in re.findall(r"python -P - <<'PY'\n(.*?)\n\s*PY\n", text, re.DOTALL):
            for node in ast.walk(ast.parse(textwrap.dedent(block))):
                if (
                    isinstance(node, ast.Assign)
                    and isinstance(node.value, ast.Dict)
                    and ast.unparse(node.targets[0]) == "merged[case_id][attempt]"
                ):
                    merges.append({
                        ast.literal_eval(key): ast.unparse(value)
                        for key, value in zip(node.value.keys, node.value.values)
                    })
        self.assertEqual(len(merges), 1)
        for field in (
            "settlement_status",
            "settlement_reason",
            "observed_ledger_spent_cents",
            "settlement_run_id",
        ):
            self.assertIn(f"record.get('{field}')", merges[0].get(field, ""), field)


if __name__ == "__main__":
    unittest.main()
