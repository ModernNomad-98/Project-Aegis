#!/usr/bin/env python3
"""Claude Code PreToolUse gate for AEGIS-DESTRUCTIVE-CLEANUP-001.

The hook reads one Claude Code PreToolUse event as a JSON object on standard
input, extracts 'tool_name' and, for the Bash tool, 'tool_input.command', and
denies a destructive cleanup call before the host executes it.

It is a gate, not an executor: it never runs the proposed command. It reuses
'cleanup_guard.py' for command classification, permit validation, execution-time
issuer-record verification and inventory status rules. Both the Docker inventory
callable and the issuer fetcher are injectable, so the tests use fixture rows
and a fake fetcher and never start a real daemon or reach the network;
production uses 'docker ps -a' and 'docker volume ls' through
'cleanup_guard.SubprocessRunner' and the GitHub issue-comment API through
'cleanup_guard.github_issuer_fetcher'.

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
import shlex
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
        "builtin",
        "command",
        "env",
        "exec",
        "nice",
        "nohup",
        "setsid",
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
VOLUME_DELETION_WORDS = frozenset({"--no-backup", "--volumes"})
HELP_FLAGS = frozenset({"-h", "--help"})

# Shell-shape analysis. The hook classifies the text a Bash tool call would
# run; it never executes it. The tokenizer is deliberately conservative: a
# shape it cannot parse is reported as unsafe and denied, never allowed.
SHELL_PUNCTUATION = "();<>|&"
COMMAND_SEPARATORS = frozenset({";", ";;", "&&", "||", "|", "&", "(", ")"})
# A line break outside quotes ends a command. The tokenizer rewrites each one
# to an explicit ';' separator before lexing, so every segment is classified
# and any destructive segment denies the whole call.
LINE_BREAK_SEPARATOR = " ; "
# A here-document body is not shell text this analyzer can prove. The shape is
# denied instead of being split into apparent commands.
HEREDOC_OPERATORS = frozenset({"<<", "<<-"})
REDIRECTION_TOKENS = frozenset(
    {">", ">>", "<", "<<", "<<<", ">&", "&>", ">|", "<&", "<>"}
)
RESERVED_WORDS = frozenset(
    {
        "!",
        "{",
        "}",
        "case",
        "do",
        "done",
        "elif",
        "else",
        "esac",
        "fi",
        "function",
        "if",
        "select",
        "then",
        "until",
        "while",
    }
)
POSIX_SHELLS = frozenset({"ash", "bash", "dash", "ksh", "sh", "zsh"})
# Windows shell hosts consume the rest of the line as the command, not just
# the one argument a POSIX '-c' takes.
REMAINDER_SCRIPT_PROGRAMS = frozenset({"cmd", "powershell", "pwsh"})
# An assignment prefix may append ('+=') or name an array element
# ('VAR[0]='); both still precede the program the shell runs.
ASSIGNMENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\[[^\]]*\])?\+?=")
DYNAMIC_PROGRAM_RE = re.compile(r"[$`]")
MAX_SHELL_DEPTH = 6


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
    unsafe: str | None = None


@dataclass(frozen=True)
class ShellAnalysis:
    """What the conservative shell-shape analyzer could prove.

    'destructive' means a cleanup command was found after unwrapping the
    shell shape. 'unsafe' names a shape the analyzer could not prove safe;
    the hook denies it rather than allowing a maybe-cleanup through.
    """

    destructive: bool = False
    unsafe: str | None = None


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


def _has_remove_orphans(tokens: Sequence[str]) -> bool:
    """True for the Compose flag that removes containers outside the project."""

    return any(
        token == "--remove-orphans" or token.startswith("--remove-orphans=")
        for token in tokens
    )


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
            and subcommand[0] in {"container", "network", "volume"}
            and subcommand[1] == "rm"
        ):
            return True
        if subcommand[0] == "compose":
            if "down" in subcommand:
                return True
            # 'docker compose rm' removes containers, and 'up
            # --remove-orphans' removes containers outside the project. Both
            # are cleanup: they need the permit and inventory gates.
            compose_plan = cg.classify_command(["docker", *subcommand])
            if compose_plan.verb == "compose-rm":
                return True
            if _has_remove_orphans(subcommand):
                return True
        return False
    if plan.tool == "docker-compose":
        return (
            "down" in args
            or "prune" in args
            or "rm" in args
            or _has_remove_orphans(args)
        )
    return False


def _separate_line_breaks(command: str) -> str:
    """Make every top-level line break an explicit ';' separator.

    A newline, a CRLF pair and a lone CR end a command only outside single or
    double quotes and outside a backslash line continuation. A line break
    inside quotes is data and stays part of its token. A heredoc body is never
    segmented: '_analyze_text' denies the heredoc shape before using tokens.
    """

    result: list[str] = []
    quote: str | None = None
    index = 0
    length = len(command)
    while index < length:
        char = command[index]
        if quote == "'":
            result.append(char)
            if char == "'":
                quote = None
            index += 1
            continue
        if char == "\\":
            # Keep the escape and the character it protects. A backslash
            # newline is a line continuation, not a command separator.
            result.append(char)
            if index + 1 < length:
                result.append(command[index + 1])
                index += 2
            else:
                index += 1
            continue
        if quote == '"':
            result.append(char)
            if char == '"':
                quote = None
            index += 1
            continue
        if char == "'":
            quote = "'"
            result.append(char)
            index += 1
            continue
        if char == '"':
            quote = '"'
            result.append(char)
            index += 1
            continue
        if char == "\r":
            if index + 1 < length and command[index + 1] == "\n":
                index += 2
            else:
                index += 1
            result.append(LINE_BREAK_SEPARATOR)
            continue
        if char == "\n":
            result.append(LINE_BREAK_SEPARATOR)
            index += 1
            continue
        result.append(char)
        index += 1
    return "".join(result)


def _shell_tokens(command: str) -> tuple[list[str], str | None]:
    """Split a shell command into words and operators without running it."""

    prepared = _separate_line_breaks(command)
    try:
        lexer = shlex.shlex(
            prepared, posix=True, punctuation_chars=SHELL_PUNCTUATION
        )
        lexer.whitespace_split = True
        lexer.commenters = ""
        return [str(token) for token in lexer], None
    except ValueError as exc:
        return [], (
            "the command shape cannot be parsed safely (shell quoting): "
            f"{exc}"
        )


def _command_substitutions(command: str) -> tuple[list[str], str | None]:
    """Return the text of $(...) and backtick substitutions, quote-aware."""

    found: list[str] = []
    index = 0
    length = len(command)
    in_single = False
    in_double = False
    while index < length:
        char = command[index]
        if in_single:
            if char == "'":
                in_single = False
            index += 1
            continue
        if char == "\\":
            index += 2
            continue
        if char == "'" and not in_double:
            in_single = True
            index += 1
            continue
        if char == '"':
            in_double = not in_double
            index += 1
            continue
        if char == "`":
            end = index + 1
            buffer: list[str] = []
            while end < length and command[end] != "`":
                if command[end] == "\\" and end + 1 < length:
                    end += 1
                buffer.append(command[end])
                end += 1
            if end >= length:
                return found, (
                    "the command shape cannot be parsed safely: unterminated "
                    "backtick command substitution"
                )
            found.append("".join(buffer))
            index = end + 1
            continue
        if char == "$" and index + 1 < length and command[index + 1] == "(":
            depth = 1
            end = index + 2
            buffer = []
            inner_single = False
            inner_double = False
            while end < length and depth:
                current = command[end]
                if inner_single:
                    if current == "'":
                        inner_single = False
                    buffer.append(current)
                    end += 1
                    continue
                if current == "\\" and end + 1 < length:
                    buffer.append(current)
                    end += 1
                    buffer.append(command[end])
                    end += 1
                    continue
                if current == "'" and not inner_double:
                    inner_single = True
                    buffer.append(current)
                    end += 1
                    continue
                if current == '"':
                    inner_double = not inner_double
                    buffer.append(current)
                    end += 1
                    continue
                if not inner_double:
                    if current == "(":
                        depth += 1
                    elif current == ")":
                        depth -= 1
                        if depth == 0:
                            break
                buffer.append(current)
                end += 1
            if depth:
                return found, (
                    "the command shape cannot be parsed safely: unterminated "
                    "$( command substitution"
                )
            found.append("".join(buffer))
            index = end + 1
            continue
        index += 1
    return found, None


def _strip_redirections(tokens: Sequence[str]) -> tuple[list[str], list[str]]:
    """Drop redirection syntax and return here-string payloads separately."""

    kept: list[str] = []
    here_strings: list[str] = []
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token == "$":
            index += 1
            continue
        if token in REDIRECTION_TOKENS:
            if token == "<<<" and index + 1 < len(tokens):
                here_strings.append(tokens[index + 1])
            index += 2
            continue
        if (
            token.isdigit()
            and index + 1 < len(tokens)
            and tokens[index + 1] in REDIRECTION_TOKENS
        ):
            index += 1
            continue
        kept.append(token)
        index += 1
    return kept, here_strings


def _strip_command_prefixes(tokens: Sequence[str]) -> list[str]:
    """Remove leading assignments, negation and shell reserved words."""

    remaining = list(tokens)
    while remaining:
        token = remaining[0]
        if token in RESERVED_WORDS or ASSIGNMENT_RE.match(token):
            remaining.pop(0)
            continue
        break
    return remaining


def _simple_commands(tokens: Sequence[str]) -> Iterable[list[str]]:
    current: list[str] = []
    for token in tokens:
        if token in COMMAND_SEPARATORS:
            if current:
                yield current
                current = []
            continue
        current.append(token)
    if current:
        yield current


def _merge_analyses(analyses: Iterable[ShellAnalysis]) -> ShellAnalysis:
    destructive = False
    unsafe: str | None = None
    for analysis in analyses:
        destructive = destructive or analysis.destructive
        if analysis.unsafe and not unsafe:
            unsafe = analysis.unsafe
    return ShellAnalysis(destructive=destructive, unsafe=unsafe)


def _wrapped_tokens(tokens: Sequence[str]) -> list[str] | None:
    """Return the command a wrapper would run, if it names one."""

    for index in range(1, len(tokens)):
        base = _program_name(tokens[index]).split("@", 1)[0]
        if (
            base in CLEANUP_PROGRAMS
            or base in SHELL_PROGRAMS
            or base in WRAPPER_PROGRAMS
            or base in PACKAGE_RUNNERS
            or base in {"docker-compose", "eval"}
        ):
            return list(tokens[index:])
    return None


def _analyze_shell(
    tokens: Sequence[str],
    program: str,
    here_strings: Sequence[str],
    depth: int,
) -> ShellAnalysis:
    """Inspect the script a shell program would run from -c or a here-string."""

    analyses: list[ShellAnalysis] = []
    index = 1
    while index < len(tokens):
        token = tokens[index]
        lowered = token.lower()
        if lowered.startswith("--command="):
            analyses.append(
                _analyze_text(token.split("=", 1)[1], depth + 1)
            )
            index += 1
            continue
        script_flag = lowered in {"-c", "/c", "-command", "--command"}
        if (
            not script_flag
            and program in POSIX_SHELLS
            and lowered.startswith("-")
            and not lowered.startswith("--")
            and "c" in lowered
        ):
            script_flag = True
        if script_flag:
            if index + 1 >= len(tokens):
                return ShellAnalysis(
                    unsafe=(
                        "the command shape cannot be parsed safely: a shell "
                        "-c option has no script text"
                    )
                )
            if program in REMAINDER_SCRIPT_PROGRAMS:
                # cmd /c and PowerShell -Command treat the remaining tokens as
                # one command line; analyzing only the next token would miss
                # the destructive verb and its arguments.
                script = " ".join(tokens[index + 1:])
                index = len(tokens)
            else:
                script = tokens[index + 1]
                index += 2
            analyses.append(_analyze_text(script, depth + 1))
            continue
        index += 1
    for payload in here_strings:
        analyses.append(_analyze_text(payload, depth + 1))
    return _merge_analyses(analyses)


def _analyze_simple(tokens: Sequence[str], depth: int) -> ShellAnalysis:
    if depth > MAX_SHELL_DEPTH:
        return ShellAnalysis(
            unsafe=(
                "the command shape cannot be parsed safely: shell nesting is "
                "too deep"
            )
        )
    remaining, here_strings = _strip_redirections(tokens)
    remaining = _strip_command_prefixes(remaining)
    if not remaining:
        return ShellAnalysis()
    program = _program_name(remaining[0])
    if program == "eval":
        payload = " ".join(remaining[1:]).strip()
        if not payload:
            return ShellAnalysis()
        return _analyze_text(payload, depth + 1)
    if program in SHELL_PROGRAMS:
        return _analyze_shell(remaining, program, here_strings, depth)
    if program in WRAPPER_PROGRAMS or program in PACKAGE_RUNNERS:
        if program == "command" and any(
            token in {"-v", "-V"} for token in remaining[1:]
        ):
            return ShellAnalysis()
        wrapped = _wrapped_tokens(remaining)
        if wrapped is None:
            return ShellAnalysis()
        return _analyze_simple(wrapped, depth + 1)
    if program in CLEANUP_PROGRAMS or program == "docker-compose":
        plan = cg.classify_command(remaining)
        return ShellAnalysis(destructive=_plan_is_destructive(plan))
    if DYNAMIC_PROGRAM_RE.search(remaining[0]):
        return ShellAnalysis(
            unsafe=(
                "the command shape cannot be parsed safely: the command name "
                "contains an unresolved shell expansion"
            )
        )
    return ShellAnalysis()


def _analyze_text(command: str, depth: int = 0) -> ShellAnalysis:
    """Analyze one shell command string, following nested script payloads."""

    if depth > MAX_SHELL_DEPTH:
        return ShellAnalysis(
            unsafe=(
                "the command shape cannot be parsed safely: shell nesting is "
                "too deep"
            )
        )
    if not isinstance(command, str) or not command.strip():
        return ShellAnalysis()
    stripped = command.strip()
    if stripped.startswith("$(") or stripped.startswith("`"):
        return ShellAnalysis(
            unsafe=(
                "the command shape cannot be parsed safely: the command is "
                "a command substitution whose output cannot be proven"
            )
        )
    substitutions, substitution_error = _command_substitutions(command)
    if substitution_error:
        return ShellAnalysis(unsafe=substitution_error)
    tokens, token_error = _shell_tokens(command)
    if token_error:
        return ShellAnalysis(unsafe=token_error)
    if any(token in HEREDOC_OPERATORS for token in tokens):
        return ShellAnalysis(
            unsafe=(
                "the command shape cannot be parsed safely: a here-document "
                "('<<') body cannot be classified, so the shape is denied"
            )
        )
    analyses = [
        _analyze_text(substitution, depth + 1)
        for substitution in substitutions
    ]
    analyses.extend(
        _analyze_simple(simple, depth + 1)
        for simple in _simple_commands(tokens)
    )
    return _merge_analyses(analyses)


def classify_cleanup(command: str) -> tuple[cg.CommandPlan, bool, str | None]:
    """Return the plan, whether cleanup is in scope, and any unsafe shape.

    The direct classifier handles an unwrapped command. The shell-shape
    analyzer unwraps leading assignments, negation, parentheses, eval,
    here-strings and common wrappers before looking for a cleanup. A shape
    that cannot be parsed safely is returned as an unsafe reason so the hook
    can deny it instead of failing open.
    """

    plan = cg.classify_command(command)
    destructive = _plan_is_destructive(plan)
    analysis = _analyze_text(command, 0)
    return plan, destructive or analysis.destructive, analysis.unsafe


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
    plan, destructive, unsafe = classify_cleanup(command)
    return Inspection(
        tool_name=tool_name,
        command=command,
        destructive=destructive,
        plan=plan,
        target=plan.project_id,
        unsafe=unsafe,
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


def _checkout_path(value: str | None) -> Path:
    """Resolve the explicit absolute --checkout, never the working directory."""

    if value is None or not str(value).strip():
        raise HookDenied(
            "--checkout is required for a destructive cleanup: name the "
            "absolute intended checkout"
        )
    text = str(value).strip()
    path = Path(text)
    if not path.is_absolute():
        raise HookDenied(
            f"--checkout {text!r} must be an absolute path; a relative value "
            "would resolve against the current working directory"
        )
    try:
        resolved = path.resolve(strict=True)
    except OSError as exc:
        raise HookDenied(f"--checkout {text!r} cannot be resolved: {exc}") from None
    if not resolved.is_dir():
        raise HookDenied(f"--checkout {text!r} is not a directory")
    return resolved


def _resolve_under_checkout(checkout: Path, value: str, label: str) -> Path:
    """Resolve a hook, permit or config path inside the checkout."""

    path = Path(value)
    if not path.is_absolute():
        path = checkout / path
    try:
        resolved = path.resolve()
    except OSError as exc:
        raise HookDenied(f"{label} {value!r} cannot be resolved: {exc}") from None
    if not resolved.is_relative_to(checkout):
        raise HookDenied(
            f"{label} {value!r} resolves outside --checkout {str(checkout)!r}; "
            "the hook only accepts the checkout's own files"
        )
    return resolved


def _check_hook_location(checkout: Path) -> None:
    """When the checkout carries its own hook, refuse a different hook file."""

    expected = checkout / "tools" / "resource_audit" / "cleanup_hook.py"
    try:
        has_expected = expected.is_file()
    except OSError:
        has_expected = False
    if not has_expected:
        return
    running = Path(__file__).resolve()
    if expected.resolve() != running:
        raise HookDenied(
            f"the running hook {str(running)!r} is not the hook in --checkout "
            f"{str(checkout)!r}; refusing a cross-checkout hook"
        )


def _evaluate_inspection(
    inspection: Inspection,
    *,
    policy: cg.Policy | None,
    permit: cg.Permit | None,
    inventory: Sequence[cg.Resource] | None,
    runner: Callable[[Sequence[str]], str] | None,
    now: datetime | None,
    checkout: Path | None = None,
    ledger_path: "str | Path | None" = None,
    reread: Callable[[], Sequence[cg.Resource]] | None = None,
    issuer_fetcher: cg.IssuerFetcher | None = None,
    coordinator_keys: "str | Path | Mapping[str, bytes] | None" = None,
    state_dir: "str | Path | None" = None,
) -> Decision:
    if inspection.unsafe:
        return Decision(
            False,
            (inspection.unsafe,),
            inspection.tool_name,
            inspection.target,
            inspection.plan,
        )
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

    current = now or cg.utc_now()
    static_errors = cg.policy_errors(policy)
    static_errors.extend(cg.validate_permit(permit, policy, current))
    static_errors.extend(cg.checkout_errors(permit, checkout))
    # The coordinator signature over the exact operation is the authorization.
    # Verify it against the coordinator trust store before the provenance fetch
    # or any inventory read; a self-issued permit dies here.
    signature_issues = cg.signing_errors(permit, coordinator_keys, checkout)
    static_errors.extend(signature_issues)
    # Verify the issuer record by fetching it before any inventory read, but
    # only after the coordinator signature holds; a forged login, a comment in
    # another repository or an unavailable fetch denies. This is the same
    # verifier the guard uses.
    if not signature_issues:
        static_errors.extend(cg.verify_issuer(permit, issuer_fetcher))
    if ledger_path is not None:
        static_errors.extend(cg.permit_use_errors(ledger_path, permit))
    static_errors = list(dict.fromkeys(static_errors))
    if static_errors:
        return Decision(
            False,
            tuple(static_errors),
            inspection.tool_name,
            permit.target,
            inspection.plan,
        )

    guard = cg.Guard(
        runner or cg.SubprocessRunner(),
        executor=None,
        now=lambda: current,
        checkout=checkout,
        issuer_fetcher=issuer_fetcher,
        coordinator_keys=coordinator_keys,
        state_dir=state_dir,
    )
    try:
        resources = inventory
        if resources is None:
            resources = guard.inventory(permit.target, policy)
        resources = tuple(resources)
        verdict = guard.check(
            inspection.command or "",
            permit,
            policy,
            inventory=resources,
            ledger_path=ledger_path,
        )
        if verdict.allowed:
            if reread is not None:
                immediate = tuple(reread())
            elif inventory is not None:
                immediate = resources
            else:
                immediate = guard.inventory(permit.target, policy)
            replacement = cg.replacement_errors(resources, immediate, permit)
            if replacement:
                return Decision(
                    False,
                    replacement,
                    inspection.tool_name,
                    permit.target,
                    inspection.plan,
                    verdict,
                )
            if immediate is not resources:
                immediate_verdict = guard.check(
                    inspection.command or "",
                    permit,
                    policy,
                    inventory=immediate,
                    ledger_path=ledger_path,
                )
                if not immediate_verdict.allowed:
                    return Decision(
                        False,
                        immediate_verdict.reasons,
                        inspection.tool_name,
                        permit.target,
                        inspection.plan,
                        immediate_verdict,
                    )
                verdict = immediate_verdict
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
    checkout: Path | None = None,
    ledger_path: "str | Path | None" = None,
    reread: Callable[[], Sequence[cg.Resource]] | None = None,
    issuer_fetcher: cg.IssuerFetcher | None = None,
    coordinator_keys: "str | Path | Mapping[str, bytes] | None" = None,
    state_dir: "str | Path | None" = None,
) -> Decision:
    """Evaluate one payload without touching a real daemon or consuming a permit."""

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
        checkout=checkout,
        ledger_path=ledger_path,
        reread=reread,
        issuer_fetcher=issuer_fetcher,
        coordinator_keys=coordinator_keys,
        state_dir=state_dir,
    )


@dataclass(frozen=True)
class Options:
    prefix: str | None = None
    lane: str | None = None
    permit: str | None = None
    config: str | None = None
    checkout: str | None = None
    ledger: str | None = None
    coordinator_keys: str | None = None
    state_dir: str | None = None


_OPTION_FIELDS = {
    "--prefix": "prefix",
    "--lane": "lane",
    "--permit": "permit",
    "--config": "config",
    "--checkout": "checkout",
    "--ledger": "ledger",
    "--coordinator-keys": "coordinator_keys",
    "--state-dir": "state_dir",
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
    reread: Callable[[], Sequence[cg.Resource]] | None = None,
    issuer_fetcher: cg.IssuerFetcher | None = None,
) -> int:
    """Run the hook. The keyword-only injections exist for hermetic tests."""

    try:
        options = parse_args(argv)
        payload = read_payload(stdin)
        inspection = inspect(payload)
        if not inspection.destructive and not inspection.unsafe:
            return EXIT_ALLOW
        if inspection.unsafe:
            return _write_deny(
                deny_payload(
                    inspection.unsafe,
                    tool_name=inspection.tool_name,
                    target=inspection.target,
                )
            )
        if not options.permit:
            return _write_deny(
                deny_payload(
                    "no cleanup permit is configured; a destructive cleanup "
                    "requires an approved permit file",
                    tool_name=inspection.tool_name,
                    target=inspection.target,
                )
            )

        checkout = _checkout_path(options.checkout)
        _check_hook_location(checkout)
        permit_path = _resolve_under_checkout(checkout, options.permit, "--permit")
        loader = permit_loader or cg.load_permit
        permit = loader(permit_path)
        config_path = (
            _resolve_under_checkout(checkout, options.config, "--config")
            if options.config
            else None
        )
        # One shared trusted ledger outside every checkout. A relative
        # --ledger resolves against the trusted state root; any other file
        # (including a checkout-local one) denies, so a second checkout cannot
        # pick a fresh ledger to evade the consumed permit or nonce.
        try:
            ledger_path = cg.resolve_trusted_ledger(
                checkout, options.ledger, options.state_dir
            )
        except cg.PermitError as exc:
            return _write_deny(
                deny_payload(
                    str(exc),
                    tool_name=inspection.tool_name,
                    target=inspection.target,
                )
            )
        policy = build_policy(options.prefix, options.lane, permit, config_path)
        current = now or cg.utc_now()
        decision = _evaluate_inspection(
            inspection,
            policy=policy,
            permit=permit,
            inventory=inventory,
            runner=runner,
            now=current,
            checkout=checkout,
            ledger_path=ledger_path,
            reread=reread,
            issuer_fetcher=issuer_fetcher,
            coordinator_keys=options.coordinator_keys,
            state_dir=options.state_dir,
        )
        if decision.allowed:
            # One-use: append the permit_id and nonce immediately before the
            # host executes the command. The hook never executes it itself.
            try:
                cg.reserve_permit(
                    ledger_path,
                    permit,
                    inspection.command or "",
                    checkout,
                    current,
                    source="pretooluse-hook",
                )
            except (cg.PermitError, OSError, ValueError) as exc:
                return _write_deny(
                    deny_payload(
                        "the one-use permit could not be recorded immediately "
                        f"before execution: {exc}",
                        tool_name=inspection.tool_name,
                        target=permit.target,
                    )
                )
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
