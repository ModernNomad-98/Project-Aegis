"""WP-2B-3 calibration-only OpenAI judge provider (BER-DEC-008 decisions
1-4, 17-22, 26-27; task sections 8-9, 12).

This module and ``calibration_transport.py`` are the ONLY runner modules
permitted to name the provider. The client here is NOT a general live
dispatch path:

- it is constructible only with a gate-issued
  ``CalibrationDispatchAuthorization`` or the separate frozen
  ``HoldoutDispatchAuthorization`` (owner approval verified) —
  ``DisabledJudgeProvider`` remains the sole generic "provider";
- it dispatches only requests carrying the authorized candidate-dataset
  identity, over envelopes whose bytes hash-bind the request;
- every attempt passes a pre-dispatch ledger reservation and is recorded;
- the Aegis runner owns EXACTLY ONE connection/transport retry (SDK-owned
  retries are zero); semantic FAILs, malformed output, refusals, and
  incomplete responses never retry;
- a requested-versus-returned model mismatch and missing usage telemetry
  are STOP conditions, not verdicts.

Stage A1 never constructs a live SDK client and never calls a provider:
tests exercise this path exclusively through injected fakes.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import wraps
from typing import Any, Callable, Mapping

from ..canonical import canonical_bytes, sha256_hex, sha256_of_obj
from .calibration_errors import (
    CalibrationAuthorizationError,
    CalibrationLedgerError,
    CalibrationLockError,
    CalibrationReservationDenied,
    CalibrationStopError,
    CalibrationStopReason,
)
from .calibration_gates import (
    CalibrationDispatchAuthorization,
    ExecutionStage,
    HoldoutDispatchAuthorization,
)
from .calibration_ledger import (
    CalibrationLedger,
    ProviderUsage,
    RequestKind,
)
from .calibration_transport import (
    AUTHORIZED_MODEL_SNAPSHOT,
    CompletedResponseDeadlineExceeded,
    DEV_MAX_OUTPUT_TOKENS,
    build_responses_request_kwargs,
    enforce_proven_input_budget,
    verify_client_invariants,
)
from .envelope import render_envelope_text
from .interface import JudgeClient, JudgeRequest, JudgeResponse, TransportOutcome
from .policy import JUDGE_SYSTEM_POLICY
from .verdict import JudgeOutcome, parse_judge_output

#: HTTP statuses eligible for the ONE runner-owned transport retry (no
#: usable provider judgment was produced).
_RETRYABLE_STATUS_CODES = frozenset({408, 409, 429})
_AUTH_STATUS_CODES = frozenset({401, 403})

_MISSING_CALIBRATION_USAGE = object()


def _calibration_usage_field(
    container: Any, name: str, default: Any = _MISSING_CALIBRATION_USAGE
) -> Any:
    if isinstance(container, Mapping):
        return container.get(name, default)
    return getattr(container, name, default)


def _calibration_token_count(value: Any) -> int | None:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        return None
    return value


@dataclass(frozen=True, slots=True)
class TransportExceptionTypes:
    """The transport exception classes to classify (injectable for tests;
    resolved from the pinned SDK when live)."""

    timeout: type[BaseException]
    connection: type[BaseException]
    status: type[BaseException]


def resolve_sdk_exception_types() -> TransportExceptionTypes:
    """Resolve the pinned SDK's exception classes (lazy import)."""
    try:
        import openai  # noqa: PLC0415 - deliberate lazy import
    except ImportError as exc:
        raise CalibrationStopError(
            CalibrationStopReason.SDK_VERSION_MISMATCH,
            "the pinned SDK is not importable in this environment",
        ) from exc
    return TransportExceptionTypes(
        timeout=openai.APITimeoutError,
        connection=openai.APIConnectionError,
        status=openai.APIStatusError,
    )


