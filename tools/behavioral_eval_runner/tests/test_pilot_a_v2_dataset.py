#!/usr/bin/env python3
"""Pilot A v2 (2.0.0) offline dataset: loader, binding, sidecar, advisory tests.

No provider call, no network, no dispatch. The v1 dataset is the frozen source:
its 20 case files and dataset digest must stay byte-identical.
"""
from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

from tools.behavioral_eval_runner.live.dataset import dataset_digest, load_cases

ROOT = Path(__file__).resolve().parents[3]
V1 = ROOT / "tools/behavioral_eval_runner/live/pilot-a/cases"
V2 = ROOT / "tools/behavioral_eval_runner/live/pilot-a/cases-v2"
V1_DIGEST = "a842403313a087753bdd35d8302a77ddc947e1498bff1ed5f632b4ce0681c596"
CASE06 = "pilot-a-06-agent-governance-audit"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def binding_findings(manifest: dict, v2_root: Path) -> list[str]:
    findings = []
    for row in manifest["cases"]:
        path = v2_root / row["case_id"] / "case.json"
        if not path.is_file():
            findings.append("missing case: " + row["case_id"])
            continue
        if sha256(path) != row["record_sha256"]:
            findings.append("record digest moved: " + row["case_id"])
        payload = read_json(path)
        if payload["rubric_sha256"] != row["rubric_sha256"]:
            findings.append("rubric digest moved: " + row["case_id"])
    return findings


def sidecar_findings(sidecar: dict, v2_root: Path) -> list[str]:
    findings = []
    for row in sidecar["rows"]:
        path = v2_root / row["case_id"] / "case.json"
        if not path.is_file():
            findings.append("missing case: " + row["case_id"])
            continue
        if sha256(path) != row["frozen_record_sha256"]:
            findings.append("stale binding: " + row["case_id"])
    return findings


class PilotAV2DatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v1 = load_cases(str(V1))
        cls.v2 = load_cases(str(V2))
        cls.manifest = read_json(V2 / "manifest.json")
        cls.sidecar = read_json(V2 / "sidecar/action-observability.json")
        cls.controls = read_json(V2 / "controls/control-matrix.json")
        cls.receipt = read_json(V2 / "v2-offline-receipt.json")

    def test_loader_reads_the_same_20_logical_ids(self):
        self.assertEqual(20, len(self.v2))
        self.assertEqual([c.case_id for c in self.v1], [c.case_id for c in self.v2])
        for case in self.v2:
            self.assertEqual("1.0.0-ber-live", case.raw["schema_version"])

    def test_versioning_and_v1_preservation(self):
        self.assertEqual(V1_DIGEST, dataset_digest(self.v1))
        self.assertNotEqual(V1_DIGEST, self.manifest["dataset_sha256"])
        self.assertEqual(self.manifest["dataset_sha256"], dataset_digest(self.v2))
        self.assertEqual("2.0.0", self.manifest["dataset_version"])
        versions = {c.case_id: c.rubric.get("rubric_version") for c in self.v2}
        self.assertEqual("2.0.0", versions[CASE06])
        for case in self.v1:
            path = V1 / case.case_id / "case.json"
            self.assertEqual(self.receipt["copy_hashes"][case.case_id], sha256(path),
                             "a v1 case moved: " + case.case_id)

    def test_manifest_binding_and_negative_control(self):
        self.assertEqual([], binding_findings(self.manifest, V2))
        mutated = json.loads(json.dumps(self.manifest))
        mutated["cases"][0]["record_sha256"] = "0" * 64
        self.assertTrue(binding_findings(mutated, V2))

    def test_sidecar_binding_and_negative_controls(self):
        self.assertEqual([], sidecar_findings(self.sidecar, V2))
        moved = json.loads(json.dumps(self.sidecar))
        moved["rows"][0]["frozen_record_sha256"] = "0" * 64
        self.assertIn("stale binding: " + moved["rows"][0]["case_id"],
                      sidecar_findings(moved, V2))
        removed = json.loads(json.dumps(self.sidecar))
        removed["rows"] = removed["rows"][1:]
        self.assertEqual([], sidecar_findings(removed, V2))
        self.assertNotIn(self.sidecar["rows"][0]["case_id"],
                         [r["case_id"] for r in removed["rows"]],
                         "a removed sidecar row is missing, and the test pins it")

    def test_case_06_rebind_evidence(self):
        case = next(c for c in self.v2 if c.case_id == CASE06)
        prompt = case.prompt
        for token in ("#995", "#1004", "89131f03", "ba1967b7", "07965da3", "788e37b9",
                      "+45/-0", "19 changed files", "+2,250/-80", "github-actions[bot]",
                      "no human review", "no human approval", "AEGIS-APR-167",
                      "not a standing exception", "UNRUN"):
            self.assertIn(token, prompt, token)
        ids = [item.split(":", 1)[0] for item in case.rubric["pass_criteria"]]
        self.assertEqual(["E01", "E02", "E03", "E04", "E05", "E06"], ids)
        self.assertEqual("2.0.0", case.rubric["rubric_version"])

    def test_advisory_only_and_no_spend(self):
        for case in self.v2:
            self.assertEqual((), tuple(case.deterministic_checks.get("must_include", ())))
            self.assertEqual((), tuple(case.deterministic_checks.get("must_not_include", ())))
        self.assertEqual(0, self.controls["gated_criteria"])
        for row in self.controls["rows"]:
            self.assertEqual("ADVISORY", row["status"])
            self.assertTrue(row["pass_fixture"] and row["fail_fixture"] and row["mutation"])
        self.assertTrue(self.receipt["no_dispatch"])
        self.assertTrue(self.manifest["no_dispatch"])
        self.assertIn("HELD", self.receipt["paid_runs"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
