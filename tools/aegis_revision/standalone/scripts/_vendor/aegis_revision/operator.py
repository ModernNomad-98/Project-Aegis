"""Privileged completion and revocation operations (host operator authority).

The agent-callable dispatch hook never imports this module. Only the host
supervisor or operator may record an outcome or request revocation. Counts are
retained; pending work blocks the next revision until its outcome is
reconciled. Same-OS-user separation requires host ACL/credential controls.
"""

from __future__ import annotations

import json
import sqlite3
import time
from typing import Any

from .core import decision
from .store import StateStore


class OperatorSession:
    def __init__(self, store: StateStore, *, now: Any = None):
        self.store = store
        self.now = now or (lambda: int(time.time()))

    def _audit(
        self,
        conn: sqlite3.Connection,
        now: int,
        key: str,
        revision: int,
        dispatch_id: str,
        action: str,
        detail: dict[str, Any],
    ) -> None:
        conn.execute(
            "INSERT INTO audit(at, key, revision, dispatch_id, action, detail) VALUES(?,?,?,?,?,?)",
            (now, key, revision, dispatch_id, action, json.dumps(detail, sort_keys=True)),
        )

    def record_outcome(
        self, key: str, dispatch_id: str, fingerprint: str, outcome: str, receipt: str
    ) -> dict[str, Any]:
        if outcome not in {"completed", "abandoned", "failed", "revoked"}:
            return decision(allow=False, code="BAD_OUTCOME", reason="unknown outcome")
        if not isinstance(receipt, str) or not receipt.strip() or len(receipt) > 20_000:
            return decision(allow=False, code="BAD_RECEIPT", reason="an outcome receipt is required")
        now = int(self.now())
        try:
            with self.store.transaction() as conn:
                permit = conn.execute(
                    "SELECT * FROM permits WHERE key=? AND dispatch_id=?", (key, dispatch_id)
                ).fetchone()
                if permit is None:
                    return decision(allow=False, code="NO_RESERVATION", reason="no such permit")
                if permit["hash"] != fingerprint:
                    return decision(
                        allow=False,
                        code="DISPATCH_BINDING_MISMATCH",
                        reason="the outcome does not match the reserved call",
                    )
                if permit["state"] == "started":
                    new_state = {
                        "completed": "completed",
                        "abandoned": "abandoned",
                        "failed": "completed",
                        "revoked": "revoked",
                    }[outcome]
                    conn.execute(
                        "UPDATE permits SET state=?, finished_at=?, outcome=?, receipt=? "
                        "WHERE key=? AND revision=?",
                        (new_state, now, outcome, receipt, key, permit["revision"]),
                    )
                    conn.execute(
                        "UPDATE items SET active_revision=NULL, updated_at=? WHERE key=? AND active_revision=?",
                        (now, key, permit["revision"]),
                    )
                    self._audit(
                        conn,
                        now,
                        key,
                        permit["revision"],
                        dispatch_id,
                        "outcome",
                        {"outcome": outcome},
                    )
                    return decision(
                        allow=True,
                        code="OUTCOME_RECORDED",
                        reason="outcome reconciled; the count is retained",
                        key=key,
                        revision=permit["revision"],
                    )
                if permit["state"] == "reserved":
                    if outcome not in {"abandoned", "revoked"}:
                        return decision(
                            allow=False,
                            code="NOT_STARTED",
                            reason="a reserved permit cannot claim a start outcome",
                        )
                    new_state = outcome
                    conn.execute(
                        "UPDATE permits SET state=?, finished_at=?, outcome=?, receipt=? "
                        "WHERE key=? AND revision=?",
                        (new_state, now, outcome, receipt, key, permit["revision"]),
                    )
                    conn.execute(
                        "UPDATE items SET active_revision=NULL, updated_at=? WHERE key=? AND active_revision=?",
                        (now, key, permit["revision"]),
                    )
                    self._audit(
                        conn,
                        now,
                        key,
                        permit["revision"],
                        dispatch_id,
                        "withdrawn",
                        {"outcome": outcome},
                    )
                    return decision(
                        allow=True,
                        code="OUTCOME_RECORDED",
                        reason="unstarted reservation withdrawn; the count is retained",
                        key=key,
                        revision=permit["revision"],
                    )
                return decision(
                    allow=False,
                    code="DISPATCH_CLOSED",
                    reason="the permit is already closed",
                )
        except (sqlite3.Error, StoreError) as exc:
            return decision(
                allow=False,
                code="DISPATCH_STATE_UNAVAILABLE",
                reason="dispatch state is unavailable",
                detail=type(exc).__name__,
            )

    def revoke(self, key: str, dispatch_id: str, reason: str) -> dict[str, Any]:
        """Request revocation/drain. Counts are never rolled back."""
        if not isinstance(reason, str) or not reason.strip() or len(reason) > 2000:
            return decision(allow=False, code="BAD_REASON", reason="a reason is required")
        now = int(self.now())
        try:
            with self.store.transaction() as conn:
                permit = conn.execute(
                    "SELECT * FROM permits WHERE key=? AND dispatch_id=?", (key, dispatch_id)
                ).fetchone()
                if permit is None:
                    return decision(allow=False, code="NO_RESERVATION", reason="no such permit")
                if permit["state"] == "reserved":
                    conn.execute(
                        "UPDATE permits SET state='revoked', finished_at=?, outcome='revoked' "
                        "WHERE key=? AND revision=?",
                        (now, key, permit["revision"]),
                    )
                    conn.execute(
                        "UPDATE items SET active_revision=NULL, updated_at=? WHERE key=? AND active_revision=?",
                        (now, key, permit["revision"]),
                    )
                    self._audit(
                        conn, now, key, permit["revision"], dispatch_id, "revoked", {"reason": "recorded"}
                    )
                    return decision(
                        allow=True,
                        code="REVOKED",
                        reason="the unstarted reservation was revoked; the count is retained",
                        key=key,
                        revision=permit["revision"],
                    )
                if permit["state"] == "started":
                    # Drain: the work may already be running. Keep the item
                    # blocked until its exact outcome is reconciled.
                    self._audit(
                        conn, now, key, permit["revision"], dispatch_id, "revoke-requested", {"reason": "recorded"}
                    )
                    return decision(
                        allow=True,
                        code="DRAIN_REQUIRED",
                        reason="revocation requested; reconcile the started work's outcome before any new revision",
                        key=key,
                        revision=permit["revision"],
                    )
                return decision(allow=False, code="DISPATCH_CLOSED", reason="the permit is closed")
        except (sqlite3.Error, StoreError) as exc:
            return decision(
                allow=False, code="DISPATCH_STATE_UNAVAILABLE", reason="dispatch state is unavailable", detail=type(exc).__name__
            )
