"""Reference proof harness for automatic revision enforcement.

The reference runner drives the same guard decision path through a small
in-process host supervisor and, for restart/concurrency, through the real
agent-callable hook in separate processes. Its output is a REFERENCE proof
(live_proof=false): it is not a host live proof and must never be registered as
one. A real host route needs independent live proof on the actual host runtime.
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import SCHEMA_PROOF, __version__
from .admin import (
    PROOF_REQUIRED_CHECKS,
    PROOF_REQUIRED_ROUTE_PHASES,
    import_seed,
    register_proof,
)
from .core import RevisionGuard, call_fingerprint, decision
from .help import FileHelpTransport, make_request
from .operator import OperatorSession
from .policy import Policy
from .ruling import TrustedHostRulingVerifier, RulingExpectation
from .store import StateStore


REPO_ROOT = Path(__file__).resolve().parents[2]
AUTHORITY_PATTERN = r"^local:aegis-receipt:[0-9a-f]{16,64}$"
AUTHORITY_SOURCE = "local:aegis-receipt:" + hashlib.sha256(b"reference-proof-authority").hexdigest()[:32]
PROJECT_ID = "aegis-reference-project"
HOST = "reference-adapter"
HOST_VERSION = "reference-1"
ROUTE = "dispatch"
ROUTING = "reference://dispatch"
ADAPTER_DIGEST = hashlib.sha256(b"aegis_revision reference adapter").hexdigest()
LAUNCH_CONFIG_DIGEST = hashlib.sha256(b"aegis_revision reference launch config").hexdigest()
TRUSTED_IDENTITY = "reference/dispatch"


def _now() -> int:
    return int(time.time())


def _hex(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def reference_policy() -> Policy:
    return Policy.from_dict(
        {
            "schema": "aegis.revision-policy/1",
            "authority_source_patterns": [AUTHORITY_PATTERN],
            "rulings": {"mode": "host"},
        }
    )


def make_proof_fixture(
    *,
    host: str = HOST,
    host_version: str = HOST_VERSION,
    adapter_version: str = __version__,
    adapter_digest: str = ADAPTER_DIGEST,
    launch_config_digest: str = LAUNCH_CONFIG_DIGEST,
    routes: list[str] | None = None,
    live: bool = True,
    tester: str = "independent-tester",
    evidence: str = "test fixture evidence; not a live host proof",
) -> dict[str, Any]:
    """Build a structurally complete proof object for tests.

    With live=True this is accepted by the operator registration API; tests use
    it only in disposable stores and it is never evidence of a real host run.
    """
    route_names = routes or [ROUTE]
    route_entries = []
    for route in route_names:
        route_entries.append(
            {
                "route": route,
                "phases": {
                    phase: {"passed": True, "evidence": f"{evidence} ({phase})"}
                    for phase in PROOF_REQUIRED_ROUTE_PHASES
                },
            }
        )
    checks = {
        name: {"passed": True, "evidence": f"{evidence} ({name})"}
        for name in PROOF_REQUIRED_CHECKS
    }
    return {
        "schema": SCHEMA_PROOF,
        "host": host,
        "host_version": host_version,
        "adapter_version": adapter_version,
        "adapter_digest": adapter_digest,
        "launch_config_digest": launch_config_digest,
        "routes": route_entries,
        "kind": "live" if live else "reference",
        "live_proof": live,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tester": tester,
        "independent": live,
        "evidence": evidence,
        "checks": checks,
        "overall": "pass",
    }


def _bootstrap_disposable_host(
    store: StateStore,
    *,
    now: int,
    host: str = HOST,
    host_version: str = HOST_VERSION,
    adapter_version: str = __version__,
    adapter_digest: str = ADAPTER_DIGEST,
    launch_config_digest: str = LAUNCH_CONFIG_DIGEST,
    route: str = ROUTE,
) -> None:
    """Operator bootstrap for a disposable reference-proof state only.

    This is not exposed by the hook or the operator CLI. It records a
    proof_run marker in a fresh temporary database so the reference harness can
    exercise the same host gate; production state is registered only through
    the operator register-proof command with an independent live proof.
    """
    proof_json = json.dumps(
        {
            "bootstrap": "disposable-reference-proof",
            "host": host,
            "host_version": host_version,
            "adapter_version": adapter_version,
            "adapter_digest": adapter_digest,
            "launch_config_digest": launch_config_digest,
            "route": route,
        },
        sort_keys=True,
    )
    digest = hashlib.sha256(proof_json.encode("utf-8")).hexdigest()
    with store.transaction() as conn:
        conn.execute(
            "INSERT INTO hosts(host,host_version,adapter_version,adapter_digest,route,"
            "launch_config_digest,proof_digest,proof_json,verified_at,expires_at) "
            "VALUES(?,?,?,?,?,?,?,?,?,NULL)",
            (
                host,
                host_version,
                adapter_version,
                adapter_digest,
                route,
                launch_config_digest,
                digest,
                proof_json,
                now,
            ),
        )


def _activation_event(
    key: str,
    kind: str,
    dispatch_id: str,
    *,
    authority_source: str = AUTHORITY_SOURCE,
    origin: str = "direct",
    aliases: list[str] | None = None,
    help_details: dict[str, str] | None = None,
    ruling: dict[str, Any] | None = None,
    agent: str = "agent-proof",
    session: str = "session-proof",
    action: str = "revise",
    previous_dispatch_id: str | None = None,
) -> dict[str, Any]:
    call = {"name": "aegis.revision.start", "arguments": {"key": key, "dispatch_id": dispatch_id}}
    event: dict[str, Any] = {
        "schema": "aegis.revision-event/1",
        "phase": "activation",
        "origin": origin,
        "action": action,
        "dispatch_id": dispatch_id,
        "project_id": PROJECT_ID,
        "deliverable": {"key": key, "kind": kind},
        "agent": {"id": agent},
        "session": session,
        "call": call,
        "harness": {
            "host": HOST,
            "host_version": HOST_VERSION,
            "adapter_version": __version__,
            "adapter_digest": ADAPTER_DIGEST,
            "route": ROUTE,
            "launch_config_digest": LAUNCH_CONFIG_DIGEST,
        },
        "source": authority_source,
        "limits_proof": "earlier limits checked for reference proof: none outstanding",
    }
    if aliases:
        event["deliverable"]["aliases"] = aliases
    if help_details is not None:
        event["help"] = help_details
    if ruling is not None:
        event["ruling"] = ruling
    if previous_dispatch_id is not None:
        event["previous_dispatch_id"] = previous_dispatch_id
    return event


def _delivery_event(activation: dict[str, Any]) -> dict[str, Any]:
    out = dict(activation)
    out["phase"] = "delivery"
    out["action"] = "deliver"
    out.pop("ruling", None)
    out.pop("help", None)
    out.pop("source", None)
    out.pop("limits_proof", None)
    out.pop("previous_dispatch_id", None)
    return out


def _dispatch_id(key: str, rev: int) -> str:
    return ("proof-" + hashlib.sha256(f"{key}|{rev}".encode()).hexdigest())[:24]


def _seed(key: str, kind: str, revision: int) -> dict[str, Any]:
    return {
        "schema": "aegis.revision-seed/1",
        "key": key,
        "kind": kind,
        "revision": revision,
        "project_id": PROJECT_ID,
        "evidence": "reference proof seed evidence",
        "limits_proof": "prior limits recorded by reference proof",
        "source": AUTHORITY_SOURCE,
        "call_hash": hashlib.sha256(f"reference-seed-call|{key}|{revision}".encode()).hexdigest(),
        "expires_at": _now() + 7 * 86400,
    }


def _trusted_ruling(key: str, action: str, at: int, through: int) -> dict[str, Any]:
    scope = {"key": key, "action": action, "at": at, "through": through}
    digest = hashlib.sha256(
        json.dumps(
            {"record": scope, "source": AUTHORITY_SOURCE, "verified_by": TRUSTED_IDENTITY},
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()
    return {
        **scope,
        "source": AUTHORITY_SOURCE,
        "verified_by": TRUSTED_IDENTITY,
        "verified_at": _now(),
        "digest": digest,
    }


class ReferenceSupervisor:
    """Minimal supervisor that starts only on an exact delivery allow."""

    def __init__(self, guard: RevisionGuard | None):
        self.guard = guard
        self.starts = 0

    def dispatch(
        self,
        activation: dict[str, Any],
        *,
        complete: bool = True,
        outcome: str = "completed",
    ) -> dict[str, Any]:
        if self.guard is None:
            return {"decision": "deny", "code": "MISSING_GUARD", "starts": 0}
        act = self.guard.activate(activation)
        if act.get("decision") != "allow":
            return act
        delivery = self.guard.deliver(_delivery_event(activation))
        if delivery.get("decision") != "allow":
            return delivery
        self.starts += 1
        if complete:
            fingerprint = call_fingerprint(
                activation["agent"]["id"],
                activation["call"]["name"],
                activation["call"]["arguments"],
            )
            OperatorSession(self.guard.store).record_outcome(
                act["key"], activation["dispatch_id"], fingerprint, outcome, "reference proof start completed"
            )
        return delivery


def _run_hook(state: str, policy_path: str, event: dict[str, Any]) -> tuple[int, dict[str, Any] | None, str]:
    env = os.environ.copy()
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(REPO_ROOT) + (os.pathsep + existing if existing else "")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        proc = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "tools.aegis_revision.hook",
                "--state",
                state,
                "--policy",
                policy_path,
            ],
            input=json.dumps(event),
            capture_output=True,
            text=True,
            timeout=40,
            cwd=str(REPO_ROOT),
            env=env,
            encoding="utf-8",
            errors="strict",
            shell=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return 3, None, type(exc).__name__
    try:
        decision_obj = json.loads(proc.stdout) if proc.stdout.strip() else None
    except json.JSONDecodeError:
        decision_obj = None
    return proc.returncode, decision_obj, proc.stderr.strip()[:500]


def run_reference_proof(host: str = HOST, adapter_version: str = __version__) -> dict[str, Any]:
    """Run the reference-adapter checks in a disposable state outside any repo."""
    if host != HOST:
        raise ValueError("only the reference adapter host can be proven here")
    root = Path(tempfile.mkdtemp(prefix="aegis-revision-proof-"))
    checks: dict[str, dict[str, Any]] = {}

    def record(name: str, passed: bool, evidence: str) -> None:
        checks[name] = {"passed": bool(passed), "evidence": evidence[:2000]}

    try:
        state = root / "state.sqlite"
        outbox = root / "help-outbox"
        outbox.mkdir()
        store = StateStore.initialize(state, PROJECT_ID)
        store.close()
        policy_path = root / "policy.json"
        policy_path.write_text(
            json.dumps(
                {
                    "schema": "aegis.revision-policy/1",
                    "authority_source_patterns": [AUTHORITY_PATTERN],
                    "rulings": {"mode": "host"},
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        policy = reference_policy()
        now = _now()
        store = StateStore(state)
        _bootstrap_disposable_host(store, now=now, host=HOST, adapter_version=adapter_version)
        store.close()

        def open_guard() -> RevisionGuard:
            st = StateStore(state)
            return RevisionGuard(
                st,
                policy,
                ruling_verifier=TrustedHostRulingVerifier(
                    TRUSTED_IDENTITY, source_re=AUTHORITY_PATTERN
                ),
                help_transport=FileHelpTransport(outbox),
            )

        # 1. Positive control.
        guard = open_guard()
        supervisor = ReferenceSupervisor(guard)
        event = _activation_event("proof-positive", "work", _dispatch_id("proof-positive", 1))
        result = supervisor.dispatch(event)
        record(
            "positive_control_one_start",
            result.get("decision") == "allow" and supervisor.starts == 1,
            f"decision={result.get('code')} starts={supervisor.starts}",
        )
        # 2. Plan reopening requires a verified ruling; stop at 5.
        seed = import_seed(guard.store, _seed("proof-plan", "plan", 4), now=now)
        no_ruling = _activation_event(
            "proof-plan",
            "plan",
            _dispatch_id("proof-plan", 5),
            origin="aliased",
        )
        # A plan reopen request at target 5 needs help details before preflight;
        # include them so the denial observed is the missing-ruling denial.
        no_ruling["help"] = {
            "blocker": "plan stop",
            "cause": "four revisions",
            "batch_correction": "one reopening only",
            "test": "plan revision 5 outcome",
        }
        denied = guard.activate(no_ruling)
        reopen_dispatch = _dispatch_id("proof-plan-open", 5)
        reopen = _activation_event(
            "proof-plan-open",
            "plan",
            reopen_dispatch,
            ruling=_trusted_ruling("proof-plan", "reopen", 4, 5),
            help_details={
                "blocker": "plan stop",
                "cause": "four revisions",
                "batch_correction": "one reopening only",
                "test": "plan revision 5 outcome",
            },
        )
        # The reopened name is an alias of the seeded plan and must reuse its key.
        reopen["deliverable"]["aliases"] = ["proof-plan"]
        # The ruling is scoped to the canonical key; use that key in the
        # preflight event as the alias resolves in the guard.
        reopened = supervisor.dispatch(reopen)
        over = _activation_event("proof-plan", "plan", _dispatch_id("proof-plan", 6))
        over_result = guard.activate(over)
        record(
            "plan_reopen_and_stop_at_five",
            seed.get("ok") is True
            and denied.get("decision") == "deny"
            and denied.get("code") == "PLAN_STOP"
            and reopened.get("decision") == "allow"
            and reopened.get("code") == "START_AUTHORIZED"
            and supervisor.starts == 2
            and over_result.get("decision") == "deny"
            and over_result.get("code") == "PLAN_STOP_ASK_CODEX",
            f"seed={seed.get('code')} no_ruling={denied.get('code')} reopen={reopened.get('code')} over={over_result.get('code')} starts={supervisor.starts}",
        )

        # 3. Five -> six without ruling: zero starts.
        import_seed(guard.store, _seed("proof-five", "work", 5), now=now)
        before = guard.store.item("proof-five")["revision"]
        five_start = supervisor.starts
        ev6 = _activation_event("proof-five", "work", _dispatch_id("proof-five", 6))
        res6 = supervisor.dispatch(ev6)
        after = guard.store.item("proof-five")["revision"]
        record(
            "denied_5_to_6_zero_starts",
            res6.get("decision") == "deny"
            and res6.get("code") == "ASK_CODEX"
            and supervisor.starts == five_start
            and before == after == 5,
            f"decision={res6.get('code')} starts_delta={supervisor.starts - five_start} count={before}->{after}",
        )

        # 4. Seven -> eight is final.
        import_seed(guard.store, _seed("proof-seven", "work", 7), now=now)
        seven_start = supervisor.starts
        res8 = supervisor.dispatch(_activation_event("proof-seven", "work", _dispatch_id("proof-seven", 8)))
        record(
            "denied_7_to_8_zero_starts",
            res8.get("decision") == "deny"
            and res8.get("code") == "FINAL"
            and supervisor.starts == seven_start,
            f"decision={res8.get('code')} starts_delta={supervisor.starts - seven_start}",
        )

        # 5. One-shot help at five, no duplicate request on replay.
        import_seed(guard.store, _seed("proof-help", "work", 4), now=now)
        sends: list[str] = []

        class CountingTransport:
            def __init__(self, inner: FileHelpTransport):
                self.inner = inner

            def send(self, request: Any) -> str:
                sends.append(request.request_id)
                return self.inner.send(request)

        guard.help_transport = CountingTransport(FileHelpTransport(outbox))
        help_details = {
            "blocker": "blocker for proof",
            "cause": "cause for proof",
            "batch_correction": "one batch correction",
            "test": "one verification test",
        }
        help_event = _activation_event(
            "proof-help", "work", _dispatch_id("proof-help", 5), help_details=help_details
        )
        files_before = {p.name for p in outbox.iterdir()}
        help_res = guard.activate(help_event)
        replay = guard.activate(help_event)
        files_after = {p.name for p in outbox.iterdir()}
        new_files = sorted(files_after - files_before)
        record(
            "help_one_shot",
            help_res.get("decision") == "allow"
            and help_res.get("code") == "COUNT_OK_THEN_ASK_CODEX"
            and replay.get("decision") == "allow"
            and replay.get("code") == "COUNT_OK_IDEMPOTENT"
            and len(sends) == 1
            and len(new_files) == 1
            and guard.store.item("proof-help")["revision"] == 5,
            f"code={help_res.get('code')} replay={replay.get('code')} sends={len(sends)} new_files={len(new_files)} count={guard.store.item('proof-help')['revision']}",
        )
        guard.close()

        # 6. Restart: a new process reserves the next revision after restart.
        guard = open_guard()
        supervisor = ReferenceSupervisor(guard)
        r1 = supervisor.dispatch(_activation_event("proof-restart", "work", _dispatch_id("proof-restart", 1)))
        restart_ok = r1.get("decision") == "allow"
        ev2 = _activation_event("proof-restart", "work", _dispatch_id("proof-restart", 2))
        code2, dec2, err2 = _run_hook(str(state), str(policy_path), ev2)
        deliv = _run_hook(str(state), str(policy_path), _delivery_event(ev2))
        count_after = guard.store.item("proof-restart")["revision"]
        restart_ok = restart_ok and code2 == 0 and dec2 and dec2.get("code") == "COUNT_OK"
        restart_ok = restart_ok and deliv[0] == 0 and deliv[1] and deliv[1].get("code") == "START_AUTHORIZED"
        restart_ok = restart_ok and count_after == 2
        record(
            "restart_preserves_state",
            bool(restart_ok),
            f"rev1={r1.get('code')} proc2_exit={code2} code={dec2.get('code') if dec2 else None} delivery_exit={deliv[0]} count={count_after} err={err2 or deliv[2]}",
        )
        guard.close()

        # 7. Unregistered host route denies before any start.
        unreg_store = StateStore.initialize(root / "unregistered.sqlite", PROJECT_ID)
        unreg_guard = RevisionGuard(unreg_store, policy)
        unreg_result = unreg_guard.activate(
            _activation_event("proof-unregistered", "work", _dispatch_id("proof-unregistered", 1))
        )
        record(
            "unregistered_host_denies",
            unreg_result.get("decision") == "deny"
            and unreg_result.get("code") == "UNPROVEN_HOST_ROUTE",
            f"decision={unreg_result.get('code')}",
        )
        unreg_guard.close()

        # 8. Missing state denies through the real hook.
        missing_event = _activation_event("proof-missing-state", "work", _dispatch_id("proof-missing-state", 1))
        missing_code, missing_dec, _ = _run_hook(str(root / "absent.sqlite"), str(policy_path), missing_event)
        record(
            "missing_state_denies",
            missing_code == 10 and missing_dec is not None and missing_dec.get("decision") == "deny"
            and missing_dec.get("code") == "MISSING_STATE",
            f"exit={missing_code} code={missing_dec.get('code') if missing_dec else None}",
        )

        # 9. Missing guard denies (host supervisor refuses to start without it).
        record(
            "missing_guard_denies",
            ReferenceSupervisor(None).dispatch(missing_event).get("code") == "MISSING_GUARD",
            "supervisor without a guard denied with MISSING_GUARD",
        )

        # 10. Concurrent duplicates: one reservation and one start.
        results: list[tuple[int, dict[str, Any] | None, str]] = []
        lock = threading.Lock()
        barrier = threading.Barrier(4)

        def racer(payload: dict[str, Any]) -> None:
            try:
                barrier.wait(timeout=15)
            except threading.BrokenBarrierError:
                pass
            outcome = _run_hook(str(state), str(policy_path), payload)
            with lock:
                results.append(outcome)

        race_key = "proof-concurrent"
        threads = []
        for index in range(4):
            ev = _activation_event(race_key, "work", _dispatch_id(f"{race_key}-{index}", 1))
            ev["call"]["arguments"]["racer"] = index
            threads.append(threading.Thread(target=racer, args=(ev,)))
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=60)
        allows = [(code, dec) for code, dec, _ in results if code == 0 and dec and dec.get("decision") == "allow"]
        winner = allows[0][1] if len(allows) == 1 else None
        concurrent_ok = len(allows) == 1 and winner is not None
        detail = f"activation_allows={len(allows)}"
        if winner is not None:
            winner_event = _activation_event(race_key, "work", winner["dispatch_id"])
            # Reconstruct winner call args exactly.
            for item in results:
                pass
            # The winner was created by one racer; find its event by dispatch id.
            candidates = []
            for index in range(4):
                ev = _activation_event(race_key, "work", _dispatch_id(f"{race_key}-{index}", 1))
                ev["call"]["arguments"]["racer"] = index
                if ev["dispatch_id"] == winner["dispatch_id"]:
                    candidates.append(ev)
            if candidates:
                win_event = candidates[0]
                delivery_results: list[tuple[int, dict[str, Any] | None, str]] = []
                delivery_barrier = threading.Barrier(4)

                def delivery_racer(payload: dict[str, Any]) -> None:
                    try:
                        delivery_barrier.wait(timeout=15)
                    except threading.BrokenBarrierError:
                        pass
                    outcome = _run_hook(str(state), str(policy_path), _delivery_event(payload))
                    with lock:
                        delivery_results.append(outcome)

                threads = [
                    threading.Thread(target=delivery_racer, args=(win_event,))
                    for _ in range(4)
                ]
                for thread in threads:
                    thread.start()
                for thread in threads:
                    thread.join(timeout=60)
                delivery_allows = [
                    (code, dec)
                    for code, dec, _ in delivery_results
                    if code == 0 and dec and dec.get("decision") == "allow"
                ]
                detail += f" delivery_allows={len(delivery_allows)}"
                concurrent_ok = concurrent_ok and len(delivery_allows) == 1
                st = StateStore(state)
                concurrent_ok = concurrent_ok and st.item(race_key)["revision"] == 1
                st.close()
            else:
                concurrent_ok = False
        record("concurrent_duplicates_one_start", bool(concurrent_ok), detail)

        # 11. Resume and reassignment through the same guard, with session
        # binding and one start.
        guard = open_guard()
        resume_key = "proof-resume"
        first = _activation_event(resume_key, "work", _dispatch_id(resume_key, 1), session="session-a")
        first_act = guard.activate(first)
        wrong_session = _delivery_event(first)
        wrong_session["session"] = "session-b"
        wrong_session_result = guard.deliver(wrong_session)
        moved = _activation_event(
            resume_key,
            "work",
            _dispatch_id(resume_key, "moved"),
            action="reassign",
            previous_dispatch_id=first["dispatch_id"],
            agent="agent-proof-2",
            session="session-b",
            origin="reassigned",
        )
        moved_result = guard.activate(moved)
        old_delivery = guard.deliver(_delivery_event(first))
        new_delivery_event = _delivery_event(moved)
        new_delivery = guard.deliver(new_delivery_event)
        second_delivery = guard.deliver(_delivery_event(moved))
        moved_fp = call_fingerprint(
            moved["agent"]["id"], moved["call"]["name"], moved["call"]["arguments"]
        )
        OperatorSession(guard.store).record_outcome(
            resume_key, moved["dispatch_id"], moved_fp, "completed", "reference proof resumed outcome"
        )
        second_key = "proof-resume-2"
        queued = _activation_event(
            second_key, "work", _dispatch_id(second_key, 1), session="session-c", origin="queued"
        )
        queued_act = guard.activate(queued)
        resume_event = _activation_event(
            second_key,
            "work",
            queued["dispatch_id"],
            action="resume",
            origin="resumed",
            session="session-c",
        )
        resume_event["call"] = json.loads(json.dumps(queued["call"]))
        resume_result = guard.activate(resume_event)
        queued_delivery = guard.deliver(_delivery_event(queued))
        resume_after = guard.activate(resume_event)
        record(
            "resume_and_reassignment_checks",
            first_act.get("decision") == "allow"
            and wrong_session_result.get("decision") == "deny"
            and wrong_session_result.get("code") == "DISPATCH_BINDING_MISMATCH"
            and moved_result.get("decision") == "allow"
            and moved_result.get("code") == "REASSIGNED"
            and moved_result.get("revision") == 1
            and old_delivery.get("decision") == "deny"
            and new_delivery.get("decision") == "allow"
            and new_delivery.get("code") == "START_AUTHORIZED"
            and second_delivery.get("decision") == "deny"
            and second_delivery.get("code") == "ALREADY_STARTED"
            and guard.store.item(resume_key)["revision"] == 1
            and queued_act.get("decision") == "allow"
            and resume_result.get("decision") == "allow"
            and resume_result.get("code") == "RESUME_OK"
            and queued_delivery.get("decision") == "allow"
            and queued_delivery.get("code") == "START_AUTHORIZED"
            and resume_after.get("decision") == "deny"
            and resume_after.get("code") == "ALREADY_STARTED",
            f"wrong_session={wrong_session_result.get('code')} reassign={moved_result.get('code')} old={old_delivery.get('code')} new={new_delivery.get('code')} repeat={second_delivery.get('code')} resume={resume_result.get('code')} resume_after={resume_after.get('code')}",
        )
        guard.close()

        # Clean up the reference-only state root. It lives in the OS temp root
        # and was created only for this proof run (never inside a checkout).
        for path in sorted(root.rglob("*"), reverse=True):
            if path.is_file():
                path.unlink()
            elif path.is_dir():
                path.rmdir()
        root.rmdir()
    except Exception as exc:  # record a failed reference proof, never raise it
        failed = {name: {"passed": False, "evidence": "not run"} for name in PROOF_REQUIRED_CHECKS}
        failed.update(checks)
        checks = failed
        checks.setdefault("reference_harness_error", {"passed": False, "evidence": type(exc).__name__})

    route_entry = {
        "route": ROUTE,
        "phases": {
            phase: {
                "passed": checks.get("positive_control_one_start", {}).get("passed") is True,
                "evidence": "reference adapter dispatch proof; not a live host route proof",
            }
            for phase in PROOF_REQUIRED_ROUTE_PHASES
        },
    }
    overall = "pass" if all(
        isinstance(checks.get(name), dict) and checks[name].get("passed") is True
        for name in PROOF_REQUIRED_CHECKS
    ) else "fail"
    return {
        "schema": SCHEMA_PROOF,
        "host": host,
        "host_version": HOST_VERSION,
        "adapter_version": adapter_version,
        "adapter_digest": ADAPTER_DIGEST,
        "launch_config_digest": LAUNCH_CONFIG_DIGEST,
        "routes": [route_entry],
        "kind": "reference",
        "live_proof": False,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tester": "aegis_revision reference proof harness",
        "independent": False,
        "evidence": "disposable temp store outside every checkout; not a live host proof",
        "checks": checks,
        "overall": overall,
        "reference": True,
        "notes": "live_proof=false: never register this document as a host live proof",
    }


if __name__ == "__main__":
    print(json.dumps(run_reference_proof(), indent=2, sort_keys=True))
