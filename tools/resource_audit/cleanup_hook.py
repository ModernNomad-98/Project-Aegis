#!/usr/bin/env python3
"""Claude Code PreToolUse gate for AEGIS-DESTRUCTIVE-CLEANUP-001.

The hook reads one Claude Code PreToolUse event as a JSON object on standard
input, extracts 'tool_name' and, for the Bash tool, 'tool_input.command', and
denies a destructive cleanup call before the host executes it.

It is a gate, not an executor: it never runs the proposed command. It reuses
'cleanup_guard.py' for command classification, permit validation and inventory
status rules. The Docker inventory callable is injectable, so the tests use
fixture rows and never start a real daemon; production uses 'docker ps -a' and
'docker volume ls' through 'cleanup_guard.SubprocessRunner'.

Contract:

* allow: exit 0, with no standard output and no standard error.
* deny: exit 2, with empty standard output and exactly one JSON error object
  on standard error.

Malformed JSON, unknown tool shapes, an unknown tool name, a destructive
command with no explicit target, no receivable permit, an incomplete policy,
an unreadable inventory or a foreign/shared/UNKNOWN inventory row all deny.
The closeout gate remains the only enforcement until the hook is registered in
the effective Claude Code settings; this module never edits settings.
"""

from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence, TextIO

# 'python -P' does not prepend the script directory to sys.path. Add this
# trusted directory explicitly so the sibling guard module always imports.
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import cleanup_guard as cg  # noqa: E402  (path is prepared above)

EXIT_ALLOW = 0
EXIT_DENY = 2
DENY_SCHEMA = "aegis.cleanup-hook-deny/1"
MAX_STDIN_BYTES = 8 * 1024 * 1024
BASH_TOOL = "Bash"

# Non-Bash Claude Code tools do not issue a shell command. The documented
# matcher for this hook is "Bash"; the list keeps an accidental matcher ".*"
# from turning this gate into a blanket deny for ordinary file tools.
NON_BASH_TOOLS = frozenset(
    {
        "Agent",
        "AskUserQuestion",
        "BashOutput",
        "Edit",
        "EnterPlanMode",
        "ExitPlanMode",
        "Glob",
        "Grep",
        "KillShell",
        "LS",
        "ListMcpResourcesTool",
        "MultiEdit",
        "NotebookEdit",
        "NotebookRead",
        "Read",
        "ReadMcpResourceTool",
        "SendMessage",
        "Skill",
        "SlashCommand",
        "Task",
        "TaskCreate",
        "TaskGet",
        "TaskList",
        "TaskOutput",
        "TaskStop",
        "TaskUpdate",
        "TeamCreate",
        "TeamDelete",
        "TodoWrite",
        "ToolSearch",
        "WebFetch",
        "WebSearch",
        "Write",
    }
)

DESTRUCTIVE_VERBS = frozenset(
    {
        "compose-down",
        "container-prune",
        "image-prune",
        "network-prune",
        "prune",
        "rm",
        "system-prune",
        "volume-prune",
        "volume-rm",
    }
)
SHELL_PROGRAMS = frozenset(
    {"ash", "bash", "cmd", "dash", "ksh", "powershell", "pwsh", "sh", "zsh"}
)
WRAPPER_PROGRAMS = frozenset(
    {
        "command",
        "env",
        "exec",
        "nice",
        "nohup",
        "stdbuf",
        "sudo",
        "time",
        "timeout",
        "xargs",
    }
)
PACKAGE_RUNNERS = frozenset({"bun", "bunx", "npm", "npx", "pnpm", "yarn"})
CLEANUP_PROGRAMS = frozenset({"docker", "supabase"})
DOCKER_GLOBAL_VALUE_OPTIONS = frozenset(
    {
        "--config",
        "--context",
        "--host",
        "--log-level",
        "--tlscacert",
        "--tlscert",
        "--tlskey",
        "-H",
        "-c",
        "-l",
    }
)
VOLUME_FLAGS = frozenset({"-v", "--volumes"})
VOLUME_DELETION_WORDS = frozenset({"--no-backup", "--volumes"})
HELP_FLAGS = frozenset({"-h", "--help"})
SHELL_SEGMENT_RE = re.compile(r"\|\||&&|[;|&\n\r\x60]|\$\(")