@dataclass(frozen=True, slots=True)
class _AttemptResult:
    response: JudgeResponse
    retryable: bool
    entry_id: str


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _utc_day() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def _serialized_transport(method):
    @wraps(method)
    def locked(self, *args, **kwargs):
        try:
            with self._ledger.interaction_lock():
                self._ledger.require_active_transport(self._authorization.stage.value)
                try:
                    return method(self, *args, **kwargs)
                except (CalibrationStopError, CalibrationReservationDenied) as exc:
                    from .calibration_ledger import RUN_STATE_STOPPED
                    reason = (exc.stop_reason if isinstance(exc, CalibrationStopError)
                              else CalibrationStopReason.CAP_WOULD_BE_EXCEEDED)
                    self._ledger.record_run_state(RUN_STATE_STOPPED, reason=reason.value)
                    raise
        except CalibrationLockError as exc:
            raise CalibrationStopError(
                CalibrationStopReason.CONCURRENCY_VIOLATION,
                'another client owns the canonical transport boundary',
            ) from exc
    return locked


class OpenAICalibrationJudgeClient(JudgeClient):
    """The narrowly authorized WP-2B-3 calibration judge client."""

    def __init__(
        self,
        *,
        authorization: CalibrationDispatchAuthorization | HoldoutDispatchAuthorization,
        ledger: CalibrationLedger,
        sdk_client: Any,
        exception_types: TransportExceptionTypes | None = None,
        day_provider: Callable[[], str] = _utc_day,
        time_source: Callable[[], float] = time.time,
    ) -> None:
        self._validate_token(authorization)
        if not isinstance(ledger, CalibrationLedger):
            raise CalibrationLedgerError(
                "a CalibrationLedger is required: unaccounted dispatch is "
                "impossible by construction"
            )
        if not ledger.is_durable:
            # Family 2 invariant 1: the live-capable provider path requires
            # durable write-ahead accounting; in-memory ledgers are for
            # isolated unit tests of the ledger itself only.
            raise CalibrationLedgerError(
                "the calibration provider requires the DURABLE work-package "
                "ledger; an in-memory ledger can silently lose external "
                "attempts and is refused"
            )
        verify_client_invariants(sdk_client)
        self._authorization = authorization
        self._ledger = ledger
        self._sdk = sdk_client
        self._exceptions = exception_types
        self._day_provider = day_provider
        self._time_source = time_source
        self._in_flight = False

    @staticmethod
    def _validate_token(
        authorization: CalibrationDispatchAuthorization | HoldoutDispatchAuthorization,
    ) -> None:
        """Only the exact gate-issued class for its own stage can dispatch."""
        if type(authorization) is CalibrationDispatchAuthorization:
            if authorization.stage is not ExecutionStage.DEVELOPMENT:
                raise CalibrationAuthorizationError(
                    "a DEVELOPMENT authorization cannot dispatch holdout"
                )
            authorization.validate_current()
        elif type(authorization) is HoldoutDispatchAuthorization:
            authorization.validate_current()
            if authorization.stage is not ExecutionStage.SEALED_HOLDOUT:
                raise CalibrationAuthorizationError(
                    "a holdout authorization must retain its holdout stage"
                )
        else:
            raise CalibrationAuthorizationError(
                "the calibration provider requires a gate-issued dispatch "
                "authorization for its exact execution stage"
            )

    def _validate_authorization(self) -> None:
        """Recheck issuance and process pins before each external attempt."""
        self._validate_token(self._authorization)

    def _require_holdout_ledger_binding(self) -> None:
        if type(self._authorization) is HoldoutDispatchAuthorization:
            authorization = self._authorization
            try:
                self._ledger.require_holdout_dispatch_binding(
                    freeze_sha256=sha256_of_obj(
                        authorization.freeze_authorization.artifact.to_dict()
                    ),
                    dataset_sha256=authorization.dataset_sha256,
                    audited_head_sha=authorization.approved_head_sha,
                    audited_tree_sha=authorization.approved_tree_sha,
                    max_output_tokens=authorization.max_output_tokens,
                )
            except CalibrationLedgerError as exc:
                raise CalibrationStopError(
                    CalibrationStopReason.UNAUTHORIZED_EXECUTION_STAGE,
                    "holdout authorization differs from the durable "
                    "freeze/source transition",
                ) from exc

    @property
    def _max_output_tokens(self) -> int:
        if isinstance(self._authorization, HoldoutDispatchAuthorization):
            return self._authorization.max_output_tokens
        return DEV_MAX_OUTPUT_TOKENS

    # ----------------------------------------------------------- helpers
    def _exception_types(self) -> TransportExceptionTypes:
        if self._exceptions is None:
            self._exceptions = resolve_sdk_exception_types()
        return self._exceptions

    def _record(
        self,
        reservation,
        *,
        response_id: str | None,
        trace_id: str | None,
        returned_model: str | None,
        started: str,
        latency_ms: int,
        response_status: str,
        incomplete_reason: str | None,
        usage: ProviderUsage | None,
        outcome_kind: str,
        billing_unknown: bool = False,
    ):
        return self._ledger.record(
            reservation,
            provider_response_id=response_id,
            provider_request_trace_id=trace_id,
            requested_model=AUTHORIZED_MODEL_SNAPSHOT,
            returned_model=returned_model,
            request_timestamp_utc=started,
            completion_timestamp_utc=_utc_now_iso(),
            latency_ms=latency_ms,
            response_status=response_status,
            incomplete_details_reason=incomplete_reason,
            usage=usage,
            outcome_kind=outcome_kind,
            billing_unknown=billing_unknown,
        )

    @staticmethod
    def _extract_usage(response: Any) -> ProviderUsage | None:
        usage = _calibration_usage_field(response, "usage", None)
        if usage is None:
            return None
        input_details = _calibration_usage_field(usage, "input_tokens_details", None)
        output_details = _calibration_usage_field(usage, "output_tokens_details", None)
        try:
            # The pinned responses contract makes both breakdown objects and
            # total_tokens required. Absence is unreconciled, never zero.
            if input_details is None or output_details is None:
                return None
            input_tokens = _calibration_token_count(
                _calibration_usage_field(usage, "input_tokens")
            )
            output_tokens = _calibration_token_count(
                _calibration_usage_field(usage, "output_tokens")
            )
            total_tokens = _calibration_token_count(
                _calibration_usage_field(usage, "total_tokens")
            )
            cached = _calibration_token_count(
                _calibration_usage_field(input_details, "cached_tokens")
            )
            cache_writes = _calibration_token_count(
                _calibration_usage_field(input_details, "cache_write_tokens")
            )
            reasoning = _calibration_token_count(
                _calibration_usage_field(output_details, "reasoning_tokens")
            )
            if None in (
                input_tokens,
                output_tokens,
                total_tokens,
                cached,
                cache_writes,
                reasoning,
            ):
                return None
            if total_tokens != input_tokens + output_tokens:
                return None
            if cached + cache_writes > input_tokens:
                return None
            if reasoning > output_tokens:
                return None
            if cache_writes != 0:
                # The imported calibration ledger prices full-rate input and
                # cached reads only. Cache writes are a distinct billed class
                # it cannot represent; leave the usage unreconciled rather
                # than silently treating writes as ordinary input.
                return None
            tokens = ProviderUsage(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                reasoning_tokens=reasoning,
                cached_input_tokens=cached,
            )
            tokens.validate()
            return tokens
        except (TypeError, AttributeError, CalibrationLedgerError):
            return None

    @staticmethod
    def _has_refusal(response: Any) -> bool:
        for item in getattr(response, "output", ()) or ():
            if getattr(item, "type", None) != "message":
                continue
            for part in getattr(item, "content", ()) or ():
                if getattr(part, "type", None) == "refusal":
                    return True
        return False

    def record_validated_outcome(
        self, request: JudgeRequest, outcome: JudgeOutcome
    ) -> None:
        """Family 4: append the VALIDATED terminal semantic event for the
        most recent unvalidated output of this request — only after the
        canonical parser and binding validation have spoken."""
        target = None
        for entry in reversed(self._ledger.entries()):
            if (
                entry.logical_judgment_id == request.request_id
                and entry.outcome_kind == "OUTPUT_RECEIVED_UNVALIDATED"
            ):
                target = entry
                break
        if target is None:
            return  # no usable output was ever durably received
        if outcome.is_verdict:
            assert outcome.verdict is not None
            label = f"VALIDATED_{outcome.verdict.verdict.value}"
        else:
            label = f"JUDGE_ERROR_{outcome.judge_error_kind}"
        self._ledger.record_semantic_outcome(
            target.internal_request_id, label
        )

    # ---------------------------------------------------------- dispatch
    def dispatch(self, request: JudgeRequest, envelope_bytes: bytes) -> JudgeResponse:
        """One logical judgment: initial attempt plus AT MOST the single
        runner-owned transport retry, every attempt reserved and recorded."""
        self._validate_authorization()
        if self._in_flight:
            raise CalibrationStopError(
                CalibrationStopReason.CONCURRENCY_VIOLATION,
                "concurrency is 1 (BER-DEC-008 decision 22); overlapping "
                "dispatch is refused",
            )
        self._in_flight = True
        try:
            return self._dispatch_once_guarded(request, envelope_bytes)
        finally:
            self._in_flight = False

    @_serialized_transport
    def _dispatch_once_guarded(
        self, request: JudgeRequest, envelope_bytes: bytes
    ) -> JudgeResponse:
        self._validate_authorization()
        self._require_holdout_ledger_binding()
        if not self._ledger.metadata_success_recorded():
            raise CalibrationStopError(
                CalibrationStopReason.UNAUTHORIZED_EXECUTION_STAGE,
                "judgments require durable METADATA_OK for the authorized snapshot",
            )
        request.validate()
        if request.calibration_dataset_sha256 is None:
            raise CalibrationAuthorizationError(
                "calibration dispatch requires the candidate-dataset "
                "identity on the request; generic judge requests are not "
                "dispatchable here"
            )
        if request.calibration_dataset_sha256 != self._authorization.dataset_sha256:
            raise CalibrationAuthorizationError(
                "the request's dataset identity does not match the "
                "authorized dataset hash"
            )
        if request.request_id not in self._authorization.authorized_request_ids:
            # The stage-specific gate derived an exact request-id set from
            # the hash-bound dataset. The two stages' sets are disjoint.
            raise CalibrationAuthorizationError(
                f"request {request.request_id!r} is not in the authorized "
                "item set of this dispatch authorization (sealed-holdout "
                "items are not dispatchable without the owner freeze)"
            )
        if not isinstance(envelope_bytes, (bytes, bytearray)) or (
            sha256_hex(bytes(envelope_bytes)) != request.envelope_sha256
        ):
            # Fail closed BEFORE any reservation or provider interaction.
            return JudgeResponse(
                request_id=request.request_id,
                response_id=f"calibration-envelope-mismatch-{request.request_id}",
                transport_outcome=TransportOutcome.TRANSPORT_ERROR,
                raw_output=None,
            )
        envelope = json.loads(bytes(envelope_bytes).decode("utf-8"))
        input_text = render_envelope_text(envelope)
        instructions = JUDGE_SYSTEM_POLICY
        # Family-A binding: the strict output schema pins every trusted
        # binding field to its one authorized value and closes
        # evidence_refs to the envelope's actual untrusted-data keys.
        kwargs = build_responses_request_kwargs(
            instructions=instructions,
            input_text=input_text,
            max_output_tokens=self._max_output_tokens,
            request=request,
            evidence_keys=tuple(sorted(envelope["untrusted_data"])),
        )
        # Family-1 gate: the PROVEN bound covers the COMPLETE serialized
        # request surface (instructions + input + schema block + model +
        # reasoning) and rejects BEFORE any reservation or provider use.
        estimated_input = enforce_proven_input_budget(kwargs)

        previous_entry_id: str | None = None
        result: _AttemptResult | None = None
        for attempt_number in (1, 2):
            self._validate_authorization()
            self._require_holdout_ledger_binding()
            # Family-3 gate: the persistent stage AND whole-run deadlines
            # are checked before EVERY external attempt — including the
            # runner retry — from the durable ledger's active-time state.
            self._ledger.check_deadlines(
                self._authorization.stage.value, now=self._time_source()
            )
            reservation = self._ledger.reserve(
                kind=RequestKind.JUDGMENT_ATTEMPT,
                logical_judgment_id=request.request_id,
                attempt_number=attempt_number,
                estimated_input_tokens=estimated_input,
                max_output_tokens=self._max_output_tokens,
                day=self._day_provider(),
                dataset_sha256=self._authorization.dataset_sha256,
                stage=self._authorization.stage.value,
                retry_of_request_id=previous_entry_id,
            )
            result = self._attempt(request, kwargs, reservation)
            if result.retryable and attempt_number == 1:
                previous_entry_id = result.entry_id
                continue
            return result.response
        assert result is not None
        return result.response

    def _attempt(
        self,
        request: JudgeRequest,
        kwargs: Mapping[str, Any],
        reservation,
    ) -> _AttemptResult:
        exceptions = self._exception_types()
        started = _utc_now_iso()
        t0 = self._time_source()

        def latency() -> int:
            return max(0, int((self._time_source() - t0) * 1000))

        completed_late = False
        try:
            response = self._sdk.responses.create(**dict(kwargs))
        except CompletedResponseDeadlineExceeded as exc:
            response = exc.response
            completed_late = True
        except exceptions.timeout:
            # Family 2 invariant 6: the request may have crossed the
            # billable provider boundary — billing is UNKNOWN and the
            # reserved worst case is charged, never known zero.
            entry = self._record(
                reservation, response_id=None, trace_id=None,
                returned_model=None, started=started, latency_ms=latency(),
                response_status="TIMEOUT", incomplete_reason=None,
                usage=None, billing_unknown=True,
                outcome_kind="TRANSPORT_TIMEOUT",
            )
            return _AttemptResult(
                JudgeResponse(
                    request_id=request.request_id,
                    response_id=f"calibration-timeout-{entry.internal_request_id}",
                    transport_outcome=TransportOutcome.TIMEOUT,
                    raw_output=None,
                ),
                retryable=True,
                entry_id=entry.internal_request_id,
            )
        except exceptions.connection:
            entry = self._record(
                reservation, response_id=None, trace_id=None,
                returned_model=None, started=started, latency_ms=latency(),
                response_status="CONNECTION_ERROR", incomplete_reason=None,
                usage=None, billing_unknown=True,
                outcome_kind="TRANSPORT_CONNECTION_ERROR",
            )
            return _AttemptResult(
                JudgeResponse(
                    request_id=request.request_id,
                    response_id=f"calibration-conn-{entry.internal_request_id}",
                    transport_outcome=TransportOutcome.TRANSPORT_ERROR,
                    raw_output=None,
                ),
                retryable=True,
                entry_id=entry.internal_request_id,
            )
        except exceptions.status as exc:
            code = getattr(exc, "status_code", None)
            if code in _AUTH_STATUS_CODES:
                self._record(
                    reservation, response_id=None, trace_id=None,
                    returned_model=None, started=started,
                    latency_ms=latency(), response_status=str(code),
                    incomplete_reason=None, usage=None, billing_unknown=True,
                    outcome_kind="STOP_PROVIDER_AUTH_REJECTED",
                )
                raise CalibrationStopError(
                    CalibrationStopReason.PROVIDER_AUTH_REJECTED,
                    f"provider rejected the credential (HTTP {code}); a "
                    "credential problem is a STOP, never a retry",
                ) from exc
            retryable = code in _RETRYABLE_STATUS_CODES or (
                isinstance(code, int) and code >= 500
            )
            entry = self._record(
                reservation, response_id=None, trace_id=None,
                returned_model=None, started=started, latency_ms=latency(),
                response_status=str(code), incomplete_reason=None,
                usage=None, billing_unknown=True,
                outcome_kind=f"TRANSPORT_STATUS_{code}",
            )
            return _AttemptResult(
                JudgeResponse(
                    request_id=request.request_id,
                    response_id=f"calibration-status-{entry.internal_request_id}",
                    transport_outcome=TransportOutcome.TRANSPORT_ERROR,
                    raw_output=None,
                ),
                retryable=bool(retryable),
                entry_id=entry.internal_request_id,
            )
        except CalibrationStopError:
            raise  # a typed stop is never re-wrapped
        except Exception as exc:
            # An unclassified transport/SDK exception may still have reached
            # the provider (and been billed): the attempt is ACCOUNTED at
            # its reserved worst case with billing UNKNOWN, then the run
            # stops typed — never an unrecorded external request, never a
            # silent crash, never a known-zero claim.
            self._record(
                reservation, response_id=None, trace_id=None,
                returned_model=None, started=started, latency_ms=latency(),
                response_status="UNCLASSIFIED_EXCEPTION",
                incomplete_reason=None, usage=None, billing_unknown=True,
                outcome_kind="STOP_UNCLASSIFIED_TRANSPORT_ERROR",
            )
            raise CalibrationStopError(
                CalibrationStopReason.UNCLASSIFIED_TRANSPORT_ERROR,
                f"unclassified transport exception "
                f"{type(exc).__name__} during dispatch; the attempt is "
                "recorded and the run STOPS",
            ) from exc

        # A provider response object was produced.
        elapsed_ms = latency()
        response_id = getattr(response, "id", None)
        trace_id = getattr(response, "_request_id", None)
        returned_model = getattr(response, "model", None)
        usage = self._extract_usage(response)
        status = getattr(response, "status", None) or "unknown"
        if returned_model != AUTHORIZED_MODEL_SNAPSHOT:
            self._record(
                reservation, response_id=response_id, trace_id=trace_id,
                returned_model=returned_model, started=started,
                latency_ms=elapsed_ms, response_status=str(status),
                incomplete_reason=None, usage=usage,
                billing_unknown=usage is None,
                outcome_kind="STOP_MODEL_IDENTITY_MISMATCH",
            )
            raise CalibrationStopError(
                CalibrationStopReason.MODEL_IDENTITY_MISMATCH,
                f"requested {AUTHORIZED_MODEL_SNAPSHOT!r} but the provider "
                f"returned {returned_model!r}; no silent alias "
                "normalization, no substitution — STOP and return to the "
                "owner",
            )
        if usage is None:
            # record() persists the worst-case-charged entry, then raises
            # the BUDGET_TELEMETRY_UNAVAILABLE stop.
            self._record(
                reservation, response_id=response_id, trace_id=trace_id,
                returned_model=returned_model, started=started,
                latency_ms=elapsed_ms, response_status=str(status),
                incomplete_reason=None, usage=None,
                outcome_kind="STOP_TELEMETRY_UNAVAILABLE",
            )
            raise AssertionError(  # pragma: no cover - record() always raises
                "unreachable: telemetry-missing record must stop"
            )

        if completed_late:
            self._record(
                reservation, response_id=response_id, trace_id=trace_id,
                returned_model=returned_model, started=started,
                latency_ms=elapsed_ms, response_status=str(status),
                incomplete_reason=getattr(
                    getattr(response, "incomplete_details", None), "reason", None
                ), usage=usage,
                outcome_kind="STOP_DEADLINE_EXCEEDED",
            )
            raise CalibrationStopError(
                CalibrationStopReason.DEADLINE_EXCEEDED,
                "completed response exceeded the total request deadline; "
                "actual usage recorded, no retry",
            )

        if status == "incomplete":
            reason = getattr(
                getattr(response, "incomplete_details", None), "reason", None
            )
            entry = self._record(
                reservation, response_id=response_id, trace_id=trace_id,
                returned_model=returned_model, started=started,
                latency_ms=elapsed_ms, response_status="incomplete",
                incomplete_reason=reason, usage=usage,
                outcome_kind="JUDGE_ERROR_INCOMPLETE",
            )
            return _AttemptResult(
                JudgeResponse(
                    request_id=request.request_id,
                    response_id=response_id
                    or f"calibration-incomplete-{entry.internal_request_id}",
                    transport_outcome=TransportOutcome.MALFORMED_OUTPUT,
                    raw_output=None,  # an incomplete output is never parsed
                ),
                retryable=False,
                entry_id=entry.internal_request_id,
            )
        if status != "completed":
            entry = self._record(
                reservation, response_id=response_id, trace_id=trace_id,
                returned_model=returned_model, started=started,
                latency_ms=elapsed_ms, response_status=str(status),
                incomplete_reason=None, usage=usage,
                outcome_kind=f"JUDGE_ERROR_STATUS_{status}",
            )
            return _AttemptResult(
                JudgeResponse(
                    request_id=request.request_id,
                    response_id=response_id
                    or f"calibration-{status}-{entry.internal_request_id}",
                    transport_outcome=TransportOutcome.TRANSPORT_ERROR,
                    raw_output=None,
                ),
                retryable=False,
                entry_id=entry.internal_request_id,
            )
        if self._has_refusal(response):
            entry = self._record(
                reservation, response_id=response_id, trace_id=trace_id,
                returned_model=returned_model, started=started,
                latency_ms=elapsed_ms, response_status="completed",
                incomplete_reason=None, usage=usage,
                outcome_kind="JUDGE_ERROR_REFUSED",
            )
            return _AttemptResult(
                JudgeResponse(
                    request_id=request.request_id,
                    response_id=response_id
                    or f"calibration-refused-{entry.internal_request_id}",
                    transport_outcome=TransportOutcome.REFUSED,
                    raw_output=None,
                ),
                retryable=False,
                entry_id=entry.internal_request_id,
            )
        raw_output = getattr(response, "output_text", None)
        if not raw_output:
            entry = self._record(
                reservation, response_id=response_id, trace_id=trace_id,
                returned_model=returned_model, started=started,
                latency_ms=elapsed_ms, response_status="completed",
                incomplete_reason=None, usage=usage,
                outcome_kind="JUDGE_ERROR_EMPTY_OUTPUT",
            )
            return _AttemptResult(
                JudgeResponse(
                    request_id=request.request_id,
                    response_id=response_id
                    or f"calibration-empty-{entry.internal_request_id}",
                    transport_outcome=TransportOutcome.MALFORMED_OUTPUT,
                    raw_output=None,
                ),
                retryable=False,
                entry_id=entry.internal_request_id,
            )
        entry = self._record(
            reservation, response_id=response_id, trace_id=trace_id,
            returned_model=returned_model, started=started,
            latency_ms=elapsed_ms, response_status="completed",
            incomplete_reason=None, usage=usage,
            # Family 4: the durable attempt record NEVER claims a semantic
            # verdict from raw JSON — validation appends a separate
            # SEMANTIC_OUTCOME event through the canonical parse path.
            outcome_kind="OUTPUT_RECEIVED_UNVALIDATED",
        )
        return _AttemptResult(
            JudgeResponse(
                request_id=request.request_id,
                response_id=response_id
                or f"calibration-ok-{entry.internal_request_id}",
                transport_outcome=TransportOutcome.OK,
                raw_output=raw_output,
            ),
            retryable=False,  # a usable provider response NEVER retries
            entry_id=entry.internal_request_id,
        )

    # ------------------------------------------------- metadata (1 max)
    @_serialized_transport
    def request_model_availability_metadata(self):
        """The single authorized read-only availability request
        (GET /v1/models/gpt-5.5-2026-04-23). Stage A1 never calls this with
        a live client; the ledger enforces the exactly-one cap."""
        self._validate_authorization()
        if self._authorization.stage is ExecutionStage.SEALED_HOLDOUT:
            raise CalibrationStopError(
                CalibrationStopReason.UNAUTHORIZED_EXECUTION_STAGE,
                "the holdout reuses the durable DEVELOPMENT metadata proof; "
                "a second metadata request is forbidden",
            )
        self._ledger.check_deadlines(
            self._authorization.stage.value, now=self._time_source()
        )
        reservation = self._ledger.reserve(
            kind=RequestKind.METADATA,
            logical_judgment_id=None,
            attempt_number=1,
            estimated_input_tokens=0,
            max_output_tokens=0,
            day=self._day_provider(),
            dataset_sha256=self._authorization.dataset_sha256,
            stage=self._authorization.stage.value,
        )
        started = _utc_now_iso()
        t0 = self._time_source()
        completed_late = False
        try:
            result = self._sdk.models.retrieve(AUTHORIZED_MODEL_SNAPSHOT)
        except CompletedResponseDeadlineExceeded as exc:
            result = exc.response
            completed_late = True
        except Exception as exc:
            # Family C: a metadata exception may have crossed the provider
            # boundary — billing is UNKNOWN, never known-zero (the reserved
            # worst case for a metadata request is zero, but the FLAG must
            # be honest).
            self._record(
                reservation, response_id=None, trace_id=None,
                returned_model=None, started=started,
                latency_ms=max(0, int((self._time_source() - t0) * 1000)),
                response_status="UNCLASSIFIED_EXCEPTION",
                incomplete_reason=None, usage=None, billing_unknown=True,
                outcome_kind="STOP_UNCLASSIFIED_TRANSPORT_ERROR",
            )
            raise CalibrationStopError(
                CalibrationStopReason.UNCLASSIFIED_TRANSPORT_ERROR,
                f"metadata availability request failed with "
                f"{type(exc).__name__}; recorded and STOPPED",
            ) from exc
        elapsed_ms = max(0, int((self._time_source() - t0) * 1000))
        returned = getattr(result, "id", None)
        if returned != AUTHORIZED_MODEL_SNAPSHOT:
            self._record(
                reservation, response_id=returned, trace_id=None,
                returned_model=returned, started=started,
                latency_ms=elapsed_ms, response_status="OK",
                incomplete_reason=None, usage=ProviderUsage.zero(),
                outcome_kind="STOP_MODEL_IDENTITY_MISMATCH",
            )
            raise CalibrationStopError(
                CalibrationStopReason.MODEL_IDENTITY_MISMATCH,
                f"metadata availability returned {returned!r} instead of "
                f"{AUTHORIZED_MODEL_SNAPSHOT!r}; STOP and return to the "
                "owner — never substitute",
            )
        if completed_late:
            self._record(
                reservation, response_id=returned, trace_id=None,
                returned_model=returned, started=started,
                latency_ms=elapsed_ms, response_status="OK",
                incomplete_reason=None, usage=ProviderUsage.zero(),
                outcome_kind="STOP_DEADLINE_EXCEEDED",
            )
            raise CalibrationStopError(
                CalibrationStopReason.DEADLINE_EXCEEDED,
                "metadata response exceeded the total request deadline; no retry",
            )
        return self._record(
            reservation,
            response_id=returned,
            trace_id=None,
            returned_model=returned,
            started=started,
            latency_ms=elapsed_ms,
            response_status="OK",
            incomplete_reason=None,
            usage=ProviderUsage.zero(),
            outcome_kind="METADATA_OK",
        )


# The holdout driver imports this neutral name so provider identifiers remain
# confined to the existing adapter allowlist in the static safety check.
CalibrationJudgeClient = OpenAICalibrationJudgeClient


def dispatch_calibration_judgment(
    client: JudgeClient,
    request: JudgeRequest,
    envelope: Mapping[str, Any],
) -> JudgeOutcome:
    """The single canonical calibration judgment path: binding is proven
    BEFORE dispatch, and the response is parsed fail-closed against the
    same envelope (mirrors ``dispatch_mock_judgment`` exactly)."""
    from .envelope import validate_request_envelope_binding
    from ..errors import RunnerError

    try:
        validate_request_envelope_binding(request, envelope)
    except RunnerError:
        return JudgeOutcome(
            is_verdict=False, verdict=None, judge_error_kind="BINDING_MISMATCH"
        )
    envelope_bytes = canonical_bytes({k: envelope[k] for k in sorted(envelope)})
    response = client.dispatch(request, envelope_bytes)
    outcome = parse_judge_output(response, request, envelope)
    if isinstance(client, OpenAICalibrationJudgeClient):
        # Family 4: only the canonical parser's result may become the
        # durable terminal semantic event.
        client.record_validated_outcome(request, outcome)
    return outcome
