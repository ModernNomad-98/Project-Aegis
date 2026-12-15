"""Executable host adapter: a subprocess supervisor launch path.

A host that can route its agent-process launches through one supervisor can use
this adapter. It translates the host dispatch request into canonical revision
events, applies an explicit route map, checks activation and delivery through
the agent-callable hook/guard, and starts the child process only after an exact
delivery allow. A denial never creates the child process.

This is a real executable adapter pattern, not a named host's live proof. A
host wiring it must be independently live-proven for the exact route bindings
before claiming enforcement.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .core import call_fingerprint
from .hook import evaluate as hook_evaluate
from .operator import OperatorSession
from .store import StateStore


ADAPTER_SCHEMA = "aegis.host-dispatch/1"
HOST_ID = "subprocess-supervisor"
HOST_VERSION = "supervisor-1"
ADAPTER_VERSION = __version__
ROUTE_MAP: dict[str, dict[str, set[str]]] = {
    "subprocess.dispatch": {
        "phases": {"activation", "delivery", "run"},
        "origins": {
            "direct",
            "issue-only",
            "nested",
            "reassigned",
            "aliased",
            "queued",
            "resumed",
            "handoff",
        },
    },
}
ORIGINS = ROUTE_MAP["subprocess.dispatch"]["origins"]


class AdapterError(ValueError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def translate_request(request: Any) -> list[dict[str, Any]]:
    """Translate one host dispatch request into canonical event(s).

    Returns one event for phase activation, one delivery event for phase
    delivery, and [activation, delivery] for phase run. Raises AdapterError for
    any unmapped route, unsupported origin/phase or malformed field.
    """
    if not isinstance(request, dict):
        raise AdapterError("BAD_REQUEST")
    allowed = {
        "schema", "phase", "route", "project_id", "harness", "work_order",
        "dispatch_id", "agent_id", "session", "call", "note",
    }
    if set(request) - allowed or request.get("schema") != ADAPTER_SCHEMA:
        raise AdapterError("BAD_REQUEST")
    project_id = request.get("project_id")
    if not isinstance(project_id, str) or not project_id:
        raise AdapterError("BAD_PROJECT_ID")
    phase = request.get("phase")
    route = request.get("route")
    if route not in ROUTE_MAP:
        raise AdapterError("UNMAPPED_ROUTE")
    if phase not in ROUTE_MAP[route]["phases"]:
        raise AdapterError("UNSUPPORTED_PHASE")
    work = request.get("work_order")
    if not isinstance(work, dict):
        raise AdapterError("BAD_WORK_ORDER")
    allowed_work = {
        "key", "kind", "origin", "action", "aliases", "source",
        "limits_proof", "ruling", "help", "expires_at",
        "previous_dispatch_id",
    }
    if set(work) - allowed_work:
        raise AdapterError("BAD_WORK_ORDER")
    origin = work.get("origin")
    if origin not in ROUTE_MAP[route]["origins"]:
        raise AdapterError("UNSUPPORTED_ORIGIN")
    action = work.get("action", "revise")
    allowed_actions = {"revise", "resume", "reassign", "handoff"}
    if action not in allowed_actions:
        raise AdapterError("BAD_ACTION")
    dispatch_id = request.get("dispatch_id")
    agent_id = request.get("agent_id")
    session = request.get("session")
    call = request.get("call")
    harness = request.get("harness")
    for name, value in (("dispatch_id", dispatch_id), ("agent_id", agent_id), ("session", session)):
        if not isinstance(value, str) or not value:
            raise AdapterError("BAD_" + name.upper())
    if not isinstance(call, dict) or set(call) != {"name", "arguments"}:
        raise AdapterError("BAD_CALL")
    if not isinstance(harness, dict) or not all(
        isinstance(harness.get(field), str) and harness.get(field)
        for field in (
            "host",
            "host_version",
            "adapter_version",
            "adapter_digest",
            "route",
            "launch_config_digest",
        )
    ):
        raise AdapterError("BAD_HARNESS")
    if harness["route"] != route:
        raise AdapterError("ROUTE_HARNESS_MISMATCH")

    deliverable: dict[str, Any] = {"key": work.get("key"), "kind": work.get("kind")}
    if "aliases" in work:
        deliverable["aliases"] = work["aliases"]
    activation: dict[str, Any] = {
        "schema": "aegis.revision-event/1",
        "phase": "activation",
        "origin": origin,
        "action": action,
        "dispatch_id": dispatch_id,
        "project_id": project_id,
        "deliverable": deliverable,
        "agent": {"id": agent_id},
        "session": session,
        "call": call,
        "harness": harness,
    }
    for field in ("source", "limits_proof", "ruling", "help", "expires_at", "previous_dispatch_id"):
        if field in work:
            activation[field] = work[field]
    if phase == "activation":
        return [activation]
    delivery = {
        **{k: activation[k] for k in (
            "schema", "origin", "dispatch_id", "project_id", "deliverable", "agent", "session", "call", "harness"
        )},
        "phase": "delivery",
        "action": "deliver",
    }
    if phase == "delivery":
        return [delivery]
    # phase == "run": a new revision (or resume/reassign) followed by delivery.
    return [activation, delivery]


def _deny(code: str, reason: str) -> dict[str, Any]:
    return {
        "schema": "aegis.revision-decision/1",
        "decision": "deny",
        "code": code,
        "reason": reason,
    }


def dispatch(
    request: Any,
    *,
    state: str,
    policy_path: str,
    help_outbox: str | None = None,
    command: list[str] | None = None,
    record_outcome: bool = False,
) -> tuple[dict[str, Any], int]:
    """Gate one dispatch. Returns (decision, exit_code).

    The child process is created only after the delivery decision is allow and
    a command was supplied. A deny/error never creates the child.
    """
    try:
        events = translate_request(request)
    except AdapterError as exc:
        return _deny(exc.code, "host dispatch request is not mapped; no start"), 10
    activation = events[0]
    phase = request.get("phase")
    if phase in ("activation", "run"):
        act_decision, act_code = hook_evaluate(
            activation,
            state=state,
            policy_path=policy_path,
            help_outbox=help_outbox,
        )
        if act_decision.get("decision") != "allow":
            return act_decision, 10
        if phase == "activation":
            return act_decision, 0
        delivery_event = events[1]
    else:
        act_decision = None
        delivery_event = events[0]
    delivery_decision, delivery_code = hook_evaluate(
        delivery_event,
        state=state,
        policy_path=policy_path,
        help_outbox=help_outbox,
    )
    if delivery_decision.get("decision") != "allow":
        return delivery_decision, 10
    started = False
    child_exit: int | None = None
    if command:
        if not isinstance(command, list) or not command or not all(isinstance(c, str) for c in command):
            return _deny("BAD_COMMAND", "the supervisor command must be an argument list"), 2
        try:
            completed = subprocess.run(command, shell=False)
        except OSError as exc:
            # The gate allowed delivery but no child process exists. Report a
            # deny-shaped result so a host cannot mistake it for a started run;
            # the permit stays started and must be reconciled by the operator.
            return {
                **_deny(
                    "CHILD_SPAWN_FAILED",
                    "the gate allowed delivery but the child process could not be started",
                ),
                "started": False,
                "child_error": type(exc).__name__,
                "gate_decision": delivery_decision.get("decision"),
                "key": delivery_decision.get("key"),
                "revision": delivery_decision.get("revision"),
                "dispatch_id": delivery_decision.get("dispatch_id"),
            }, 3
        started = True
        child_exit = completed.returncode
    result = dict(delivery_decision)
    result["started"] = started
    if child_exit is not None:
        result["child_exit"] = child_exit
    if started and record_outcome:
        try:
            store = StateStore(state)
            try:
                fingerprint = call_fingerprint(
                    activation["agent"]["id"],
                    activation["call"]["name"],
                    activation["call"]["arguments"],
                )
                outcome = "completed" if child_exit == 0 else "failed"
                receipt = f"supervisor launch observed child exit {child_exit}"
                outcome_result = OperatorSession(store).record_outcome(
                    delivery_decision["key"],
                    activation["dispatch_id"],
                    fingerprint,
                    outcome,
                    receipt,
                )
                result["outcome"] = outcome_result.get("code")
            finally:
                store.close()
        except Exception as exc:  # the child already started; report without rollback
            result["outcome"] = "OUTCOME_RECORD_FAILED"
            result["outcome_error"] = type(exc).__name__
    if child_exit is not None and child_exit != 0:
        return result, 1
    return result, 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.aegis_revision.adapter",
        description=(
            "Subprocess-supervisor host adapter: gate activation and delivery, "
            "then launch the child agent command only on an exact allow."
        ),
    )
    parser.add_argument("--state", required=True)
    parser.add_argument("--policy", required=True)
    parser.add_argument("--request", required=True, help="host dispatch request JSON path, or - for stdin")
    parser.add_argument("--help-outbox")
    parser.add_argument("--record-outcome", action="store_true")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2
    command = list(args.command)
    if command and command[0] == "--":
        command = command[1:]
    if command and not args.request:
        return 2
    try:
        if args.request == "-":
            raw = sys.stdin.buffer.read(2 * 1024 * 1024 + 1)
            if len(raw) > 2 * 1024 * 1024:
                raise ValueError("request too large")
            request = json.loads(raw.decode("utf-8"))
        else:
            request = json.loads(Path(args.request).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        sys.stderr.write(json.dumps({"error": "BAD_REQUEST", "message": type(exc).__name__}) + "\n")
        return 2
    result, code = dispatch(
        request,
        state=args.state,
        policy_path=args.policy,
        help_outbox=args.help_outbox,
        command=command or None,
        record_outcome=args.record_outcome,
    )
    sys.stdout.write(json.dumps(result, ensure_ascii=False, sort_keys=True) + "\n")
    sys.stdout.flush()
    return code


if __name__ == "__main__":
    raise SystemExit(main())
