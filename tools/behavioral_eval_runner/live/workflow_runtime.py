"""Consolidated workflow runtime: allowance history + atomic reservations.

This is the annex-approved proposed runtime path. It preserves the behavior of
the former allowance_history.py and reservations.py modules.
"""

from __future__ import annotations

"""Shared Pilot A allowance-history collector.

Reads the immutable GitHub artifacts that prove prior spend (eval-smoke proofs
and eval-run resume manifests) and feeds the SAME tested cumulative helpers used
by the workflows. All GitHub access is injected as a gh callable so the
collector can be exercised offline with fake runs/artifacts; the workflows pass
a thin subprocess.run adapter.

This module performs no network, provider, credential or paid action itself.
"""


import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping

from .providers import proof_provenance_pins
from .cumulative import (
    ACCOUNTING_SCHEMA,
    add_smoke_spend,
    merge_smoke_gate_spend,
    normalize_smoke_run_id,
    smoke_spend_total,
    strict_cents,
    validate_smoke_spend,
)

SMOKE_PROOF_SCHEMA = "ber-live-smoke-proof/1.0.0"
RESUME_MANIFEST_SCHEMA = "ber-resume-manifest/1.2.0"
LEGACY_RESUME_MANIFEST_SCHEMA = "ber-resume-manifest/1.1.0"
#: Registered resume-manifest reader paths. The current writer emits 1.2.0; the
#: legacy 1.1.0 path exists only so the allowance-history collector can read the
#: spend evidence already published by earlier eval-run dispatches. Both paths
#: validate the same plan provenance except that the legacy path accepts the
#: output cap those artifacts actually recorded (see _validate_trial_manifest);
#: an unregistered schema still refuses before any field is interpreted.
REGISTERED_RESUME_MANIFEST_SCHEMAS = (
    RESUME_MANIFEST_SCHEMA,
    LEGACY_RESUME_MANIFEST_SCHEMA,
)
ALLOWANCE_HISTORY_SCHEMA = "ber-allowance-history/1.0.0"
SMOKE_ARTIFACT_NAME = "ber-live-smoke-proof"
SMOKE_ARTIFACT_MEMBER = "smoke-proof.json"
TRIAL_ARTIFACT_NAME = "ber-resume-manifest"
TRIAL_ARTIFACT_MEMBER = "manifest.json"
# S4: a two-job dispatch publishes the canonical resume manifest only from job 2
# after job 1 was verified. If job 1 succeeded but job 2 never ran (job-2
# verification refused, or the run ended between the jobs), the durable state is
# the job-1-scoped artifact; it is a valid resume record for a later dispatch and
# must be consumed rather than treated as a missing (UNKNOWN) record.
JOB1_TRIAL_ARTIFACT_NAME = "ber-resume-manifest-job-1"
TRIAL_ARTIFACT_NAMES = (TRIAL_ARTIFACT_NAME, JOB1_TRIAL_ARTIFACT_NAME)
TRIAL_JOB2_NAME = "eval-run-job-2"
PAID_STEP_PREFIX = "Run the remaining cases"
STATE_ARTIFACT_NAME = "ber-shared-allowance-state"
STATE_ARTIFACT_MEMBER = "allowance-state.json"
JOB1_STATE_ARTIFACT_NAME = "ber-shared-allowance-state-job-1"
STATE_ARTIFACT_NAMES = (STATE_ARTIFACT_NAME, JOB1_STATE_ARTIFACT_NAME)
PRESERVED_HISTORICAL_LEDGER_CENTS = 222
PRESERVED_HISTORICAL_SMOKE_CENTS = 18

#: Version-aware smoke-proof config pin registry: accepted historical smoke
#: config TEMPLATE identities (the exact sha256 the producer records as the
#: proof's config_template_sha256 field) mapped to the max_output_tokens they
#: pinned. A proof whose recorded identity is absent is refused (fail closed), so
#: a future committed-config change must update this registry in the same
#: reviewed change; the drift-guard test pins the current entry.
#:
#: Current committed template
#: (tools/behavioral_eval_runner/live/config/pilot-a-smoke-config.json):
#: 332 B / c484d8d9eff3f53cfdeaf05f86701351c498bb3a0dae442d5ddae66f7b76877e
#: -> 16,384, re-adopted by the owner's 2026-12-04 decision so the single-case
#: smoke exercises the same output budget the full trial requires.
#:
#: Retained identity: 218d3fdf... (331 B, 4,096) produced the first citable live
#: smoke proof (run 47483981808) and stays accepted, as does the legacy a90ae2ce
#: identity below. History recorded rather than erased: 16,384 never produced a
#: successful live smoke before this re-adoption — the two paid 16,384 dispatches
#: (42769599894, 42815400201) halted pre-judge, one with HTTP 400 — so a proof
#: that fails at the provider is the expected first check of the re-adoption.
#:
#: Legacy 2026-10-31 template identity recorded by both retained historical
#: proofs (eval-smoke runs 41213566873 / 41179846875, artifacts 13046737982 /
#: 13034581056, 2,253 B each) -> 4,096. The legacy identity is a TEXTUAL
#: two-value substitution of the exact current committed template bytes
#: (max_output_tokens 16384 -> 4096 and spend_ceiling_cents 200 -> 50), yielding
#: 330 B / a90ae2ce...; it is not a JSON re-serialization (a sorted-key
#: re-serialization is also 330 B but hashes to a227082d..., which is not an
#: accepted identity), and no regenerated template file is claimed.
SMOKE_PROOF_CONFIG_PINS: Mapping[str, int] = {
    "218d3fdf9d82867553892d67b03e199b3f260567631e9480c98e89278150b724": 4_096,
    "c484d8d9eff3f53cfdeaf05f86701351c498bb3a0dae442d5ddae66f7b76877e": 16_384,
    "a90ae2ce140e8dfb4beb60a4caef4782e4fbf07702dc60ab73fa4527d3c4e1d0": 4_096,
}

