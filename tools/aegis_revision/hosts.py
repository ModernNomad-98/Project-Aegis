"""Informational host-adapter status registry.

Only the host-owned SQLite store's hosts table, populated by an operator-
registered independent live proof, can authorize a host route. This static
module records known capability gaps for reports and never grants a route.
"""

from __future__ import annotations

DSH_CONSTRAINTS = (
    "ctx.tools.guard is code-level only; no guard or protected store is installed in profile desktop",
    "missing guard is fail-open; no public pre-hook before ctx.subagents.startActivation or sendMessage/cold resume",
    "profile plugin installation is profile-wide, operator-only and survives restart",
    "agent/created runs after factory setup/live registration and fails open when the plugin is absent",
    "agent/pre-step rejects after the turn opens and claimed messages are removed; subagent/start is observe-only",
    "no supervisor-owned dispatch path or permit/outcome API",
    "optional dsh hook-protocol / claude-code / codex hook packages are not installed; config is process-level",
)

HOSTS: dict[str, dict[str, object]] = {
    "dsh-desktop": {
        "runtime": "@deepseek-ai/dsh-desktop-runtime 0.2.2-rc.5 (Electron 44.7.0, Node 24.21.0, node:sqlite 3.53.4)",
        "status": "unverified",
        "installed": False,
        "verified_routes": [],
        "reason": "no supported per-delegation pre-dispatch guard; missing guard fails open; no supervisor permit/outcome API",
        "constraints": DSH_CONSTRAINTS,
    },
    "reference-adapter": {
        "runtime": "aegis_revision in-process reference supervisor (test harness)",
        "status": "reference-only",
        "installed": False,
        "verified_routes": [],
        "reason": "the reference proof exercises the guard; it is not a live host proof and must not be registered as one",
        "constraints": (),
    },
    "subprocess-supervisor": {
        "runtime": "tools/aegis_revision/adapter.py (aegis.host-dispatch/1)",
        "status": "unverified",
        "installed": False,
        "verified_routes": [],
        "reason": "executable adapter shipped and tested; not wired into a named host and no independent live proof is registered",
        "constraints": (),
    },
    "claude-code": {
        "runtime": "Claude Code CLI / VS Code extension",
        "status": "unverified",
        "installed": False,
        "verified_routes": [],
        "reason": "existing Aegis Claude adapter is an L2 tool gate; it has no tested pre-dispatch revision-activation hook; no live proof is registered",
        "constraints": (),
    },
    "codex-cli": {
        "runtime": "Codex CLI",
        "status": "unverified",
        "installed": False,
        "verified_routes": [],
        "reason": "no supported pre-dispatch hook or protected supervisor state is wired and no live proof is registered",
        "constraints": (),
    },
}


def describe(host: str) -> dict[str, object]:
    """Return informational status; an unknown host is unverified, never allowed."""
    return HOSTS.get(
        host,
        {
            "runtime": "unknown",
            "status": "unverified",
            "installed": False,
            "verified_routes": [],
            "reason": "no live proof registered for this host",
            "constraints": (),
        },
    )
