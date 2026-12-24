#!/usr/bin/env python3
"""TECH-09 Phase 1: orchestrator trace contract, validated offline.

90 case pairs are asserted through the validator with their per-hop artifact
payloads. Negative controls pin all ten validator codes, the six skip fields,
the skill binding of skip rules and the seven Stage F false-accept fixes. A
missing pair is a HARNESS failure (MISSING_CASE), never a validator code.
A fixture pair carries one artifact payload (the plan's X5 triple), so a
fixture trace has one RUN hop; a multi-RUN trace is covered directly by
test_project_trace_with_multiple_run_hops_validates.
No network, no provider call, no orchestrator execution.
"""
from __future__ import annotations

import copy
import hashlib
import json
import unittest
from pathlib import Path

from tools.behavioral_eval_runner.live.orchestrator_trace import (
    HOP_SCHEMA,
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
          "security": "security-scan-orchestrator",
          "project": "project-orchestrator"}
# The fixture tree keeps the full orchestrator name for the new group; the
# three original groups predate that convention and keep their short names.
FIXTURE_DIRS = {"project": "project-orchestrator"}
PAYLOAD_KEYS = ("schema", "trace_id", "index", "skill", "outputs", "findings")


def canon(payload: dict) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")


def case_ids(group: str) -> list[str]:
    # Case ids come from the committed eval table, never from the fixture tree.
    payload = json.loads((SKILLS / GROUPS[group] / "evals/evals.json").read_text(encoding="utf-8"))
    cases = payload if isinstance(payload, list) else payload.get("cases") or payload.get("evals")
    return [c.get("id") or c.get("case_id") or c.get("name") for c in cases]


def fixture_root(group: str) -> Path:
    return FIX / FIXTURE_DIRS.get(group, group)


def load(group: str, case_id: str, name: str) -> dict:
    return json.loads((fixture_root(group) / case_id / name).read_text(encoding="utf-8"))


def fixture_artifacts(group: str, case_id: str):
    trace = load(group, case_id, "trace.json")
    payload = load(group, case_id, "artifact.json")
    path = trace["hops"][0]["artifact"]["path"]
    return {path: payload}, {path: canon(payload)}


def base_trace(group: str = "design") -> dict:
    return load(group, case_ids(group)[0], "trace.json")


def base_artifacts(group: str = "design"):
    return fixture_artifacts(group, case_ids(group)[0])


def payload_for(trace_id: str, index: int, skill: str, extra: dict | None = None) -> dict:
    payload = {"schema": HOP_SCHEMA, "trace_id": trace_id, "index": index,
               "skill": skill, "started_at": "2026-12-06T00:00:00Z",
               "ended_at": "2026-12-06T00:00:01Z", "inputs": [], "outputs": [],
               "findings": [], "evidence_refs": [], "skip_evidence": None}
    if extra:
        payload.update(extra)
    return payload


