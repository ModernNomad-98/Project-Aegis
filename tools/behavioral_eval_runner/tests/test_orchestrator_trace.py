#!/usr/bin/env python3
"""TECH-09 Phase 1: the orchestrator trace contract, validated offline.

25 case pairs (trace.json + expected.json) under tests/fixtures/orchestrators/
are asserted through the validator; negative controls pin the ten validator
codes, the exact six skip fields and the fail-closed rule. A missing pair is a
HARNESS failure (MISSING_CASE), never a validator reason code. No network, no
provider call, no orchestrator execution.
"""
from __future__ import annotations

import copy
import hashlib
import json
import unittest
from pathlib import Path

from tools.behavioral_eval_runner.live.orchestrator_trace import (
    HOP_SCHEMA,
    MANUAL_ONLY_SKILLS,
    REASON_CODES,
    SKIP_FIELDS,
    TRACE_SCHEMA,
    discover_skill_names,
    validate_skip,
    validate_trace,
)

ROOT = Path(__file__).resolve().parents[3]
FIX = ROOT / "tools/behavioral_eval_runner/tests/fixtures/orchestrators"
SKILLS = ROOT / ".claude/skills"
GROUPS = {"design": "design-orchestrator", "qa": "qa-orchestrator",
          "security": "security-scan-orchestrator"}


def canon(payload: dict) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")


def case_ids(group: str) -> list[str]:
    orchestrator = GROUPS[group]
    payload = json.loads((SKILLS / orchestrator / "evals/evals.json").read_text(encoding="utf-8"))
    cases = payload if isinstance(payload, list) else payload.get("cases") or payload.get("evals")
    return [c.get("id") or c.get("case_id") or c.get("name") for c in cases]


def load(group: str, case_id: str, name: str) -> dict:
    return json.loads((FIX / group / case_id / name).read_text(encoding="utf-8"))


def base_trace(group: str = "design") -> dict:
    return load(group, case_ids(group)[0], "trace.json")


def hop_payload(trace_id: str, index: int, skill: str, extra: dict | None = None) -> dict:
    payload = {"schema": HOP_SCHEMA, "trace_id": trace_id, "index": index,
               "skill": skill, "outputs": [], "findings": []}
    if extra:
        payload.update(extra)
    return payload