#: Explicit, fail-closed registry of identified historical ended eval-smoke runs
#: that have NO proof artifact. Only the exact run ids below are eligible, and
#: only when the proof artifact is absent and the run entry's recorded conclusion,
#: head (or retained head prefix) and run_attempt all match. An unregistered
#: artifactless run stays UNKNOWN-not-zero; a present artifact always goes through
#: the download/validation path first (the registry never bypasses proof
#: validation). A GitHub re-run keeps the run id and head while incrementing
#: run_attempt, so run_attempt is part of the paid-attempt identity: a missing
#: recorded attempt, or a missing/invalid run attempt, fails closed and is never
#: guessed or defaulted.
#:
#: 41167546138: the 2026-10-30 pre-artifact judge-output-contract failure run
#:   (zero artifacts). Its spend is the committed preserved-floor residual:
#:   PRESERVED_HISTORICAL_SMOKE_CENTS (18) minus the two retained 6c proofs
#:   leaves 6c; booking it keeps the identified history exactly at the unchanged
#:   preserved floor (derived, not a measured bill). The full head SHA was never
#:   retained locally; only the identification-record prefix is registered.
#:   Recorded attempt 1 (metadata fact, not spend proof).
#: 42134872074: the 2026-11-06 admission-refused dispatch (failed before any
#:   credential mapping or provider call; documented $0; zero artifacts).
#:   Recorded attempt 1 (metadata fact, not spend proof).
#: 42744285101: the PRE-FIX 2026-11-10T02:39:43Z eval-smoke dispatch. It failed
#:   closed at the "Shared allowance admission preflight" on the then-current
#:   legacy-manifest reader (ValueError: unsupported trial manifest schema:
#:   'ber-resume-manifest/1.1.0'), before any credential mapping or provider
#:   call; zero artifacts; $0 (no provider call, no artifact). Recorded attempt
#:   1 (metadata fact, not spend proof). Registering it lets later smoke
#:   dispatches count the failed pre-fix run instead of refusing its missing
#:   proof as UNKNOWN.
#: 42753652159: the POST-FIX 2026-11-10T04:06:01Z eval-smoke dispatch at head
#:   75053caf (the merge of PR #1007, which registered 42744285101). It failed
#:   closed in the same "Shared allowance admission preflight" before any
#:   credential mapping or provider call; zero artifacts; $0 (no provider call,
#:   no artifact). Its observed failure log is the recorded basis: "REFUSED:
#:   shared allowance history is unavailable: ValueError: ended smoke run
#:   42744285101 has no proof artifact: UNKNOWN, not zero" -- the refusal names
#:   the still-unregistered PRE-FIX run, which is exactly the self-perpetuating
#:   loop this registry breaks. Recorded attempt 1 (metadata fact, not spend
#:   proof).
#: 42759036516: the 2026-11-10T04:57:08Z eval-smoke dispatch at head bb8e4849. It failed at the "Offline preflight of the staged smoke"
#:   with "REFUSED" and the recorded detail "the owner gate has expired" (the
#:   Pilot A owner-gate renewal was still pending at the time). The live smoke
#:   step was skipped, so no credential mapping or provider call occurred; only
#:   the shared-allowance admission/state artifacts were published, with no
#:   smoke proof; $0 (run metadata + failure log). Recorded attempt 1 (metadata
#:   fact, not spend proof).
#: 42765936890: the 2026-11-10T06:03:16Z eval-smoke dispatch at head 035bab42. It failed at the "Shared allowance admission preflight" on
#:   the still-unregistered 42759036516; the observed log reads "REFUSED:
#:   shared allowance history is unavailable: ValueError: ended smoke run
#:   42759036516 has no proof artifact: UNKNOWN, not zero". The failure is at
#:   the first preflight step, whose position in the workflow means no
#:   credential mapping or provider call occurred; zero artifacts; $0 (run
#:   metadata + failure log). Recorded attempt 1 (metadata fact, not spend
#:   proof).
#:
#: 42769599894: the 2026-11-10T06:36:05Z live eval-smoke dispatch at head
#:   41d3b27a. Unlike every entry above, this run reached the live step and spent
#:   real money before it halted: the live-run summary records exit 3, status
#:   HALTED, dispatched_calls 1, spent_cents 21 and halt_reason_code
#:   TRANSPORT_ERROR, so the judge call was not reached. Only the
#:   ber-shared-allowance-admission and ber-shared-allowance-state artifacts were
#:   uploaded (the 200c reservation is RESERVED and was never trued up); there is
#:   no smoke proof. Its 21c is therefore measured live spend, not a documented
#:   zero and not a preserved-floor residual. Recorded attempt 1 (metadata fact,
#:   not spend proof). The run is deliberately NOT in ZERO_SPEND_SMOKE_RUN_IDS:
#:   that set means "documented $0, no provider call", and a non-zero value there
#:   refuses.
#:
#: 42815400201: the 2026-11-10T12:23:54Z authorized retry (the one bounded
#:   retry under the recorded owner line) at head 51c33fdc, dispatched after
#:   PR #1011 merged. It also reached the live step and spent real money before
#:   halting: the retained failure evidence records exit 3, status HALTED,
#:   dispatched_calls 1, spent_cents 21, halt_reason_code TRANSPORT_ERROR,
#:   transport_class VENDOR_SDK and detail "anthropic transport failure:
#:   BadRequestError" (HTTP 400); the judge was not reached and no smoke proof
#:   exists. Unlike 42769599894, the failure-path artifacts (run summary,
#:   ledger, evidence bundle and redacted stderr) were retained. Its 21c is
#:   measured live spend, and it is deliberately NOT in
#:   ZERO_SPEND_SMOKE_RUN_IDS.
#:
#: The nine documented-$0 runs (42134872074, 42744285101, 42753652159,
#: 42759036516, 42765936890, 47443650337, 47461830266, 47495864621 and
#: 47547266904) are pinned zero by ZERO_SPEND_SMOKE_RUN_IDS: a
#: non-zero committed value for one of them is a registry inconsistency and
#: refuses rather than booking an unmeasured amount. 42769599894, 42815400201
#: and 42855141731 are the registered non-zero measured entries, and 41167546138
#: is the preserved-floor residual; all four are intentionally absent from that
#: set.
#:
#: Known residual (recorded, not hidden): this registry is a bounded, reviewed,
#: exact-match list, not a wildcard. Any FUTURE dispatch that fails before it
#: produces a proof artifact is itself artifactless and must be registered here,
#: or the next dispatch refuses its history and admission stays blocked. The
#: loop-breaking requirement is therefore ongoing: every artifactless failure
#: needs its own reviewed registration with the same exact-match bounds.
SMOKE_RUNS_WITHOUT_PROOF: Mapping[str, Mapping[str, Any]] = {
    "41167546138": {
        "spent_cents": 6,
        "expected_conclusion": "failure",
        "expected_attempt": 1,
        "head_sha_prefix": "88fdec73",
        "basis": (
            "preserved-floor residual: 18c floor - 6c - 6c; 2026-10-30 "
            "judge-output-contract failure; zero artifacts (identification record; "
            "docs/behavioral-eval-runner-schema-compatibility.md:43)"
        ),
    },
    "42134872074": {
        "spent_cents": 0,
        "expected_conclusion": "failure",
        "expected_attempt": 1,
        "head_sha": "2cad63e57d3d215f62a9d5f22b1f2b23cbaf8abf",
        "basis": (
            "admission-refused before credential mapping/provider call; documented "
            "$0 spend; zero artifacts (SMOKE-RUN-RESULT-2026-11-06 + dispatch receipt)"
        ),
    },
    "42744285101": {
        "spent_cents": 0,
        "expected_conclusion": "failure",
        "expected_attempt": 1,
        "head_sha": "307ba3c625ba97aaeca18ed531001d6d96670499",
        "basis": (
            "pre-fix eval-smoke 2026-11-10T02:39:43Z, head 307ba3c6..., attempt "
            "1; admission-refused at the Shared allowance admission preflight "
            "before credential mapping/provider call (refusal log: unsupported "
            "trial manifest schema 'ber-resume-manifest/1.1.0'); zero "
            "artifacts; $0 spend (run metadata + refusal log)"
        ),
    },
    "42753652159": {
        "spent_cents": 0,
        "expected_conclusion": "failure",
        "expected_attempt": 1,
        "head_sha": "75053caf52a4f7a8e5ad8e6172cd29806b7707d1",
        "basis": (
            "post-fix eval-smoke 2026-11-10T04:06:01Z, head 75053caf..., attempt "
            "1; admission-refused at the Shared allowance admission preflight "
            "before credential mapping/provider call; zero artifacts; $0 spend. "
            "Observed failure log: 'REFUSED: shared allowance history is "
            "unavailable: ValueError: ended smoke run 42744285101 has no proof "
            "artifact: UNKNOWN, not zero' (run metadata + failure log)"
        ),
    },
    "42759036516": {
        "spent_cents": 0,
        "expected_conclusion": "failure",
        "expected_attempt": 1,
        "head_sha": "bb8e4849a7679a80fbe571cff4ef9252e5d8c96c",
        "basis": (
            "post-renewal eval-smoke 2026-11-10T04:57:08Z, head bb8e4849..., "
            "attempt 1; offline preflight REFUSED with 'the owner gate has "
            "expired' (owner gate renewal pending at the time); the live smoke "
            "step was skipped, so no credential mapping/provider call; only the "
            "admission/state artifacts, no proof; $0 spend (run metadata + "
            "failure log)"
        ),
    },
    "42765936890": {
        "spent_cents": 0,
        "expected_conclusion": "failure",
        "expected_attempt": 1,
        "head_sha": "035bab42d5dc27c666a93856adbb5382c87c5468",
        "basis": (
            "post-renewal eval-smoke 2026-11-10T06:03:16Z, head 035bab42..., "
            "attempt 1; admission preflight refused on the still-unregistered "
            "42759036516 (observed log: 'REFUSED: shared allowance history is "
            "unavailable: ValueError: ended smoke run 42759036516 has no proof "
            "artifact: UNKNOWN, not zero'); step order means no credential "
            "mapping/provider call; zero artifacts; $0 spend (run metadata + "
            "failure log)"
        ),
    },
    "42769599894": {
        "spent_cents": 21,
        "expected_conclusion": "failure",
        "expected_attempt": 1,
        "head_sha": "41d3b27a0e77247ed04297cb6be93b6d815a412b",
        "basis": (
            "live eval-smoke 2026-11-10T06:36:05Z, head 41d3b27a..., attempt 1; "
            "the live step ran and the live-run summary records exit 3, status "
            "HALTED, dispatched_calls 1, spent_cents 21, halt_reason_code "
            "TRANSPORT_ERROR, so the judge was not reached; only the "
            "ber-shared-allowance-admission and ber-shared-allowance-state "
            "artifacts were uploaded (reservation 200c RESERVED), no smoke "
            "proof (run metadata + live-step log)"
        ),
    },
    "42815400201": {
        "spent_cents": 21,
        "expected_conclusion": "failure",
        "expected_attempt": 1,
        "head_sha": "51c33fdcfbce357eeff9a8a7a1752f70fac1c522",
        "basis": (
            "authorized retry of the live eval-smoke 2026-11-10T12:23:54Z, "
            "head 51c33fdc..., attempt 1, dispatched after PR #1011 merged; the "
            "live step ran and the retained failure evidence records exit 3, "
            "status HALTED, dispatched_calls 1, spent_cents 21, "
            "halt_reason_code TRANSPORT_ERROR, transport_class VENDOR_SDK and "
            "detail 'anthropic transport failure: BadRequestError' (HTTP 400), "
            "so the judge was not reached; no smoke proof (failure-path run / "
            "ledger / evidence artifacts retained)"
        ),
    },
    "42855141731": {
        "spent_cents": 9,
        "expected_conclusion": "failure",
        "expected_attempt": 1,
        "head_sha": "7f86ebb5b36fa946ae5ae12b9482738101bcbd0f",
        "basis": (
            "live eval-smoke 2026-11-10T16:30:05Z, head 7f86ebb5..., attempt 1; the live step ran and halted and published no smoke proof, and its failure-path artifacts are no longer retained; the retained job log measures the spend: at 16:30:48Z it printed live-run smoke exit code 3 then {dispatched_calls: 1, halt_reason_code: TRANSPORT_ERROR, spent_cents: 9, status: HALTED}. Booked at that measured 9c (run metadata + live-step log)"
        ),
    },
    "47476958014": {
        "spent_cents": 30,
        "expected_conclusion": "failure",
        "expected_attempt": 1,
        "head_sha": "fc2dde37a625fd66bf0822ae53947f76b533aa01",
        "basis": (
            "live eval-smoke 2026-12-05T04:08Z, head fc2dde37..., attempt 1; the "
            "subject call succeeded (3c actual, reconciled) "
            "and the judge call halted on the judge vendor 401 expired_secret_key, so no "
            "proof was published; ledger spent_cents 30 (3c actual + 27c reserved), "
            "failure-path artifacts retained (run summary / ledger / evidence bundle / redacted stderr)"
        ),
    },
    "47547266904": {
        "spent_cents": 0,
        "expected_conclusion": "failure",
        "expected_attempt": 1,
        "head_sha": "213c588755aa47ff3d042519e062b21397c6abf7",
        "basis": (
            "eval-smoke 2026-12-05T17:20Z, head 213c5887..., attempt 1; REFUSED at the "
            "shared-allowance admission preflight before any call (observed: ended trial "
            "run 47547171735 has no resume manifest, UNKNOWN not zero); zero artifacts; $0"
        ),
    },
    "47495864621": {
        "spent_cents": 0,
        "expected_conclusion": "failure",
        "expected_attempt": 1,
        "head_sha": "66299577f15641712c65f389e7c28ba36b9e7aa9",
        "basis": (
            "eval-smoke 2026-12-05T07:48Z, head 66299577..., attempt 1; REFUSED at "
            "the shared-allowance admission preflight before any credential mapping "
            "or provider call (observed: ended trial run 47484320899 has no resume "
            "manifest, UNKNOWN not zero); zero artifacts; $0 spend by step order"
        ),
    },
    "47461830266": {
        "spent_cents": 0,
        "expected_conclusion": "failure",
        "expected_attempt": 1,
        "head_sha": "adafa2cfdc124a3e1388aa781adeef750731857b",
        "basis": (
            "eval-smoke 2026-12-05T01:30:58Z, head adafa2cf..., attempt 1; "
            "REFUSED at the shared-allowance admission preflight before any "
            "credential mapping or provider call (observed: ended trial run "
            "47461754542 has no resume manifest, UNKNOWN not zero); zero "
            "artifacts; $0 spend by step order (run metadata + failure log)"
        ),
    },
    "47443650337": {
        "spent_cents": 0,
        "expected_conclusion": "failure",
        "expected_attempt": 1,
        "head_sha": "ab1a76e6b0dca38b2ff3e0538013cf56ad89f32a",
        "basis": (
            "eval-smoke 2026-12-04T23:04:14Z, head ab1a76e6..., attempt 1; REFUSED at the shared-allowance admission preflight before any credential mapping or provider call (observed: ended smoke run 42855141731 has no proof artifact, UNKNOWN not zero); zero artifacts; $0 spend by step order (run metadata + failure log)"
        ),
    },
}

#: Registered artifactless smoke runs whose documented spend is exactly $0 (the
#: run failed before any provider call and published no artifact). Their
#: registry entries record 0; a non-zero committed value is a registry
#: inconsistency and refuses instead of booking an unmeasured amount.
#: The two measured 21c transport-halt runs (42769599894, 42815400201) are
#: deliberately outside this set; a non-zero value here refuses.
ZERO_SPEND_SMOKE_RUN_IDS = frozenset(
    {
        "42134872074",
        "42744285101",
        "42753652159",
        "42759036516",
        "42765936890",
        "47443650337",
        "47461830266",
        "47495864621",
        "47547266904",
    }
)