class HookDenied(Exception):
    """A malformed event or an unprovable cleanup. The hook exits 2."""

    def __init__(
        self,
        reason: str,
        *,
        tool_name: str | None = None,
        target: str | None = None,
        reasons: Sequence[str] | None = None,
    ) -> None:
        super().__init__(reason)
        self.reason = reason
        self.tool_name = tool_name
        self.target = target
        self.reasons = tuple(reasons) if reasons else (reason,)


@dataclass(frozen=True)
class Inspection:
    """What the hook could prove from the PreToolUse payload."""

    tool_name: str
    command: str | None
    destructive: bool
    plan: cg.CommandPlan | None = None
    target: str | None = None


@dataclass(frozen=True)
class Decision:
    """The hook's allow/deny result and the guard reasons behind it."""

    allowed: bool
    reasons: tuple[str, ...]
    tool_name: str | None = None
    target: str | None = None
    plan: cg.CommandPlan | None = None
    verdict: cg.Verdict | None = None


def _object_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def read_payload(stream: TextIO | None = None) -> dict[str, Any]:
    """Read exactly one UTF-8 JSON object from the hook's standard input."""

    source = stream if stream is not None else sys.stdin
    try:
        binary = getattr(source, "buffer", None)
        if binary is not None:
            raw = binary.read(MAX_STDIN_BYTES + 1)
            if len(raw) > MAX_STDIN_BYTES:
                raise HookDenied("hook input is too large")
            try:
                text = raw.decode("utf-8-sig")
            except UnicodeDecodeError:
                raise HookDenied("hook input is not valid UTF-8") from None
        else:
            text = source.read(MAX_STDIN_BYTES + 1)
            if isinstance(text, bytes):
                text = text.decode("utf-8-sig")
            if len(text) > MAX_STDIN_BYTES:
                raise HookDenied("hook input is too large")
    except HookDenied:
        raise
    except (OSError, UnicodeError) as exc:
        raise HookDenied(f"cannot read hook input: {exc}") from None

    if not isinstance(text, str) or not text.strip():
        raise HookDenied("hook input is empty")
    try:
        payload = json.loads(text, object_pairs_hook=_object_pairs)
    except (json.JSONDecodeError, ValueError, RecursionError) as exc:
        raise HookDenied(f"hook input is not valid JSON: {exc}") from None
    if not isinstance(payload, dict):
        raise HookDenied("hook input must be a JSON object")
    return payload


def _program_name(token: str) -> str:
    name = os.path.basename(str(token)).strip().lower()
    if name.endswith(".exe"):
        name = name[:-4]
    return name


def _docker_subcommand(args: Sequence[str]) -> list[str]:
    """Skip Docker global options so a global flag cannot hide the verb."""

    index = 0
    while index < len(args):
        token = args[index]
        if token in DOCKER_GLOBAL_VALUE_OPTIONS:
            index += 2
            continue
        if token.startswith("-"):
            index += 1
            continue
        return list(args[index:])
    return []


def _plan_is_destructive(plan: cg.CommandPlan) -> bool:
    """True when the classifier put the command in the cleanup scope.

    This decides whether the hook must ask the guard. It does not decide
    whether the cleanup is allowed; 'Guard.check' does that.
    """

    if not plan.argv:
        return False
    tokens = [str(token).lower() for token in plan.argv]
    args = tokens[1:]
    if any(token in HELP_FLAGS for token in args):
        return False

    if plan.tool == "supabase":
        return (
            plan.verb == "stop"
            or "stop" in args
            or any(token in VOLUME_DELETION_WORDS for token in args)
        )
    if plan.tool == "docker":
        if plan.prune or plan.verb in DESTRUCTIVE_VERBS:
            return True
        subcommand = _docker_subcommand(args)
        if not subcommand:
            return False
        if "prune" in subcommand:
            return True
        if subcommand[0] == "rm":
            return True
        if (
            len(subcommand) >= 2
            and subcommand[0] in {"container", "volume"}
            and subcommand[1] == "rm"
        ):
            return True
        if subcommand[0] == "compose" and "down" in subcommand:
            return True
        return False
    if plan.tool == "docker-compose":
        return "down" in args or "prune" in args
    return False