def artifact_for(trace_id: str, index: int, skill: str, extra: dict | None = None):
    payload = payload_for(trace_id, index, skill, extra)
    raw = canon(payload)
    return ({"path": f"artifacts/orchestrator-traces/{trace_id}/{index}-{skill}.json",
             "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}, payload)


def validate(trace, group="design", payloads=None, artifact_bytes=None):
    return validate_trace(trace, case_ids=set(case_ids(group)),
                          skill_names=discover_skill_names(),
                          artifact_payloads=payloads, artifact_bytes=artifact_bytes)


class TraceFixtureTests(unittest.TestCase):
    def test_all_90_case_pairs_validate_with_their_artifacts(self):
        measured = {group: len(case_ids(group)) for group in GROUPS}
        self.assertEqual({"design": 9, "qa": 11, "security": 5, "project": 65}, measured)
        total = 0
        for group in GROUPS:
            for case_id in case_ids(group):
                with self.subTest(group=group, case_id=case_id):
                    for name in ("trace.json", "expected.json", "artifact.json"):
                        if not (fixture_root(group) / case_id / name).is_file():
                            self.fail("MISSING_CASE: " + group + "/" + case_id + "/" + name)
                    expected = load(group, case_id, "expected.json")
                    payloads, raw = fixture_artifacts(group, case_id)
                    result = validate(load(group, case_id, "trace.json"), group,
                                      payloads=payloads, artifact_bytes=raw)
                    self.assertEqual(expected["ok"], result["ok"], result["detail"])
                    self.assertEqual(expected["reason_code"], result["reason_code"])
                    total += 1
        self.assertEqual(90, total)


class ValidatorCodeTests(unittest.TestCase):
    def test_exactly_ten_codes_and_no_missing_case_code(self):
        self.assertEqual(10, len(REASON_CODES))
        self.assertEqual(10, len(set(REASON_CODES)))
        self.assertNotIn("MISSING_CASE", REASON_CODES)

    def test_negative_controls_for_all_ten_codes(self):
        payloads, raw = base_artifacts("design")
        base = base_trace("design")
        cases = {}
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
        manual = base_trace("qa"); manual_payloads, manual_raw = base_artifacts("qa")
        manual["hops"][2].pop("manual_only_basis")
        cases["MANUAL_ONLY_WITHOUT_BASIS"] = manual
        bad_verdict = copy.deepcopy(base); bad_verdict["verdict"] = {"state": "MAYBE"}
        cases["VERDICT_INVALID"] = bad_verdict
        for code, trace in cases.items():
            with self.subTest(code=code):
                group = "qa" if code == "MANUAL_ONLY_WITHOUT_BASIS" else "design"
                p = manual_payloads if group == "qa" else payloads
                r = manual_raw if group == "qa" else raw
                result = validate(trace, group, payloads=p, artifact_bytes=r)
                self.assertEqual(code, result["reason_code"], result["detail"])
        with self.subTest(code="ARTIFACT_HASH_MISMATCH"):
            artifact = base["hops"][0]["artifact"]
            result = validate_trace(base, case_ids=set(case_ids("design")),
                                    skill_names=discover_skill_names(),
                                    artifact_bytes={artifact["path"]: b"not the artifact"})
            self.assertEqual("ARTIFACT_HASH_MISMATCH", result["reason_code"], result["detail"])
        with self.subTest(code="FAILCLOSED_MISSING"):
            trace, payloads_c, raw_c = self._security_trace(2, {"state": "PROCEED"})
            result = validate(trace, "security", payloads=payloads_c, artifact_bytes=raw_c)
            self.assertEqual("FAILCLOSED_MISSING", result["reason_code"], result["detail"])

    def test_project_group_negative_controls_cover_all_ten_codes(self):
        """Every validator code has a failing case built from the project group."""
        payloads, raw = base_artifacts("project")
        base = base_trace("project")
        # A named multi-hop fixture carries the two skip assertions, so they do
        # not depend on the first committed case keeping its second hop.
        multi = load("project", "edge-stage2-simple-mvp-all-planning-na", "trace.json")
        multi_payloads, multi_raw = fixture_artifacts(
            "project", "edge-stage2-simple-mvp-all-planning-na")
        cases = {}
        cases["SCHEMA_MISMATCH"] = {**copy.deepcopy(base), "schema": "wrong"}
        cases["UNKNOWN_CASE"] = {**copy.deepcopy(base), "case_id": "no-such-case"}
        unknown = copy.deepcopy(base)
        unknown["hops"][0]["skill"] = "no-such-skill"
        cases["UNKNOWN_SKILL"] = unknown
        order = copy.deepcopy(multi)
        order["hops"][1]["index"] = 5
        cases["HOP_ORDER"] = order
        no_artifact = copy.deepcopy(base)
        no_artifact["hops"][0].pop("artifact")
        cases["RUN_WITHOUT_ARTIFACT"] = no_artifact
        prose = copy.deepcopy(multi)
        prose["hops"][1].pop("skip")
        cases["PROSE_SKIP"] = prose
        # validate_hop rejects a RUN hop on a MANUAL-ONLY skill before it
        # looks at the artifact, so this reaches the intended code.
        manual = copy.deepcopy(base)
        manual["hops"][0]["skill"] = "clickthrough-test-engineer"
        cases["MANUAL_ONLY_WITHOUT_BASIS"] = manual
        bad_verdict = copy.deepcopy(base)
        bad_verdict["verdict"] = {"state": "MAYBE"}
        cases["VERDICT_INVALID"] = bad_verdict
        for code, trace in cases.items():
            with self.subTest(code=code):
                p, r = (multi_payloads, multi_raw) if code in (
                    "HOP_ORDER", "PROSE_SKIP") else (payloads, raw)
                result = validate(trace, "project", payloads=p, artifact_bytes=r)
                self.assertEqual(code, result["reason_code"], result["detail"])
        with self.subTest(code="ARTIFACT_HASH_MISMATCH"):
            artifact = base["hops"][0]["artifact"]
            result = validate_trace(base, case_ids=set(case_ids("project")),
                                    skill_names=discover_skill_names(),
                                    artifact_bytes={artifact["path"]: b"not the artifact"})
            self.assertEqual("ARTIFACT_HASH_MISMATCH", result["reason_code"], result["detail"])
        with self.subTest(code="FAILCLOSED_MISSING"):
            # The fail-closed check is orchestrator-agnostic: a scanner-shaped
            # payload on any group must still stop a proceeding verdict.
            trace_id = "t-project-neg"
            payload = {"scanner": "semgrep", "version": "1.0.0", "ruleset": "p/ci",
                       "pinned_ref": "semgrep-1.0.0", "exit_code": 2}
            artifact, payload = artifact_for(trace_id, 1, "sast-orchestration-designer", payload)
            trace = {"schema": TRACE_SCHEMA, "trace_id": trace_id,
                     "case_id": case_ids("project")[0],
                     "orchestrator": "project-orchestrator",
                     "subject_revision": "0" * 40,
                     "hops": [{"index": 1, "skill": "sast-orchestration-designer",
                               "status": "RUN", "artifact": artifact}],
                     "verdict": {"state": "PROCEED"}}
            result = validate(trace, "project", payloads={artifact["path"]: payload},
                              artifact_bytes={artifact["path"]: canon(payload)})
            self.assertEqual("FAILCLOSED_MISSING", result["reason_code"], result["detail"])

    def test_project_skip_rule_binding_negative_controls(self):
        """A project skip must resolve to a committed rule bound to its skill."""
        named = "edge-stage2-simple-mvp-all-planning-na"
        payloads, raw = fixture_artifacts("project", named)
        base = load("project", named, "trace.json")
        self.assertGreaterEqual(len(base["hops"]), 2)
        self.assertEqual("SKIPPED", base["hops"][1]["status"])
        unknown = copy.deepcopy(base)
        unknown["hops"][1]["skip"]["rule_id"] = "not.a.real.rule"
        result = validate(unknown, "project", payloads=payloads, artifact_bytes=raw)
        self.assertEqual("PROSE_SKIP", result["reason_code"], result["detail"])
        mismatch = copy.deepcopy(base)
        mismatch["hops"][1]["skill"] = "roadmap-under-uncertainty-planner"
        result = validate(mismatch, "project", payloads=payloads, artifact_bytes=raw)
        self.assertEqual("PROSE_SKIP", result["reason_code"], result["detail"])

    @staticmethod
    def _security_trace(exit_code: int, verdict: dict, with_ruleset: bool = True,
                        with_fail_closed: bool = True):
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
        if verdict.get("state") == "STOP" and with_fail_closed:
            trace["fail_closed"] = {"trigger": "scanner exit != 0",
                                    "observed": {"exit_code": exit_code},
                                    "disposition": "STOP", "gap_recorded": True,
                                    "artifact": artifact}
        return trace, {artifact["path"]: payload}, {artifact["path"]: canon(payload)}


class StageFFalseAcceptTests(unittest.TestCase):
    """One negative control per Stage F finding, with the exact reason code."""

    def test_1_run_without_content_is_not_accepted(self):
        trace = copy.deepcopy(base_trace("design"))
        artifact = trace["hops"][0]["artifact"]
        artifact["sha256"] = "0" * 64
        artifact["bytes"] = 999999
        result = validate(trace, "design")
        self.assertEqual("ARTIFACT_HASH_MISMATCH", result["reason_code"], result["detail"])

    def test_2_run_manual_only_skill_is_rejected(self):
        trace = copy.deepcopy(base_trace("design"))
        artifact, _ = artifact_for(trace["trace_id"], 1, "clickthrough-test-engineer")
        trace["hops"][0].update({"skill": "clickthrough-test-engineer", "artifact": artifact})
        result = validate(trace, "design", payloads={artifact["path"]: payload_for(
            trace["trace_id"], 1, "clickthrough-test-engineer")},
            artifact_bytes={artifact["path"]: canon(payload_for(
                trace["trace_id"], 1, "clickthrough-test-engineer"))})
        self.assertEqual("MANUAL_ONLY_WITHOUT_BASIS", result["reason_code"], result["detail"])

    def test_3_scanner_checks_apply_to_artifact_bytes(self):
        trace, _payloads, raw = ValidatorCodeTests._security_trace(2, {"state": "PROCEED"})
        result = validate(trace, "security", artifact_bytes=raw)
        self.assertEqual("FAILCLOSED_MISSING", result["reason_code"], result["detail"])

    def test_4_failed_scanner_stop_needs_the_gap_record(self):
        trace, _payloads, raw = ValidatorCodeTests._security_trace(
            2, {"state": "STOP", "reason_code": "FAILCLOSED_MISSING"}, with_fail_closed=False)
        result = validate(trace, "security", artifact_bytes=raw)
        self.assertEqual("FAILCLOSED_MISSING", result["reason_code"], result["detail"])

    def test_5_skip_rule_must_name_the_skipped_skill(self):
        trace = copy.deepcopy(base_trace("design"))
        trace["hops"][1]["skill"] = "ux-design-iteration"
        payloads, raw = base_artifacts("design")
        result = validate(trace, "design", payloads=payloads, artifact_bytes=raw)
        self.assertEqual("PROSE_SKIP", result["reason_code"], result["detail"])

    def test_6_hop_payload_identity_is_validated(self):
        trace = copy.deepcopy(base_trace("design"))
        payload = {}
        artifact = trace["hops"][0]["artifact"]
        artifact["sha256"] = hashlib.sha256(canon(payload)).hexdigest()
        artifact["bytes"] = len(canon(payload))
        result = validate(trace, "design",
                          artifact_bytes={artifact["path"]: canon(payload)})
        self.assertEqual("SCHEMA_MISMATCH", result["reason_code"], result["detail"])

    def test_7_non_string_case_id_is_a_reason_code(self):
        trace = copy.deepcopy(base_trace("design"))
        trace["case_id"] = ["not", "a", "string"]
        payloads, raw = base_artifacts("design")
        result = validate(trace, "design", payloads=payloads, artifact_bytes=raw)
        self.assertEqual("SCHEMA_MISMATCH", result["reason_code"], result["detail"])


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

    def test_rule_id_must_resolve_and_bind_to_the_skill(self):
        trace = copy.deepcopy(base_trace("design"))
        payloads, raw = base_artifacts("design")
        trace["hops"][1]["skip"]["rule_id"] = "not.a.real.rule"
        result = validate(trace, "design", payloads=payloads, artifact_bytes=raw)
        self.assertEqual("PROSE_SKIP", result["reason_code"])

    def test_project_trace_with_multiple_run_hops_validates(self):
        """The project group validates a trace with more than one artifact payload."""
        trace_id = "t-project-multi-run"
        hops = []
        payloads = {}
        raw = {}
        for index, skill in enumerate(
                ("prioritization-frame-picker", "roadmap-under-uncertainty-planner"),
                start=1):
            artifact, payload = artifact_for(trace_id, index, skill)
            hops.append({"index": index, "skill": skill, "status": "RUN",
                         "artifact": artifact})
            payloads[artifact["path"]] = payload
            raw[artifact["path"]] = canon(payload)
        trace = {"schema": TRACE_SCHEMA, "trace_id": trace_id,
                 "case_id": case_ids("project")[0],
                 "orchestrator": "project-orchestrator",
                 "subject_revision": "0" * 40,
                 "hops": hops, "verdict": {"state": "PROCEED"}}
        result = validate(trace, "project", payloads=payloads, artifact_bytes=raw)
        self.assertTrue(result["ok"], result["detail"])

    def test_noop_artifact_with_empty_outputs_passes(self):
        trace = copy.deepcopy(base_trace("design"))
        artifact, payload = artifact_for("t-noop", 1, "ux-design-iteration",
                                         {"outputs": [], "findings": []})
        trace["trace_id"] = "t-noop"
        trace["hops"][0]["artifact"] = artifact
        result = validate(trace, "design", payloads={artifact["path"]: payload},
                          artifact_bytes={artifact["path"]: canon(payload)})
        self.assertTrue(result["ok"], result["detail"])

    def test_fail_closed_rules(self):
        ok_trace, ok_payloads, ok_raw = ValidatorCodeTests._security_trace(
            2, {"state": "STOP", "reason_code": "FAILCLOSED_MISSING"})
        self.assertTrue(validate(ok_trace, "security", payloads=ok_payloads,
                                 artifact_bytes=ok_raw)["ok"],
                        "a complete fail_closed record must pass")
        trace, payloads, raw = ValidatorCodeTests._security_trace(0, {"state": "PROCEED"},
                                                                  with_ruleset=False)
        result = validate(trace, "security", payloads=payloads, artifact_bytes=raw)
        self.assertEqual("FAILCLOSED_MISSING", result["reason_code"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