#: Explicit, exact-match EXPIRY-ONLY registry for the two identified historical
#: eval-smoke proofs whose GitHub artifacts are subject to 14-day retention
#: (eval-smoke.yml retention-days: 14; uploaded 2026-10-31; GitHub auto-deletion
#: observed pending, expected on/about 2026-11-14, exact deletion time UNKNOWN).
#: Once GitHub deletes them the runs become artifactless and, absent this record,
#: the collector would refuse their history as UNKNOWN and block admission.
#:
#: This is a bounded, documented exception to live artifact verification, NOT a
#: general compatibility rule and NOT a wildcard: only the exact run ids below are
#: eligible, only when the proof artifact is ABSENT, and only when the run entry's
#: recorded conclusion, full head SHA and run_attempt all match the committed
#: record. Any mismatch refuses. The paid-attempt identity includes run_attempt (a
#: GitHub re-run keeps the run id/head and increments the attempt), so a missing
#: recorded attempt or a missing/invalid run attempt fails closed and is never
#: guessed or defaulted. A present artifact always goes through the existing
#: download/provenance/tamper validation path first and never uses this registry;
#: an unregistered artifactless run stays UNKNOWN-not-zero. Each entry records the
#: run attempt as a metadata fact, not as spend proof.
#:
#: Recorded proof identities are the verbatim captured artifact member bytes
#: (read-only capture R-RETENTION-CAPTURE-RECEIPT-2026-11-06, receipt
#: 1,605 B / 9cefc0f9...; copies committed byte-identically as
#: tests/fixtures/live/smoke-proof/smoke-proof-run-<id>.json). The recorded
#: spend is the amount the artifact-proof path booked before expiry (6c each), so
#: the identified history keeps the unchanged preserved floors: smoke 18c,
#: ledger 222c, and the same records/totals as when the artifacts were readable.
#:
#: Security implication (requires explicit change-owner acceptance and independent
#: review; this module cannot grant either): accepting recorded-hash history
#: without the artifact is weaker than verifying the artifact. The exact ids,
#: heads, attempts and committed-byte hashes bound the exception, and the
#: fixture-hash drift guard fails if the recorded identity drifts, but this path
#: cannot prove the artifact was not tampered with while it existed, and an
#: operator with code-change access could alter this registry. It must not be
#: extended to other runs and does not restore live artifact verification.
#:
#: 41213566873: created 2026-10-31T15:10:21Z, head 1bfdf4a9..., conclusion
#:   success, attempt 1; artifact 13046737982, 1,266 B; proof file 2,253 B /
#:   d1b18fe2..., spent 6c.
#: 41179846875: created 2026-10-31T07:15:02Z, head cef6e91c..., conclusion
#:   success, attempt 1; artifact 13034581056, 1,264 B; proof file 2,253 B /
#:   a202b4ac..., spent 6c.
#: P3-2 (deferred): this stays a plain module-level Mapping because tests patch
#: it under mock.patch; an immutable wrapper is non-blocking follow-up work.
#: Entries remain bounded by the committed exact-match values above. This is a
#: bounded two-run exception, not a fix for the workflow's recurring 14-day
#: retention: any other/future run past retention stays UNKNOWN (see README).
SMOKE_RUNS_WITH_EXPIRED_PROOF: Mapping[str, Mapping[str, Any]] = {
    "41213566873": {
        "spent_cents": 6,
        "expected_conclusion": "success",
        "head_sha": "1bfdf4a96966a97059270e383b6d0b90e1d88fa0",
        "expected_attempt": 1,
        "proof_bytes": 2_253,
        "proof_sha256": "d1b18fe21bf8d56920b0551f9179c48a7b964f3572120b5dcee350e8935f8ade",
        "basis": (
            "2026-10-31T15:10:21Z eval-smoke run; artifact 13046737982 (1,266 B) "
            "uploaded 2026-10-31, expires 2026-11-14; captured proof 2,253 B / "
            "d1b18fe2...; recorded spend 6c"
        ),
    },
    "41179846875": {
        "spent_cents": 6,
        "expected_conclusion": "success",
        "head_sha": "cef6e91cbae4af1114f182dce0f0d98ebc146b65",
        "expected_attempt": 1,
        "proof_bytes": 2_253,
        "proof_sha256": "a202b4ac43a6ac20b4da518a1c0006ef5657efd6e6258a3a7809e223cac416f4",
        "basis": (
            "2026-10-31T07:15:02Z eval-smoke run; artifact 13034581056 (1,264 B) "
            "uploaded 2026-10-31, expires 2026-11-14; captured proof 2,253 B / "
            "a202b4ac...; recorded spend 6c"
        ),
    },
}

#: Explicit, fail-closed registry of identified historical ended eval-run runs
#: that have NO resume manifest because they were PREFLIGHT-ONLY: the run
#: validated the dispatch without a provider call, so it published no trial
#: manifest. Only the exact run ids below are eligible, only when no resume
#: artifact is present, and only when the run entry's recorded conclusion, full
#: head SHA and run_attempt all match the committed record. A mismatch fails
#: closed. The registered spend is 0 by definition, so the run contributes
#: nothing to the cumulative total; an unregistered artifactless trial run stays
#: UNKNOWN-not-zero and keeps admission blocked.
#:
#: 47443297402 and 47461754542: the 2026-12-04 and 2026-12-05 preflight-only
#:   eval-runs. They map no provider key and make no provider call, produce no
#:   resume manifest (no case ran), and publish only
#:   ber-dispatch-context-job-1, so their $0 is established by step order rather
#:   than by the preflight-only.json marker the 2026-11-05 run had.
#:
#: 41145124808: 2026-11-05 preflight-only eval-run. Artifact
#:   eval-run-structured-41145124808-1 member preflight-only.json records
#:   preflight_only=true, cost_incurred_cents=0, provider_call_made=false,
#:   sdk_calls=0, network_calls=0, dispatch_sha=877d6a27...; no resume manifest
#:   was produced because no case ran. Recorded attempt 1 (metadata fact, not
#:   spend proof).
TRIAL_RUNS_WITHOUT_MANIFEST: Mapping[str, Mapping[str, Any]] = {
    "41145124808": {
        "spent_cents": 0,
        "expected_conclusion": "success",
        "head_sha": "877d6a27a36923cbdeff88a324640ec8cd8a7783",
        "expected_attempt": 1,
        "basis": (
            "preflight-only eval-run: artifact preflight-only.json records "
            "cost_incurred_cents=0 and provider_call_made=false; no resume "
            "manifest (dispatch_sha 877d6a27...)"
        ),
    },
    "47547171735": {
        "spent_cents": 0,
        "expected_conclusion": "failure",
        "expected_attempt": 1,
        "head_sha": "213c588755aa47ff3d042519e062b21397c6abf7",
        "basis": (
            "eval-run 2026-12-05T17:19Z, head 213c5887..., attempt 1; refused at "
            "'Require a passing single-case live smoke at this exact head' because no "
            "successful eval-smoke existed at that head; no provider call; zero artifacts; $0"
        ),
    },
    "47484320899": {
        "spent_cents": 0,
        "expected_conclusion": "failure",
        "expected_attempt": 1,
        "head_sha": "b10e1cff22427a47900c08b16bbc94e4944c8445",
        "basis": (
            "eval-run 2026-12-05T05:31Z, head b10e1cff..., attempt 1; refused at "
            "'Require a passing single-case live smoke at this exact head' before "
            "any trial case ran; no provider call; zero artifacts; $0 spend"
        ),
    },
    "47503109900": {
        "spent_cents": 0,
        "expected_conclusion": "failure",
        "expected_attempt": 1,
        "head_sha": "0fe3802580360ce6e76e1e557e1fd35a3359259c",
        "basis": (
            "eval-run 2026-12-05T09:13Z, head 0fe38025..., attempt 1; passed the "
            "single-case smoke gate and was REFUSED at 'Restore every prior "
            "dispatch's resume state' on the 10c ledger point of run 41213647310; "
            "no provider call; only ber-dispatch-context-job-1; no resume "
            "manifest; $0"
        ),
    },
   "47374202089": {
        "spent_cents": 0,
        "expected_conclusion": "failure",
        "expected_attempt": 1,
        "head_sha": "ecfbba92b7a5fcafe80638dc55f43b9b2f7903d8",
        "basis": (
            "eval-run 2026-12-04T19:17:19Z, head ecfbba92..., attempt 1; failed "
            "at the planned-calls assertion before any credential mapping or "
            "provider call; zero artifacts; $0 spend (run metadata + log)"
        ),
    },
    "47374467150": {
        "spent_cents": 0,
        "expected_conclusion": "failure",
        "expected_attempt": 1,
        "head_sha": "ecfbba92b7a5fcafe80638dc55f43b9b2f7903d8",
        "basis": (
            "eval-run 2026-12-04T19:18:56Z, head ecfbba92..., attempt 1; live "
            "preflight REFUSED with the owner gate expired; network_calls 0 and "
            "sdk_calls 0; zero artifacts; $0 spend (run metadata + log)"
        ),
    },
    "47443297402": {
        "spent_cents": 0,
        "expected_conclusion": "success",
        "head_sha": "ab1a76e6b0dca38b2ff3e0538013cf56ad89f32a",
        "expected_attempt": 1,
        "basis": (
            "preflight-only eval-run 2026-12-04T23:02Z, head ab1a76e6...; the "
            "preflight maps no provider key and makes no provider call, and no "
            "case runs, so no resume manifest exists; only the "
            "ber-dispatch-context-job-1 artifact was published ($0 by step order)"
        ),
    },
    "47461754542": {
        "spent_cents": 0,
        "expected_conclusion": "success",
        "head_sha": "adafa2cfdc124a3e1388aa781adeef750731857b",
        "expected_attempt": 1,
        "basis": (
            "preflight-only eval-run 2026-12-05T01:30Z, head adafa2cf...; the "
            "preflight maps no provider key and makes no provider call, and no "
            "case runs, so no resume manifest exists; only the "
            "ber-dispatch-context-job-1 artifact was published ($0 by step order)"
        ),
    },
    "47557483057": {
        "spent_cents": 0,
        "expected_conclusion": "failure",
        "head_sha": "7ca4b16a17a6bde6e634401a8bd99d827fe6e0b7",
        "expected_attempt": 1,
        "basis": (
            "eval-run 2026-12-05T19:04Z, head 7ca4b16a..., attempt 1; refused at "
            "step 9 ('Restore every prior dispatch's resume state') before any "
            "provider key; zero artifacts except dispatch context "
            "(ber-dispatch-context-job-1, 2,989 B); no resume manifest; $0"
        ),
    },
}