def _nested_commands(plan: cg.CommandPlan) -> Iterable[str | Sequence[str]]:
    """Yield a shell script or a wrapped argv that may hide a cleanup call."""

    argv = list(plan.argv)
    if not argv:
        return
    tool = plan.tool

    if tool in SHELL_PROGRAMS:
        for index, token in enumerate(argv[1:], 1):
            lowered = token.lower()
            script_flag = lowered in {"-c", "/c", "-command", "--command"}
            if (
                not script_flag
                and tool in {"ash", "bash", "dash", "ksh", "sh", "zsh"}
                and lowered.startswith("-")
                and not lowered.startswith("--")
                and "c" in lowered
            ):
                script_flag = True
            if script_flag and index + 1 < len(argv):
                yield argv[index + 1]
        return

    if tool in WRAPPER_PROGRAMS or tool in PACKAGE_RUNNERS:
        for index, token in enumerate(argv[1:], 1):
            base = _program_name(token).split("@", 1)[0]
            if base in CLEANUP_PROGRAMS:
                yield argv[index:]
                return


def _is_destructive_text(value: str | Sequence[str], depth: int = 0) -> bool:
    plan = cg.classify_command(value)
    if _plan_is_destructive(plan):
        return True
    if depth >= 3:
        return False
    for nested in _nested_commands(plan):
        if _is_destructive_text(nested, depth + 1):
            return True
    return False


def _sanitize_shell(command: str) -> str:
    """Remove characters that prevent argv parsing, for a conservative retry."""

    return cg.SHELL_META_RE.sub(" ", command)


def _shell_segments(command: str) -> Iterable[str]:
    for part in SHELL_SEGMENT_RE.split(command):
        part = part.strip()
        if part:
            yield part


def classify_cleanup(command: str) -> tuple[cg.CommandPlan, bool]:
    """Return the classifier plan and whether the command is cleanup in scope."""

    plan = cg.classify_command(command)
    if _plan_is_destructive(plan):
        return plan, True
    if _is_destructive_text(command, 1):
        return plan, True
    if cg.SHELL_META_RE.search(command):
        for segment in _shell_segments(command):
            if _is_destructive_text(segment, 1):
                return plan, True
        sanitized = _sanitize_shell(command)
        if sanitized != command and _is_destructive_text(sanitized, 1):
            return plan, True
    return plan, False


def inspect(payload: Mapping[str, Any]) -> Inspection:
    """Validate the PreToolUse shape and classify the Bash command."""

    if not isinstance(payload, Mapping):
        raise HookDenied("hook input must be a JSON object")
    tool_name = payload.get("tool_name")
    if not isinstance(tool_name, str) or not tool_name.strip():
        raise HookDenied("hook input field 'tool_name' must be a non-empty string")
    tool_name = tool_name.strip()

    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, Mapping):
        raise HookDenied(
            "hook input field 'tool_input' must be a JSON object",
            tool_name=tool_name,
        )
    if tool_name != BASH_TOOL:
        if tool_name in NON_BASH_TOOLS:
            return Inspection(tool_name=tool_name, command=None, destructive=False)
        raise HookDenied(
            f"unrecognized tool_name {tool_name!r}; only Bash is in scope",
            tool_name=tool_name,
        )

    command = tool_input.get("command")
    if not isinstance(command, str) or not command.strip():
        raise HookDenied(
            "Bash tool_input.command must be a non-empty string",
            tool_name=tool_name,
        )
    plan, destructive = classify_cleanup(command)
    return Inspection(
        tool_name=tool_name,
        command=command,
        destructive=destructive,
        plan=plan,
        target=plan.project_id,
    )


