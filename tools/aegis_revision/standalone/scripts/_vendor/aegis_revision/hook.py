"""Agent-callable, fail-closed dispatch hook for automatic revision enforcement.

One canonical revision event is read from standard input. The hook can only
check activation or delivery; it has no command that imports counts, registers
proof, writes rulings by hand or resets state. Exit codes: 0 allow, 10 deny,
2 usage error, 3 internal/policy/state error. Every non-zero exit is a deny.

Run as: python -P -m tools.aegis_revision.hook --state S --policy P
       [--help-outbox DIR]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .core import RevisionGuard, decision
from .help import FileHelpTransport, HelpError
from .policy import Policy, PolicyError
from .store import StateStore, StoreError


MAX_INPUT = 9 * 1024 * 1024


def _emit(decision_obj: dict[str, Any], code: int) -> int:
    sys.stdout.write(json.dumps(decision_obj, ensure_ascii=False, sort_keys=True) + "\n")
    sys.stdout.flush()
    return code


def _error(message: str, code: str = "ERROR") -> int:
    sys.stderr.write(json.dumps({"error": code, "message": message}, ensure_ascii=False) + "\n")
    sys.stderr.flush()
    return 3


def evaluate(
    event: Any,
    *,
    state: str,
    policy_path: str,
    help_outbox: str | None = None,
) -> tuple[dict[str, Any], int]:
    """Evaluate one event against an existing store and policy."""
    try:
        policy = Policy.load(Path(policy_path))
    except PolicyError as exc:
        return (
            decision(allow=False, code="BAD_POLICY", reason=str(exc)),
            10,
        )
    try:
        store = StateStore(state)
    except StoreError as exc:
        code = "MISSING_STATE" if str(exc) == "NO_STORE" else "BAD_STATE"
        return (
            decision(allow=False, code=code, reason="the state store is unavailable; no start"),
            10,
        )
    transport = None
    if help_outbox:
        try:
            transport = FileHelpTransport(help_outbox)
        except HelpError:
            transport = None
    guard = RevisionGuard(store, policy, help_transport=transport)
    try:
        if isinstance(event, dict) and event.get("phase") == "delivery":
            result = guard.deliver(event)
        else:
            result = guard.activate(event)
    except Exception as exc:  # fail closed on any unexpected guard error
        result = decision(
            allow=False,
            code="GUARD_ERROR",
            reason="the guard failed closed; no start is permitted",
            detail=type(exc).__name__,
        )
    finally:
        guard.close()
    allow = result.get("decision") == "allow"
    return result, 0 if allow else 10


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.aegis_revision.hook",
        description="Aegis automatic revision-enforcement dispatch hook (fail closed).",
    )
    parser.add_argument("--state", required=True)
    parser.add_argument("--policy", required=True)
    parser.add_argument("--help-outbox")
    parser.add_argument("--version", action="store_true")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2
    if args.version:
        sys.stdout.write(__version__ + "\n")
        return 0
    try:
        raw = sys.stdin.buffer.read(MAX_INPUT + 1)
    except OSError as exc:
        return _error(f"cannot read event: {type(exc).__name__}", "READ_ERROR")
    if not raw or len(raw) > MAX_INPUT:
        return _error("event is empty or too large", "BAD_EVENT")
    try:
        text = raw.decode("utf-8", errors="strict")
        if "\x00" in text:
            raise ValueError("NUL")
        event = json.loads(text)
    except (UnicodeDecodeError, ValueError, json.JSONDecodeError) as exc:
        return _error(f"event is not valid JSON: {type(exc).__name__}", "BAD_EVENT")
    if not isinstance(event, dict):
        return _error("event must be a JSON object", "BAD_EVENT")
    result, code = evaluate(
        event,
        state=args.state,
        policy_path=args.policy,
        help_outbox=args.help_outbox,
    )
    return _emit(result, code)


if __name__ == "__main__":
    raise SystemExit(main())
