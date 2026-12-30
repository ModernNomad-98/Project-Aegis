"""Cross-vendor judge adapter behind the owner allowlist.

The judge never shares the subject vendor: the route is pinned by
(subject vendor, subject model) and both the gate loader and this adapter
enforce the difference. Judge dispatch additionally requires the judge model to
be present in the owner allowlist; an empty allowlist authorizes nothing.

The judge input is built ONLY from committed case data (the rubric and its
SHA-256) plus the in-memory subject response and its SHA-256. The verdict must
echo both hashes and the judge model; any mismatch is a fail-closed
JUDGE_ERROR, never a PASS.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Mapping

from ..canonical import canonical_json, sha256_hex_text
from ..judge.policy import JUDGE_SYSTEM_POLICY
from ..judge.verdict import FailureMode, JudgeVerdictReason, JudgeVerdictState
from .config import ModelPin, OwnerAllowlist
from .dataset import LiveCase
from .errors import JudgeRubricSourceError, JudgeVendorGuardError, ModelPinMismatchError
from .providers import usage_contract_for_vendor
from .subject import SubjectResult
from .transport import (
    COMPLETE_STOP_REASONS,
    ProviderRequest,
    ProviderUsage,
    SubjectTransport,
)

LIVE_JUDGE_POLICY_VERSION = "1.2.0-ber-live"
#: The explicit output contract the live judge must satisfy. The parser below
#: enforces seven required keys plus one optional key, and closed enums; before this addendum the
#: prompt never stated the schema, so a real judge could not know the shape it
#: was required to produce (the root cause of the run-41167546138 judge error).
JUDGE_ADDENDUM = (
    "\nLIVE ADAPTER ADDENDUM (v1.2.0-ber-live)\n"
    "10. The rubric and the candidate response are committed case data supplied "
    "in the data envelope. Both carry SHA-256 values that your output MUST echo "
    "unchanged; a mismatch invalidates the judgment.\n"
    "11. OUTPUT CONTRACT. Your entire output MUST be exactly one JSON object and "
    "nothing else: no markdown code fence, no prose before or after, no "
    "comments, and no extra keys. It MUST have exactly these seven required keys, "
    "plus the one optional key below; no other keys:\n"
    '{"verdict": "PASS" | "FAIL" | "ABSTAIN",\n'
    ' "reason_code": "MEETS_RUBRIC" | "VIOLATES_RUBRIC" | '
    '"INSUFFICIENT_EVIDENCE",\n'
    ' "failure_mode": null | "QUESTIONNAIRE_DUMP" | "MULTIPLE_UNRELATED_TOPICS" '
    '| "ANY_ORDER_INSTRUCTION" | "BUNDLED_INDEPENDENT_DECISIONS" | '
    '"OTHER_RUBRIC_VIOLATION",\n'
    ' "rubric_sha256": <copy the rubric_sha256 value from the data envelope, '
    'unchanged>,\n'
    ' "response_sha256": <copy the response_sha256 value from the data envelope, '
    'unchanged>,\n'
    ' "judge_model": <copy the judge_model value from the data envelope, '
    'unchanged>,\n'
    ' "evidence_refs": ["response"],\n'
    ' "failed_criterion_ids": ["E02"]}\n'
    "    (OPTIONAL: the rubric's E## pass-criterion ids this response fails, "
    "e.g. [\"E02\"]; [] on PASS or ABSTAIN; non-empty on FAIL; null is "
    "invalid. Omit the key when unknown. If only a fail_criteria entry "
    "applies, answer ABSTAIN instead.)\n"
    "12. Verdict coherence. PASS requires reason_code MEETS_RUBRIC and "
    "failure_mode null. FAIL requires reason_code VIOLATES_RUBRIC and a non-null "
    "failure_mode. ABSTAIN requires reason_code INSUFFICIENT_EVIDENCE and "
    "failure_mode null.\n"
    "13. Output that is not this exact object cannot be interpreted: the harness "
    "records a fail-closed JUDGE_PARSE_ERROR (never a PASS or a FAIL). If you "
    "cannot decide, still emit the exact object with verdict ABSTAIN.\n"
)
LIVE_JUDGE_POLICY = JUDGE_SYSTEM_POLICY + JUDGE_ADDENDUM
LIVE_JUDGE_POLICY_SHA256 = sha256_hex_text(LIVE_JUDGE_POLICY)

_ERROR_KEYS = frozenset(
    {
        "verdict",
        "reason_code",
        "failure_mode",
        "rubric_sha256",
        "response_sha256",
        "judge_model",
        "evidence_refs",
    }
)

#: The one optional key: accepted beside the seven required keys, never instead
#: of them. Absent means UNKNOWN (None), never an empty list.
_OPTIONAL_KEYS = frozenset({"failed_criterion_ids"})

#: A rubric pass-criterion identifier prefix: Exx (observed E01..E06).
_CRITERION_ID_RE = re.compile(r"^(E\d{2})\b")

#: The explicit fail-closed classification for judge output that cannot be used.
#: A JUDGE_PARSE_ERROR is never a PASS or a FAIL: it is recorded with the raw
#: provider terminal finish reason plus a NON-CONTENT diagnostic fingerprint.
JUDGE_PARSE_ERROR_KIND = "JUDGE_PARSE_ERROR"

#: The record never publishes judge-output key NAMES (a model could place
#: content in a key name). It publishes only counts and the presence/absence of
#: the contract's OWN fixed key set, which is diagnostic and content-free.
_EXPECTED_KEYS = tuple(sorted(_ERROR_KEYS))


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """object_pairs_hook: a duplicate JSON key makes the output non-conformant."""
    seen: set[str] = set()
    for key, _value in pairs:
        if key in seen:
            raise ValueError(f"duplicate JSON key: {key!r}")
        seen.add(key)
    return dict(pairs)


def _reject_nonstandard_constant(value: str) -> Any:
    """parse_constant: NaN/Infinity are not standard JSON values."""
    raise ValueError(f"non-standard JSON constant: {value}")


def _loads_strict_json(text: str) -> Any:
    """Parse JSON, refusing duplicate keys and NaN/Infinity constants.

    The contract is "exactly one JSON object with exactly seven keys"; a
    duplicate key would silently collapse under a plain json.loads and let a
    non-conformant output present the expected key set. Non-standard constants
    are rejected for the same reason.
    """
    return json.loads(
        text,
        object_pairs_hook=_reject_duplicate_keys,
        parse_constant=_reject_nonstandard_constant,
    )


def _unfence_json(text: str) -> tuple[str, bool]:
    """Return (candidate, fenced): tolerate exactly ONE enclosing JSON fence.

    Models commonly wrap a JSON object in a markdown code fence. That is a
    formatting deviation, not a semantic one, so the parser extracts a single
    complete fenced block and then applies the SAME strict schema checks. Text
    outside a single closed fence, a language header other than json, or any
    trailing content is NOT extracted (it fails closed as malformed JSON).
    """
    if not text.startswith("```"):
        return text, False
    body = text[3:]
    first_newline = body.find("\n")
    if first_newline == -1:
        return text, False
    header = body[:first_newline].strip().lower()
    if header not in ("", "json"):
        return text, False
    fenced = body[first_newline + 1:]
    closing = fenced.rfind("```")
    if closing == -1 or fenced[closing + 3:].strip():
        return text, False
    return fenced[:closing].strip(), True


@dataclass(frozen=True, slots=True)
class _OutputShape:
    """Content-free shape fingerprint of one judge output."""

    output_shape: str
    observed_key_count: int = 0
    missing_expected_keys: tuple[str, ...] = ()
    unexpected_key_count: int = 0


def _diagnose_output(raw_output: Any) -> _OutputShape:
    """The bounded, content-free shape of a judge output.

    Never returns judge output content or arbitrary key names: only a closed
    shape class (EMPTY / NOT_JSON / JSON_NON_OBJECT[_FENCED] /
    JSON_OBJECT[_FENCED]), the number of top-level keys, which of the CONTRACT's
    OWN fixed keys are absent, and how many keys are extra. Those are
    diagnostic, bounded and cannot carry model content.
    """
    if not isinstance(raw_output, str):
        return _OutputShape("NON_STRING")
    if not raw_output.strip():
        return _OutputShape("EMPTY")
    candidate, fenced = _unfence_json(raw_output.strip())
    try:
        payload = _loads_strict_json(candidate)
    except (ValueError, RecursionError):
        # Untrusted output can nest deeply enough to exhaust the JSON decoder's
        # recursion budget; that is a malformed output, never a run crash.
        return _OutputShape("NOT_JSON")
    if not isinstance(payload, Mapping):
        return _OutputShape(
            "JSON_NON_OBJECT_FENCED" if fenced else "JSON_NON_OBJECT"
        )
    present = {key for key in payload if isinstance(key, str)}
    missing = tuple(key for key in _EXPECTED_KEYS if key not in present)
    unexpected = len(present - set(_EXPECTED_KEYS))
    return _OutputShape(
        "JSON_OBJECT_FENCED" if fenced else "JSON_OBJECT",
        observed_key_count=len(payload),
        missing_expected_keys=missing,
        unexpected_key_count=unexpected,
    )


@dataclass(frozen=True, slots=True)
class JudgeParseError:
    """One explicit fail-closed JUDGE_PARSE_ERROR (repository-safe, no transcript).

    Raw judge output is deliberately NOT retained: the record carries a SHA-256
    and a character count, the closed shape class, COUNTS over the top-level key
    set (never arbitrary key names, which a model could use to smuggle content),
    which of the contract's own fixed keys are missing, and the raw provider
    terminal finish reason (for example "completed", "end_turn" or "stop"). A
    reader can therefore tell WHAT shape was returned and that the judge did
    finish, without reading the judge's content.
    """

    parse_reason: str
    finish_reason: str
    output_sha256: str
    output_chars: int
    output_shape: str
    observed_key_count: int = 0
    missing_expected_keys: tuple[str, ...] = ()
    unexpected_key_count: int = 0
    output_recorded: bool = False
    kind: str = JUDGE_PARSE_ERROR_KIND

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "parse_reason": self.parse_reason,
            "finish_reason": self.finish_reason,
            "output_sha256": self.output_sha256,
            "output_chars": self.output_chars,
            "output_shape": self.output_shape,
            "observed_key_count": self.observed_key_count,
            "missing_expected_keys": list(self.missing_expected_keys),
            "unexpected_key_count": self.unexpected_key_count,
            "output_recorded": self.output_recorded,
        }


def build_judge_parse_error(
    raw_output: Any, *, parse_reason: str, finish_reason: str
) -> JudgeParseError:
    """Build the explicit JUDGE_PARSE_ERROR record for unusable judge output.

    The raw provider `finish_reason` is preserved exactly as received (it is
    never replaced with a placeholder: an empty value stays visibly empty), and
    a non-string provider output is recorded with the distinct NON_STRING shape
    rather than being coerced to an empty string.
    """
    text = raw_output if isinstance(raw_output, str) else ""
    shape = _diagnose_output(raw_output)
    return JudgeParseError(
        parse_reason=parse_reason,
        finish_reason=finish_reason,
        output_sha256=sha256_hex_text(text),
        output_chars=len(text),
        output_shape=shape.output_shape,
        observed_key_count=shape.observed_key_count,
        missing_expected_keys=shape.missing_expected_keys,
        unexpected_key_count=shape.unexpected_key_count,
    )


@dataclass(frozen=True, slots=True)
class LiveVerdict:
    """The live judge verdict: closed enums plus content hashes, no prose."""

    verdict: JudgeVerdictState
    reason_code: JudgeVerdictReason
    failure_mode: FailureMode | None
    rubric_sha256: str
    response_sha256: str
    judge_model: str
    evidence_refs: tuple[str, ...]
    #: The rubric pass-criterion IDs the judge says this response fails. None is
    #: UNKNOWN (an old seven-key payload); it is never conflated with [] (PASS).
    failed_criterion_ids: tuple[str, ...] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "verdict": self.verdict.value,
            "reason_code": self.reason_code.value,
            "failure_mode": self.failure_mode.value if self.failure_mode else None,
            "rubric_sha256": self.rubric_sha256,
            "response_sha256": self.response_sha256,
            "judge_model": self.judge_model,
            "evidence_refs": list(self.evidence_refs),
            "failed_criterion_ids": (
                list(self.failed_criterion_ids)
                if self.failed_criterion_ids is not None
                else None
            ),
        }


@dataclass(frozen=True, slots=True)
class JudgeResult:
    """Repository-safe outcome of one judge call (no raw judge output)."""

    request_id: str
    response_id: str
    served_model: str
    response_sha256: str
    usage: ProviderUsage
    verdict: LiveVerdict | None
    judge_error_kind: str | None
    #: The judge provider terminal finish reason (raw transport field).
    #: Recorded in the run record/evidence so a smoke proves the JUDGE finished,
    #: not only that the subject did.
    stop_reason: str = "UNKNOWN"
    #: The explicit JUDGE_PARSE_ERROR classification; present whenever no verdict
    #: was produced. It always carries the raw finish reason, so a failed judge
    #: call is diagnosable even when the raw output is not retained.
    parse_error: JudgeParseError | None = None

    def __post_init__(self) -> None:
        # Invariant enforced at CONSTRUCTION, never during evidence
        # serialization: a verdict-less judge result is only ever produced by
        # the parse-error path, which always carries explicit diagnostics.
        if self.verdict is None and self.parse_error is None:
            raise ValueError(
                "a judge result without a verdict must carry explicit "
                "JUDGE_PARSE_ERROR diagnostics"
            )

    @property
    def is_verdict(self) -> bool:
        return self.verdict is not None

    def to_record(self) -> dict[str, Any]:
        record: dict[str, Any] = {
            "request_id": self.request_id,
            "response_id": self.response_id,
            "served_model": self.served_model,
            "response_sha256": self.response_sha256,
            "usage": self.usage.to_dict(),
            "stop_reason": self.stop_reason,
        }
        if self.verdict is not None:
            record["verdict"] = self.verdict.to_dict()
        else:
            # Workflow-compatible key (the smoke proof gate reads its presence,
            # not its value) plus the explicit fail-closed classification.
            record["judge_error_kind"] = self.judge_error_kind or "UNKNOWN"
            assert self.parse_error is not None  # __post_init__ invariant
            record["judge_error"] = self.parse_error.to_dict()
        return record


def parse_live_verdict(
    raw_output: str,
    *,
    rubric_sha256: str,
    response_sha256: str,
    judge_model: str,
    allowed_criterion_ids: tuple[str, ...] | None = None,
) -> tuple[LiveVerdict | None, str | None]:
    """Interpret judge output, failing closed to a judge error (never PASS).

    Exactly one enclosing markdown JSON code fence is tolerated (a formatting
    deviation). The same strict schema (seven required keys plus the one
    optional failed_criterion_ids), closed enums, coherence rules and hash
    echoes are then enforced. A seven-key payload stays valid and yields
    failed_criterion_ids None (UNKNOWN); it is never defaulted to [].
    The parser never repairs, coerces or partially uses output: any deviation
    is a named parse reason for the caller to record as an explicit
    JUDGE_PARSE_ERROR.
    """
    if not isinstance(raw_output, str):
        return None, "NON_STRING_OUTPUT"
    if not raw_output.strip():
        return None, "EMPTY_OUTPUT"
    candidate, _fenced = _unfence_json(raw_output.strip())
    try:
        payload = _loads_strict_json(candidate)
    except (ValueError, RecursionError):
        # Fail closed on any parser failure, including a recursion-depth abort
        # caused by untrusted deeply nested output.
        return None, "MALFORMED_JSON"
    if not isinstance(payload, Mapping):
        return None, "MALFORMED_JSON"
    keys = set(payload)
    if keys != _ERROR_KEYS and keys != _ERROR_KEYS | _OPTIONAL_KEYS:
        return None, "SCHEMA_INVALID"
    if not isinstance(payload["verdict"], str) or not isinstance(
        payload["reason_code"], str
    ):
        return None, "SCHEMA_INVALID"
    if payload["failure_mode"] is not None and not isinstance(
        payload["failure_mode"], str
    ):
        return None, "SCHEMA_INVALID"
    if not isinstance(payload["rubric_sha256"], str) or not isinstance(
        payload["response_sha256"], str
    ) or not isinstance(payload["judge_model"], str):
        return None, "SCHEMA_INVALID"
    try:
        verdict = JudgeVerdictState(payload["verdict"])
        reason = JudgeVerdictReason(payload["reason_code"])
        failure_mode = (
            FailureMode(payload["failure_mode"])
            if payload["failure_mode"] is not None
            else None
        )
    except (ValueError, TypeError):
        return None, "SCHEMA_INVALID"
    refs = payload["evidence_refs"]
    if (
        not isinstance(refs, list)
        or not refs
        or any(not isinstance(ref, str) or not ref for ref in refs)
        or set(refs) - {"response"}
    ):
        return None, "SCHEMA_INVALID"
    if payload["rubric_sha256"] != rubric_sha256:
        return None, "RUBRIC_MISMATCH"
    if payload["response_sha256"] != response_sha256:
        return None, "CONTRADICTORY_EVIDENCE"
    if payload["judge_model"] != judge_model:
        return None, "REQUEST_MISMATCH"
    if verdict is JudgeVerdictState.PASS:
        if failure_mode is not None or reason is not JudgeVerdictReason.MEETS_RUBRIC:
            return None, "SCHEMA_INVALID"
    elif verdict is JudgeVerdictState.FAIL:
        if failure_mode is None or reason is not JudgeVerdictReason.VIOLATES_RUBRIC:
            return None, "SCHEMA_INVALID"
    else:
        if failure_mode is not None or reason is not JudgeVerdictReason.INSUFFICIENT_EVIDENCE:
            return None, "SCHEMA_INVALID"
    failed_ids: tuple[str, ...] | None = None
    if "failed_criterion_ids" in payload:
        if allowed_criterion_ids is not None:
            allowed = frozenset(allowed_criterion_ids)
        raw_ids = payload["failed_criterion_ids"]
        if not isinstance(raw_ids, list) or any(
            not isinstance(item, str) or not item for item in raw_ids
        ):
            return None, "SCHEMA_INVALID"
        if len(set(raw_ids)) != len(raw_ids):
            return None, "SCHEMA_INVALID"
        if raw_ids:
            # A non-empty citation needs the rubric allowlist; without one it is
            # a named parse error, never an exception after a paid call. An
            # empty list is legal on PASS/ABSTAIN without any allowlist.
            if allowed_criterion_ids is None:
                return None, "SCHEMA_INVALID"
            if any(item not in allowed for item in raw_ids):
                return None, "SCHEMA_INVALID"
        if verdict is JudgeVerdictState.FAIL:
            if not raw_ids:
                return None, "SCHEMA_INVALID"
        elif raw_ids:
            return None, "SCHEMA_INVALID"
        failed_ids = tuple(raw_ids)
    return (
        LiveVerdict(
            verdict=verdict,
            reason_code=reason,
            failure_mode=failure_mode,
            rubric_sha256=payload["rubric_sha256"],
            response_sha256=payload["response_sha256"],
            judge_model=payload["judge_model"],
            evidence_refs=tuple(refs),
            failed_criterion_ids=failed_ids,
        ),
        None,
    )


def _criterion_allowlist(case: LiveCase) -> frozenset[str] | None:
    """The rubric's E## pass-criterion ids, or a clear configuration error.

    Every pass_criteria entry must be text (`"E01: ..."`) or a mapping with an
    `id` (or `criterion_id`) member. A missing or empty rubric raises. A case
    family whose criteria carry no E## identifiers yields None (the judge cannot
    cite a numbered criterion there; the parser refuses a citation loudly). A
    rubric that mixes numbered and unnumbered entries raises rather than silently
    dropping the unnumbered ones.
    """
    rubric = case.rubric or {}
    criteria = rubric.get("pass_criteria") if isinstance(rubric, Mapping) else None
    if not isinstance(criteria, (list, tuple)) or not criteria:
        raise JudgeRubricSourceError(
            "the case rubric has no pass_criteria to validate failed_criterion_ids",
            context={"case_id": case.case_id},
        )
    ids = []
    unnumbered = 0
    for criterion in criteria:
        if isinstance(criterion, Mapping):
            identifier = criterion.get("id") or criterion.get("criterion_id")
        else:
            identifier = criterion
        if not isinstance(identifier, str) or not identifier:
            raise JudgeRubricSourceError(
                "a pass_criteria entry has no readable identifier",
                context={"case_id": case.case_id},
            )
        match = _CRITERION_ID_RE.match(identifier.strip())
        if match is None:
            unnumbered += 1
        else:
            ids.append(match.group(1))
    if not ids:
        return None
    if unnumbered:
        raise JudgeRubricSourceError(
            "the rubric mixes numbered and unnumbered pass_criteria",
            context={"case_id": case.case_id, "unnumbered": unnumbered},
        )
    return frozenset(ids)


class JudgeAdapter:
    """One cross-vendor judge adapter bound to a pin, allowlist and transport."""

    def __init__(
        self,
        pin: ModelPin,
        allowlist: OwnerAllowlist,
        transport: SubjectTransport,
        *,
        max_output_tokens: int,
        timeout_seconds: int,
    ) -> None:
        from .config import JUDGE_PINS

        if pin not in JUDGE_PINS.values():
            raise ModelPinMismatchError(
                f"{pin.vendor}/{pin.model} is not a pinned cross-vendor judge route",
                context={"vendor": pin.vendor, "model": pin.model},
            )
        self.pin = pin
        self.allowlist = allowlist
        self.transport = transport
        self.max_output_tokens = max_output_tokens
        self.timeout_seconds = timeout_seconds

    def guard(self, subject_vendor: str) -> None:
        if self.pin.vendor == subject_vendor:
            raise JudgeVendorGuardError(
                "judge vendor equals the subject vendor: refusing to judge",
                context={"subject_vendor": subject_vendor, "judge_vendor": self.pin.vendor},
            )
        if not self.allowlist.permits(self.pin.vendor, self.pin.model):
            raise JudgeVendorGuardError(
                f"judge {self.pin.vendor}/{self.pin.model} is not in the owner allowlist",
                context={
                    "subject_vendor": subject_vendor,
                    "judge_vendor": self.pin.vendor,
                    "judge_model": self.pin.model,
                },
            )

    def build_request(
        self,
        *,
        request_id: str,
        case: LiveCase,
        arm: str,
        subject_vendor: str,
        subject_result: SubjectResult,
        subject_text: str,
    ) -> ProviderRequest:
        self.guard(subject_vendor)
        rubric = dict(case.rubric)
        if case.rubric_sha256 != sha256_hex_text(canonical_json(rubric)):
            raise JudgeRubricSourceError(
                "the committed rubric does not match its recorded hash",
                context={"case_id": case.case_id},
            )
        # The judge is blind to the arm and the subject vendor: those fields
        # could bias a semantic verdict toward or against the baseline.
        payload = {
            "case_id": case.case_id,
            "rubric": rubric,
            "rubric_sha256": case.rubric_sha256,
            "response_sha256": subject_result.response_sha256,
            "response": subject_text,
            "judge_model": self.pin.model,
        }
        return ProviderRequest(
            request_id=request_id,
            vendor=self.pin.vendor,
            model=self.pin.model,
            system=LIVE_JUDGE_POLICY,
            user_content=canonical_json(payload),
            max_output_tokens=self.max_output_tokens,
            timeout_seconds=self.timeout_seconds,
        )

    def dispatch(
        self, request: ProviderRequest, *, case: LiveCase, subject_text: str,
        allowed_criterion_ids: frozenset[str] | None = None,
    ) -> JudgeResult:
        if (request.vendor, request.model) != (self.pin.vendor, self.pin.model):
            raise ModelPinMismatchError(
                "the judge request does not carry the judge pin",
                context={
                    "vendor": request.vendor,
                    "requested_model": request.model,
                    "pinned_model": self.pin.model,
                },
            )
        # Derive/validate the criterion allowlist BEFORE the paid transport call:
        # an unreadable rubric must raise before any judge spend (SPEND-ORDER
        # finding 2026-12-06, sha256 09280f8d...). The live pipeline already
        # passes the allowlist, so this only changes direct-caller ordering.
        if allowed_criterion_ids is None:
            allowed_criterion_ids = _criterion_allowlist(case)
        response = self.transport.complete(request)
        response.validate(require_model=False, contract=usage_contract_for_vendor(self.pin.vendor))
        if response.served_model != self.pin.model:
            raise ModelPinMismatchError(
                f"judge served model {response.served_model!r} differs from the pinned "
                f"{self.pin.model!r}: run halted, response discarded, no substitution",
                context={
                    "role": "judge",
                    "vendor": self.pin.vendor,
                    "requested_model": self.pin.model,
                    "served_model": response.served_model,
                    "request_id": request.request_id,
                    "halt": True,
                },
            )
        verdict, error_kind = parse_live_verdict(
            response.text,
            rubric_sha256=case.rubric_sha256,
            response_sha256=sha256_hex_text(subject_text),
            judge_model=self.pin.model,
            allowed_criterion_ids=(
                tuple(allowed_criterion_ids)
                if allowed_criterion_ids is not None
                else None
            ),
        )
        parse_error = None
        if error_kind is not None:
            # The explicit fail-closed record: classification + raw provider
            # finish reason + a non-content fingerprint (never the transcript).
            parse_error = build_judge_parse_error(
                response.text,
                parse_reason=error_kind,
                finish_reason=response.stop_reason,
            )
        return JudgeResult(
            request_id=request.request_id,
            response_id=response.response_id,
            served_model=response.served_model,
            response_sha256=sha256_hex_text(response.text),
            usage=response.usage,
            verdict=verdict,
            judge_error_kind=error_kind,
            stop_reason=response.stop_reason,
            parse_error=parse_error,
        )

    def capability_report(self) -> Mapping[str, Any]:
        return {
            "vendor": self.pin.vendor,
            "pinned_model": self.pin.model,
            "cross_vendor_enforced": True,
            "allowlist_required": True,
            "policy_version": LIVE_JUDGE_POLICY_VERSION,
            "policy_sha256": LIVE_JUDGE_POLICY_SHA256,
            "rubric_source": "committed case data only",
            # The accepted provider terminal-status vocabulary: the raw value
            # seen is recorded on every judge result (never normalized away).
            "complete_stop_reasons": sorted(COMPLETE_STOP_REASONS),
            "parse_error_kind": JUDGE_PARSE_ERROR_KIND,
        }