def build_policy(
    prefix: str | None,
    lane: str | None,
    permit: cg.Permit | None,
    config_path: str | None,
) -> cg.Policy | None:
    """Build the approved policy from the hook command and the permit."""

    resolved_prefix = (prefix or "").strip()
    resolved_lane = (lane or "").strip()
    if permit is not None:
        resolved_prefix = resolved_prefix or permit.project_prefix
        resolved_lane = resolved_lane or permit.lane
    config_default = None
    if config_path:
        config_default = cg.read_config_default(config_path)
    if not resolved_prefix and not resolved_lane and config_default is None:
        return None
    return cg.Policy(resolved_prefix, resolved_lane, config_default)


def _evaluate_inspection(
    inspection: Inspection,
    *,
    policy: cg.Policy | None,
    permit: cg.Permit | None,
    inventory: Sequence[cg.Resource] | None,
    runner: Callable[[Sequence[str]], str] | None,
    now: datetime | None,
) -> Decision:
    if not inspection.destructive:
        return Decision(True, (), inspection.tool_name, inspection.target, inspection.plan)
    if permit is None:
        reason = (
            "no cleanup permit is configured; a destructive cleanup requires "
            "an approved permit file"
        )
        return Decision(
            False, (reason,), inspection.tool_name, inspection.target, inspection.plan
        )
    if policy is None:
        reason = (
            "the approved project prefix and lane are not configured; the "
            "cleanup target cannot be proven"
        )
        return Decision(
            False, (reason,), inspection.tool_name, inspection.target, inspection.plan
        )
    policy_errors = cg.policy_errors(policy)
    if policy_errors:
        return Decision(
            False,
            tuple(policy_errors),
            inspection.tool_name,
            inspection.target,
            inspection.plan,
        )

    current = now or cg.utc_now()
    guard = cg.Guard(
        runner or cg.SubprocessRunner(),
        executor=None,
        now=lambda: current,
    )
    try:
        resources = inventory
        if resources is None:
            resources = guard.inventory(permit.target, policy)
        verdict = guard.check(
            inspection.command or "",
            permit,
            policy,
            inventory=resources,
        )
    except (cg.PermitError, cg.InventoryError, OSError, RuntimeError, ValueError) as exc:
        detail = str(exc).strip() or type(exc).__name__
        reason = f"cannot prove the cleanup target, inventory or permit: {detail}"
        return Decision(
            False, (reason,), inspection.tool_name, permit.target, inspection.plan
        )

    if verdict.allowed:
        return Decision(
            True, (), inspection.tool_name, permit.target, inspection.plan, verdict
        )
    reasons = verdict.reasons or ("cleanup denied",)
    return Decision(
        False,
        tuple(reasons),
        inspection.tool_name,
        permit.target,
        inspection.plan,
        verdict,
    )


def evaluate(
    payload: Mapping[str, Any],
    *,
    policy: cg.Policy | None,
    permit: cg.Permit | None,
    inventory: Sequence[cg.Resource] | None = None,
    runner: Callable[[Sequence[str]], str] | None = None,
    now: datetime | None = None,
) -> Decision:
    """Evaluate one payload without touching a real daemon."""

    try:
        inspection = inspect(payload)
    except HookDenied as exc:
        return Decision(False, exc.reasons, exc.tool_name, exc.target)
    return _evaluate_inspection(
        inspection,
        policy=policy,
        permit=permit,
        inventory=inventory,
        runner=runner,
        now=now,
    )


@dataclass(frozen=True)
class Options:
    prefix: str | None = None
    lane: str | None = None
    permit: str | None = None
    config: str | None = None


