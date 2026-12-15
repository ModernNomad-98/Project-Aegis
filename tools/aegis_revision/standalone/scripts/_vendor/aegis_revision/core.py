"""The automatic revision-enforcement state machine.

RevisionGuard is the trusted supervisor's synchronous check. Activation of a
substantive revision reserves its count atomically; delivery (including a
cold resume) is checked again immediately before a start. Every failed or
unavailable check denies and starts nothing. Counts are never rolled back.
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import time
from dataclasses import dataclass
from typing import Any

from . import SCHEMA_DECISION, SCHEMA_EVENT, __version__
from .help import HelpError, HelpRequest, make_request, validate_help, HelpTransport
from .policy import KindLimit, Policy, PolicyError, normalize_key
from .ruling import (
    GithubRulingVerifier,
    RulingError,
    RulingExpectation,
    RulingVerifier,
    VerifiedRuling,
)
from .store import StateStore, StoreError


KEY_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,127}$")
DISPATCH_RE = re.compile(r"^[A-Za-z0-9._:-]{8,128}$")
IDENT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:@/+-]{0,199}$")
HOST_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$")
SIMPLE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
PROJECT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,199}$")

ORIGINS = {
    "direct",
    "issue-only",
    "nested",
    "reassigned",
    "aliased",
    "queued",
    "resumed",
    "delivery",
    "handoff",
}
ACTIVATION_ACTIONS = {"revise", "resume", "reassign", "handoff"}
MAX_ARGUMENT_BYTES = 8 * 1024 * 1024
MAX_SOURCE_LEN = 2048
MAX_PROOF_LEN = 4000


class EventError(ValueError):
    def __init__(self, code: str = "BAD_EVENT"):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class Event:
    raw: dict[str, Any]
    phase: str
    origin: str
    action: str
    dispatch_id: str
    project_id: str
    key: str
    kind: str | None
    aliases: tuple[str, ...]
    agent_id: str
    session: str
    fingerprint: str
    host: str
    host_version: str
    adapter_version: str
    adapter_digest: str
    route: str
    launch_config_digest: str
    model: str | None
    source: str | None
    limits_proof: str | None
    ruling: Any
    help: Any
    expires_at: int | None
    previous_dispatch_id: str | None


@dataclass(frozen=True)
class HelpPlan:
    key: str
    kind: str
    revision: int
    request: HelpRequest
    anchor: str


def _no_nul(text: str) -> bool:
    return "\x00" not in text


def _req_text(value: Any, name: str, max_len: int = 256) -> str:
    if (
        not isinstance(value, str)
        or not value
        or value.strip() != value
        or len(value) > max_len
        or not _no_nul(value)
        or "\n" in value
        or "\r" in value
    ):
        raise EventError("BAD_" + name.upper())
    return value


def _opt_text(value: Any, name: str, max_len: int = 256) -> str | None:
    if value is None:
        return None
    return _req_text(value, name, max_len)


def call_fingerprint(agent_id: Any, name: Any, arguments: Any) -> str:
    """sha256 of the canonical JSON array [agent.id, name, arguments].

    Host adapters use JSON.stringify([agent.id, name, arguments]) with compact
    separators. arguments must be present (null is a value).
    """
    if not isinstance(agent_id, str) or not agent_id or len(agent_id) > 256 or not _no_nul(agent_id):
        raise EventError("BAD_AGENT")
    if not isinstance(name, str) or not name or len(name) > 256 or not _no_nul(name):
        raise EventError("BAD_CALL_NAME")
    try:
        encoded = json.dumps(
            [agent_id, name, arguments],
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        )
    except (TypeError, ValueError, OverflowError) as exc:
        raise EventError("BAD_ARGUMENTS") from exc
    if len(encoded.encode("utf-8")) > MAX_ARGUMENT_BYTES:
        raise EventError("ARGUMENTS_TOO_LARGE")
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def parse_event(raw: Any) -> Event:
    if not isinstance(raw, dict):
        raise EventError("BAD_EVENT")
    allowed_top = {
        "schema",
        "phase",
        "origin",
        "action",
        "dispatch_id",
        "deliverable",
        "agent",
        "session",
        "call",
        "harness",
        "source",
        "limits_proof",
        "ruling",
        "help",
        "previous_dispatch_id",
        "expires_at",
        "project_id",
    }
    if set(raw) - allowed_top:
        raise EventError("UNKNOWN_EVENT_FIELD")
    if raw.get("schema") != SCHEMA_EVENT:
        raise EventError("BAD_EVENT_SCHEMA")
    project_id = raw.get("project_id")
    if not isinstance(project_id, str) or not PROJECT_RE.match(project_id):
        raise EventError("BAD_PROJECT_ID")
    phase = raw.get("phase")
    if phase not in {"activation", "delivery"}:
        raise EventError("BAD_PHASE")
    origin = raw.get("origin")
    if origin not in ORIGINS:
        raise EventError("BAD_ORIGIN")
    action = raw.get("action")
    if phase == "delivery":
        if action != "deliver":
            raise EventError("BAD_ACTION")
    elif action not in ACTIVATION_ACTIONS:
        raise EventError("BAD_ACTION")
    dispatch_id = _req_text(raw.get("dispatch_id"), "dispatch_id", 128)
    if not DISPATCH_RE.match(dispatch_id):
        raise EventError("BAD_DISPATCH_ID")

    deliverable = raw.get("deliverable")
    if not isinstance(deliverable, dict):
        raise EventError("BAD_DELIVERABLE")
    if set(deliverable) - {"key", "kind", "aliases"}:
        raise EventError("BAD_DELIVERABLE")
    key_raw = deliverable.get("key")
    if not isinstance(key_raw, str):
        raise EventError("BAD_DELIVERABLE")
    try:
        key = normalize_key(key_raw)
    except PolicyError as exc:
        raise EventError("BAD_DELIVERABLE") from exc
    kind = deliverable.get("kind")
    if kind is not None:
        if not isinstance(kind, str) or not SIMPLE_RE.match(kind):
            raise EventError("BAD_KIND")
        if kind not in {"work", "plan", "ws7-spec", "ws7-strict"}:
            raise EventError("BAD_KIND")
    aliases_raw = deliverable.get("aliases", [])
    if not isinstance(aliases_raw, list) or len(aliases_raw) > 16:
        raise EventError("BAD_ALIASES")
    aliases: list[str] = []
    for alias in aliases_raw:
        try:
            norm = normalize_key(alias)
        except PolicyError as exc:
            raise EventError("BAD_ALIASES") from exc
        if norm not in aliases:
            aliases.append(norm)

    agent = raw.get("agent")
    if not isinstance(agent, dict) or set(agent) != {"id"}:
        raise EventError("BAD_AGENT")
    agent_id = _req_text(agent.get("id"), "agent_id", 256)
    session = _req_text(raw.get("session"), "session", 256)

    call = raw.get("call")
    if not isinstance(call, dict) or set(call) != {"name", "arguments"}:
        raise EventError("BAD_CALL")
    fingerprint = call_fingerprint(agent_id, call.get("name"), call.get("arguments"))

    harness = raw.get("harness")
    if not isinstance(harness, dict):
        raise EventError("BAD_HARNESS")
    if set(harness) - {
        "host",
        "host_version",
        "adapter_version",
        "adapter_digest",
        "route",
        "launch_config_digest",
        "model",
    }:
        raise EventError("BAD_HARNESS")
    host = _req_text(harness.get("host"), "host", 128)
    if not HOST_RE.match(host):
        raise EventError("BAD_HOST")
    host_version = _req_text(harness.get("host_version"), "host_version", 200)
    adapter_version = _req_text(harness.get("adapter_version"), "adapter_version", 200)
    route = _req_text(harness.get("route"), "route", 128)
    if not SIMPLE_RE.match(route) or route == "*":
        raise EventError("BAD_ROUTE")
    adapter_digest = _req_text(harness.get("adapter_digest"), "adapter_digest", 64)
    if not re.fullmatch(r"[0-9a-f]{64}", adapter_digest):
        raise EventError("BAD_ADAPTER_DIGEST")
    launch_config_digest = _req_text(harness.get("launch_config_digest"), "launch_config_digest", 64)
    if not re.fullmatch(r"[0-9a-f]{64}", launch_config_digest):
        raise EventError("BAD_LAUNCH_CONFIG_DIGEST")
    model = _opt_text(harness.get("model"), "model", 128)

    source_raw = raw.get("source")
    source = None
    if source_raw is not None:
        source = _req_text(source_raw, "source", MAX_SOURCE_LEN)
    limits_raw = raw.get("limits_proof")
    limits_proof = None
    if limits_raw is not None:
        limits_proof = _req_text(limits_raw, "limits_proof", MAX_PROOF_LEN)

    previous = raw.get("previous_dispatch_id")
    previous_dispatch_id = None
    if previous is not None:
        previous_dispatch_id = _req_text(previous, "previous_dispatch_id", 128)
        if not DISPATCH_RE.match(previous_dispatch_id):
            raise EventError("BAD_PREVIOUS_DISPATCH_ID")

    expires_at = raw.get("expires_at")
    if expires_at is not None:
        if type(expires_at) is not int or expires_at <= 0:
            raise EventError("BAD_EXPIRES_AT")

    if phase == "activation" and action == "revise":
        if kind is None:
            raise EventError("KIND_REQUIRED")
        if source is None or limits_proof is None:
            raise EventError("AUTHORITY_REQUIRED")
    if action == "reassign" and previous_dispatch_id is None:
        raise EventError("PREVIOUS_DISPATCH_REQUIRED")

    return Event(
        raw=raw,
        phase=phase,
        origin=origin,
        action=action,
        dispatch_id=dispatch_id,
        project_id=project_id,
        key=key,
        kind=kind,
        aliases=tuple(aliases),
        agent_id=agent_id,
        session=session,
        fingerprint=fingerprint,
        host=host,
        host_version=host_version,
        adapter_version=adapter_version,
        adapter_digest=adapter_digest,
        route=route,
        launch_config_digest=launch_config_digest,
        model=model,
        source=source,
        limits_proof=limits_proof,
        ruling=raw.get("ruling"),
        help=raw.get("help"),
        expires_at=expires_at,
        previous_dispatch_id=previous_dispatch_id,
    )


def decision(
    *,
    allow: bool,
    code: str,
    reason: str,
    phase: str = "",
    key: str | None = None,
    kind: str | None = None,
    revision: int | None = None,
    dispatch_id: str | None = None,
    detail: str | None = None,
    help_requested: bool = False,
    help_id: str | None = None,
) -> dict[str, Any]:
    out: dict[str, Any] = {
        "schema": SCHEMA_DECISION,
        "decision": "allow" if allow else "deny",
        "code": code,
        "reason": reason,
    }
    if phase:
        out["phase"] = phase
    if key is not None:
        out["key"] = key
    if kind is not None:
        out["kind"] = kind
    if revision is not None:
        out["revision"] = revision
    if dispatch_id is not None:
        out["dispatch_id"] = dispatch_id
    if detail is not None:
        out["detail"] = detail
    out["help_requested"] = bool(help_requested)
    if help_id is not None:
        out["help_id"] = help_id
    return out


class RevisionGuard:
    """Trusted synchronous dispatch guard over an existing state store."""

    def __init__(
        self,
        store: StateStore,
        policy: Policy,
        *,
        ruling_verifier: RulingVerifier | None = None,
        now: Any = None,
        help_transport: HelpTransport | None = None,
    ):
        self.store = store
        self.policy = policy
        self.now = now or (lambda: int(time.time()))
        self.help_transport = help_transport
        if ruling_verifier is None and policy.rulings.get("mode") == "github":
            ruling_verifier = GithubRulingVerifier(
                repository=policy.rulings["repository"],
                inbox_issue=policy.rulings["inbox_issue"],
                owner_login=policy.rulings["owner_login"],
            )
        self.ruling_verifier = ruling_verifier

    def close(self) -> None:
        self.store.close()

    # ------------------------------------------------------------------
    # Host proof gate
    # ------------------------------------------------------------------
    def _host_allowed(self, conn: sqlite3.Connection, ev: Event, now: int) -> bool:
        # Exact binding: host runtime version, adapter version and digest,
        # route and launch configuration must all have registered live proof.
        row = conn.execute(
            "SELECT 1 FROM hosts WHERE host=? AND host_version=? AND adapter_version=? "
            "AND adapter_digest=? AND route=? AND launch_config_digest=? "
            "AND (expires_at IS NULL OR expires_at > ?)",
            (
                ev.host,
                ev.host_version,
                ev.adapter_version,
                ev.adapter_digest,
                ev.route,
                ev.launch_config_digest,
                now,
            ),
        ).fetchone()
        return row is not None

    @staticmethod
    def _same_binding(permit: sqlite3.Row, ev: Event) -> bool:
        return (
            permit["hash"] == ev.fingerprint
            and permit["agent_id"] == ev.agent_id
            and permit["session"] == ev.session
            and permit["host"] == ev.host
            and permit["host_version"] == ev.host_version
            and permit["adapter_version"] == ev.adapter_version
            and permit["adapter_digest"] == ev.adapter_digest
            and permit["route"] == ev.route
            and permit["launch_config_digest"] == ev.launch_config_digest
        )

    # ------------------------------------------------------------------
    # Read-only preflight for a ruling (network verification happens here,
    # outside the write lock; the write transaction re-validates freshness)
    # ------------------------------------------------------------------
    @staticmethod
    def _seed_expired(conn: sqlite3.Connection, key: str, now: int) -> bool:
        row = conn.execute(
            "SELECT expires_at FROM imports WHERE key=? ORDER BY revision DESC LIMIT 1",
            (key,),
        ).fetchone()
        return row is not None and row["expires_at"] <= now

    def _resolve_name(self, conn: sqlite3.Connection, key: str) -> str:
        seen = set()
        current = key
        while True:
            if current in seen:
                return current
            seen.add(current)
            alias = conn.execute(
                "SELECT canonical FROM aliases WHERE alias=?", (current,)
            ).fetchone()
            if alias is None:
                return current
            current = alias["canonical"]

    def _candidate_canonicals(self, conn: sqlite3.Connection, ev: Event) -> set[str]:
        names = [ev.key, *ev.aliases]
        found: set[str] = set()
        for name in names:
            alias = conn.execute(
                "SELECT canonical FROM aliases WHERE alias=?", (name,)
            ).fetchone()
            if alias is not None:
                found.add(alias["canonical"])
                continue
            if conn.execute("SELECT 1 FROM items WHERE key=?", (name,)).fetchone():
                found.add(name)
        return found

    def _preflight_ruling(self, ev: Event) -> RulingExpectation | None:
        """Best-effort read outside a write lock; None means none needed now."""
        conn = self.store.conn
        try:
            candidates = self._candidate_canonicals(conn, ev)
        except sqlite3.Error:
            return None
        if len(candidates) != 1:
            return None
        canonical = next(iter(candidates))
        item = conn.execute("SELECT * FROM items WHERE key=?", (canonical,)).fetchone()
        if item is None:
            return None
        if ev.action != "revise" or ev.kind is None or ev.kind != item["kind"]:
            return None
        lim = self.policy.kind(item["kind"])
        if item["frozen"] or lim.frozen or canonical in self.policy.frozen:
            return None
        if item["active_revision"] is not None:
            # An in-flight or duplicate activation cannot make a fresh
            # reservation, so no ruling is fetched for it here; the write
            # transaction returns the idempotent receipt or REVISION_IN_FLIGHT.
            return None
        high = item["revision"]
        target = high + 1
        if target > lim.max_revision:
            return None
        return self._ruling_requirement(lim, item["kind"], high, target, canonical)

    def _preflight_help(self, ev: Event) -> HelpPlan | None:
        """Send the one help request before a revision-5 reservation commits.

        The transport is idempotent per (key, revision); a missing transport or
        a failed send raises HelpError and the activation is denied without
        consuming a count. This is outside the write lock, so the request is
        sent at most once and retried with the same request id.
        """
        if ev.action != "revise" or ev.kind is None:
            return None
        conn = self.store.conn
        try:
            candidates = self._candidate_canonicals(conn, ev)
        except sqlite3.Error:
            return None
        if len(candidates) > 1:
            return None
        if candidates:
            canonical = next(iter(candidates))
            item = conn.execute("SELECT * FROM items WHERE key=?", (canonical,)).fetchone()
            if (
                item is None
                or item["kind"] != ev.kind
                or item["active_revision"] is not None
                or item["frozen"]
            ):
                return None
            high = item["revision"]
        else:
            canonical = ev.key
            high = 0
        lim = self.policy.kind(ev.kind)
        target = high + 1
        if lim.help_at is None or target != lim.help_at or target > lim.max_revision:
            return None
        if canonical in self.policy.frozen or lim.frozen:
            return None
        # An idempotent replay of an existing reservation must not send a second
        # help request. The write transaction returns the existing receipt.
        if conn.execute(
            "SELECT 1 FROM permits WHERE key=? AND dispatch_id=?",
            (canonical, ev.dispatch_id),
        ).fetchone():
            return None
        clean = validate_help(ev.help)
        if self.help_transport is None:
            raise HelpError("HELP_DELIVERY_UNAVAILABLE")
        request = make_request(canonical, ev.kind, target, clean, created_at=int(self.now()))
        try:
            anchor = self.help_transport.send(request)
        except HelpError:
            raise
        except OSError as exc:
            raise HelpError("HELP_DELIVERY_UNAVAILABLE") from exc
        if not isinstance(anchor, str) or not anchor or "\n" in anchor or "\r" in anchor or "\x00" in anchor or len(anchor) > 512:
            raise HelpError("HELP_DELIVERY_UNAVAILABLE")
        return HelpPlan(canonical, ev.kind, target, request, anchor)

    def _ruling_requirement(
        self, lim: KindLimit, kind: str, high: int, target: int, key: str
    ) -> RulingExpectation | None:
        if kind == "ws7-spec":
            return None
        if lim.reopen_at is not None and high == lim.reopen_at:
            through = lim.reopen_through if lim.reopen_through is not None else target
            return RulingExpectation(key, "reopen", lim.reopen_at, target, through)
        if lim.continue_at is not None and high >= lim.continue_at:
            return RulingExpectation(key, "continue", lim.continue_at, target, lim.max_revision)
        return None

    @staticmethod
    def _ruling_deny_code(expectation: RulingExpectation | None) -> str:
        if expectation is not None and expectation.action == "reopen":
            return "PLAN_STOP"
        return "ASK_CODEX"

    # ------------------------------------------------------------------
    # Public phases
    # ------------------------------------------------------------------
    def activate(self, raw_event: Any) -> dict[str, Any]:
        try:
            ev = parse_event(raw_event)
        except EventError as exc:
            return decision(
                allow=False,
                code=exc.code,
                reason="event failed validation; nothing is counted or started",
            )
        if ev.phase != "activation":
            return decision(
                allow=False,
                code="WRONG_PHASE",
                reason="activate accepts only activation events",
            )
        now = int(self.now())
        if ev.project_id != self.store.project_id:
            return decision(
                allow=False,
                code="PROJECT_MISMATCH",
                reason="the event project does not match this canonical project state store; nothing starts",
                phase="activation",
                key=ev.key,
                dispatch_id=ev.dispatch_id,
            )
        # The host proof gate runs before any preflight side effect (ruling
        # fetch or one-shot help delivery). An unproven route does nothing.
        try:
            if not self._host_allowed(self.store.conn, ev, now):
                return decision(
                    allow=False,
                    code="UNPROVEN_HOST_ROUTE",
                    reason="this host, runtime version, adapter, launch configuration and route have no registered live proof",
                    phase="activation",
                    key=ev.key,
                    dispatch_id=ev.dispatch_id,
                )
        except sqlite3.Error:
            return decision(
                allow=False,
                code="DISPATCH_STATE_UNAVAILABLE",
                reason="dispatch state is unavailable; no start is permitted",
            )
        verified: VerifiedRuling | None = None
        requirement: RulingExpectation | None = None
        help_plan: HelpPlan | None = None
        if ev.action == "revise":
            # Validate source and limits before any ruling fetch or help send.
            if ev.source is None or not self.policy.authority_source_ok(ev.source):
                return decision(
                    allow=False,
                    code="SOURCE_NOT_VERIFIED",
                    reason="the authority source does not match the configured authority pattern",
                    phase="activation",
                    key=ev.key,
                    kind=ev.kind,
                    dispatch_id=ev.dispatch_id,
                )
            if ev.limits_proof is None or not ev.limits_proof.strip():
                return decision(
                    allow=False,
                    code="LIMITS_PROOF_REQUIRED",
                    reason="earlier limits must be checked and recorded before a revision",
                    phase="activation",
                    key=ev.key,
                    kind=ev.kind,
                    dispatch_id=ev.dispatch_id,
                )
            if ev.expires_at is not None and ev.expires_at <= now:
                return decision(
                    allow=False,
                    code="BAD_EXPIRES_AT",
                    reason="the reservation expiry is not in the future; nothing reserved",
                    phase="activation",
                    key=ev.key,
                    kind=ev.kind,
                    dispatch_id=ev.dispatch_id,
                )
            # Expired imported evidence must deny before any ruling fetch or
            # one-shot help send, just as it does inside the write transaction.
            try:
                candidates = self._candidate_canonicals(self.store.conn, ev)
                if len(candidates) == 1 and self._seed_expired(
                    self.store.conn, next(iter(candidates)), now
                ):
                    return decision(
                        allow=False,
                        code="SEED_EXPIRED",
                        reason="the imported work-order evidence has expired; reconcile before any revision",
                        phase="activation",
                        key=next(iter(candidates)),
                        kind=ev.kind,
                        dispatch_id=ev.dispatch_id,
                    )
            except sqlite3.Error:
                return decision(
                    allow=False,
                    code="DISPATCH_STATE_UNAVAILABLE",
                    reason="dispatch state is unavailable; no start is permitted",
                )
            requirement = self._preflight_ruling(ev)
            if requirement is not None:
                if self.ruling_verifier is None:
                    return decision(
                        allow=False,
                        code=self._ruling_deny_code(requirement),
                        reason="a verified scoped ruling is required before this revision",
                        phase="activation",
                        key=ev.key,
                        kind=ev.kind,
                        dispatch_id=ev.dispatch_id,
                        detail="RULING_UNVERIFIED",
                    )
                try:
                    verified = self.ruling_verifier.verify(ev.ruling, requirement)
                except RulingError as exc:
                    return decision(
                        allow=False,
                        code=self._ruling_deny_code(requirement),
                        reason="the ruling is missing or failed verification",
                        phase="activation",
                        key=ev.key,
                        kind=ev.kind,
                        dispatch_id=ev.dispatch_id,
                        detail=exc.code,
                    )
            try:
                help_plan = self._preflight_help(ev)
            except HelpError as exc:
                if exc.code in {"HELP_REQUIRED", "HELP_MALFORMED"}:
                    code = exc.code
                    reason = "revision five requires blocker, cause, batch correction and test"
                else:
                    code = "HELP_DELIVERY_UNAVAILABLE"
                    reason = "the one-shot Codex help request could not be delivered; no start"
                return decision(
                    allow=False,
                    code=code,
                    reason=reason,
                    phase="activation",
                    key=ev.key,
                    kind=ev.kind,
                    dispatch_id=ev.dispatch_id,
                    detail=exc.code,
                )
        try:
            with self.store.transaction() as conn:
                if not self._host_allowed(conn, ev, now):
                    return decision(
                        allow=False,
                        code="UNPROVEN_HOST_ROUTE",
                        reason="this host, adapter version and route have no registered live proof",
                        phase="activation",
                        key=ev.key,
                        dispatch_id=ev.dispatch_id,
                    )
                if ev.action == "revise":
                    return self._revise_txn(conn, ev, now, verified, requirement, help_plan)
                if ev.action == "resume":
                    return self._resume_txn(conn, ev, now)
                # reassign / handoff
                return self._reassign_txn(conn, ev, now)
        except RulingError as exc:
            return decision(
                allow=False,
                code="ASK_CODEX",
                reason="the ruling is missing or failed verification",
                phase="activation",
                key=ev.key,
                dispatch_id=ev.dispatch_id,
                detail=exc.code,
            )
        except StoreError as exc:
            return decision(
                allow=False,
                code=str(exc),
                reason="dispatch state is unavailable; no start is permitted",
            )
        except sqlite3.Error as exc:
            return decision(
                allow=False,
                code="DISPATCH_STATE_UNAVAILABLE",
                reason="dispatch state is unavailable; no start is permitted",
                detail=type(exc).__name__,
            )

    def deliver(self, raw_event: Any) -> dict[str, Any]:
        try:
            ev = parse_event(raw_event)
        except EventError as exc:
            return decision(
                allow=False,
                code=exc.code,
                reason="delivery event failed validation; no start is permitted",
            )
        if ev.phase != "delivery" or ev.action != "deliver":
            return decision(
                allow=False,
                code="WRONG_PHASE",
                reason="deliver accepts only delivery events",
            )
        now = int(self.now())
        if ev.project_id != self.store.project_id:
            return decision(
                allow=False,
                code="PROJECT_MISMATCH",
                reason="the event project does not match this canonical project state store; no start",
                phase="delivery",
                key=ev.key,
                dispatch_id=ev.dispatch_id,
            )
        try:
            with self.store.transaction() as conn:
                if not self._host_allowed(conn, ev, now):
                    return decision(
                        allow=False,
                        code="UNPROVEN_HOST_ROUTE",
                        reason="this host, adapter version and route have no registered live proof; no start",
                        phase="delivery",
                        key=ev.key,
                        dispatch_id=ev.dispatch_id,
                    )
                candidates = self._candidate_canonicals(conn, ev)
                if len(candidates) != 1:
                    return decision(
                        allow=False,
                        code="UNKNOWN_DELIVERABLE" if not candidates else "AMBIGUOUS_DELIVERABLE",
                        reason="delivery does not resolve to exactly one reserved deliverable; no start",
                        phase="delivery",
                        key=ev.key,
                        dispatch_id=ev.dispatch_id,
                    )
                canonical = next(iter(candidates))
                item = conn.execute(
                    "SELECT * FROM items WHERE key=?", (canonical,)
                ).fetchone()
                permit = conn.execute(
                    "SELECT * FROM permits WHERE key=? AND dispatch_id=?",
                    (canonical, ev.dispatch_id),
                ).fetchone()
                if item is None or permit is None:
                    return decision(
                        allow=False,
                        code="NO_RESERVATION",
                        reason="no reserved revision exists for this dispatch; no start",
                        phase="delivery",
                        key=canonical,
                        dispatch_id=ev.dispatch_id,
                    )
                if self._seed_expired(conn, canonical, now):
                    return decision(
                        allow=False,
                        code="SEED_EXPIRED",
                        reason="the imported work-order evidence has expired; no start",
                        phase="delivery",
                        key=canonical,
                        revision=permit["revision"],
                        dispatch_id=ev.dispatch_id,
                    )
                if not self._same_binding(permit, ev):
                    return decision(
                        allow=False,
                        code="DISPATCH_BINDING_MISMATCH",
                        reason="the call, agent or host does not match the reservation; no start",
                        phase="delivery",
                        key=canonical,
                        revision=permit["revision"],
                        dispatch_id=ev.dispatch_id,
                    )
                if permit["state"] != "reserved":
                    code = "ALREADY_STARTED" if permit["state"] == "started" else "DISPATCH_CLOSED"
                    return decision(
                        allow=False,
                        code=code,
                        reason="this reservation cannot start again; no start",
                        phase="delivery",
                        key=canonical,
                        revision=permit["revision"],
                        dispatch_id=ev.dispatch_id,
                    )
                if permit["expires_at"] <= now:
                    return decision(
                        allow=False,
                        code="RESERVATION_EXPIRED",
                        reason="the reservation expired; no start",
                        phase="delivery",
                        key=canonical,
                        revision=permit["revision"],
                        dispatch_id=ev.dispatch_id,
                    )
                if (
                    item["revision"] != permit["revision"]
                    or item["active_revision"] != permit["revision"]
                ):
                    return decision(
                        allow=False,
                        code="STALE_RESERVATION",
                        reason="the reservation is not the current revision; no start",
                        phase="delivery",
                        key=canonical,
                        revision=permit["revision"],
                        dispatch_id=ev.dispatch_id,
                    )
                if (
                    item["frozen"]
                    or self.policy.kind(item["kind"]).frozen
                    or canonical in self.policy.frozen
                ):
                    return decision(
                        allow=False,
                        code="FROZEN",
                        reason="the deliverable is frozen; no start",
                        phase="delivery",
                        key=canonical,
                        revision=permit["revision"],
                        dispatch_id=ev.dispatch_id,
                    )
                # Re-verify the exact revision is still within the policy limit.
                lim = self.policy.kind(item["kind"])
                if permit["revision"] > lim.max_revision:
                    return decision(
                        allow=False,
                        code="FINAL",
                        reason="the reserved revision exceeds the controlling limit; no start",
                        phase="delivery",
                        key=canonical,
                        revision=permit["revision"],
                        dispatch_id=ev.dispatch_id,
                    )
                conn.execute(
                    "UPDATE permits SET state='started', started_at=? WHERE key=? AND revision=?",
                    (now, canonical, permit["revision"]),
                )
                self._audit(
                    conn,
                    now,
                    canonical,
                    permit["revision"],
                    ev.dispatch_id,
                    "started",
                    {"agent": ev.agent_id, "host": ev.host, "route": ev.route},
                )
                return decision(
                    allow=True,
                    code="START_AUTHORIZED",
                    reason="exactly this reserved revision may start now",
                    phase="delivery",
                    key=canonical,
                    kind=item["kind"],
                    revision=permit["revision"],
                    dispatch_id=ev.dispatch_id,
                )
        except StoreError as exc:
            return decision(
                allow=False,
                code=str(exc),
                reason="dispatch state is unavailable; no start is permitted",
            )
        except sqlite3.Error as exc:
            return decision(
                allow=False,
                code="DISPATCH_STATE_UNAVAILABLE",
                reason="dispatch state is unavailable; no start is permitted",
                detail=type(exc).__name__,
            )

    # ------------------------------------------------------------------
    # Activation internals
    # ------------------------------------------------------------------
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

    def _resolve_for_write(
        self, conn: sqlite3.Connection, ev: Event
    ) -> tuple[str, sqlite3.Row | None, list[str]]:
        """Resolve the stable key and aliases for an activation.

        Returns (canonical, existing item or None, new alias names to bind).
        Raises EventError for a conflict (caller must deny before any write).
        """
        candidates = self._candidate_canonicals(conn, ev)
        if len(candidates) > 1:
            raise EventError("AMBIGUOUS_DELIVERABLE")
        names = [ev.key, *ev.aliases]
        if candidates:
            canonical = next(iter(candidates))
            item = conn.execute(
                "SELECT * FROM items WHERE key=?", (canonical,)
            ).fetchone()
            new_aliases: list[str] = []
            for name in names:
                if name == canonical:
                    continue
                alias_row = conn.execute(
                    "SELECT canonical FROM aliases WHERE alias=?", (name,)
                ).fetchone()
                if alias_row is not None:
                    if alias_row["canonical"] != canonical:
                        raise EventError("ALIAS_CONFLICT")
                    continue
                if conn.execute("SELECT 1 FROM items WHERE key=?", (name,)).fetchone():
                    raise EventError("ALIAS_CONFLICT")
                if name not in new_aliases:
                    new_aliases.append(name)
            if item is None:
                raise EventError("AMBIGUOUS_DELIVERABLE")
            return canonical, item, new_aliases
        canonical = ev.key
        new_aliases = []
        for name in ev.aliases:
            if name == canonical:
                continue
            if conn.execute(
                "SELECT 1 FROM aliases WHERE alias=? OR alias=?", (name, canonical)
            ).fetchone():
                raise EventError("ALIAS_CONFLICT")
            if conn.execute(
                "SELECT 1 FROM items WHERE key=? OR key=?", (name, canonical)
            ).fetchone():
                raise EventError("ALIAS_CONFLICT")
            if name not in new_aliases:
                new_aliases.append(name)
        return canonical, None, new_aliases

    def _revise_txn(
        self,
        conn: sqlite3.Connection,
        ev: Event,
        now: int,
        verified: VerifiedRuling | None,
        preflight_requirement: RulingExpectation | None,
        help_plan: HelpPlan | None,
    ) -> dict[str, Any]:
        assert ev.kind is not None and ev.source is not None and ev.limits_proof is not None
        if not self.policy.authority_source_ok(ev.source):
            return decision(
                allow=False,
                code="SOURCE_NOT_VERIFIED",
                reason="the authority source does not match the configured authority pattern",
                phase="activation",
                key=ev.key,
                dispatch_id=ev.dispatch_id,
            )
        if not ev.limits_proof.strip():
            return decision(
                allow=False,
                code="LIMITS_PROOF_REQUIRED",
                reason="earlier limits must be checked and recorded before a revision",
                phase="activation",
                key=ev.key,
                dispatch_id=ev.dispatch_id,
            )
        try:
            canonical, item, new_aliases = self._resolve_for_write(conn, ev)
        except EventError as exc:
            return decision(
                allow=False,
                code=exc.code,
                reason="the deliverable or alias resolution conflicts; nothing reserved",
                phase="activation",
                key=ev.key,
                dispatch_id=ev.dispatch_id,
            )
        if self._seed_expired(conn, canonical, now):
            return decision(
                allow=False,
                code="SEED_EXPIRED",
                reason="the imported work-order evidence has expired; reconcile before any revision",
                phase="activation",
                key=canonical,
                dispatch_id=ev.dispatch_id,
            )
        kind = ev.kind
        lim = self.policy.kind(kind)
        if item is not None:
            if item["kind"] != kind:
                return decision(
                    allow=False,
                    code="KIND_MISMATCH",
                    reason="the controlling kind of this deliverable differs; nothing reserved",
                    phase="activation",
                    key=canonical,
                    dispatch_id=ev.dispatch_id,
                )
            # Idempotent duplicate of the same assignment.
            existing_permit = conn.execute(
                "SELECT * FROM permits WHERE key=? AND dispatch_id=?",
                (canonical, ev.dispatch_id),
            ).fetchone()
            if existing_permit is not None:
                if (
                    existing_permit["hash"] == ev.fingerprint
                    and existing_permit["agent_id"] == ev.agent_id
                    and existing_permit["host"] == ev.host
                    and existing_permit["adapter_version"] == ev.adapter_version
                    and existing_permit["route"] == ev.route
                    and existing_permit["state"] == "reserved"
                ):
                    return decision(
                        allow=True,
                        code="COUNT_OK_IDEMPOTENT",
                        reason="the same assignment already holds this revision; no extra count",
                        phase="activation",
                        key=canonical,
                        kind=kind,
                        revision=existing_permit["revision"],
                        dispatch_id=ev.dispatch_id,
                    )
                return decision(
                    allow=False,
                    code="DISPATCH_CLOSED" if existing_permit["state"] != "reserved" else "DISPATCH_ID_CONFLICT",
                    reason="this dispatch id is already used with another assignment; nothing reserved",
                    phase="activation",
                    key=canonical,
                    revision=existing_permit["revision"],
                    dispatch_id=ev.dispatch_id,
                )
            if item["frozen"] or lim.frozen or canonical in self.policy.frozen:
                return decision(
                    allow=False,
                    code="FROZEN" if not lim.frozen and kind != "ws7-spec" else "FINAL",
                    reason="the deliverable is frozen; nothing reserved",
                    phase="activation",
                    key=canonical,
                    dispatch_id=ev.dispatch_id,
                )
            if item["active_revision"] is not None:
                return decision(
                    allow=False,
                    code="REVISION_IN_FLIGHT",
                    reason="an earlier revision is still reserved or started; nothing reserved",
                    phase="activation",
                    key=canonical,
                    revision=item["revision"],
                    dispatch_id=ev.dispatch_id,
                )
            high = item["revision"]
        else:
            if lim.frozen or canonical in self.policy.frozen:
                return decision(
                    allow=False,
                    code="FINAL" if kind == "ws7-spec" else "FROZEN",
                    reason="this kind or deliverable is frozen and accepts no revision",
                    phase="activation",
                    key=canonical,
                    dispatch_id=ev.dispatch_id,
                )
            high = 0
        target = high + 1
        if target > lim.max_revision:
            if kind == "ws7-strict":
                code = "STOP_ASK_CODEX"
            elif kind == "plan":
                code = "PLAN_STOP_ASK_CODEX"
            else:
                code = "FINAL"
            return decision(
                allow=False,
                code=code,
                reason="no revision beyond the controlling maximum is permitted",
                phase="activation",
                key=canonical,
                kind=kind,
                revision=high,
                dispatch_id=ev.dispatch_id,
            )
        requirement = self._ruling_requirement(lim, kind, high, target, canonical)
        ruling_digest: str | None = None
        if requirement is not None:
            if verified is None:
                return decision(
                    allow=False,
                    code=self._ruling_deny_code(requirement),
                    reason="a verified scoped ruling is required before this revision",
                    phase="activation",
                    key=canonical,
                    kind=kind,
                    revision=high,
                    dispatch_id=ev.dispatch_id,
                    detail="RULING_UNVERIFIED",
                )
            # The write transaction re-derives the requirement; a race that
            # changes it invalidates the preflight verification.
            if (
                preflight_requirement is None
                or requirement != preflight_requirement
                or verified.key != requirement.key
                or verified.action != requirement.action
                or verified.at != requirement.at
                or verified.through < requirement.through_min
                or verified.through > requirement.through_max
            ):
                return decision(
                    allow=False,
                    code=self._ruling_deny_code(requirement),
                    reason="state changed after ruling verification; nothing reserved",
                    phase="activation",
                    key=canonical,
                    kind=kind,
                    revision=high,
                    dispatch_id=ev.dispatch_id,
                    detail="RULING_STALE_RETRY",
                )
            conn.execute(
                "INSERT OR IGNORE INTO rulings(digest,key,action,at,through,source,verified_at,verified_by,record_json) "
                "VALUES(?,?,?,?,?,?,?,?,?)",
                (
                    verified.digest,
                    verified.key,
                    verified.action,
                    verified.at,
                    verified.through,
                    verified.source,
                    verified.verified_at,
                    verified.verified_by,
                    verified.record_json,
                ),
            )
            ruling_digest = verified.digest
        # The one-shot help request was delivered in preflight, outside the
        # write lock. The write transaction records that delivery atomically
        # with the revision-5 reservation. If the state changed after the
        # preflight, deny without consuming a count and let the host retry.
        help_request: HelpRequest | None = None
        help_anchor: str | None = None
        if lim.help_at is not None and target == lim.help_at:
            if (
                help_plan is None
                or help_plan.key != canonical
                or help_plan.kind != kind
                or help_plan.revision != target
            ):
                return decision(
                    allow=False,
                    code="HELP_DELIVERY_UNAVAILABLE",
                    reason="the one-shot Codex help request was not delivered for this reservation",
                    phase="activation",
                    key=canonical,
                    kind=kind,
                    revision=high,
                    dispatch_id=ev.dispatch_id,
                    detail="HELP_NOT_PREFLIGHTED",
                )
            help_request = help_plan.request
            help_anchor = help_plan.anchor
        # All validations for a fresh reservation passed. Writes follow.
        expires_at = now + self.policy.permit_ttl_seconds
        if ev.expires_at is not None:
            if ev.expires_at <= now:
                return decision(
                    allow=False,
                    code="BAD_EXPIRES_AT",
                    reason="the reservation expiry is not in the future; nothing reserved",
                    phase="activation",
                    key=canonical,
                    dispatch_id=ev.dispatch_id,
                )
            expires_at = min(expires_at, ev.expires_at)
        if item is None:
            conn.execute(
                "INSERT INTO items(key,kind,revision,frozen,active_revision,created_at,updated_at) "
                "VALUES(?,?,?,?,?,?,?)",
                (canonical, kind, target, 0, target, now, now),
            )
        else:
            conn.execute(
                "UPDATE items SET revision=?, active_revision=?, updated_at=? WHERE key=?",
                (target, target, now, canonical),
            )
        for alias in new_aliases:
            conn.execute(
                "INSERT INTO aliases(alias, canonical, created_at) VALUES(?,?,?)",
                (alias, canonical, now),
            )
        conn.execute(
            "INSERT INTO permits(key,revision,hash,dispatch_id,agent_id,session,host,"
            "host_version,adapter_version,adapter_digest,route,launch_config_digest,"
            "origin,source,limits_proof,ruling_digest,state,created_at,expires_at) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                canonical,
                target,
                ev.fingerprint,
                ev.dispatch_id,
                ev.agent_id,
                ev.session,
                ev.host,
                ev.host_version,
                ev.adapter_version,
                ev.adapter_digest,
                ev.route,
                ev.launch_config_digest,
                ev.origin,
                ev.source,
                ev.limits_proof,
                ruling_digest,
                "reserved",
                now,
                expires_at,
            ),
        )
        conn.execute(
            "INSERT INTO log(key,revision,dispatch_id,hash,kind,origin,source,limits_proof,"
            "ruling_digest,recorded_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (
                canonical,
                target,
                ev.dispatch_id,
                ev.fingerprint,
                kind,
                ev.origin,
                ev.source,
                ev.limits_proof,
                ruling_digest,
                now,
            ),
        )
        self._audit(
            conn,
            now,
            canonical,
            target,
            ev.dispatch_id,
            "reserved",
            {"kind": kind, "origin": ev.origin, "agent": ev.agent_id, "host": ev.host},
        )
        if help_request is not None:
            conn.execute(
                "INSERT INTO help(key,revision,request_id,blocker,cause,batch_correction,test,"
                "created_at,delivery_state,delivery_anchor) VALUES(?,?,?,?,?,?,?,?,?,?)",
                (
                    canonical,
                    target,
                    help_request.request_id,
                    help_request.blocker,
                    help_request.cause,
                    help_request.batch_correction,
                    help_request.test,
                    now,
                    "sent",
                    help_anchor,
                ),
            )
            self._audit(
                conn,
                now,
                canonical,
                target,
                ev.dispatch_id,
                "help-sent",
                {"request_id": help_request.request_id},
            )
        if target == lim.help_at:
            code = "COUNT_OK_THEN_ASK_CODEX"
            help_requested = True
        elif target == lim.max_revision:
            code = "COUNT_OK_FINAL"
            help_requested = help_request is not None
        else:
            code = "COUNT_OK"
            help_requested = help_request is not None
        result = decision(
            allow=True,
            code=code,
            reason="revision reserved atomically; delivery is checked again before any start",
            phase="activation",
            key=canonical,
            kind=kind,
            revision=target,
            dispatch_id=ev.dispatch_id,
            help_requested=help_requested,
            help_id=help_request.request_id if help_request is not None else None,
        )
        return result

    def _resume_txn(
        self, conn: sqlite3.Connection, ev: Event, now: int
    ) -> dict[str, Any]:
        candidates = self._candidate_canonicals(conn, ev)
        if len(candidates) != 1:
            return decision(
                allow=False,
                code="NO_RESERVATION",
                reason="resume does not resolve to a reserved deliverable; nothing starts",
                phase="activation",
                key=ev.key,
                dispatch_id=ev.dispatch_id,
            )
        canonical = next(iter(candidates))
        item = conn.execute("SELECT * FROM items WHERE key=?", (canonical,)).fetchone()
        permit = conn.execute(
            "SELECT * FROM permits WHERE key=? AND dispatch_id=?",
            (canonical, ev.dispatch_id),
        ).fetchone()
        if item is None or permit is None:
            return decision(
                allow=False,
                code="NO_RESERVATION",
                reason="resume has no existing reservation for this dispatch",
                phase="activation",
                key=canonical,
                dispatch_id=ev.dispatch_id,
            )
        if ev.kind is not None and ev.kind != item["kind"]:
            return decision(
                allow=False,
                code="KIND_MISMATCH",
                reason="the resume kind differs from the reservation",
                phase="activation",
                key=canonical,
                dispatch_id=ev.dispatch_id,
            )
        if not self._same_binding(permit, ev):
            return decision(
                allow=False,
                code="DISPATCH_BINDING_MISMATCH",
                reason="the resumed call does not match the reservation",
                phase="activation",
                key=canonical,
                revision=permit["revision"],
                dispatch_id=ev.dispatch_id,
            )
        if permit["state"] != "reserved":
            return decision(
                allow=False,
                code="ALREADY_STARTED" if permit["state"] == "started" else "DISPATCH_CLOSED",
                reason="the reservation cannot be resumed in this state",
                phase="activation",
                key=canonical,
                revision=permit["revision"],
                dispatch_id=ev.dispatch_id,
            )
        if permit["expires_at"] <= now:
            return decision(
                allow=False,
                code="RESERVATION_EXPIRED",
                reason="the reservation expired before resume",
                phase="activation",
                key=canonical,
                revision=permit["revision"],
                dispatch_id=ev.dispatch_id,
            )
        if item["active_revision"] != permit["revision"]:
            return decision(
                allow=False,
                code="STALE_RESERVATION",
                reason="the reservation is not the live revision",
                phase="activation",
                key=canonical,
                revision=permit["revision"],
                dispatch_id=ev.dispatch_id,
            )
        if item["frozen"] or self.policy.kind(item["kind"]).frozen or canonical in self.policy.frozen:
            return decision(
                allow=False,
                code="FROZEN",
                reason="the deliverable is frozen",
                phase="activation",
                key=canonical,
                revision=permit["revision"],
                dispatch_id=ev.dispatch_id,
            )
        self._audit(
            conn,
            now,
            canonical,
            permit["revision"],
            ev.dispatch_id,
            "resume-checked",
            {"agent": ev.agent_id, "origin": ev.origin},
        )
        return decision(
            allow=True,
            code="RESUME_OK",
            reason="the existing reservation is valid; delivery is still required before start",
            phase="activation",
            key=canonical,
            kind=item["kind"],
            revision=permit["revision"],
            dispatch_id=ev.dispatch_id,
        )

    def _reassign_txn(
        self, conn: sqlite3.Connection, ev: Event, now: int
    ) -> dict[str, Any]:
        assert ev.previous_dispatch_id is not None
        candidates = self._candidate_canonicals(conn, ev)
        if len(candidates) != 1:
            return decision(
                allow=False,
                code="NO_RESERVATION",
                reason="reassignment does not resolve to a reserved deliverable",
                phase="activation",
                key=ev.key,
                dispatch_id=ev.dispatch_id,
            )
        canonical = next(iter(candidates))
        item = conn.execute("SELECT * FROM items WHERE key=?", (canonical,)).fetchone()
        old = conn.execute(
            "SELECT * FROM permits WHERE key=? AND dispatch_id=?",
            (canonical, ev.previous_dispatch_id),
        ).fetchone()
        if item is None or old is None:
            return decision(
                allow=False,
                code="NO_RESERVATION",
                reason="reassignment has no matching reservation",
                phase="activation",
                key=canonical,
                dispatch_id=ev.dispatch_id,
            )
        if old["state"] != "reserved":
            code = "ALREADY_STARTED" if old["state"] == "started" else "DISPATCH_CLOSED"
            return decision(
                allow=False,
                code=code,
                reason="only an unstarted reservation can be reassigned; otherwise a new revision is required",
                phase="activation",
                key=canonical,
                revision=old["revision"],
                dispatch_id=ev.dispatch_id,
            )
        if old["expires_at"] <= now:
            return decision(
                allow=False,
                code="RESERVATION_EXPIRED",
                reason="the reservation expired before reassignment",
                phase="activation",
                key=canonical,
                revision=old["revision"],
                dispatch_id=ev.dispatch_id,
            )
        if conn.execute(
            "SELECT 1 FROM permits WHERE key=? AND dispatch_id=?",
            (canonical, ev.dispatch_id),
        ).fetchone():
            return decision(
                allow=False,
                code="DISPATCH_ID_CONFLICT",
                reason="the new dispatch id already exists",
                phase="activation",
                key=canonical,
                revision=old["revision"],
                dispatch_id=ev.dispatch_id,
            )
        if conn.execute(
            "SELECT 1 FROM permits WHERE key=? AND hash=? AND revision<>?",
            (canonical, ev.fingerprint, old["revision"]),
        ).fetchone():
            return decision(
                allow=False,
                code="DISPATCH_ID_CONFLICT",
                reason="the new call was already used for another revision",
                phase="activation",
                key=canonical,
                revision=old["revision"],
                dispatch_id=ev.dispatch_id,
            )
        if item["frozen"] or self.policy.kind(item["kind"]).frozen or canonical in self.policy.frozen:
            return decision(
                allow=False,
                code="FROZEN",
                reason="the deliverable is frozen",
                phase="activation",
                key=canonical,
                dispatch_id=ev.dispatch_id,
            )
        expires = min(now + self.policy.permit_ttl_seconds, old["expires_at"])
        conn.execute(
            "UPDATE permits SET hash=?, dispatch_id=?, agent_id=?, session=?, host=?, "
            "host_version=?, adapter_version=?, adapter_digest=?, route=?, "
            "launch_config_digest=?, origin=?, expires_at=? WHERE key=? AND revision=?",
            (
                ev.fingerprint,
                ev.dispatch_id,
                ev.agent_id,
                ev.session,
                ev.host,
                ev.host_version,
                ev.adapter_version,
                ev.adapter_digest,
                ev.route,
                ev.launch_config_digest,
                ev.origin,
                expires,
                canonical,
                old["revision"],
            ),
        )
        self._audit(
            conn,
            now,
            canonical,
            old["revision"],
            ev.dispatch_id,
            "reassigned",
            {
                "from_dispatch": ev.previous_dispatch_id,
                "from_agent": old["agent_id"],
                "to_agent": ev.agent_id,
                "host": ev.host,
            },
        )
        return decision(
            allow=True,
            code="REASSIGNED",
            reason="the unstarted reservation moved to the new agent; delivery is still required",
            phase="activation",
            key=canonical,
            kind=item["kind"],
            revision=old["revision"],
            dispatch_id=ev.dispatch_id,
        )

    # ------------------------------------------------------------------
    # Supervisor completion and help
    # ------------------------------------------------------------------
    def send_help(self, key: str, revision: int) -> str | None:
        """Attempt delivery of one durable help request; idempotent by request id."""
        if self.help_transport is None:
            return None
        row = self.store.help_row(key, revision)
        if row is None:
            return None
        if row["delivery_state"] == "sent":
            return row["delivery_anchor"]
        item = self.store.item(key)
        kind = item["kind"] if item is not None else "work"
        request = HelpRequest(
            key=row["key"],
            kind=kind,
            revision=row["revision"],
            request_id=row["request_id"],
            blocker=row["blocker"],
            cause=row["cause"],
            batch_correction=row["batch_correction"],
            test=row["test"],
            created_at=row["created_at"],
        )
        try:
            anchor = self.help_transport.send(request)
        except (HelpError, OSError) as exc:
            with self.store.transaction() as conn:
                conn.execute(
                    "UPDATE help SET delivery_state='failed' WHERE key=? AND revision=?",
                    (key, revision),
                )
                self._audit(
                    conn, int(self.now()), key, revision, request.request_id, "help-failed",
                    {"error": getattr(exc, "code", type(exc).__name__)},
                )
            return None
        with self.store.transaction() as conn:
            conn.execute(
                "UPDATE help SET delivery_state='sent', delivery_anchor=? WHERE key=? AND revision=?",
                (anchor, key, revision),
            )
            self._audit(
                conn, int(self.now()), key, revision, request.request_id, "help-sent", {"anchor": anchor}
            )
        return anchor

    def send_pending_help(self, limit: int = 100) -> list[dict[str, Any]]:
        """Drain queued/failed help requests; one request per (key, revision)."""
        if self.help_transport is None:
            return []
        rows = self.store.conn.execute(
            "SELECT key, revision FROM help WHERE delivery_state IN ('queued','failed') "
            "ORDER BY created_at LIMIT ?",
            (limit,),
        ).fetchall()
        results = []
        for row in rows:
            anchor = self.send_help(row["key"], row["revision"])
            results.append(
                {"key": row["key"], "revision": row["revision"], "sent": anchor is not None, "anchor": anchor}
            )
        return results

    def status(self) -> list[dict[str, Any]]:
        """Read-only status for reports and handoffs."""
        out = []
        for item in self.store.items():
            permit = None
            help_row = None
            if item["active_revision"] is not None:
                row = self.store.conn.execute(
                    "SELECT * FROM permits WHERE key=? AND revision=?",
                    (item["key"], item["active_revision"]),
                ).fetchone()
                if row is not None:
                    permit = {
                        "revision": row["revision"],
                        "dispatch_id": row["dispatch_id"],
                        "state": row["state"],
                        "agent": row["agent_id"],
                        "host": row["host"],
                        "route": row["route"],
                        "expires_at": row["expires_at"],
                    }
            hrow = self.store.conn.execute(
                "SELECT * FROM help WHERE key=? ORDER BY revision DESC LIMIT 1", (item["key"],)
            ).fetchone()
            if hrow is not None:
                help_row = {
                    "revision": hrow["revision"],
                    "request_id": hrow["request_id"],
                    "delivery_state": hrow["delivery_state"],
                    "anchor": hrow["delivery_anchor"],
                }
            out.append(
                {
                    "key": item["key"],
                    "kind": item["kind"],
                    "revision": item["revision"],
                    "frozen": bool(item["frozen"]),
                    "active": permit,
                    "help": help_row,
                }
            )
        return out