#: Explicit, fail-closed registry of identified LEGACY resume manifests whose
#: writer predates the smoke_spend field (ber-resume-manifest/1.1.0), so the
#: manifest itself cannot prove the smoke spend of its own dispatch. Only the
#: exact run ids below are eligible, and only when the parsed manifest's schema
#: and the run entry's recorded conclusion, full head SHA and run_attempt all
#: match the frozen values; any mismatch fails closed. The recorded smoke spend
#: is exactly 0 because the three 6c smoke records of these dispatches are
#: already counted in the preserved 18c smoke floor (SMOKE_RUNS_WITHOUT_PROOF
#: 41167546138 and SMOKE_RUNS_WITH_EXPIRED_PROOF 41179846875, 41213566873);
#: 0 here is an accounted floor, not an absence. A missing or non-zero
#: smoke_spend_cents refuses. No writer is changed and no artifact byte is
#: rewritten.
RESUME_MANIFESTS_WITHOUT_SMOKE: Mapping[str, Mapping[str, Any]] = {
    "41145221349": {
        "schema": LEGACY_RESUME_MANIFEST_SCHEMA,
        "expected_conclusion": "failure",
        "head_sha": "877d6a27a36923cbdeff88a324640ec8cd8a7783",
        "expected_attempt": 1,
        "smoke_spend_cents": 0,
        "basis": (
            "1.1.0 writer predates the smoke_spend field; ledger-only totals 8c "
            "(41213647310: 222c). Smoke spend for these dispatches is the three "
            "6c records already counted in the 18c preserved floor "
            "(41167546138, 41179846875, 41213566873: one no-proof, two "
            "expired-proof); 0 here is accounted, not silent "
            "(docs/behavioral-eval-runner-schema-compatibility.md:66)"
        ),
    },
    "41213647310": {
        "schema": LEGACY_RESUME_MANIFEST_SCHEMA,
        "expected_conclusion": "failure",
        "head_sha": "1bfdf4a96966a97059270e383b6d0b90e1d88fa0",
        "expected_attempt": 1,
        "smoke_spend_cents": 0,
        "basis": (
            "1.1.0 writer predates the smoke_spend field; ledger-only totals 222c "
            "(41145221349: 8c). Smoke spend for this dispatch is the three 6c "
            "records in the 18c preserved floor, including the same-head smoke "
            "41213566873 (expired-proof, 6c); 0 here is accounted, not silent"
        ),
    },
}


def _completed(gh: Callable[..., Any], args: list[str], label: str) -> Any:
    completed = gh(args)
    if completed is None:
        raise ValueError(label + " could not be executed")
    if getattr(completed, "returncode", 1) != 0:
        raise ValueError(label + " failed")
    return completed


def _json_pages(gh: Callable[..., Any], args: list[str], label: str) -> list[dict[str, Any]]:
    completed = _completed(gh, args, label)
    try:
        payload = json.loads(getattr(completed, "stdout", "") or "[]")
    except ValueError as exc:
        raise ValueError(label + " was not JSON") from exc
    if not isinstance(payload, list):
        raise ValueError(label + " was not a list of pages")
    pages: list[dict[str, Any]] = []
    for page in payload:
        if not isinstance(page, dict):
            raise ValueError(label + " contained a non-object page")
        pages.append(page)
    return pages


def list_workflow_runs(
    gh: Callable[..., Any], repository: str, workflow_file: str
) -> list[dict[str, Any]]:
    """List every run of one workflow across all pages, refusing an incomplete list."""
    pages = _json_pages(
        gh,
        ["api", "--paginate", "--slurp",
         "repos/" + repository + "/actions/workflows/" + workflow_file + "/runs?per_page=100"],
        "workflow run listing",
    )
    declared_total = None
    runs: list[dict[str, Any]] = []
    for page in pages:
        if declared_total is None:
            declared_total = page.get("total_count")
        page_runs = page.get("workflow_runs")
        if not isinstance(page_runs, list):
            raise ValueError("a workflow run listing page has no workflow_runs list")
        runs.extend(page_runs)
    if type(declared_total) is not int or declared_total < 0:
        raise ValueError("the workflow run listing did not report an integer total_count")
    if len(runs) != declared_total:
        raise ValueError(
            "the workflow run listing is incomplete: " + str(len(runs))
            + " of " + str(declared_total)
        )
    return runs


def list_run_artifacts(
    gh: Callable[..., Any], repository: str, run_id: Any
) -> list[dict[str, Any]]:
    pages = _json_pages(
        gh,
        ["api", "--paginate", "--slurp",
         "repos/" + repository + "/actions/runs/" + str(run_id) + "/artifacts?per_page=100"],
        "artifact listing",
    )
    artifacts: list[dict[str, Any]] = []
    declared_total = None
    for page in pages:
        page_artifacts = page.get("artifacts")
        if not isinstance(page_artifacts, list):
            raise ValueError("an artifact listing page has no artifacts list")
        if declared_total is None:
            declared_total = page.get("total_count")
        artifacts.extend(page_artifacts)
    if type(declared_total) is not int or declared_total < 0:
        raise ValueError("artifact listing did not report an integer total_count")
    if len(artifacts) != declared_total:
        raise ValueError("artifact listing is incomplete")
    return artifacts


def download_artifact_json(
    gh: Callable[..., Any], repository: str, run_id: Any, artifact_name: str,
    member: str, work_dir: Path,
) -> dict[str, Any]:
    member_path = Path(member)
    if member_path.is_absolute() or ".." in member_path.parts or not member_path.parts:
        raise ValueError("artifact member path is not a safe relative path")
    out_dir = Path(work_dir) / ("artifact-" + str(run_id))
    out_dir.mkdir(parents=True, exist_ok=True)
    _completed(
        gh,
        ["run", "download", str(run_id), "--repo", repository,
         "--name", artifact_name, "--dir", str(out_dir)],
        "artifact download",
    )
    target = out_dir / member_path
    try:
        text = target.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError("artifact " + artifact_name + " has no readable " + member) from exc
    try:
        payload = json.loads(text)
    except ValueError as exc:
        raise ValueError("artifact " + artifact_name + " member is not JSON") from exc
    if not isinstance(payload, dict):
        raise ValueError("artifact " + artifact_name + " member is not a JSON object")
    return payload


HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def _require_text(payload: Mapping[str, Any], key: str, label: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(label + " missing or not a non-empty string: " + key)
    return value


def _require_hex(payload: Mapping[str, Any], key: str, pattern, label: str) -> str:
    value = _require_text(payload, key, label)
    if not pattern.match(value):
        raise ValueError(label + " has malformed provenance: " + key)
    return value


def _validate_run_provenance(run: Mapping[str, Any]) -> dict[str, Any]:
    run_id = run.get("id")
    if isinstance(run_id, bool) or not isinstance(run_id, (int, str)):
        raise ValueError("run entry has no positive id")
    if isinstance(run_id, int) and run_id <= 0:
        raise ValueError("run entry id must be positive")
    attempt = run.get("run_attempt", 1)
    if isinstance(attempt, bool) or not isinstance(attempt, int) or attempt <= 0:
        raise ValueError("run attempt must be a positive integer")
    head = _require_hex(run, "head_sha", HEX40, "run entry")
    return {"run_id": run_id, "attempt": attempt, "head_sha": head}


def _validate_smoke_proof(payload: Mapping[str, Any], run: Mapping[str, Any]) -> dict[str, Any]:
    pins = proof_provenance_pins()
    provenance = _validate_run_provenance(run)
    if payload.get("schema") != SMOKE_PROOF_SCHEMA:
        raise ValueError("unsupported smoke proof schema: " + repr(payload.get("schema")))
    if payload.get("status") not in {"PASS", "FAIL"}:
        raise ValueError("smoke proof status is missing or untrusted")
    if payload.get("workflow") != "eval-smoke":
        raise ValueError("smoke proof workflow is not eval-smoke")
    if payload.get("citability") != "REAL_HOST":
        raise ValueError("smoke proof citability is not REAL_HOST")
    if _require_hex(payload, "head_sha", HEX40, "smoke proof") != provenance["head_sha"]:
        raise ValueError("smoke proof head does not match the workflow run head")
    # A re-run keeps the workflow run id and head but increments run_attempt, and
    # gh run download --name may otherwise select an earlier attempt's artifact for
    # the later API run entry. Bind the retained proof's own workflow provenance to
    # the API run metadata: both the recorded run id and the recorded attempt must
    # match, and missing/malformed evidence on either side fails closed.
    run_attempt = run.get("run_attempt")
    if isinstance(run_attempt, bool) or not isinstance(run_attempt, int) or run_attempt <= 0:
        raise ValueError("smoke proof workflow run has no readable attempt evidence")
    proof_run_id = _require_text(payload, "workflow_run_id", "smoke proof")
    proof_attempt_text = _require_text(payload, "workflow_run_attempt", "smoke proof")
    if not proof_attempt_text.isdigit() or int(proof_attempt_text) <= 0:
        raise ValueError("smoke proof workflow run attempt is not a positive integer")
    if normalize_smoke_run_id(proof_run_id) != normalize_smoke_run_id(provenance["run_id"]):
        raise ValueError("smoke proof workflow run id does not match the workflow run id")
    if int(proof_attempt_text) != run_attempt:
        raise ValueError(
            "smoke proof workflow run attempt does not match the workflow run attempt"
        )
    _require_hex(payload, "dataset_sha256", HEX64, "smoke proof")
    _require_hex(payload, "built_config_sha256", HEX64, "smoke proof")
    config_identity = _require_hex(payload, "config_template_sha256", HEX64, "smoke proof")
    _require_text(payload, "gate_id", "smoke proof")
    if _require_text(payload, "subject_vendor", "smoke proof") != pins["subject_vendor"]:
        raise ValueError("smoke proof subject vendor is not pinned")
    if _require_text(payload, "judge_vendor", "smoke proof") != pins["judge_vendor"]:
        raise ValueError("smoke proof judge vendor is not pinned")
    if _require_text(payload, "judge_model", "smoke proof") != pins["judge_model"]:
        raise ValueError("smoke proof judge model is not pinned")
    expected_cap = SMOKE_PROOF_CONFIG_PINS.get(config_identity)
    if expected_cap is None:
        raise ValueError("smoke proof config identity is not a recognized smoke config pin")
    if payload.get("max_output_tokens") != expected_cap:
        raise ValueError(
            "smoke proof max_output_tokens is not the pinned value for its config identity"
        )
    if payload.get("planned_calls") != 2 or payload.get("dispatched_calls") != 2:
        raise ValueError("smoke proof call shape is not exactly two calls")
    supplied = _require_hex(payload, "proof_sha256", HEX64, "smoke proof")
    import hashlib
    recomputed = hashlib.sha256(json.dumps(
        {k: v for k, v in payload.items() if k != "proof_sha256"},
        sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")).hexdigest()
    if supplied != recomputed:
        raise ValueError("smoke proof hash does not verify")
    return {**provenance, "proof_sha256": supplied}


def _validate_trial_manifest(payload: Mapping[str, Any], run: Mapping[str, Any]) -> dict[str, Any]:
    """Validate one resume manifest; the allowance collector is its only caller.

    Module-internal, and reached only from collect_latest_trial_spend, so the
    registered legacy acceptance cannot widen any other reader's contract.
    """
    provenance = _validate_run_provenance(run)
    schema = payload.get("schema")
    if schema not in REGISTERED_RESUME_MANIFEST_SCHEMAS:
        raise ValueError("unsupported trial manifest schema: " + repr(schema))
    plan = payload.get("plan")
    if not isinstance(plan, Mapping):
        raise ValueError("trial manifest has no plan provenance")
    if _require_hex(plan, "dispatch_sha", HEX40, "trial plan") != provenance["head_sha"]:
        raise ValueError("trial plan dispatch head does not match the workflow run head")
    _require_hex(plan, "config_sha256", HEX64, "trial plan")
    _require_hex(plan, "dataset_sha256", HEX64, "trial plan")
    _require_text(plan, "gate_id", "trial plan")
    if plan.get("subject_vendors") != [proof_provenance_pins()["subject_vendor"]]:
        raise ValueError("trial plan subject vendor is not the pinned single vendor")
    if schema == LEGACY_RESUME_MANIFEST_SCHEMA:
        # The two published 1.1.0 artifacts record the legacy per-call output
        # budget: eval-run 41213647310 records 4,096 and eval-run 41145221349
        # omits the field entirely (the 1.1.0 writer did not always publish it).
        # Their recorded totals, not this cap, drive allowance accounting, so
        # the legacy reader accepts absent or a positive int at or below the
        # pinned cap. A present non-int, boolean, non-positive or over-cap value
        # fails closed. This is the only legacy field exception; 1.2.0 stays
        # pinned to exactly 16,384 below.
        if "max_output_tokens" in plan:
            legacy_cap = plan["max_output_tokens"]
            if (
                isinstance(legacy_cap, bool)
                or not isinstance(legacy_cap, int)
                or legacy_cap <= 0
                or legacy_cap > 16_384
            ):
                raise ValueError(
                    "legacy trial plan output cap is not a positive int at or below 16384"
                )
    else:
        cap = plan.get("max_output_tokens")
        if isinstance(cap, bool) or not isinstance(cap, int) or cap != 16_384:
            raise ValueError("trial plan output cap is not the pinned 16384")
    # The legacy 1.1.0 manifest was written before smoke_spend was published;
    # its absence means "no standalone smoke spend recorded here" and is
    # normalized to an empty record set by the caller. No field meaning changes:
    # when smoke_spend is present it is still validated exactly as in 1.2.0.
    return {**provenance, "schema": schema}


def _available_artifact_name(
    names: list[Any], candidates: tuple[str, ...],
) -> str | None:
    """First published artifact among the canonical and S4 job-scoped names."""
    for candidate in candidates:
        if candidate in names:
            return candidate
    return None


def _run_has_ended(run: Mapping[str, Any]) -> bool:
    # Enumerate every ended run regardless of conclusion: failed/cancelled runs
    # can still have spent money and must not be skipped. A re-run that is still
    # waiting has an ended first attempt, whose money counts as well.
    return run.get("status") == "completed" or run.get("run_attempt", 1) != 1


def paid_step_may_have_started(
    gh: Callable[..., Any], repository: str, run: Mapping[str, Any],
    job_name: str | None = None,
) -> bool:
    """Whether a paid step of this trial run started, as far as GitHub can show.

    False needs proof from the run's job list: every job (or every job called
    `job_name`) was skipped whole, or its paid step is listed as skipped. An
    ended job without a listed paid step is not proof. Neither is a list that
    lacks the first attempt's jobs, the only ones that can pay: `filter=all` asks
    for them, and a re-run without them, or a named job without one, refuses. An
    empty list passes for a first attempt alone: GitHub gives it for a run that
    was cancelled while it waited, before any job existed.
    """
    pages = _json_pages(
        gh,
        ["api", "--paginate", "--slurp",
         "repos/" + repository + "/actions/runs/" + str(run.get("id"))
         + "/jobs?filter=all&per_page=100"],
        "job listing",
    )
    jobs: list[Any] = []
    for page in pages:
        if not isinstance(page.get("jobs"), list):
            raise ValueError("a job listing page has no jobs list")
        jobs.extend(page["jobs"])
    if not pages or len(jobs) != pages[0].get("total_count"):
        raise ValueError("job listing is incomplete")
    if any(not isinstance(job, Mapping) for job in jobs):
        raise ValueError("a job listing entry was not an object")
    if job_name is not None:
        jobs = [job for job in jobs if job.get("name") == job_name]
    if job_name is not None or run.get("run_attempt", 1) != 1:
        if not any(job.get("run_attempt") == 1 for job in jobs):
            return True
    for job in jobs:
        if job.get("conclusion") == "skipped":
            continue
        paid = [
            step.get("conclusion") for step in job.get("steps") or []
            if isinstance(step, Mapping)
            and str(step.get("name")).startswith(PAID_STEP_PREFIX)
        ]
        if any(conclusion != "skipped" for conclusion in paid):
            return True
        if not paid and _run_has_ended(run):
            return True
    return False


def _fail_unknown(label: str) -> None:
    raise ValueError(label + ": UNKNOWN, not zero")


def _registered_legacy_run_spend(run: Mapping[str, Any]) -> int | None:
    """Registered spend for an identified artifactless ended run, else None.

    Only the exact run ids committed in SMOKE_RUNS_WITHOUT_PROOF are eligible,
    and only when the run entry's recorded conclusion, head (or retained head
    prefix) and run_attempt all match the committed record; a mismatch fails
    closed rather than booking the residual. The paid-attempt identity includes
    run_attempt (a GitHub re-run keeps run id/head and increments the attempt),
    so a missing recorded attempt or a missing/invalid run attempt also fails
    closed and is never defaulted. A run in ZERO_SPEND_SMOKE_RUN_IDS (documented
    $0, no provider call) must record exactly 0c; a non-zero committed value is a
    registry inconsistency and refuses. Callers reach this only when the proof
    artifact is absent: a present artifact is always handled by download and
    validation first.
    """
    run_id = str(run.get("id"))
    registered = SMOKE_RUNS_WITHOUT_PROOF.get(run_id)
    if registered is None:
        return None
    label = "registered legacy smoke run " + run_id
    if run.get("conclusion") != registered.get("expected_conclusion"):
        raise ValueError(label + " does not match its recorded conclusion")
    expected_attempt = registered.get("expected_attempt")
    if (
        isinstance(expected_attempt, bool)
        or not isinstance(expected_attempt, int)
        or expected_attempt <= 0
    ):
        raise ValueError(label + " has no recorded attempt evidence")
    attempt = run.get("run_attempt")
    if isinstance(attempt, bool) or not isinstance(attempt, int) or attempt <= 0:
        raise ValueError(label + " has no readable attempt evidence")
    if attempt != expected_attempt:
        raise ValueError(label + " does not match its recorded attempt")
    head = _require_hex(run, "head_sha", HEX40, "run entry")
    expected_head = registered.get("head_sha")
    if expected_head is not None:
        if head != expected_head:
            raise ValueError(label + " does not match its recorded head")
    else:
        expected_prefix = registered.get("head_sha_prefix")
        if (
            not isinstance(expected_prefix, str)
            or not expected_prefix
            or not head.startswith(expected_prefix)
        ):
            raise ValueError(label + " does not match its recorded head prefix")
    spent = strict_cents(registered.get("spent_cents"), "registered legacy smoke spend")
    if run_id in ZERO_SPEND_SMOKE_RUN_IDS and spent != 0:
        raise ValueError(label + " records non-zero spend and cannot be booked")
    return spent


def _registered_expired_proof_run_spend(run: Mapping[str, Any]) -> int | None:
    """Registered spend for an identified ended run whose proof artifact expired.

    Only the exact run ids committed in SMOKE_RUNS_WITH_EXPIRED_PROOF are eligible,
    and only when the run entry's recorded conclusion, full head SHA and run_attempt
    all match the committed record; a mismatch fails closed rather than booking the
    recorded spend. The paid-attempt identity includes run_attempt (a GitHub re-run
    keeps the run id/head and increments the attempt), so a missing recorded attempt
    or a missing/invalid run attempt also fails closed and is never guessed or
    defaulted. Callers reach this only when the proof artifact is absent or is
    listed with expired=true (treated as absent); such an expired listing record
    therefore does NOT receive provenance/tamper validation, and only a genuinely
    live artifact is downloaded and validated. A run listing both an expired and a
    live same-name record refuses as ambiguous because the name-based download
    cannot be constrained to one artifact id.

    P3-1 (deferred): the recorded proof_bytes / proof_sha256 fields are audit-only
    here. They are not re-validated at runtime because the artifact is absent; the
    committed-fixture drift guard in required CI enforces them, and that fixture
    identity is what bounds the recorded-hash acceptance.
    """
    run_id = str(run.get("id"))
    registered = SMOKE_RUNS_WITH_EXPIRED_PROOF.get(run_id)
    if registered is None:
        return None
    label = "registered expired-proof smoke run " + run_id
    if run.get("conclusion") != registered.get("expected_conclusion"):
        raise ValueError(label + " does not match its recorded conclusion")
    expected_attempt = registered.get("expected_attempt")
    if (
        isinstance(expected_attempt, bool)
        or not isinstance(expected_attempt, int)
        or expected_attempt <= 0
    ):
        raise ValueError(label + " has no recorded attempt evidence")
    attempt = run.get("run_attempt")
    if isinstance(attempt, bool) or not isinstance(attempt, int) or attempt <= 0:
        raise ValueError(label + " has no readable attempt evidence")
    if attempt != expected_attempt:
        raise ValueError(label + " does not match its recorded attempt")
    head = _require_hex(run, "head_sha", HEX40, "run entry")
    if head != registered.get("head_sha"):
        raise ValueError(label + " does not match its recorded head")
    return strict_cents(registered.get("spent_cents"), "registered expired smoke spend")


def collect_smoke_proof_spends(
    *, gh: Callable[..., Any], repository: str, work_dir: Path,
    current_run_id: Any = None, smoke_workflow_file: str = "eval-smoke.yml",
) -> dict[str, int]:
    """Collect every successful smoke proof and the identified legacy runs.

    A successful run without a readable proof is UNKNOWN and refuses; it is never
    counted as zero. Two documented exceptions exist, both keyed by exact run id and
    both reached only when the proof artifact is absent or is listed with
    expired=true (GitHub can report expiry before physical removal; such a record is
    treated as absent here): an ended run committed in SMOKE_RUNS_WITHOUT_PROOF, and
    an identified historical run committed in SMOKE_RUNS_WITH_EXPIRED_PROOF whose
    proof artifact expired under the workflow retention. Each books only its
    committed recorded spend, and only when the recorded run metadata (conclusion,
    head/prefix and run_attempt) matches; a mismatch refuses.

    Bounded exception, not a retention fix: only the two committed runs are
    registered. Any other or future successful run older than the workflow's
    14-day retention becomes artifactless and unregistered, stays UNKNOWN and keeps
    admission blocked; increasing retention or otherwise changing the workflow is a
    settings change outside this module.

    Artifact selection is deliberately fail closed: the available download is
    name-based and cannot be constrained to one artifact id, so a run listing more
    than one same-name proof artifact (duplicate live records, an expired/live mix,
    or multiple expired records) refuses rather than guessing. A single record is
    unambiguous: expired=true uses the exact-match registry path; a genuinely live
    artifact is downloaded and validated, and a present-but-unreadable, malformed or
    tampered artifact never enters either registry path and remains a hard refusal.
    A non-boolean expired flag is a malformed listing and refuses. The artifact-
    listing completeness check remains on the raw records (including expired ones)
    before any expiry handling, so a page total that includes expired records still
    has to reconcile. For a live artifact the proof's own workflow_run_id and
    workflow_run_attempt must match the API run entry.
    """
    records: dict[str, int] = {}
    for run in list_workflow_runs(gh, repository, smoke_workflow_file):
        if not isinstance(run, Mapping):
            raise ValueError("a workflow run entry was not an object")
        run_id = run.get("id")
        if run_id is None:
            raise ValueError("a smoke workflow run entry has no id")
        if current_run_id is not None and str(run_id) == str(current_run_id):
            continue
        if not _run_has_ended(run):
            continue
        _validate_run_provenance(run)
        artifacts = list_run_artifacts(gh, repository, run_id)
        proof_artifacts = [
            item for item in artifacts
            if isinstance(item, Mapping) and item.get("name") == SMOKE_ARTIFACT_NAME
        ]
        # Fail closed on ambiguous same-name selections: the available download is
        # name-based (there is no artifact-id selector here), so more than one
        # same-name proof record -- duplicate live, an expired/live mix, or several
        # expired records -- cannot be resolved to one provable artifact and refuses.
        # A malformed (non-boolean) expired flag also refuses. A single record is
        # unambiguous: expired=true is treated as absent and takes the exact-match
        # registry path; otherwise it is the one live artifact to download and validate.
        for item in proof_artifacts:
            if not isinstance(item.get("expired", False), bool):
                raise ValueError(
                    "ended smoke run " + str(run_id) + " has a non-boolean expired "
                    "flag on its " + SMOKE_ARTIFACT_NAME + " listing record"
                )
        if len(proof_artifacts) > 1:
            described = ", ".join(
                "id=" + str(item.get("id")) + " expired=" + str(item.get("expired"))
                for item in proof_artifacts
            )
            raise ValueError(
                "ended smoke run " + str(run_id) + " has "
                + str(len(proof_artifacts)) + " duplicate " + SMOKE_ARTIFACT_NAME
                + " artifacts; refusing an ambiguous selection for a name-only "
                "download (records: " + described + ")"
            )
        proof_artifact = proof_artifacts[0] if proof_artifacts else None
        if proof_artifact is None or proof_artifact.get("expired") is True:
            registered_spent = _registered_legacy_run_spend(run)
            if registered_spent is None:
                registered_spent = _registered_expired_proof_run_spend(run)
            if registered_spent is None:
                _fail_unknown("ended smoke run " + str(run_id) + " has no proof artifact")
            attempt = run.get("run_attempt")  # validated positive int by the registry
            records = merge_smoke_gate_spend(
                records,
                {"smoke_run_id": normalize_smoke_run_id(run_id),
                 "smoke_run_attempt": attempt, "spent_cents": registered_spent},
            )
            continue
        payload = download_artifact_json(
            gh, repository, run_id, SMOKE_ARTIFACT_NAME,
            SMOKE_ARTIFACT_MEMBER, work_dir,
        )
        validated = _validate_smoke_proof(payload, run)
        spent = strict_cents(payload.get("spent_cents"), "smoke proof spent_cents")
        records = merge_smoke_gate_spend(
            records,
            {"smoke_run_id": normalize_smoke_run_id(run_id),
             "smoke_run_attempt": validated["attempt"], "spent_cents": spent},
        )
    return records


def _run_created_at(run: Mapping[str, Any], label: str) -> datetime:
    """The run's recorded creation time, required for legacy manifest ordering.

    GitHub returns an ISO-8601 UTC timestamp. A missing or malformed value is
    refused rather than guessed: "newest" is the whole authority rule for the
    legacy reader, so an unorderable record cannot be reconciled safely.
    """
    value = run.get("created_at")
    if not isinstance(value, str) or not value.strip():
        raise ValueError(label + " has no readable created_at")
    text = value.strip()
    # A date-only or naive timestamp is parseable but not a complete GitHub
    # UTC instant; accepting it could silently change "newest" ordering, so it
    # is refused instead of being assigned an assumed timezone.
    if "T" not in text:
        raise ValueError(label + " has malformed created_at")
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(label + " has malformed created_at") from exc
    if parsed.tzinfo is None:
        raise ValueError(label + " has malformed created_at")
    return parsed.astimezone(timezone.utc)


def _run_id_ordinal(run_id: Any, label: str) -> int:
    """Numeric run-id sort key; a non-numeric id refuses rather than tying.

    "Newest" is the authority rule for legacy reconciliation, so a run id that
    cannot be ordered cannot silently share the missing-id sort position.
    """
    if isinstance(run_id, int) and not isinstance(run_id, bool):
        return run_id
    text = str(run_id)
    if not text.isdigit():
        raise ValueError(label + " has a non-numeric run id")
    return int(text)


def _trial_manifest_order_key(run: Mapping[str, Any], label: str) -> tuple[datetime, int]:
    return (_run_created_at(run, label), _run_id_ordinal(run.get("id"), label))


def _registered_manifestless_trial_spend(run: Mapping[str, Any]) -> int | None:
    """Registered zero spend for an identified preflight-only trial run, else None.

    Only the exact run ids committed in TRIAL_RUNS_WITHOUT_MANIFEST are eligible,
    and only when no resume artifact is present and the run entry's recorded
    conclusion, full head SHA and run_attempt all match the committed record; a
    mismatch fails closed. The registry records 0 spend, so a non-zero committed
    value is a registry inconsistency and refuses rather than being skipped.
    """
    run_id = str(run.get("id"))
    registered = TRIAL_RUNS_WITHOUT_MANIFEST.get(run_id)
    if registered is None:
        return None
    label = "registered preflight-only trial run " + run_id
    if run.get("conclusion") != registered.get("expected_conclusion"):
        raise ValueError(label + " does not match its recorded conclusion")
    expected_attempt = registered.get("expected_attempt")
    if (
        isinstance(expected_attempt, bool)
        or not isinstance(expected_attempt, int)
        or expected_attempt <= 0
    ):
        raise ValueError(label + " has no recorded attempt evidence")
    attempt = run.get("run_attempt")
    if isinstance(attempt, bool) or not isinstance(attempt, int) or attempt <= 0:
        raise ValueError(label + " has no readable attempt evidence")
    if attempt != expected_attempt:
        raise ValueError(label + " does not match its recorded attempt")
    head = _require_hex(run, "head_sha", HEX40, "run entry")
    if head != registered.get("head_sha"):
        raise ValueError(label + " does not match its recorded head")
    spent = strict_cents(registered.get("spent_cents"), "registered preflight-only trial spend")
    if spent != 0:
        raise ValueError(label + " records non-zero spend and cannot be skipped")
    return 0


def registered_resume_manifest_smoke_spend(
    manifest: Mapping[str, Any], run: Mapping[str, Any],
    expected_run_id: Any = None,
) -> int | None:
    """Registered smoke spend for an identified legacy resume manifest, else None.

    Only the exact run ids committed in RESUME_MANIFESTS_WITHOUT_SMOKE are
    eligible, and only when the parsed resume manifest's schema and the run
    entry's recorded conclusion, full head SHA and run_attempt all match the
    frozen values; any mismatch fails closed with a ValueError naming the field
    rather than booking the recorded zero. The paid-attempt identity includes
    run_attempt (a GitHub re-run keeps run id/head and increments the attempt),
    so a missing or invalid run attempt also fails closed and is never guessed
    or defaulted. A recorded smoke_spend_cents other than exactly 0 is a
    registry inconsistency and refuses.

    The zero is the accounted smoke floor, not an absence: the three 6c smoke
    records of these dispatches are re-collected on every dispatch by
    collect_smoke_proof_spends and counted in the preserved 18c floor
    independently of the resuming manifests. A caller that receives None must
    keep its existing refusal (no silent zero).
    """
    run_id = str(run.get("id"))
    if expected_run_id is not None and str(expected_run_id) != run_id:
        # Callers that iterate run ids pass the id they are holding: a stale or
        # unrelated record must never be booked against this manifest.
        raise ValueError(
            "resume manifest for run " + str(expected_run_id)
            + " was handed the record of run " + run_id
        )
    registered = RESUME_MANIFESTS_WITHOUT_SMOKE.get(run_id)
    if registered is None:
        return None
    label = "registered legacy resume manifest " + run_id
    if manifest.get("schema") != registered.get("schema"):
        raise ValueError(label + " does not match its recorded schema")
    if run.get("conclusion") != registered.get("expected_conclusion"):
        raise ValueError(label + " does not match its recorded conclusion")
    expected_attempt = registered.get("expected_attempt")
    if (
        isinstance(expected_attempt, bool)
        or not isinstance(expected_attempt, int)
        or expected_attempt <= 0
    ):
        raise ValueError(label + " has no recorded attempt evidence")
    attempt = run.get("run_attempt")
    if isinstance(attempt, bool) or not isinstance(attempt, int) or attempt <= 0:
        raise ValueError(label + " has no readable attempt evidence")
    if attempt != expected_attempt:
        raise ValueError(label + " does not match its recorded attempt")
    head = _require_hex(run, "head_sha", HEX40, "run entry")
    if head != registered.get("head_sha"):
        raise ValueError(label + " does not match its recorded head")
    spent = strict_cents(
        registered.get("smoke_spend_cents"),
        "registered resume-manifest smoke spend",
    )
    if spent != 0:
        raise ValueError(label + " records non-zero smoke spend and cannot be booked")
    return 0


def _trial_ledger_spend(artifact_dir: Path) -> int:
    """The sum of every cost ledger in one downloaded trial artifact.

    The run step adds its total up from the same files. One that cannot be read
    or has no valid cost refuses.
    """
    total = 0
    for path in sorted((artifact_dir / "ledgers").glob("*.json")):
        try:
            ledger = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ValueError("cost ledger " + path.name + " is unreadable") from exc
        if not isinstance(ledger, Mapping):
            raise ValueError("cost ledger " + path.name + " is not a JSON object")
        total += strict_cents(ledger.get("spent_cents"), "cost ledger " + path.name)
    return total


def collect_latest_trial_spend(
    *, gh: Callable[..., Any], repository: str, work_dir: Path,
    current_run_id: Any = None, trial_workflow_file: str = "eval-run.yml",
) -> dict[str, Any]:
    """Use the newest successful eval-run resume manifest as the authoritative
    cumulative trial total; a successful run without a manifest is UNKNOWN.

    Registered compatibility paths preserve already-published evidence without
    changing any field meaning:

    * A legacy `ber-resume-manifest/1.1.0` record is read through its registered
      path. Its plan fields are validated as 1.2.0's, except that the recorded
      legacy output cap may be absent or a positive int at or below 16,384 (the
      two real artifacts record 4,096 or omit it); its absent `smoke_spend`
      normalizes to an empty record set (the legacy writer did not publish one).
      Because the legacy manifests are sequential cumulative totals rather than
      independent deltas, the NEWEST legacy manifest (by run
      `created_at`, tie-break run id) is authoritative and must be greater than
      or equal to every older legacy total; a regression fails closed. Totals
      are never summed.
    * 1.2.0 keeps its existing rule: more than one distinct total refuses as
      ambiguous aggregation.
    * An identified preflight-only run with no resume manifest is skipped as $0
      only through the exact-match TRIAL_RUNS_WITHOUT_MANIFEST registry; an
      unregistered artifactless run stays UNKNOWN-not-zero.
    """
    legacy_records: list[dict[str, Any]] = []
    modern_records: list[dict[str, Any]] = []
    for run in list_workflow_runs(gh, repository, trial_workflow_file):
        if not isinstance(run, Mapping):
            raise ValueError("a trial workflow-run entry was not an object")
        run_id = run.get("id")
        if run_id is None:
            raise ValueError("a trial workflow-run entry has no id")
        if current_run_id is not None and str(run_id) == str(current_run_id):
            continue
        if not _run_has_ended(run):
            continue
        _validate_run_provenance(run)
        artifacts = list_run_artifacts(gh, repository, run_id)
        names = [item.get("name") for item in artifacts if isinstance(item, Mapping)]
        artifact_name = _available_artifact_name(names, TRIAL_ARTIFACT_NAMES)
        if artifact_name is None:
            registered_spent = _registered_manifestless_trial_spend(run)
            if registered_spent is None:
                _fail_unknown("ended trial run " + str(run_id) + " has no resume manifest")
            # A registered preflight-only run spent nothing; it contributes no
            # total and must not create a fabricated manifest record.
            continue
        if artifact_name == JOB1_TRIAL_ARTIFACT_NAME and paid_step_may_have_started(
            gh, repository, run, TRIAL_JOB2_NAME,
        ):
            _fail_unknown(
                "ended trial run " + str(run_id) + " has only job 1's manifest, and "
                "job 2's paid step may have started"
            )
        payload = download_artifact_json(
            gh, repository, run_id, artifact_name,
            TRIAL_ARTIFACT_MEMBER, work_dir,
        )
        validated = _validate_trial_manifest(payload, run)
        totals = payload.get("totals")
        if not isinstance(totals, Mapping):
            _fail_unknown("trial manifest " + str(run_id) + " has no totals")
        spent = strict_cents(totals.get("spent_cents"), "trial total spent_cents")
        smoke_records = validate_smoke_spend(payload.get("smoke_spend", {}))
        smoke = smoke_spend_total(smoke_records)
        if spent < smoke:
            raise ValueError("trial manifest total is below its smoke spend")
        # A job 2 that was cut short leaves job 1's total beside its own ledgers.
        ledgers = _trial_ledger_spend(Path(work_dir) / ("artifact-" + str(run_id)))
        spent = max(spent, ledgers + smoke)
        record = {
            "schema": validated["schema"],
            "spent": spent,
            "payload": payload,
            "ledger_spend": spent - smoke,
            "run": run,
        }
        if validated["schema"] == LEGACY_RESUME_MANIFEST_SCHEMA:
            record["order"] = _trial_manifest_order_key(
                run, "legacy trial run " + str(run_id),
            )
            legacy_records.append(record)
        else:
            modern_records.append(record)
    if len({record["spent"] for record in modern_records}) > 1:
        raise ValueError("multiple independent trial manifests have different totals; aggregation is ambiguous, fail closed")
    chosen: dict[str, Any] | None = None
    if legacy_records:
        legacy_records.sort(key=lambda record: record["order"])
        authoritative = legacy_records[-1]
        for older in legacy_records[:-1]:
            if authoritative["spent"] < older["spent"]:
                raise ValueError(
                    "legacy trial manifest totals regress: newest total "
                    + str(authoritative["spent"]) + " is below an older total "
                    + str(older["spent"]) + "; fail closed"
                )
        chosen = authoritative
    if modern_records:
        if chosen is None:
            # Modern-only histories keep the established selection: distinct
            # totals already refused above, so any equal-total record is valid.
            chosen = modern_records[0]
        else:
            # A mixed history is ordered by the SAME (created_at, run id) key as
            # the legacy records. Selecting the newest modern record explicitly
            # avoids depending on the API listing order.
            modern_chosen = max(
                modern_records,
                key=lambda record: _trial_manifest_order_key(
                    record["run"],
                    "trial run " + str(record["run"].get("id")),
                ),
            )
            modern_order = _trial_manifest_order_key(
                modern_chosen["run"],
                "trial run " + str(modern_chosen["run"].get("id")),
            )
            if modern_order > chosen["order"]:
                chosen = modern_chosen
    if chosen is not None and legacy_records:
        # Once legacy cumulative totals are in the history, the authoritative
        # total may never fall below any recorded total, whichever schema is
        # newest. This is a monotonicity check, not a sum.
        for record in legacy_records + modern_records:
            if chosen["spent"] < record["spent"]:
                raise ValueError(
                    "trial manifest totals regress: authoritative total "
                    + str(chosen["spent"]) + " is below a recorded total "
                    + str(record["spent"]) + "; fail closed"
                )
    if chosen is None:
        return {
            "schema": RESUME_MANIFEST_SCHEMA,
            "source_schema": RESUME_MANIFEST_SCHEMA,
            "ledger_spend_cents": PRESERVED_HISTORICAL_LEDGER_CENTS,
            "smoke_spend": {},
            "preserved_historical": True,
        }
    return {
        # The collector's output schema is unchanged; the manifest actually read
        # is recorded separately as provenance. A legacy source never makes the
        # returned spend record advertise a legacy output schema.
        "schema": RESUME_MANIFEST_SCHEMA,
        "source_schema": chosen["schema"],
        "ledger_spend_cents": max(chosen["ledger_spend"], PRESERVED_HISTORICAL_LEDGER_CENTS),
        "smoke_spend": validate_smoke_spend(chosen["payload"].get("smoke_spend", {})),
        "preserved_historical": True,
    }


def collect_allowance_history(
    *, gh: Callable[..., Any], repository: str, work_dir: Path,
    current_run_id: Any = None,
) -> dict[str, Any]:
    """One shared-allowance history view for admission and wrapper tests."""
    smoke_records = collect_smoke_proof_spends(
        gh=gh, repository=repository, work_dir=Path(work_dir) / "smoke",
        current_run_id=current_run_id,
    )
    trial = collect_latest_trial_spend(
        gh=gh, repository=repository, work_dir=Path(work_dir) / "trial",
        current_run_id=current_run_id,
    )
    for identity, spent in validate_smoke_spend(trial["smoke_spend"]).items():
        parts = identity.split("|")
        if len(parts) == 4:
            run_id, attempt = parts[1], int(parts[2]) if parts[2].isdigit() else 1
        else:
            run_id, _, attempt_text = identity.partition("#")
            attempt = int(attempt_text) if attempt_text.isdigit() else 1
        smoke_records = add_smoke_spend(
            smoke_records, run_id, spent, run_attempt=attempt
        )
    recorded_smoke = smoke_spend_total(smoke_records)
    if recorded_smoke == 0:
        smoke_records = add_smoke_spend(
            smoke_records, "preserved-historical-20261031", PRESERVED_HISTORICAL_SMOKE_CENTS
        )
    elif recorded_smoke < PRESERVED_HISTORICAL_SMOKE_CENTS:
        raise ValueError(
            "observed smoke history is below the preserved historical floor and "
            "cannot be deduplicated without double counting; fail closed"
        )
    return {
        "schema": ALLOWANCE_HISTORY_SCHEMA,
        "ledger_spend_cents": strict_cents(
            max(trial["ledger_spend_cents"], PRESERVED_HISTORICAL_LEDGER_CENTS),
            "trial ledger_spend_cents",
        ),
        "preserved_historical_ledger_cents": PRESERVED_HISTORICAL_LEDGER_CENTS,
        "preserved_historical_smoke_cents": PRESERVED_HISTORICAL_SMOKE_CENTS,
        "smoke_spend": smoke_records,
        "smoke_spend_cents": smoke_spend_total(smoke_records),
        "source_schema": {"trial": trial["source_schema"], "accounting": ACCOUNTING_SCHEMA},
    }


def collect_latest_allowance_state(
    *, gh: Callable[..., Any], repository: str, work_dir: Path,
    current_run_id: Any = None, settlement_records_dir: Any = None,
) -> dict[str, Any] | None:
    """Return the total still held by every ended run of either workflow.

    `outstanding_reservations_cents` adds, and never nets, two things: each
    listed state's outstanding amount, unless an ATTESTED settlement record
    names that run; and the uncounted cost in every ATTESTED record, which stays
    counted after the state artifact is gone. A later run's state never replaces
    an earlier run's hold. A PENDING record releases nothing: its hold counts in
    full, from the record when the state is no longer listed.

    The other fields come from the newest listed state and describe that run
    only; callers read the total. A present-but-unreadable state, an invalid
    record, or an ATTESTED record that does not match its listed state refuses.
    No listed state and no record is None (no fabricated zero).
    """

    records = load_settlement_records(settlement_records_dir)
    held_total = sum(
        record["uncounted_spend_cents"] for record in records.values()
        if record["status"] == SETTLEMENT_ATTESTED
    )
    listed: set[str] = set()
    newest: tuple[int, dict[str, Any]] | None = None
    for workflow_file in ("eval-smoke.yml", "eval-run.yml"):
        for run in list_workflow_runs(gh, repository, workflow_file):
            if not isinstance(run, Mapping):
                raise ValueError("a state workflow-run entry was not an object")
            run_id = run.get("id")
            if run_id is None:
                raise ValueError("a state workflow-run entry has no id")
            if current_run_id is not None and str(run_id) == str(current_run_id):
                continue
            if not _run_has_ended(run):
                continue
            artifacts = list_run_artifacts(gh, repository, run_id)
            names = [item.get("name") for item in artifacts if isinstance(item, Mapping)]
            artifact_name = _available_artifact_name(names, STATE_ARTIFACT_NAMES)
            if artifact_name is None:
                continue
            payload = download_artifact_json(
                gh, repository, run_id, artifact_name,
                STATE_ARTIFACT_MEMBER, Path(work_dir) / "state",
            )
            validated = validate_state(payload)
            listed.add(str(run_id))
            record = records.get(str(run_id))
            if record is not None and record["status"] == SETTLEMENT_ATTESTED:
                if (
                    record["workflow"] != workflow_file
                    or record["state_identity"] != validated["identity"]
                    or record["state_status"] != validated["status"]
                    or record["held_cents"] != validated["outstanding_reservations_cents"]
                ):
                    raise ValueError(
                        "the settlement record for run " + str(run_id)
                        + " does not match that run's reservation state"
                    )
            else:
                held_total += validated["outstanding_reservations_cents"]
            numeric_id = int(run_id) if isinstance(run_id, int) else 0
            if newest is None or numeric_id > newest[0]:
                newest = (numeric_id, validated)
    for run_id, record in records.items():
        if record["status"] == SETTLEMENT_PENDING and run_id not in listed:
            held_total += record["held_cents"]
    if newest is not None:
        combined = dict(newest[1])
    elif records:
        combined = {
            "schema": RESERVATION_STATE_SCHEMA,
            "status": STATUS_CANCELLED,
            "ledger_spend_cents": 0,
            "smoke_spend_cents": 0,
            "ceiling_cents": 0,
        }
    else:
        return None
    combined["outstanding_reservations_cents"] = held_total
    if held_total and combined["status"] == STATUS_TRUE_UP:
        # A settled status cannot carry an amount: the newest run settled, but
        # an earlier hold or a recorded cost is still counted.
        combined["status"] = STATUS_CANCELLED
    return validate_state(combined)


# ---- formerly live/reservations.py ----

"""Atomic reservation/true-up persistence for the shared allowance.

A reservation is written atomically before a spend-bearing dispatch and survives
cancellation/interruption; next admission must count it as outstanding exposure.
True-up moves the reserved amount into ledger+specific spend and atomically
clears the outstanding amount. No network/provider call is made here.
"""


import json
import os
import tempfile
from pathlib import Path
from typing import Any, Mapping

from .cumulative import ACCOUNTING_SCHEMA, strict_cents

RESERVATION_STATE_SCHEMA = "ber-reservation-state/1.0.0"
STATUS_RESERVED = "RESERVED"
STATUS_TRUE_UP = "TRUE_UP"
STATUS_CANCELLED = "CANCELLED"


def atomic_write_json(path: Any, payload: Mapping[str, Any]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    fd, temp_name = tempfile.mkstemp(prefix=target.name + ".", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, target)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def validate_state(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, Mapping):
        raise ValueError("reservation state must be a mapping")
    schema = payload.get("schema")
    if schema != RESERVATION_STATE_SCHEMA:
        raise ValueError("unsupported reservation state schema: " + repr(schema))
    status = payload.get("status")
    if status not in {STATUS_RESERVED, STATUS_TRUE_UP, STATUS_CANCELLED}:
        raise ValueError("reservation state has an invalid status")
    outstanding = strict_cents(payload.get("outstanding_reservations_cents"), "outstanding_reservations_cents")
    ledger = strict_cents(payload.get("ledger_spend_cents"), "ledger_spend_cents")
    smoke = strict_cents(payload.get("smoke_spend_cents"), "smoke_spend_cents")
    ceiling = strict_cents(payload.get("ceiling_cents"), "ceiling_cents")
    if status == STATUS_TRUE_UP and outstanding != 0:
        raise ValueError("a true-up state must have zero outstanding reservations")
    return {
        "schema": RESERVATION_STATE_SCHEMA,
        "status": status,
        "outstanding_reservations_cents": outstanding,
        "ledger_spend_cents": ledger,
        "smoke_spend_cents": smoke,
        "ceiling_cents": ceiling,
        "allowance_id": str(payload.get("allowance_id") or ""),
        "workflow_run_id": str(payload.get("workflow_run_id") or ""),
        "identity": str(payload.get("identity") or ""),
    }


def load_state(path: Any) -> dict[str, Any]:
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError("reservation state is unavailable") from exc
    return validate_state(payload)


SETTLEMENT_RECORD_SCHEMA = "ber-reservation-settlement/1.0.0"
SETTLEMENT_PENDING = "PENDING"
SETTLEMENT_ATTESTED = "ATTESTED"
#: Committed, owner-attested settlement records (see the README in that folder).
SETTLEMENT_RECORDS_DIR = Path(__file__).resolve().parent / "reservation-settlements"
SETTLEMENT_RECORD_KEYS = frozenset({
    "schema",
    "status",
    "workflow",
    "run_id",
    "state_identity",
    "state_status",
    "held_cents",
    "uncounted_spend_cents",
    "evidence_ref",
    "attested_by",
    "attested_on",
    "attestation_ref",
    "limitations",
})


def validate_settlement_record(payload: Any) -> dict[str, Any]:
    """Validate one settlement record; anything unexpected refuses."""
    if not isinstance(payload, Mapping):
        raise ValueError("a settlement record must be a JSON object")
    if set(payload) != SETTLEMENT_RECORD_KEYS:
        raise ValueError(
            "a settlement record has unknown or missing fields: "
            + str(sorted(SETTLEMENT_RECORD_KEYS.symmetric_difference(payload)))
        )
    if payload["schema"] != SETTLEMENT_RECORD_SCHEMA:
        raise ValueError("unsupported settlement record schema: " + repr(payload["schema"]))
    for field in (
        "status", "workflow", "run_id", "state_identity", "state_status",
        "evidence_ref", "attested_by", "attested_on", "attestation_ref",
    ):
        if not isinstance(payload[field], str):
            raise ValueError("settlement record " + field + " must be a string")
    if payload["status"] not in (SETTLEMENT_PENDING, SETTLEMENT_ATTESTED):
        raise ValueError("a settlement record status must be PENDING or ATTESTED")
    if payload["workflow"] not in ("eval-run.yml", "eval-smoke.yml"):
        raise ValueError("a settlement record names an unknown workflow")
    if not re.fullmatch(r"[1-9][0-9]*", payload["run_id"]):
        raise ValueError("a settlement record run_id must be the GitHub run id")
    if not payload["state_identity"].strip():
        raise ValueError("a settlement record must name the state identity")
    if payload["state_status"] not in (STATUS_RESERVED, STATUS_CANCELLED):
        raise ValueError("a settlement record must name an unsettled state status")
    held = strict_cents(payload["held_cents"], "settlement record held_cents")
    uncounted = strict_cents(
        payload["uncounted_spend_cents"], "settlement record uncounted_spend_cents"
    )
    if held == 0:
        raise ValueError("a settlement record must name a hold above zero")
    if uncounted > held:
        raise ValueError("a settlement record cost is above its hold")
    attestation = [
        payload[field].strip()
        for field in ("attested_by", "attested_on", "attestation_ref")
    ]
    if payload["status"] == SETTLEMENT_ATTESTED:
        if not all(attestation) or not payload["evidence_ref"].strip():
            raise ValueError("an ATTESTED settlement record needs evidence and attestation")
    elif any(attestation):
        raise ValueError("a PENDING settlement record cannot carry attestation fields")
    limitations = payload["limitations"]
    if not isinstance(limitations, list) or any(
        not isinstance(item, str) for item in limitations
    ):
        raise ValueError("settlement record limitations must be a list of strings")
    return dict(payload)


def load_settlement_records(directory: Any = None) -> dict[str, dict[str, Any]]:
    """Every settlement record in a folder, keyed by run id.

    The default is the committed folder. A missing folder is an empty set; an
    unreadable or invalid record, or two records for one run, refuses.
    """
    folder = SETTLEMENT_RECORDS_DIR if directory is None else Path(directory)
    records: dict[str, dict[str, Any]] = {}
    for path in sorted(folder.glob("*.json")):
        try:
            record = validate_settlement_record(
                json.loads(path.read_text(encoding="utf-8"))
            )
        except (OSError, ValueError) as exc:
            raise ValueError(
                "settlement record " + path.name + " is invalid: " + str(exc)
            ) from exc
        if record["run_id"] in records:
            raise ValueError("two settlement records name run " + record["run_id"])
        records[record["run_id"]] = record
    return records


def reserve(path: Any, *, allowance_id: str, workflow_run_id: Any, identity: str,
            amount_cents: Any, ledger_spend_cents: Any, smoke_spend_cents: Any,
            ceiling_cents: Any) -> dict[str, Any]:
    amount = strict_cents(amount_cents, "reservation amount")
    current = {
        "schema": RESERVATION_STATE_SCHEMA,
        "status": STATUS_RESERVED,
        "allowance_id": allowance_id,
        "workflow_run_id": str(workflow_run_id),
        "identity": identity,
        "outstanding_reservations_cents": amount,
        "ledger_spend_cents": strict_cents(ledger_spend_cents, "ledger_spend_cents"),
        "smoke_spend_cents": strict_cents(smoke_spend_cents, "smoke_spend_cents"),
        "ceiling_cents": strict_cents(ceiling_cents, "ceiling_cents"),
    }
    atomic_write_json(path, current)
    return validate_state(current)


def true_up(path: Any, *, spent_cents: Any) -> dict[str, Any]:
    state = load_state(path)
    spent = strict_cents(spent_cents, "spent_cents")
    state.update({
        "status": STATUS_TRUE_UP,
        "outstanding_reservations_cents": 0,
        "ledger_spend_cents": state["ledger_spend_cents"] + spent,
    })
    atomic_write_json(path, state)
    return validate_state(state)


def cancel(path: Any) -> dict[str, Any]:
    """Cancellation keeps the reservation as known outstanding exposure."""
    state = load_state(path)
    state["status"] = STATUS_CANCELLED
    atomic_write_json(path, state)
    return validate_state(state)


def dispatch_if_admitted(admission: Any, dispatch: Any, *args: Any, **kwargs: Any) -> Any:
    """Production admission gate for a spend-bearing dispatch.

    Only an admission object explicitly carrying admitted=True may cross to the
    caller's dispatch. A missing/malformed/False admission returns None without
    calling dispatch, so a bypass would be observable as an actual transport call.
    """
    if not isinstance(admission, Mapping) or admission.get("admitted") is not True:
        return None
    return dispatch(*args, **kwargs)