_OPTION_FIELDS = {
    "--prefix": "prefix",
    "--lane": "lane",
    "--permit": "permit",
    "--config": "config",
}


def parse_args(argv: Sequence[str] | None = None) -> Options:
    arguments = list(sys.argv[1:] if argv is None else argv)
    values: dict[str, str | None] = {
        field: None for field in _OPTION_FIELDS.values()
    }
    index = 0
    while index < len(arguments):
        token = arguments[index]
        name, separator, inline = token.partition("=")
        field = _OPTION_FIELDS.get(name)
        if field is None:
            raise HookDenied(f"unknown hook argument {token!r}")
        if values[field] is not None:
            raise HookDenied(f"{name} was supplied more than once")
        if separator:
            value = inline
        else:
            index += 1
            if index >= len(arguments):
                raise HookDenied(f"{name} requires a value")
            value = arguments[index]
        values[field] = value
        index += 1
    return Options(**values)


def deny_payload(
    reason: str,
    *,
    reasons: Sequence[str] | None = None,
    tool_name: str | None = None,
    target: str | None = None,
) -> dict[str, Any]:
    unique: list[str] = []
    for item in reasons if reasons else (reason,):
        text = str(item).strip() or "cleanup denied"
        if text not in unique:
            unique.append(text)
    if not unique:
        unique.append("cleanup denied")
    return {
        "allowed": False,
        "decision": "deny",
        "error": unique[0],
        "reasons": unique,
        "rule_id": cg.RULE_ID,
        "schema": DENY_SCHEMA,
        "target": target,
        "tool_name": tool_name,
    }


def _write_deny(payload: Mapping[str, Any]) -> int:
    # One JSON object, one line, standard error only. The hook never writes to
    # standard output, so a host that reads a decision from stdout stays empty.
    print(
        json.dumps(payload, sort_keys=True, separators=(",", ":")),
        file=sys.stderr,
    )
    return EXIT_DENY


def main(
    argv: Sequence[str] | None = None,
    *,
    stdin: TextIO | None = None,
    inventory: Sequence[cg.Resource] | None = None,
    permit_loader: Callable[[str], cg.Permit] | None = None,
    runner: Callable[[Sequence[str]], str] | None = None,
    now: datetime | None = None,
) -> int:
    """Run the hook. The keyword-only injections exist for hermetic tests."""

    try:
        options = parse_args(argv)
        payload = read_payload(stdin)
        inspection = inspect(payload)
        if not inspection.destructive:
            return EXIT_ALLOW

        permit = None
        if options.permit:
            loader = permit_loader or cg.load_permit
            permit = loader(options.permit)
        policy = (
            build_policy(options.prefix, options.lane, permit, options.config)
            if permit is not None
            else None
        )
        decision = _evaluate_inspection(
            inspection,
            policy=policy,
            permit=permit,
            inventory=inventory,
            runner=runner,
            now=now,
        )
        if decision.allowed:
            return EXIT_ALLOW
        reason = decision.reasons[0] if decision.reasons else "cleanup denied"
        return _write_deny(
            deny_payload(
                reason,
                reasons=decision.reasons,
                tool_name=decision.tool_name,
                target=decision.target,
            )
        )
    except HookDenied as exc:
        return _write_deny(
            deny_payload(
                exc.reason,
                reasons=exc.reasons,
                tool_name=exc.tool_name,
                target=exc.target,
            )
        )
    except (cg.PermitError, cg.InventoryError, OSError, ValueError, RuntimeError) as exc:
        detail = str(exc).strip() or type(exc).__name__
        return _write_deny(
            deny_payload(f"cannot prove the cleanup permit or inventory: {detail}")
        )
    except Exception as exc:  # fail closed; keep exactly one JSON object
        detail = str(exc).strip() or type(exc).__name__
        return _write_deny(
            deny_payload(f"unexpected cleanup hook error: {detail}")
        )


if __name__ == "__main__":
    raise SystemExit(main())