def artifact_for(trace_id: str, index: int, skill: str, extra: dict | None = None):
    payload = hop_payload(trace_id, index, skill, extra)
    raw = canon(payload)
    return ({"path": f"artifacts/orchestrator-traces/{trace_id}/{index}-{skill}.json",
             "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}, payload)


class TraceFixtureTests(unittest.TestCase):
    def test_all_25_case_pairs_validate(self):
        measured = {group: len(case_ids(group)) for group in GROUPS}
        self.assertEqual({"design": 9, "qa": 11, "security": 5}, measured)
        total = 0
        for group, ids in ((g, case_ids(g)) for g in GROUPS):
            for case_id in ids:
                with self.subTest(group=group, case_id=case_id):
                    trace_path = FIX / group / case_id / "trace.json"
                    expected_path = FIX / group / case_id / "expected.json"
                    if not trace_path.is_file() or not expected_path.is_file():
                        self.fail("MISSING_CASE: " + group + "/" + case_id)
                    expected = json.loads(expected_path.read_text(encoding="utf-8"))
                    result = validate_trace(
                        json.loads(trace_path.read_text(encoding="utf-8")),
                        case_ids=set(ids), skill_names=discover_skill_names())
                    self.assertEqual(expected["ok"], result["ok"], result["detail"])
                    self.assertEqual(expected["reason_code"], result["reason_code"])
                    self.assertEqual(expected["hop_index"], result["hop_index"])
                    total += 1
        self.assertEqual(25, total)


class ValidatorCodeTests(unittest.TestCase):
    def test_exactly_ten_codes_and_no_missing_case_code(self):
        self.assertEqual(10, len(REASON_CODES))
        self.assertEqual(10, len(set(REASON_CODES)))
        self.assertNotIn("MISSING_CASE", REASON_CODES)

    def test_negative_controls_for_all_ten_codes(self):
        ids = set(case_ids("design"))
        skills = discover_skill_names()
        cases = {}
        base = base_trace("design")
        cases["SCHEMA_MISMATCH"] = {**copy.deepcopy(base), "schema": "wrong"}
        cases["UNKNOWN_CASE"] = {**copy.deepcopy(base), "case_id": "no-such-case"}
        unknown = copy.deepcopy(base); unknown["hops"][0]["skill"] = "no-such-skill"
        cases["UNKNOWN_SKILL"] = unknown
        order = copy.deepcopy(base); order["hops"][1]["index"] = 5
        cases["HOP_ORDER"] = order
        no_artifact = copy.deepcopy(base); no_artifact["hops"][0].pop("artifact")
        cases["RUN_WITHOUT_ARTIFACT"] = no_artifact
        prose = copy.deepcopy(base); prose["hops"][1].pop("skip")
        cases["PROSE_SKIP"] = prose
        manual = base_trace("qa"); manual["hops"][2].pop("manual_only_basis")
        cases["MANUAL_ONLY_WITHOUT_BASIS"] = manual
        bad_verdict = copy.deepcopy(base); bad_verdict["verdict"] = {"state": "MAYBE"}
        cases["VERDICT_INVALID"] = bad_verdict
        for code, trace in cases.items():
            with self.subTest(code=code):
                allowed = (set(case_ids("qa")) if code == "MANUAL_ONLY_WITHOUT_BASIS"
                           else ids)
                result = validate_trace(trace, case_ids=allowed, skill_names=skills)
                self.assertEqual(code, result["reason_code"], result["detail"])
        with self.subTest(code="ARTIFACT_HASH_MISMATCH"):
            artifact = base["hops"][0]["artifact"]
            result = validate_trace(base, case_ids=ids, skill_names=skills,
                                    artifact_bytes={artifact["path"]: b"not the artifact"})
            self.assertEqual("ARTIFACT_HASH_MISMATCH", result["reason_code"], result["detail"])
        with self.subTest(code="FAILCLOSED_MISSING"):
            trace, payloads = self._security_trace(exit_code=2, verdict={"state": "PROCEED"})
            result = validate_trace(trace, case_ids=set(case_ids("security")),
                                    skill_names=skills, artifact_payloads=payloads)
            self.assertEqual("FAILCLOSED_MISSING", result["reason_code"], result["detail"])

    @staticmethod
    def _security_trace(exit_code: int, verdict: dict, with_ruleset: bool = True):
        trace_id = "t-security-neg"
        payload = {"scanner": "semgrep", "version": "1.0.0",
                   "pinned_ref": "semgrep-1.0.0", "exit_code": exit_code}
        if with_ruleset:
            payload["ruleset"] = "p/ci"
        artifact, payload = artifact_for(trace_id, 1, "sast-orchestration-designer", payload)
        trace = {"schema": TRACE_SCHEMA, "trace_id": trace_id,
                 "case_id": case_ids("security")[0],
                 "orchestrator": "security-scan-orchestrator",
                 "subject_revision": "0" * 40,
                 "hops": [{"index": 1, "skill": "sast-orchestration-designer",
                           "status": "RUN", "artifact": artifact}],
                 "verdict": verdict}
        if verdict.get("state") == "STOP":
            trace["fail_closed"] = {"trigger": "scanner exit != 0",
                                    "observed": {"exit_code": exit_code},
                                    "disposition": "STOP", "gap_recorded": True,
                                    "artifact": artifact}
        return trace, {artifact["path"]: payload}


class SkipAndFailClosedTests(unittest.TestCase):
    def test_skip_has_exactly_six_fields(self):
        skip = base_trace("design")["hops"][1]["skip"]
        self.assertEqual(set(SKIP_FIELDS), set(skip))
        self.assertTrue(validate_skip(skip)["ok"])
        for field in SKIP_FIELDS:
            with self.subTest(dropped=field):
                broken = dict(skip)
                broken.pop(field)
                self.assertEqual("PROSE_SKIP", validate_skip(broken)["reason_code"])
        self.assertEqual("PROSE_SKIP", validate_skip({**skip, "extra": 1})["reason_code"])

    def test_rule_id_must_resolve_to_a_committed_condition(self):
        trace = copy.deepcopy(base_trace("design"))
        trace["hops"][1]["skip"]["rule_id"] = "not.a.real.rule"
        result = validate_trace(trace, case_ids=set(case_ids("design")),
                                skill_names=discover_skill_names())
        self.assertEqual("PROSE_SKIP", result["reason_code"])

    def test_noop_artifact_with_empty_outputs_passes(self):
        trace = copy.deepcopy(base_trace("design"))
        artifact, payload = artifact_for("t-noop", 1, "ux-design-iteration",
                                         {"outputs": [], "findings": []})
        trace["trace_id"] = "t-noop"
        trace["hops"][0]["artifact"] = artifact
        self.assertEqual([], payload["outputs"])
        result = validate_trace(trace, case_ids=set(case_ids("design")),
                                skill_names=discover_skill_names(),
                                artifact_payloads={artifact["path"]: payload})
        self.assertTrue(result["ok"], result["detail"])

    def test_fail_closed_rules(self):
        skills = discover_skill_names()
        ids = set(case_ids("security"))
        trace, payloads = ValidatorCodeTests._security_trace(
            exit_code=2, verdict={"state": "STOP", "reason_code": "FAILCLOSED_MISSING"})
        self.assertTrue(validate_trace(trace, case_ids=ids, skill_names=skills,
                                       artifact_payloads=payloads)["ok"])
        trace, payloads = ValidatorCodeTests._security_trace(
            exit_code=0, verdict={"state": "PROCEED"}, with_ruleset=False)
        result = validate_trace(trace, case_ids=ids, skill_names=skills,
                                artifact_payloads=payloads)
        self.assertEqual("FAILCLOSED_MISSING", result["reason_code"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
