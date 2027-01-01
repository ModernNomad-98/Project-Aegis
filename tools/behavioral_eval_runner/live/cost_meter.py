"""Cost meter: pre-call reservation, per-call usage, hard ceiling halt.

Every call reserves a conservative upper bound BEFORE dispatch, using integer
cents from the configured price table and a safe input-token upper bound (the
UTF-8 byte count of the prompt; a byte-level tokenizer cannot emit more tokens
than bytes). The reservation is reconciled against the provider-reported usage
after the call.

When the next reservation would exceed the ceiling the meter refuses, records a
halt, and raises CostCeilingHaltError. The caller must mark every remaining
case UNRUN/BUDGET_CAP; an unrun case is never PASS. The ledger artifact lists
per-call usage and the halt, and is written into the evidence bundle.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Mapping

from ..budget import BudgetCaps, BudgetLedger, Reservation
from ..canonical import canonical_json
from ..errors import BudgetError, ReservationDeniedError
from . import LIVE_SCHEMA_VERSION
from .config import ModelPin
from .errors import CostCeilingHaltError

MICRO_CENTS_PER_CENT = 1_000_000


def ceil_cents(
    input_tokens: int,
    input_cents_per_mtok: int,
    output_tokens: int,
    output_cents_per_mtok: int,
) -> int:
    """Integer cents for a usage amount, rounded UP; a nonzero call costs >= 1."""
    numerator = input_tokens * input_cents_per_mtok + output_tokens * output_cents_per_mtok
    if numerator <= 0:
        return 1
    return -(-numerator // MICRO_CENTS_PER_CENT)


def _token_count(name: str, value: Any) -> int:
    """Reject non-integer, boolean, negative or fractional token counts."""
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"{name} must be a non-negative int, got {value!r}")
    return value


@dataclass(frozen=True, slots=True)
class ReservationHandle:
    """A pre-call reservation; dispatch is forbidden if reserve() raised."""

    reservation_id: str
    call_index: int
    call_ref: str
    vendor: str
    model: str
    reserved_input_tokens: int
    reserved_output_tokens: int
    reserved_cents: int
    input_cents_per_mtok: int
    output_cents_per_mtok: int


class CostMeter:
    """Reservation-first spend accounting with a hard halt at the ceiling."""

    def __init__(
        self,
        ceiling_cents: int,
        *,
        max_calls: int,
        max_output_tokens: int,
        clock=None,
        snapshot_path: str | None = None,
    ) -> None:
        if not isinstance(ceiling_cents, int) or isinstance(ceiling_cents, bool):
            raise ValueError("ceiling_cents must be an int")
        if ceiling_cents <= 0:
            raise ValueError("ceiling_cents must be > 0")
        if not isinstance(max_calls, int) or isinstance(max_calls, bool) or max_calls < 1:
            raise ValueError("max_calls must be an int >= 1")
        if not isinstance(max_output_tokens, int) or max_output_tokens < 1:
            raise ValueError("max_output_tokens must be an int >= 1")
        self.ceiling_cents = ceiling_cents
        self.max_calls = max_calls
        self.max_output_tokens = max_output_tokens
        self._clock = clock
        self.snapshot_path = snapshot_path
        self._ledger = BudgetLedger(
            BudgetCaps(limits={"calls": max_calls, "monetary_cents": ceiling_cents}),
            clock=clock,
        )
        self._entries: list[dict[str, Any]] = []
        self._call_index = 0
        self._halt: dict[str, Any] | None = None
        self._reserved_ids: set[str] = set()
        self._accounted: dict[str, tuple[tuple[Any, ...], dict[str, Any]]] = {}
        self._outstanding: dict[str, dict[str, Any]] = {}
        self._snapshot_pending = False

    # ------------------------------------------------------------- properties
    @property
    def halted(self) -> bool:
        return self._halt is not None

    @property
    def halt_record(self) -> Mapping[str, Any] | None:
        return dict(self._halt) if self._halt is not None else None

    @property
    def calls(self) -> tuple[Mapping[str, Any], ...]:
        return tuple(dict(entry) for entry in self._entries)

    @property
    def attempts(self) -> int:
        """Every reservation that reached dispatch, reconciled or not."""
        return len(self._entries)

    def spent_cents(self) -> int:
        return sum(int(entry["cost_cents"]) for entry in self._entries)

    def remaining_cents(self) -> int:
        return self.ceiling_cents - self.spent_cents()

    # -------------------------------------------------------------- reservation
    def reserve(
        self,
        *,
        call_ref: str,
        pin: ModelPin,
        system_bytes: int,
        user_bytes: int,
        max_output_tokens: int | None = None,
    ) -> ReservationHandle:
        """Reserve a conservative upper bound BEFORE the call; denial halts.

        The output bound is the one the request will actually ask the provider
        for. It defaults to the meter configured bound, so existing callers keep
        their behaviour; passing the request's own bound keeps the reservation
        exact when a role uses a different output cap.
        """
        if self.halted:
            raise CostCeilingHaltError(
                "the cost meter is halted; no further call may be reserved",
                context=dict(self._halt or {}),
            )
        output_bound = (
            self.max_output_tokens if max_output_tokens is None else max_output_tokens
        )
        if (
            not isinstance(output_bound, int)
            or isinstance(output_bound, bool)
            or output_bound < 1
        ):
            raise ValueError("max_output_tokens must be an int >= 1")
        input_upper = max(1, max(0, int(system_bytes)) + max(0, int(user_bytes)))
        reserved = ceil_cents(
            input_upper,
            pin.input_cents_per_mtok,
            output_bound,
            pin.output_cents_per_mtok,
        )
        try:
            reservation = self._ledger.reserve(
                call_ref,
                {"calls": 1, "monetary_cents": reserved},
            )
        except BudgetError as exc:
            self._record_halt(
                reason_code="BUDGET_CAP",
                detail=str(exc),
                call_ref=call_ref,
                requested_cents=reserved,
                vendor=pin.vendor,
                model=pin.model,
            )
            raise CostCeilingHaltError(
                f"spend ceiling reached before {call_ref!r}: {exc}",
                context=dict(self._halt or {}),
            ) from exc
        self._call_index += 1
        self._reserved_ids.add(reservation.reservation_id)
        handle = ReservationHandle(
            reservation_id=reservation.reservation_id,
            call_index=self._call_index,
            call_ref=call_ref,
            vendor=pin.vendor,
            model=pin.model,
            reserved_input_tokens=input_upper,
            reserved_output_tokens=output_bound,
            reserved_cents=reserved,
            input_cents_per_mtok=pin.input_cents_per_mtok,
            output_cents_per_mtok=pin.output_cents_per_mtok,
        )
        # Record the accepted reservation durably BEFORE the handle is returned:
        # an interrupted process leaves this outstanding record visible, and a
        # failed write denies dispatch because reserve() raises.
        self._outstanding[handle.reservation_id] = {
            "reservation_id": handle.reservation_id,
            "call_index": handle.call_index,
            "call_ref": handle.call_ref,
            "vendor": handle.vendor,
            "model": handle.model,
            "reserved_input_tokens": handle.reserved_input_tokens,
            "reserved_output_tokens": handle.reserved_output_tokens,
            "reserved_cents": handle.reserved_cents,
        }
        self._write_snapshot()
        return handle

    # -------------------------------------------------------------- reconcile
    def _accounting_key(
        self, handle: ReservationHandle, *identity: Any
    ) -> tuple[Any, ...]:
        """Identity of one accounting outcome, including every recorded field."""
        return (
            *identity,
            handle.call_index,
            handle.call_ref,
            handle.vendor,
            handle.model,
            handle.reserved_cents,
            handle.input_cents_per_mtok,
            handle.output_cents_per_mtok,
            self.ceiling_cents,
        )

    def _repeat_or_refuse(
        self, handle: ReservationHandle, key: tuple[Any, ...]
    ) -> dict[str, Any] | None:
        """Return a prior identical accounting; refuse a conflicting replay."""
        prior = self._accounted.get(handle.reservation_id)
        if prior is not None:
            prior_key, prior_entry = prior
            if prior_key == key:
                self._finish_pending_snapshot()
                return dict(prior_entry)
            raise ValueError(
                f"conflicting usage record for reservation "
                f"{handle.reservation_id!r}; refusing to rewrite or inflate the report"
            )
        if handle.reservation_id not in self._reserved_ids:
            raise ValueError(
                f"unknown reservation {handle.reservation_id!r}; refusing to account it"
            )
        return None

    def _remember(
        self,
        handle: ReservationHandle,
        key: tuple[Any, ...],
        entry: Mapping[str, Any],
    ) -> dict[str, Any]:
        stored = dict(entry)
        self._accounted[handle.reservation_id] = (key, dict(stored))
        self._reserved_ids.discard(handle.reservation_id)
        self._outstanding.pop(handle.reservation_id, None)
        return stored

    def _snapshot_accounted(self) -> None:
        """Write the snapshot after the accounting state is already committed."""
        self._snapshot_pending = True
        self._finish_pending_snapshot()

    def _finish_pending_snapshot(self) -> None:
        if not self._snapshot_pending:
            return
        self._snapshot()
        self._snapshot_pending = False

    def _raise_prior_halt(self, prior_entry: Mapping[str, Any]) -> None:
        """Reproduce a stored ceiling stop on an identical replay."""
        if (
            prior_entry.get("reconciled") is False
            and prior_entry.get("reason_code") == "BUDGET_CAP"
        ):
            halt = dict(self._halt or {})
            detail = str(halt.get("detail") or "reservation drift")
            raise CostCeilingHaltError(
                "the cost meter is halted; identical replay reproduces the "
                f"ceiling stop: {detail}",
                context=halt,
            )

    def reconcile(
        self,
        handle: ReservationHandle,
        *,
        input_tokens: int,
        output_tokens: int,
        served_model: str,
    ) -> dict[str, Any]:
        """Record provider usage and release the unused reservation."""
        input_tokens = _token_count("input_tokens", input_tokens)
        output_tokens = _token_count("output_tokens", output_tokens)
        key = self._accounting_key(
            handle, "RECONCILED", input_tokens, output_tokens, served_model
        )
        prior = self._repeat_or_refuse(handle, key)
        if prior is not None:
            self._raise_prior_halt(prior)
            return prior
        actual = ceil_cents(
            input_tokens,
            handle.input_cents_per_mtok,
            output_tokens,
            handle.output_cents_per_mtok,
        )
        try:
            self._ledger.reconcile(
                Reservation(
                    handle.reservation_id,
                    {"calls": 1, "monetary_cents": handle.reserved_cents},
                ),
                {"calls": 1, "monetary_cents": actual},
            )
        except BudgetError as exc:
            entry = {
                "call_index": handle.call_index,
                "call_ref": handle.call_ref,
                "vendor": handle.vendor,
                "model": handle.model,
                "served_model": served_model,
                "pinned_match": served_model == handle.model,
                "input_tokens": int(input_tokens),
                "output_tokens": int(output_tokens),
                "reserved_cents": handle.reserved_cents,
                "actual_cents": actual,
                "cost_cents": max(actual, handle.reserved_cents),
                "cumulative_cents": self.spent_cents()
                + max(actual, handle.reserved_cents),
                "ceiling_cents": self.ceiling_cents,
                "reconciled": False,
                "reason_code": "BUDGET_CAP",
                "detail": "reservation drift: actual usage exceeded the reservation",
            }
            self._entries.append(entry)
            self._record_halt(
                reason_code="BUDGET_CAP",
                detail=f"reservation drift: {exc}",
                call_ref=handle.call_ref,
                requested_cents=actual,
                vendor=handle.vendor,
                model=handle.model,
            )
            self._remember(handle, key, entry)
            self._snapshot_accounted()
            raise CostCeilingHaltError(
                f"actual usage exceeded the reservation for {handle.call_ref!r}: {exc}",
                context=dict(self._halt or {}),
            ) from exc
        entry = {
            "call_index": handle.call_index,
            "call_ref": handle.call_ref,
            "vendor": handle.vendor,
            "model": handle.model,
            "served_model": served_model,
            "pinned_match": served_model == handle.model,
            "input_tokens": int(input_tokens),
            "output_tokens": int(output_tokens),
            "reserved_cents": handle.reserved_cents,
            "actual_cents": actual,
            "cost_cents": actual,
            "cumulative_cents": self.spent_cents() + actual,
            "ceiling_cents": self.ceiling_cents,
            "reconciled": True,
            "reason_code": None,
        }
        self._entries.append(entry)
        stored = self._remember(handle, key, entry)
        self._snapshot_accounted()
        return stored

    def reconcile_ungraded_response(
        self,
        handle: ReservationHandle,
        *,
        input_tokens: int,
        output_tokens: int,
        served_model: str,
        reason_code: str,
        detail: str,
        stop_reason: str | None = None,
        response_id: str | None = None,
        response_chars: int | None = None,
    ) -> dict[str, Any]:
        """Reconcile a dispatched call whose response is not usable evidence.

        The provider answered and its usage telemetry exists, but the response
        must never be graded (for example it was truncated at the output
        budget). The actual provider usage is recorded and the unused
        reservation is released, exactly like a normal reconcile, so the ledger
        is accounted without an owner attestation. The entry is explicitly
        marked as an ungraded incomplete response: no PASS or FAIL is derived
        from it, and the caller still halts fail-closed on the transport error.

        Accounting stays exact only while the provider-reported usage fits the
        reservation. If usage exceeds the reservation (unexpected for honest
        usage, where the byte-derived input bound is at least the token count and
        the output is capped), the same conservative drift branch as reconcile()
        records the call unreconciled with reason BUDGET_CAP and halts the run:
        usage present implies reconciled only when usage <= reservation.
        """
        input_tokens = _token_count("input_tokens", input_tokens)
        output_tokens = _token_count("output_tokens", output_tokens)
        key = self._accounting_key(
            handle,
            "UNGRADED_INCOMPLETE",
            input_tokens,
            output_tokens,
            served_model,
            reason_code,
            detail,
            stop_reason,
            response_id,
            response_chars,
        )
        prior = self._repeat_or_refuse(handle, key)
        if prior is not None:
            self._raise_prior_halt(prior)
            return prior
        actual = ceil_cents(
            input_tokens,
            handle.input_cents_per_mtok,
            output_tokens,
            handle.output_cents_per_mtok,
        )
        try:
            self._ledger.reconcile(
                Reservation(
                    handle.reservation_id,
                    {"calls": 1, "monetary_cents": handle.reserved_cents},
                ),
                {"calls": 1, "monetary_cents": actual},
            )
        except BudgetError as exc:
            entry = {
                "call_index": handle.call_index,
                "call_ref": handle.call_ref,
                "vendor": handle.vendor,
                "model": handle.model,
                "served_model": served_model,
                "pinned_match": served_model == handle.model,
                "input_tokens": int(input_tokens),
                "output_tokens": int(output_tokens),
                "reserved_cents": handle.reserved_cents,
                "actual_cents": actual,
                "cost_cents": max(actual, handle.reserved_cents),
                "cumulative_cents": self.spent_cents()
                + max(actual, handle.reserved_cents),
                "ceiling_cents": self.ceiling_cents,
                "reconciled": False,
                "reason_code": "BUDGET_CAP",
                "detail": "reservation drift: actual usage exceeded the reservation",
            }
            self._entries.append(entry)
            self._record_halt(
                reason_code="BUDGET_CAP",
                detail=f"reservation drift: {exc}",
                call_ref=handle.call_ref,
                requested_cents=actual,
                vendor=handle.vendor,
                model=handle.model,
            )
            self._remember(handle, key, entry)
            self._snapshot_accounted()
            raise CostCeilingHaltError(
                f"actual usage exceeded the reservation for {handle.call_ref!r}: {exc}",
                context=dict(self._halt or {}),
            ) from exc
        entry = {
            "call_index": handle.call_index,
            "call_ref": handle.call_ref,
            "vendor": handle.vendor,
            "model": handle.model,
            "served_model": served_model,
            "pinned_match": served_model == handle.model,
            "input_tokens": int(input_tokens),
            "output_tokens": int(output_tokens),
            "reserved_cents": handle.reserved_cents,
            "actual_cents": actual,
            "cost_cents": actual,
            "cumulative_cents": self.spent_cents() + actual,
            "ceiling_cents": self.ceiling_cents,
            "reconciled": True,
            "reason_code": reason_code,
            "response_state": "UNGRADED_INCOMPLETE",
            "stop_reason": stop_reason,
            "response_id": response_id,
            "response_chars": response_chars,
            "detail": detail,
        }
        self._entries.append(entry)
        stored = self._remember(handle, key, entry)
        self._snapshot_accounted()
        return stored

    def _write_snapshot(self) -> None:
        """Atomically persist the current ledger snapshot."""
        if not self.snapshot_path:
            return
        parent = os.path.dirname(os.path.abspath(self.snapshot_path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        temp = f"{self.snapshot_path}.tmp-{os.getpid()}"
        with open(temp, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(canonical_json(self.to_dict()))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, self.snapshot_path)

    def _snapshot(self) -> None:
        """Write the ledger after every accounted call (atomic replace).

        A terminated process can then still leave a ledger of what has already
        been charged, instead of losing the whole run's accounting.
        """
        self._write_snapshot()

    def release_unreconciled(
        self, handle: ReservationHandle, *, reason_code: str, detail: str
    ) -> dict[str, Any]:
        """Charge a call that was dispatched but produced no usage report.

        A call that reached the transport and then failed (model-pin mismatch,
        transport error, malformed response) can still have cost money, so the
        full reservation is charged conservatively and recorded. The ceiling is
        never restored by a failure, and the ledger never omits the attempt.
        """
        key = self._accounting_key(handle, "UNRECONCILED", reason_code, detail)
        prior = self._repeat_or_refuse(handle, key)
        if prior is not None:
            return prior
        try:
            self._ledger.reconcile(
                Reservation(
                    handle.reservation_id,
                    {"calls": 1, "monetary_cents": handle.reserved_cents},
                ),
                {"calls": 1, "monetary_cents": handle.reserved_cents},
            )
        except BudgetError as exc:  # pragma: no cover - defensive
            raise CostCeilingHaltError(
                f"could not charge the unreconciled reservation for "
                f"{handle.call_ref!r}: {exc}",
                context=dict(self._halt or {}),
            ) from exc
        entry = {
            "call_index": handle.call_index,
            "call_ref": handle.call_ref,
            "vendor": handle.vendor,
            "model": handle.model,
            "served_model": None,
            "pinned_match": None,
            "input_tokens": None,
            "output_tokens": None,
            "reserved_cents": handle.reserved_cents,
            "actual_cents": None,
            "cost_cents": handle.reserved_cents,
            "cumulative_cents": self.spent_cents() + handle.reserved_cents,
            "ceiling_cents": self.ceiling_cents,
            "reconciled": False,
            "reason_code": reason_code,
            "detail": detail,
        }
        self._entries.append(entry)
        stored = self._remember(handle, key, entry)
        self._snapshot_accounted()
        return stored

    def _record_halt(
        self,
        *,
        reason_code: str,
        detail: str,
        call_ref: str,
        requested_cents: int,
        vendor: str,
        model: str,
    ) -> None:
        if self._halt is not None:
            return
        self._halt = {
            "halted": True,
            "reason_code": reason_code,
            "detail": detail,
            "call_ref": call_ref,
            "requested_cents": requested_cents,
            "spent_cents": self.spent_cents(),
            "ceiling_cents": self.ceiling_cents,
            "calls_dispatched": len(self._entries),
            "vendor": vendor,
            "model": model,
        }

    # ---------------------------------------------------------------- artifact
    def to_dict(self) -> dict[str, Any]:
        return {
            "ledger_kind": "ber-live-cost-ledger",
            "schema_version": LIVE_SCHEMA_VERSION,
            "ceiling_cents": self.ceiling_cents,
            "max_calls": self.max_calls,
            "calls": [dict(entry) for entry in self._entries],
            "outstanding_reservations": [
                dict(entry)
                for entry in sorted(
                    self._outstanding.values(),
                    key=lambda entry: (entry["call_index"], entry["reservation_id"]),
                )
            ],
            "call_count": len(self._entries),
            "attempt_count": len(self._entries),
            "reconciled_count": sum(1 for e in self._entries if e["reconciled"]),
            "unreconciled_count": sum(1 for e in self._entries if not e["reconciled"]),
            "spent_cents": self.spent_cents(),
            "remaining_cents": self.remaining_cents(),
            "halt": dict(self._halt) if self._halt is not None else None,
        }

    def write(self, path: str) -> str:
        """Atomically write the cost ledger artifact and return the path."""
        parent = os.path.dirname(os.path.abspath(path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        temp = f"{path}.tmp-{os.getpid()}"
        with open(temp, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(canonical_json(self.to_dict()))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
        return path
