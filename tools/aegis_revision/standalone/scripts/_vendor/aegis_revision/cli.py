"""Operator command-line interface for automatic revision enforcement.

Operator commands (init-state, import-seed, register-proof, outcome, revoke,
install, upgrade, proof) are intentionally separate from the agent-callable
dispatch hook (tools.aegis_revision.hook). The host operator must keep these
commands away from agents; the hook cannot invoke them.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .admin import import_seed, register_proof
from .install import InstallError, doctor, install_repo
from .operator import OperatorSession
from .policy import Policy, PolicyError
from .store import StateStore, StoreError


def _print(value: Any) -> None:
    sys.stdout.write(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def _fail(code: str, message: str, **extra: Any) -> int:
    payload = {"ok": False, "code": code, "message": message}
    payload.update(extra)
    _print(payload)
    return 1


def _open(path: str) -> StateStore | None:
    try:
        return StateStore(path)
    except StoreError as exc:
        return None


def _load_json_arg(path: str) -> Any:
    if path == "-":
        raw = sys.stdin.buffer.read(2 * 1024 * 1024 + 1)
        if len(raw) > 2 * 1024 * 1024:
            raise ValueError("input too large")
        return json.loads(raw.decode("utf-8"))
    return json.loads(Path(path).read_text(encoding="utf-8"))


def cmd_init(args: argparse.Namespace) -> int:
    try:
        store = StateStore.initialize(args.state, args.project_id)
    except StoreError as exc:
        return _fail(str(exc), "state was not created; an existing store is never reset")
    project_id = store.project_id
    store.close()
    _print(
        {
            "ok": True,
            "code": "STATE_INITIALIZED",
            "state": str(Path(args.state).resolve()),
            "project_id": project_id,
            "schema_version": 1,
        }
    )
    return 0


def cmd_import_seed(args: argparse.Namespace) -> int:
    store = _open(args.state)
    if store is None:
        return _fail("MISSING_STATE", "state store is missing or invalid")
    try:
        seed = _load_json_arg(args.seed)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        store.close()
        return _fail("BAD_SEED", f"cannot read seed: {type(exc).__name__}")
    result = import_seed(store, seed)
    store.close()
    _print(result)
    return 0 if result.get("ok") else 1


def cmd_register_proof(args: argparse.Namespace) -> int:
    store = _open(args.state)
    if store is None:
        return _fail("MISSING_STATE", "state store is missing or invalid")
    try:
        proof = _load_json_arg(args.proof)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        store.close()
        return _fail("BAD_PROOF", f"cannot read proof: {type(exc).__name__}")
    result = register_proof(store, proof, ttl_seconds=args.ttl_seconds)
    store.close()
    _print(result)
    return 0 if result.get("ok") else 1


def cmd_outcome(args: argparse.Namespace) -> int:
    store = _open(args.state)
    if store is None:
        return _fail("MISSING_STATE", "state store is missing or invalid")
    if args.receipt_file:
        try:
            receipt = Path(args.receipt_file).read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            store.close()
            return _fail("BAD_RECEIPT", f"cannot read receipt: {type(exc).__name__}")
    else:
        receipt = args.receipt or ""
    session = OperatorSession(store)
    result = session.record_outcome(args.key, args.dispatch_id, args.fingerprint, args.outcome, receipt)
    store.close()
    _print(result)
    return 0 if result.get("decision") == "allow" else 1


def cmd_revoke(args: argparse.Namespace) -> int:
    store = _open(args.state)
    if store is None:
        return _fail("MISSING_STATE", "state store is missing or invalid")
    session = OperatorSession(store)
    result = session.revoke(args.key, args.dispatch_id, args.reason)
    store.close()
    _print(result)
    return 0 if result.get("decision") == "allow" else 1


def cmd_status(args: argparse.Namespace) -> int:
    store = _open(args.state)
    if store is None:
        return _fail("MISSING_STATE", "state store is missing or invalid")
    try:
        out: dict[str, Any] = {"schema_version": 1, "items": [], "hosts": [], "rulings": 0}
        for item in store.items():
            if args.key and item["key"] != args.key:
                continue
            permit = None
            if item["active_revision"] is not None:
                row = store.conn.execute(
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
                        "host_version": row["host_version"],
                        "route": row["route"],
                        "expires_at": row["expires_at"],
                    }
            help_row = store.conn.execute(
                "SELECT * FROM help WHERE key=? ORDER BY revision DESC LIMIT 1", (item["key"],)
            ).fetchone()
            help_info = None
            if help_row is not None:
                help_info = {
                    "revision": help_row["revision"],
                    "request_id": help_row["request_id"],
                    "delivery_state": help_row["delivery_state"],
                    "anchor": help_row["delivery_anchor"],
                }
            out["items"].append(
                {
                    "key": item["key"],
                    "kind": item["kind"],
                    "revision": item["revision"],
                    "frozen": bool(item["frozen"]),
                    "active": permit,
                    "help": help_info,
                }
            )
        out["hosts"] = [
            dict(row)
            for row in store.conn.execute(
                "SELECT host, host_version, adapter_version, adapter_digest, route, "
                "launch_config_digest, verified_at, expires_at FROM hosts ORDER BY host, route"
            ).fetchall()
        ]
        out["rulings"] = store.conn.execute("SELECT COUNT(*) FROM rulings").fetchone()[0]
        latest_audit = store.conn.execute(
            "SELECT at,key,revision,action FROM audit ORDER BY id DESC LIMIT 20"
        ).fetchall()
        out["recent_audit"] = [dict(row) for row in latest_audit]
        _print(out)
        return 0
    finally:
        store.close()


def cmd_install(args: argparse.Namespace) -> int:
    patterns = None
    if args.authority_source_regex:
        patterns = list(args.authority_source_regex)
    try:
        result = install_repo(
            args.repo,
            authority_regexes=patterns,
            include_skill=True if getattr(args, "with_skill", False) else None,
        )
    except InstallError as exc:
        return _fail("INSTALL_FAILED", str(exc))
    except OSError as exc:
        return _fail("INSTALL_FAILED", f"filesystem error: {type(exc).__name__}")
    _print(result)
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    ok, findings = doctor(args.repo)
    for line in findings:
        print(line)
    if ok:
        print("OK: rule block, policy, installed files and manifest verified; state is not created by install")
        return 0
    return 1


def cmd_check_policy(args: argparse.Namespace) -> int:
    try:
        policy = Policy.load(Path(args.policy))
    except PolicyError as exc:
        return _fail("BAD_POLICY", str(exc))
    _print(
        {
            "ok": True,
            "kinds": {name: limit.to_json() for name, limit in sorted(policy.kinds.items())},
            "frozen": sorted(policy.frozen),
            "rulings_mode": policy.rulings.get("mode"),
            "authority_source_patterns": list(policy.authority_source_regexes),
        }
    )
    return 0


def cmd_proof(args: argparse.Namespace) -> int:
    from .proof import run_reference_proof

    proof = run_reference_proof(host=args.host, adapter_version=__version__)
    try:
        Path(args.out).write_text(json.dumps(proof, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except OSError as exc:
        return _fail("PROOF_NOT_WRITTEN", f"cannot write proof: {type(exc).__name__}")
    _print({"ok": proof.get("overall") == "pass", "overall": proof.get("overall"), "out": args.out, "reference": True})
    return 0 if proof.get("overall") == "pass" else 1


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m tools.aegis_revision",
        description="Aegis automatic revision enforcement operator commands (no agent grants).",
    )
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init-state", help="create a new host-owned state store for one canonical project")
    p.add_argument("--state", required=True)
    p.add_argument("--project-id", required=True, help="canonical project identity; events must carry the same value")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("import-seed", help="import a verified existing high-water count")
    p.add_argument("--state", required=True)
    p.add_argument("--seed", required=True, help="path to seed JSON, or - for stdin")
    p.set_defaults(func=cmd_import_seed)

    p = sub.add_parser("register-proof", help="register an independent live proof for a host route")
    p.add_argument("--state", required=True)
    p.add_argument("--proof", required=True, help="path to live proof JSON, or - for stdin")
    p.add_argument("--ttl-seconds", type=int, default=30 * 86400)
    p.set_defaults(func=cmd_register_proof)

    p = sub.add_parser("outcome", help="record the host outcome for a started permit")
    p.add_argument("--state", required=True)
    p.add_argument("--key", required=True)
    p.add_argument("--dispatch-id", required=True)
    p.add_argument("--fingerprint", required=True)
    p.add_argument("--outcome", required=True, choices=["completed", "abandoned", "failed", "revoked"])
    p.add_argument("--receipt")
    p.add_argument("--receipt-file")
    p.set_defaults(func=cmd_outcome)

    p = sub.add_parser("revoke", help="request revocation/drain of a permit")
    p.add_argument("--state", required=True)
    p.add_argument("--key", required=True)
    p.add_argument("--dispatch-id", required=True)
    p.add_argument("--reason", required=True)
    p.set_defaults(func=cmd_revoke)

    p = sub.add_parser("status", help="read-only status of counts, permits, help and host proofs")
    p.add_argument("--state", required=True)
    p.add_argument("--key")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("install", help="install or upgrade the rule and local guard in a repository")
    p.add_argument("--repo", required=True)
    p.add_argument("--authority-source-regex", action="append")
    p.add_argument("--with-skill", action="store_true", help="also install the standalone skill bundle under .claude/skills/")
    p.set_defaults(func=cmd_install)

    p = sub.add_parser("upgrade", help="upgrade an existing repository install, preserving state")
    p.add_argument("--repo", required=True)
    p.add_argument("--with-skill", action="store_true", help="also install the standalone skill bundle under .claude/skills/")
    p.set_defaults(func=cmd_install)

    p = sub.add_parser("doctor", help="read-only verification of an installed enforcement copy")
    p.add_argument("--repo", required=True)
    p.set_defaults(func=cmd_doctor)

    p = sub.add_parser("check-policy", help="validate a policy file; loosening is rejected")
    p.add_argument("--policy", required=True)
    p.set_defaults(func=cmd_check_policy)

    p = sub.add_parser("proof", help="run the reference-adapter proof (not a host live proof)")
    p.add_argument("--out", required=True)
    p.add_argument("--host", default="reference-adapter")
    p.set_defaults(func=cmd_proof)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except BrokenPipeError:
        return 1
