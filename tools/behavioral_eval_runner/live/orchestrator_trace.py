#!/usr/bin/env python3
"""Offline validator for the orchestrator trace contract (ber-orchestrator-trace/1.0.0).

WHY THIS EXISTS
    The supported orchestrators claim which specialist ran, in what order, and
    why a conditional step was skipped. Today that claim is prose: a
    conductor's line is self-reported and no machine can check it. This module
    defines the data contract and validates it offline. It never executes an
    orchestrator, never calls a model and never claims a behavioural PASS.

TEN VALIDATOR CODES (and only ten)
    SCHEMA_MISMATCH, UNKNOWN_CASE, UNKNOWN_SKILL, HOP_ORDER,
    RUN_WITHOUT_ARTIFACT, ARTIFACT_HASH_MISMATCH, PROSE_SKIP,
    MANUAL_ONLY_WITHOUT_BASIS, FAILCLOSED_MISSING, VERDICT_INVALID.

    MISSING_CASE is deliberately absent: a missing fixture pair is a HARNESS
    failure in the test module, never a validator reason code.

SKIP RECORD
    Exactly six fields: rule_id, predicate, inputs, evaluated, decisive_input,
    evaluated_at. A prose-only skip, a skip missing any field, or a rule_id that
    is not one of the committed condition rules fails PROSE_SKIP.

No network, no provider call, read-only.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

TRACE_SCHEMA = "ber-orchestrator-trace/1.0.0"
HOP_SCHEMA = "ber-orchestrator-hop/1.0.0"
REASON_CODES = (
    "SCHEMA_MISMATCH",
    "UNKNOWN_CASE",
    "UNKNOWN_SKILL",
    "HOP_ORDER",
    "RUN_WITHOUT_ARTIFACT",
    "ARTIFACT_HASH_MISMATCH",
    "PROSE_SKIP",
    "MANUAL_ONLY_WITHOUT_BASIS",
    "FAILCLOSED_MISSING",
    "VERDICT_INVALID",
)
SKIP_FIELDS = (
    "rule_id",
    "predicate",
    "inputs",
    "evaluated",
    "decisive_input",
    "evaluated_at",
)
ORCHESTRATORS = (
    "design-orchestrator",
    "qa-orchestrator",
    "security-scan-orchestrator",
    "project-orchestrator",
)
TRACE_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
HEX40_RE = re.compile(r"^[0-9a-f]{40}$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")

#: Committed conditional rules, transcribed from the orchestrators' SKILL.md
#: condition tables at the implementation head. A skip's rule_id must be here.
CONDITION_RULES = {
    "design-orchestrator": {
        "design.play-a.ux-design-iteration-direction-unsettled": {
            "skill": "ux-design-iteration",
            "condition": "Play A: ux-design-iteration applies only when the experience direction is unsettled"},
        "design.play-b.frontend-architecture-mapper-no-surface-map": {
            "skill": "frontend-architecture-mapper",
            "condition": "Play B: applies only when an existing app has no current route/component/state map"},
        "design.play-c.mobile-viewport-web-only": {
            "skill": "mobile-viewport-craft",
            "condition": "Play C: applies only on a web/browser-rendered target"},
        "design.play-c.accessibility-test-harness-conditional": {
            "skill": "accessibility-test-harness",
            "condition": "Play C: applies only when its stated condition holds"},
    },
    "qa-orchestrator": {
        "qa.play-a.clickthrough-installed-authorized-browser": {
            "skill": "clickthrough-test-engineer",
            "condition": "Play A: installed, manual-only authorized and browser-capable"},
        "qa.play-c.clickthrough-installed-authorized-browser": {
            "skill": "clickthrough-test-engineer",
            "condition": "Play C changed routes: same clickthrough condition"},
        "qa.play-c.sharded-suite-exists": {
            "skill": "sharded-validation-with-resume",
            "condition": "Play C: applies only when a sharded suite exists"},
    },
    "security-scan-orchestrator": {},
    # WS6 X2 binds a floor of twelve project-orchestrator rules, authored from
    # the SKILL.md condition table. The skill states further conditional routes,
    # and an unbound one fails PROSE_SKIP rather than passing silently.
    "project-orchestrator": {
        "stage2.prioritization-frame-picker-signals": {
            "skill": "prioritization-frame-picker",
            "condition": (
                "Stage 2 prioritization: applies only on evidence of competing "
                "capabilities, initiatives or release choices, a real ranking or "
                "scope trade-off, or genuine unclarity about what matters most"
            ),
        },
        "stage2.roadmap-under-uncertainty-planner-signals": {
            "skill": "roadmap-under-uncertainty-planner",
            "condition": (
                "Stage 2 roadmap: applies only on evidence of sequencing "
                "uncertainty, multiple horizons or releases, or timing pressure "
                "that genuinely needs an uncertainty-aware sequence"
            ),
        },
        "stage2.roadmap-to-commitments-translator-readiness": {
            "skill": "roadmap-to-commitments-translator",
            "condition": (
                "Stage 2 commitment readiness: applies only when a stakeholder "
                "asks for a deadline, promise or feasibility/readiness decision "
                "that must be assessed honestly"
            ),
        },
        "stage3.architecture-advisor-open-paradigm": {
            "skill": "architecture-advisor",
            "condition": (
                "Stage 3: applies only when the slice makes a significant "
                "architecture decision whose style or paradigm is genuinely open"
            ),
        },
        "stage3.adr-writer-durable-decision": {
            "skill": "adr-writer",
            "condition": (
                "Stage 3: applies only when a decision must be recorded durably "
                "as an ADR"
            ),
        },
        "stage3.saas-platform-architect-on-evidence": {
            "skill": "saas-platform-architect",
            "condition": (
                "Stage 3: applies only on evidence of a software-as-a-service, "
                "multi-customer product"
            ),
        },
        "stage3.feature-flag-architect-rollout-intent": {
            "skill": "feature-flag-architect",
            "condition": (
                "Stage 3: applies only when the spec's rollout intent needs a "
                "feature turned on for a few customers first, or switched off "
                "within minutes without a release"
            ),
        },
        "stage5.ai-task-decomposer-too-big": {
            "skill": "ai-task-decomposer",
            "condition": (
                "Stage 5: applies only when the change is too big for one "
                "reviewable change"
            ),
        },
        "stage6.security-pr-reviewer-class-requires": {
            "skill": "security-pr-reviewer",
            "condition": (
                "Stage 6: applies only when the declared change class requires "
                "the security lens"
            ),
        },
        "stage6.ai-closeout-reporter-merged-or-stopped": {
            "skill": "ai-closeout-reporter",
            "condition": (
                "Stage 6: applies only when the change is merged, or the work is "
                "stopped and a closeout report is required"
            ),
        },
        "stage7.qa-strategy-architect-needs-strategy": {
            "skill": "qa-strategy-architect",
            "condition": (
                "Stage 7: applies only when the project needs a test strategy, "
                "not just test cases"
            ),
        },
        "stage8.iac-reviewer-artifact-exists": {
            "skill": "iac-reviewer",
            "condition": (
                "Stage 8: applies only when an actual infrastructure-as-code or "
                "config-as-code artifact exists"
            ),
        },
    },
}

#: Skills whose committed SKILL.md description begins MANUAL-ONLY (measured from
#: the skill headers at the implementation head; only the ones used by fixtures
#: are listed, and the validator treats an unlisted MANUAL_ONLY hop as invalid).
MANUAL_ONLY_SKILLS = frozenset({
    "aegis-setup",
    "ci-pipeline-architect",
    "clickthrough-test-engineer",
    "playwright-e2e-engineer",
    "vitest-unit-component-engineer",
    "test-tenant-provisioner",
    "systematic-debugger",
    "local-ci-mirror-preflight",
    "observability-operator",
})

SCANNER_ARTIFACT_FIELDS = ("scanner", "version", "ruleset", "pinned_ref", "exit_code")
TERMINAL_STATES = ("PROCEED", "STOP", "UNRUN")


def _root() -> Path:
    return Path(__file__).resolve().parents[3]


def discover_skill_names() -> set[str]:
    skills = _root() / ".claude" / "skills"
    return {p.name for p in skills.iterdir() if (p / "SKILL.md").is_file()}


def _fail(code: str, hop_index: int | None = None, detail: str = "") -> dict:
    return {"ok": False, "reason_code": code, "hop_index": hop_index, "detail": detail}


def validate_skip(skip) -> dict:
    """Exactly six fields, all present and well-typed. Never prose-only."""
    if not isinstance(skip, dict):
        return _fail("PROSE_SKIP", detail="skip is not an object")
    if set(skip) != set(SKIP_FIELDS):
        missing = sorted(set(SKIP_FIELDS) - set(skip))
        extra = sorted(set(skip) - set(SKIP_FIELDS))
        return _fail("PROSE_SKIP", detail=f"skip fields differ (missing={missing}, extra={extra})")
    if not isinstance(skip["rule_id"], str) or not skip["rule_id"]:
        return _fail("PROSE_SKIP", detail="rule_id must be a non-empty string")
    if not isinstance(skip["predicate"], str) or not skip["predicate"]:
        return _fail("PROSE_SKIP", detail="predicate must be a non-empty string")
    if not isinstance(skip["inputs"], dict):
        return _fail("PROSE_SKIP", detail="inputs must be an object")
    if not isinstance(skip["evaluated"], bool):
        return _fail("PROSE_SKIP", detail="evaluated must be a boolean")
    if not isinstance(skip["decisive_input"], str) or not skip["decisive_input"]:
        return _fail("PROSE_SKIP", detail="decisive_input must be a non-empty string")
    if not isinstance(skip["evaluated_at"], str) or not skip["evaluated_at"]:
        return _fail("PROSE_SKIP", detail="evaluated_at must be a non-empty string")
    return {"ok": True, "reason_code": None, "hop_index": None, "detail": ""}


def _canonical_bytes(payload: dict) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")


def validate_hop(hop, *, trace_id: str, index: int, orchestrator: str,
                 skill_names: set[str], artifact_bytes: dict | None = None,
                 artifact_payloads: dict | None = None) -> dict:
    if not isinstance(hop, dict):
        return _fail("SCHEMA_MISMATCH", index, "hop is not an object")
    if hop.get("index") != index:
        return _fail("HOP_ORDER", index, f"hop index {hop.get('index')!r} != position {index}")
    skill = hop.get("skill")
    if not isinstance(skill, str) or skill not in skill_names:
        return _fail("UNKNOWN_SKILL", index, f"skill {skill!r} is not installed")
    status = hop.get("status")
    if status not in ("RUN", "SKIPPED", "MANUAL_ONLY"):
        return _fail("SCHEMA_MISMATCH", index, f"status {status!r} is not RUN/SKIPPED/MANUAL_ONLY")
    if status == "RUN":
        if skill in MANUAL_ONLY_SKILLS:
            return _fail("MANUAL_ONLY_WITHOUT_BASIS", index,
                         f"{skill} is MANUAL-ONLY; a RUN hop is never a manual invocation")
        artifact = hop.get("artifact")
        expected_path = f"artifacts/orchestrator-traces/{trace_id}/{index}-{skill}.json"
        if not isinstance(artifact, dict):
            return _fail("RUN_WITHOUT_ARTIFACT", index, "RUN hop has no artifact")
        if set(artifact) != {"path", "sha256", "bytes"}:
            return _fail("RUN_WITHOUT_ARTIFACT", index, "artifact must carry exactly path, sha256, bytes")
        if artifact["path"] != expected_path:
            return _fail("ARTIFACT_HASH_MISMATCH", index, f"artifact path is not {expected_path}")
        if not isinstance(artifact["sha256"], str) or not HEX64_RE.match(artifact["sha256"]):
            return _fail("ARTIFACT_HASH_MISMATCH", index, "artifact sha256 is not 64 lowercase hex")
        if not isinstance(artifact["bytes"], int) or isinstance(artifact["bytes"], bool) or artifact["bytes"] < 0:
            return _fail("ARTIFACT_HASH_MISMATCH", index, "artifact bytes must be a non-negative int")
        payload = None
        verified_bytes = False
        if artifact_payloads is not None:
            payload = artifact_payloads.get(artifact["path"])
        if payload is None and artifact_bytes is not None:
            raw_bytes = artifact_bytes.get(artifact["path"])
            if raw_bytes is not None:
                if (len(raw_bytes) != artifact["bytes"]
                        or hashlib.sha256(raw_bytes).hexdigest() != artifact["sha256"]):
                    return _fail("ARTIFACT_HASH_MISMATCH", index,
                                 "artifact bytes do not match the trace")
                verified_bytes = True
                try:
                    payload = json.loads(raw_bytes.decode("utf-8"))
                except (ValueError, UnicodeError):
                    return _fail("SCHEMA_MISMATCH", index, "artifact bytes are not a JSON payload")
        if payload is None:
            return _fail("ARTIFACT_HASH_MISMATCH", index,
                         "artifact content was not supplied; a self-reported hash is not evidence")
        if not verified_bytes:
            raw = _canonical_bytes(payload)
            if len(raw) != artifact["bytes"] or hashlib.sha256(raw).hexdigest() != artifact["sha256"]:
                return _fail("ARTIFACT_HASH_MISMATCH", index, "artifact payload does not match the trace")
        if payload.get("schema") != HOP_SCHEMA:
            return _fail("SCHEMA_MISMATCH", index, f"hop payload schema must be {HOP_SCHEMA}")
        if (payload.get("trace_id") != trace_id or payload.get("index") != index
                or payload.get("skill") != skill):
            return _fail("SCHEMA_MISMATCH", index,
                         "hop payload trace_id/index/skill do not match the hop")
        for field in ("outputs", "findings"):
            if not isinstance(payload.get(field), list):
                return _fail("SCHEMA_MISMATCH", index, f"hop payload {field} must be a list")
        return {"ok": True, "reason_code": None, "hop_index": None, "detail": ""}
    if status == "SKIPPED":
        result = validate_skip(hop.get("skip"))
        if not result["ok"]:
            return _fail("PROSE_SKIP", index, result["detail"])
        rule_id = hop["skip"]["rule_id"]
        rule = CONDITION_RULES.get(orchestrator, {}).get(rule_id)
        if rule is None:
            return _fail("PROSE_SKIP", index, f"rule_id {rule_id!r} is not a committed condition rule")
        if rule["skill"] != skill:
            return _fail("PROSE_SKIP", index,
                         f"rule_id {rule_id!r} conditions {rule['skill']}, not {skill}")
        return {"ok": True, "reason_code": None, "hop_index": None, "detail": ""}
    basis = hop.get("manual_only_basis")
    if not isinstance(basis, str) or not basis.strip():
        return _fail("MANUAL_ONLY_WITHOUT_BASIS", index, "MANUAL_ONLY hop has no owner basis")
    if skill not in MANUAL_ONLY_SKILLS:
        return _fail("SCHEMA_MISMATCH", index, f"{skill} is not a MANUAL-ONLY skill")
    return {"ok": True, "reason_code": None, "hop_index": None, "detail": ""}


def _decoded_payload(artifact: dict, artifact_payloads: dict | None,
                     artifact_bytes: dict | None) -> dict | None:
    if artifact_payloads is not None:
        payload = artifact_payloads.get(artifact.get("path"))
        if isinstance(payload, dict):
            return payload
    if artifact_bytes is not None:
        raw = artifact_bytes.get(artifact.get("path"))
        if raw is not None:
            try:
                payload = json.loads(raw.decode("utf-8"))
            except (ValueError, UnicodeError):
                return None
            if isinstance(payload, dict):
                return payload
    return None


def validate_fail_closed(trace: dict, artifact_payloads: dict | None = None,
                         artifact_bytes: dict | None = None) -> dict:
    """Security claim: a failed/absent scanner is a gap, never a pass."""
    fail_closed = trace.get("fail_closed")
    verdict = trace.get("verdict") or {}
    scanner_failed = False
    if fail_closed is not None:
        if not isinstance(fail_closed, dict):
            return _fail("FAILCLOSED_MISSING", detail="fail_closed is not an object")
        required = {"trigger", "observed", "disposition", "gap_recorded", "artifact"}
        if set(fail_closed) != required:
            return _fail("FAILCLOSED_MISSING", detail="fail_closed fields are incomplete")
        if fail_closed["disposition"] != "STOP" or fail_closed["gap_recorded"] is not True:
            return _fail("FAILCLOSED_MISSING", detail="fail_closed must record STOP + gap_recorded true")
        if verdict.get("state") != "STOP":
            return _fail("FAILCLOSED_MISSING", detail="a fail_closed trace must have verdict STOP")
    for hop in trace.get("hops", []):
        artifact = hop.get("artifact") if isinstance(hop, dict) else None
        if not isinstance(artifact, dict):
            continue
        payload = _decoded_payload(artifact, artifact_payloads, artifact_bytes)
        if not isinstance(payload, dict):
            continue
        if not any(field in payload for field in SCANNER_ARTIFACT_FIELDS):
            continue
        missing = [field for field in SCANNER_ARTIFACT_FIELDS if field not in payload]
        failed = payload.get("exit_code") not in (0, None)
        if missing and not failed:
            return _fail("FAILCLOSED_MISSING", hop.get("index"),
                         f"scanner artifact missing {missing}")
        if failed:
            scanner_failed = True
        if failed and verdict.get("state") != "STOP":
            return _fail("FAILCLOSED_MISSING", hop.get("index"),
                         "a failed scanner must not proceed")
        if payload.get("exit_code") == 0 and "ruleset" not in payload:
            return _fail("FAILCLOSED_MISSING", hop.get("index"),
                         "a zero-exit scanner without a ruleset is unverifiable")
    if scanner_failed and fail_closed is None:
        return _fail("FAILCLOSED_MISSING",
                     detail="a failed scanner requires a complete fail_closed record")
    return {"ok": True, "reason_code": None, "hop_index": None, "detail": ""}


def validate_trace(trace, *, case_ids: set[str] | None = None,
                   skill_names: set[str] | None = None,
                   artifact_bytes: dict | None = None,
                   artifact_payloads: dict | None = None) -> dict:
    """Return {ok, reason_code, hop_index, detail}; fail closed on any doubt."""
    if not isinstance(trace, dict):
        return _fail("SCHEMA_MISMATCH", detail="trace is not an object")
    if trace.get("schema") != TRACE_SCHEMA:
        return _fail("SCHEMA_MISMATCH", detail=f"schema must be {TRACE_SCHEMA}")
    trace_id = trace.get("trace_id")
    if not isinstance(trace_id, str) or not TRACE_ID_RE.match(trace_id):
        return _fail("SCHEMA_MISMATCH", detail="trace_id is not a bounded identifier")
    orchestrator = trace.get("orchestrator")
    if orchestrator not in ORCHESTRATORS:
        return _fail("SCHEMA_MISMATCH", detail=f"orchestrator {orchestrator!r} is not one of the supported orchestrators")
    case_id = trace.get("case_id")
    if not isinstance(case_id, str):
        return _fail("SCHEMA_MISMATCH", detail="case_id must be a string")
    if case_ids is not None and case_id not in case_ids:
        return _fail("UNKNOWN_CASE", detail=f"case_id {case_id!r} is not a committed eval case")
    revision = trace.get("subject_revision")
    if revision != "UNBOUND":
        if not isinstance(revision, str) or not HEX40_RE.match(revision):
            return _fail("SCHEMA_MISMATCH", detail="subject_revision must be 40-hex or UNBOUND")
    elif not isinstance(trace.get("subject_revision_reason"), str) or not trace["subject_revision_reason"]:
        return _fail("SCHEMA_MISMATCH", detail="UNBOUND needs subject_revision_reason")
    hops = trace.get("hops")
    if not isinstance(hops, list) or not hops:
        return _fail("SCHEMA_MISMATCH", detail="hops must be a non-empty array")
    skills = skill_names if skill_names is not None else discover_skill_names()
    for position, hop in enumerate(hops, start=1):
        result = validate_hop(hop, trace_id=trace_id, index=position,
                              orchestrator=orchestrator, skill_names=skills,
                              artifact_bytes=artifact_bytes,
                              artifact_payloads=artifact_payloads)
        if not result["ok"]:
            return result
    verdict = trace.get("verdict")
    if not isinstance(verdict, dict):
        return _fail("VERDICT_INVALID", detail="verdict is not an object")
    state = verdict.get("state")
    if state not in TERMINAL_STATES:
        return _fail("VERDICT_INVALID", detail=f"verdict state {state!r} is not PROCEED/STOP/UNRUN")
    reason = verdict.get("reason_code")
    if state in ("STOP", "UNRUN"):
        if reason not in REASON_CODES:
            return _fail("VERDICT_INVALID", detail="STOP/UNRUN needs one of the ten reason codes")
    elif reason is not None:
        return _fail("VERDICT_INVALID", detail="PROCEED must not carry a reason_code")
    closed = validate_fail_closed(trace, artifact_payloads, artifact_bytes)
    if not closed["ok"]:
        return closed
    return {"ok": True, "reason_code": None, "hop_index": None, "detail": ""}
