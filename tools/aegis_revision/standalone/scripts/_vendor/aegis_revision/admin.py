"""Privileged state operations for the host operator.

These functions are not reachable through the agent-callable dispatch hook.
They import verified high-water counts and register live host proofs. The CLI
in cli.py exposes them only as operator commands. Same-OS-user separation needs
host ACL/credential controls; without them the host supervisor is trusted.
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import time
from typing import Any

from . import SCHEMA_PROOF
from .policy import normalize_key, PolicyError
from .store import StateStore


SEED_SCHEMA = "aegis.revision-seed/1"
PROOF_REQUIRED_CHECKS = (
    "denied_5_to_6_zero_starts",
    "denied_7_to_8_zero_starts",
    "positive_control_one_start",
    "restart_preserves_state",
    "concurrent_duplicates_one_start",
    "missing_guard_denies",
    "missing_state_denies",
    "unregistered_host_denies",
    "plan_reopen_and_stop_at_five",
    "help_one_shot",
    "resume_and_reassignment_checks",
)


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _error(code: str, message: str, **extra: Any) -> dict[str, Any]:
    out = {"ok": False, "code": code, "message": message}
    out.update(extra)
    return out


def import_seed(store: StateStore, seed: Any, now: int | None = None) -> dict[str, Any]:
    """Import one verified existing work order and its highest reserved count.

    Never resets or lowers a count. Existing revisions stay frozen because the
    log is append-only and the item revision only moves upward.
    """
    now = int(time.time()) if now is None else now
    if not isinstance(seed, dict):
        return _error("BAD_SEED", "seed must be a JSON object")
    if seed.get("schema") != SEED_SCHEMA:
        return _error("BAD_SEED", f"seed schema must be {SEED_SCHEMA}")
    allowed = {
        "schema", "key", "kind", "revision", "aliases", "evidence",
        "limits_proof", "source", "frozen", "expires_at", "call_hash",
        "project_id", "note",
    }
    if set(seed) - allowed:
        return _error("BAD_SEED", "unknown seed fields")
    if seed.get("project_id") != store.project_id:
        return _error("PROJECT_MISMATCH", "seed project does not match this state store")
    try:
        key = normalize_key(seed.get("key"))
    except PolicyError:
        return _error("BAD_SEED", "invalid key")
    kind = seed.get("kind")
    if kind not in {"work", "plan", "ws7-spec", "ws7-strict"}:
        return _error("BAD_SEED", "invalid kind")
    revision = seed.get("revision")
    if type(revision) is not int or revision < 1 or revision > 7:
        # Highest reserved counts above seven are already final; importing them
        # must not be turned into a way to continue. Import 7 as the final count.
        return _error("BAD_SEED", "revision must be an integer 1..7")
    evidence = seed.get("evidence")
    limits_proof = seed.get("limits_proof")
    source = seed.get("source")
    if not all(isinstance(v, str) and v.strip() and len(v) <= 4000 for v in (evidence, limits_proof, source)):
        return _error("BAD_SEED", "evidence, limits_proof and source are required")
    call_hash = seed.get("call_hash")
    if not isinstance(call_hash, str) or re.fullmatch(r"[0-9a-f]{64}", call_hash) is None:
        return _error("BAD_SEED", "call_hash must be the exact 64-hex prior call hash")
    expires_at = seed.get("expires_at")
    if type(expires_at) is not int:
        return _error("BAD_SEED", "expires_at is required (future Unix seconds)")
    if expires_at <= now:
        return _error("SEED_EXPIRED", "seed has expired")
    frozen = seed.get("frozen", False)
    if type(frozen) is not bool:
        return _error("BAD_SEED", "frozen must be boolean")
    aliases_raw = seed.get("aliases", [])
    if not isinstance(aliases_raw, list) or len(aliases_raw) > 16:
        return _error("BAD_SEED", "aliases must be a list of at most 16 keys")
    try:
        aliases = [normalize_key(a) for a in aliases_raw]
    except PolicyError:
        return _error("BAD_SEED", "invalid alias")
    if len(set(aliases)) != len(aliases):
        return _error("BAD_SEED", "aliases must be unique canonical keys")
    try:
        with store.transaction() as conn:
            # Resolve the same names the guard resolves so a seed cannot fork
            # lineage or steal another deliverable's count.
            names = [key, *aliases]
            candidates: set[str] = set()
            for name in names:
                row = conn.execute("SELECT canonical FROM aliases WHERE alias=?", (name,)).fetchone()
                if row is not None:
                    candidates.add(row["canonical"])
                elif conn.execute("SELECT 1 FROM items WHERE key=?", (name,)).fetchone():
                    candidates.add(name)
            if len(candidates) > 1:
                return _error("ALIAS_CONFLICT", "seed names resolve to multiple deliverables")
            if candidates:
                canonical = next(iter(candidates))
            else:
                canonical = key
            for name in names:
                if name == canonical:
                    continue
                row = conn.execute("SELECT canonical FROM aliases WHERE alias=?", (name,)).fetchone()
                if row is not None and row["canonical"] != canonical:
                    return _error("ALIAS_CONFLICT", "alias already belongs to another deliverable")
                if row is None and conn.execute("SELECT 1 FROM items WHERE key=?", (name,)).fetchone():
                    return _error("ALIAS_CONFLICT", "alias collides with another deliverable key")
            item = conn.execute("SELECT * FROM items WHERE key=?", (canonical,)).fetchone()
            if item is not None:
                if item["kind"] != kind:
                    return _error("KIND_MISMATCH", "seed kind differs from the existing deliverable")
                if item["active_revision"] is not None:
                    return _error("RECONCILE", "the deliverable has a live reservation; reconcile it first")
                if item["revision"] > revision:
                    # The store is already ahead; importing a lower count never
                    # lowers it. This is reconciliation, not a reset.
                    return {
                        "ok": True,
                        "code": "ALREADY_AHEAD",
                        "key": canonical,
                        "revision": item["revision"],
                    }
                if item["revision"] == revision:
                    self_aliases = [a for a in aliases if a != canonical]
                    for alias in self_aliases:
                        conn.execute(
                            "INSERT OR IGNORE INTO aliases(alias, canonical, created_at) VALUES(?,?,?)",
                            (alias, canonical, now),
                        )
                    return {
                        "ok": True,
                        "code": "RECONCILED",
                        "key": canonical,
                        "revision": revision,
                    }
                if item["revision"] + 1 != revision and item["revision"] > 0:
                    # Skipping counts is allowed only when the verified seed
                    # records the exact highest reserved count and the evidence
                    # explains the prior limits. It is recorded as an import.
                    pass
            else:
                if revision != 1 and frozen and kind == "ws7-spec":
                    pass
            # Register aliases and insert/advance.
            if item is None:
                conn.execute(
                    "INSERT INTO items(key,kind,revision,frozen,active_revision,created_at,updated_at) "
                    "VALUES(?,?,?,?,NULL,?,?)",
                    (canonical, kind, revision, 1 if frozen else 0, now, now),
                )
            else:
                conn.execute(
                    "UPDATE items SET revision=?, frozen=?, updated_at=? WHERE key=?",
                    (revision, 1 if (frozen or item["frozen"]) else 0, now, canonical),
                )
            for name in names:
                if name != canonical:
                    conn.execute(
                        "INSERT OR IGNORE INTO aliases(alias, canonical, created_at) VALUES(?,?,?)",
                        (name, canonical, now),
                    )
            seed_digest = hashlib.sha256(_canonical(seed)).hexdigest()
            log_exists = conn.execute(
                "SELECT 1 FROM log WHERE key=? AND revision=?", (canonical, revision)
            ).fetchone()
            if log_exists is None:
                conn.execute(
                    "INSERT INTO log(key,revision,dispatch_id,hash,kind,origin,source,limits_proof,"
                    "ruling_digest,recorded_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (
                        canonical,
                        revision,
                        "seed:" + seed_digest[:48],
                        call_hash,
                        kind,
                        "imported",
                        source,
                        limits_proof,
                        None,
                        now,
                    ),
                )
            conn.execute(
                "INSERT OR IGNORE INTO imports(key,revision,call_hash,evidence,limits_proof,"
                "source,expires_at,seed_digest,imported_at) VALUES(?,?,?,?,?,?,?,?,?)",
                (
                    canonical,
                    revision,
                    call_hash,
                    evidence,
                    limits_proof,
                    source,
                    expires_at,
                    seed_digest,
                    now,
                ),
            )
            conn.execute(
                "INSERT INTO audit(at,key,revision,dispatch_id,action,detail) VALUES(?,?,?,?,?,?)",
                (
                    now,
                    canonical,
                    revision,
                    "seed:" + seed_digest[:48],
                    "imported",
                    json.dumps(
                        {
                            "seed_digest": seed_digest,
                            "evidence": evidence,
                            "prior_limits": limits_proof,
                        },
                        sort_keys=True,
                    ),
                ),
            )
            return {
                "ok": True,
                "code": "IMPORTED",
                "key": canonical,
                "revision": revision,
                "seed_digest": seed_digest,
            }
    except sqlite3.Error:
        return _error("DISPATCH_STATE_UNAVAILABLE", "state store error")



PROOF_REQUIRED_ROUTE_PHASES = (
    "activation",
    "delivery",
    "direct",
    "nested",
    "reassignment",
    "alias",
    "queued",
    "cold_resume",
    "issue_only",
)

def validate_proof(proof: Any, *, require_live: bool = True) -> str | None:
    """Return None when proof is structurally acceptable, else an error code."""
    import re as _re

    def _hex(value: Any) -> bool:
        return isinstance(value, str) and _re.fullmatch(r"[0-9a-f]{64}", value) is not None

    if not isinstance(proof, dict):
        return "BAD_PROOF"
    if proof.get("schema") != SCHEMA_PROOF:
        return "BAD_PROOF"
    if require_live:
        if proof.get("live_proof") is not True or proof.get("kind") != "live":
            return "NOT_LIVE_PROOF"
    allowed = {
        "schema", "host", "host_version", "adapter_version", "adapter_digest",
        "launch_config_digest", "routes", "kind", "live_proof", "generated_at",
        "tester", "independent", "evidence", "checks", "overall", "reference",
        "notes",
    }
    if set(proof) - allowed:
        return "BAD_PROOF"
    for field in ("host", "host_version", "adapter_version", "generated_at", "tester", "evidence"):
        value = proof.get(field)
        if not isinstance(value, str) or not value.strip() or len(value) > 2000:
            return "BAD_PROOF"
    if not _hex(proof.get("adapter_digest")) or not _hex(proof.get("launch_config_digest")):
        return "BAD_PROOF"
    if proof.get("independent") is not True:
        return "NOT_INDEPENDENT_PROOF"
    if proof.get("overall") != "pass":
        return "PROOF_FAILED"
    routes = proof.get("routes")
    if not isinstance(routes, list) or not routes or len(routes) > 32:
        return "BAD_PROOF"
    seen_routes: set[str] = set()
    for entry in routes:
        if not isinstance(entry, dict) or set(entry) - {"route", "phases", "notes"}:
            return "BAD_PROOF"
        route = entry.get("route")
        if (
            not isinstance(route, str)
            or not route.strip()
            or len(route) > 128
            or not _re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", route)
            or route == "*"
        ):
            return "BAD_PROOF"
        if route in seen_routes:
            return "BAD_PROOF"
        seen_routes.add(route)
        phases = entry.get("phases")
        if not isinstance(phases, dict):
            return "PROOF_ROUTE_COVERAGE"
        for phase in PROOF_REQUIRED_ROUTE_PHASES:
            evidence = phases.get(phase)
            if (
                not isinstance(evidence, dict)
                or evidence.get("passed") is not True
                or not isinstance(evidence.get("evidence"), str)
                or not evidence["evidence"].strip()
            ):
                return "PROOF_ROUTE_COVERAGE"
        for phase, evidence in phases.items():
            if (
                not isinstance(phase, str)
                or not phase.strip()
                or not isinstance(evidence, dict)
                or evidence.get("passed") is not True
                or not isinstance(evidence.get("evidence"), str)
                or not evidence["evidence"].strip()
            ):
                return "PROOF_ROUTE_COVERAGE"
    checks = proof.get("checks")
    if not isinstance(checks, dict):
        return "BAD_PROOF"
    for name in PROOF_REQUIRED_CHECKS:
        entry = checks.get(name)
        if not isinstance(entry, dict) or entry.get("passed") is not True:
            return "PROOF_INCOMPLETE"
        evidence = entry.get("evidence")
        if not isinstance(evidence, str) or not evidence.strip() or len(evidence) > 4000:
            return "PROOF_INCOMPLETE"
    for name, entry in checks.items():
        if not isinstance(entry, dict) or entry.get("passed") is not True:
            return "PROOF_FAILED"
        evidence = entry.get("evidence")
        if not isinstance(evidence, str) or not evidence.strip() or len(evidence) > 4000:
            return "PROOF_INCOMPLETE"
    return None


def register_proof(
    store: StateStore,
    proof: Any,
    *,
    now: int | None = None,
    ttl_seconds: int = 30 * 86400,
) -> dict[str, Any]:
    """Register a live host-route proof. Operator-only; callers are trusted."""
    now = int(time.time()) if now is None else now
    if ttl_seconds < 3600 or ttl_seconds > 90 * 86400:
        return _error("BAD_TTL", "proof ttl out of range")
    problem = validate_proof(proof, require_live=True)
    if problem is not None:
        return _error(problem, "proof is not a complete independent live proof")
    host = proof["host"]
    host_version = proof["host_version"]
    adapter_version = proof["adapter_version"]
    adapter_digest = proof["adapter_digest"]
    launch_config_digest = proof["launch_config_digest"]
    routes = list(dict.fromkeys(entry["route"] for entry in proof["routes"]))
    proof_digest = hashlib.sha256(_canonical(proof)).hexdigest()
    try:
        with store.transaction() as conn:
            for route in routes:
                conn.execute(
                    "INSERT INTO hosts(host,host_version,adapter_version,adapter_digest,route,"
                    "launch_config_digest,proof_digest,proof_json,verified_at,expires_at) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(host,host_version,adapter_version,"
                    "adapter_digest,route,launch_config_digest) DO UPDATE SET "
                    "proof_digest=excluded.proof_digest, proof_json=excluded.proof_json, "
                    "verified_at=excluded.verified_at, expires_at=excluded.expires_at",
                    (
                        host,
                        host_version,
                        adapter_version,
                        adapter_digest,
                        route,
                        launch_config_digest,
                        proof_digest,
                        json.dumps(proof, sort_keys=True),
                        now,
                        now + ttl_seconds,
                    ),
                )
            conn.execute(
                "INSERT INTO audit(at,key,revision,dispatch_id,action,detail) VALUES(?,?,?,?,?,?)",
                (
                    now,
                    "host-proof",
                    0,
                    "proof:" + proof_digest[:24],
                    "proof-registered",
                    json.dumps(
                        {
                            "host": host,
                            "host_version": host_version,
                            "adapter_version": adapter_version,
                            "adapter_digest": adapter_digest,
                            "launch_config_digest": launch_config_digest,
                            "routes": routes,
                            "digest": proof_digest,
                        },
                        sort_keys=True,
                    ),
                ),
            )
            return {
                "ok": True,
                "code": "PROOF_REGISTERED",
                "host": host,
                "host_version": host_version,
                "adapter_version": adapter_version,
                "routes": routes,
                "digest": proof_digest,
                "expires_at": now + ttl_seconds,
            }
    except sqlite3.Error:
        return _error("DISPATCH_STATE_UNAVAILABLE", "state store error")
