"""Command-line interface for the Aegis Claude adapter v1.

Commands:

  install   create a default policy when absent, then merge SessionStart and
            PreToolUse hook entries into <repo>/.claude/settings.json
  uninstall remove only hook commands that name tools.aegis_claude.hook
  doctor    read-only inspection of settings, hooks, policy and guard path

The adapter is repository-local. It never edits a user-level or global Claude
Code settings file, never installs a plugin or extension, and makes no network
call. It is an L2 policy adapter, not an operating-system sandbox.
"""

from __future__ import annotations

import argparse
import copy
import importlib
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Sequence

from . import (
    BACKUP_DIR_REL,
    HOOK_MODULE,
    POLICY_SCHEMA,
    SETTINGS_REL,
    TOOL_NAME,
    __version__,
)


def _import_line_policy() -> Any:
    """Import the line-policy module, or return None only when it is absent.

    A bare "except ImportError" also treated a transitive import failure inside
    the module as "unavailable", silently disabling line support. Only a
    missing "tools.aegis_guard.line_policy", or the "tools.aegis_guard"
    package that would contain it, is genuine absence; every other import
    failure propagates so the adapter fails loudly instead of degrading.
    """

    try:
        return importlib.import_module("tools.aegis_guard.line_policy")
    except ModuleNotFoundError as exc:
        if exc.name not in (
            "tools.aegis_guard",
            "tools.aegis_guard.line_policy",
        ):
            raise
        return None


line_policy = _import_line_policy()

EXIT_OK = 0
EXIT_FAIL = 1
EXIT_USAGE = 2

GUARD_MAIN_REL = Path("tools/aegis_guard/__main__.py")
GUARD_MODULE = "tools.aegis_guard"
ADOPT_MODULE = "tools.aegis_adopt"
SESSION_TIMEOUT_SECONDS = 120
HOOK_MODULE_REL = Path("tools/aegis_claude/hook.py")
DEFAULT_POLICY_REL = Path(".aegis/policy.json")
LINE_POLICY_SUFFIX = ".lines"

REQUIRED_POLICY_FIELDS = (
    "schema",
    "allowed_tools",
    "denied_tools",
    "allowed_roots",
    "denied_paths",
    "deny_outside_repo",
    "network_commands",
    "required_session_files",
)
OPTIONAL_POLICY_FIELDS = ("bash_allowlist",)
LIST_POLICY_FIELDS = (
    "allowed_tools",
    "denied_tools",
    "allowed_roots",
    "denied_paths",
    "network_commands",
    "required_session_files",
    "bash_allowlist",
)

DEFAULT_POLICY: dict[str, Any] = {
    "schema": POLICY_SCHEMA,
    "allowed_tools": ["Read", "Write", "Edit"],
    "denied_tools": ["WebFetch", "WebSearch", "Task"],
    "allowed_roots": ["."],
    "denied_paths": [
        "**/.aegis/**",
        "**/.claude/settings.json",
        "**/.claude/settings.local.json",
        "**/.git/**",
        "**/.env*",
        "**/.envrc*",
        "**/.ssh/**",
        "**/.aws/**",
        "**/.gnupg/**",
        "**/.git-credentials",
        "**/id_rsa*",
        "**/*.pem",
        "**/*.key",
        "**/secrets/**",
        "**/credentials*",
    ],
    "deny_outside_repo": True,
    "network_commands": [],
    "required_session_files": [".aegis/project.json"],
    "bash_allowlist": [],
}

# Characters that cannot be embedded safely in the one-line shell command the
# host executes. The command is quoted for spaces; these characters either
# expand in a POSIX shell inside double quotes ($, backtick) or expand in
# cmd.exe (%); rejecting them keeps install fail-closed rather than writing a
# command that can change meaning.
_SHELL_UNSAFE = frozenset({'"', "$", chr(96), "%", "\x00", "\n", "\r"})

_SAFE_SHELL_WORD = re.compile(r"[A-Za-z0-9_./:\\-]+")


class AdapterError(Exception):
    """A validation or filesystem error. The CLI prints it and exits 1."""


class UsageError(Exception):
    """An argument error detected after parsing. The CLI prints it and exits 2."""


@dataclass(frozen=True)
class HookRef:
    """One of our hook objects, with its enclosing group's matcher."""

    event: str
    matcher: str | None
    command: str


def default_policy() -> dict[str, Any]:
    """Return a fresh copy of the documented default policy."""

    return copy.deepcopy(DEFAULT_POLICY)


def _fold_win32_final_component(path: Path) -> Path:
    """Fold trailing spaces and dots that Win32 ignores in the final name.

    Win32 strips trailing U+0020 and U+002E from a file name, so
    ``policy.lines.`` and ``policy.lines `` name the same file as
    ``policy.lines``. Deriving or comparing the line-file path from the raw
    spelling would miss that alias and could overwrite the policy on a Win32
    host. On other hosts the characters are part of the name and are kept. A
    name that folds to nothing is returned unchanged, so an unusual path cannot
    become an empty component.
    """

    if os.name != "nt":
        return path
    name = path.name
    folded = name.rstrip(" .")
    if not folded or folded == name:
        return path
    return path.with_name(folded)


def line_policy_path(policy: Path) -> Path:
    """Return the generated line file that sits beside the JSON policy.

    The final component is Win32-folded first so ``policy.lines.`` and
    ``policy.lines `` derive the line path they actually name on that host.
    """

    return _fold_win32_final_component(policy).with_suffix(LINE_POLICY_SUFFIX)


def _line_policy_is_policy(policy: Path) -> bool:
    """True when the generated line path is the policy path itself.

    A ``*.lines`` policy maps to itself under :func:`line_policy_path`, so
    writing the projection would overwrite the policy and removing a stale
    line file would unlink it. Compare resolved, case-folded paths so a case
    variant is refused on a case-insensitive filesystem as well. A path that
    cannot be resolved falls back to its literal form, which still catches the
    exact suffix collision. Both sides are Win32-folded first, so a trailing
    dot or space is compared as the name Windows resolves it to.
    """

    policy = _fold_win32_final_component(policy)
    line_path = line_policy_path(policy)
    try:
        line_text = os.path.realpath(os.fspath(line_path))
        policy_text = os.path.realpath(os.fspath(policy))
    except (OSError, ValueError):
        line_text = os.fspath(line_path)
        policy_text = os.fspath(policy)
    return os.path.normcase(line_text).casefold() == os.path.normcase(
        policy_text
    ).casefold()


def _say(message: str) -> None:
    print(message)


def _warn(message: str) -> None:
    print(f"WARN {message}")


def _fail(message: str) -> None:
    print(f"FAIL {message}")


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _decode_json_object(raw: bytes, path: Path, what: str) -> dict[str, Any]:
    """Decode bytes already read from *path* into a JSON object."""

    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise AdapterError(f"{what} is not valid UTF-8: {path}") from None
    try:
        value = json.loads(text, object_pairs_hook=_reject_duplicate_keys)
    except (json.JSONDecodeError, ValueError, RecursionError) as exc:
        raise AdapterError(f"{what} is not valid JSON: {path}: {exc}") from None
    if not isinstance(value, dict):
        raise AdapterError(f"{what} must be a JSON object: {path}")
    return value


def _read_json_object(path: Path, what: str) -> dict[str, Any]:
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        raise AdapterError(f"{what} is missing: {path}") from None
    except (OSError, ValueError) as exc:
        detail = getattr(exc, "strerror", None) or str(exc)
        raise AdapterError(f"cannot read {what} {path}: {detail}") from None
    return _decode_json_object(raw, path, what)


def _load_settings(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    if not path.is_file():
        raise AdapterError(f"Claude settings path is not a file: {path}")
    return _read_json_object(path, "Claude settings")


def _shell_token(value: str) -> str:
    """Quote one path for the host's hook command line.

    Unambiguous paths stay bare, matching the documented command shape. A path
    with whitespace or shell grouping characters is enclosed in double quotes.
    Characters that would still expand inside double quotes are rejected.
    """

    if any(character in _SHELL_UNSAFE for character in value):
        raise AdapterError(
            "path contains a character that cannot be embedded safely in the "
            f"hook command: {value!r}"
        )
    if _SAFE_SHELL_WORD.fullmatch(value):
        return value
    return f'"{value}"'


def build_hook_command(aegis_path: Path, repo: Path, policy: Path) -> str:
    """Render the one hook command used for both events."""

    return " ".join(
        (
            f"PYTHONPATH={_shell_token(aegis_path.as_posix())}",
            "python",
            "-P",
            "-m",
            HOOK_MODULE,
            "--repo",
            _shell_token(repo.as_posix()),
            "--policy",
            _shell_token(policy.as_posix()),
        )
    )


def _is_our_hook(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and isinstance(value.get("command"), str)
        and HOOK_MODULE in value["command"]
    )


def _group_has_ours(group: Any) -> bool:
    if not isinstance(group, dict):
        return False
    entries = group.get("hooks")
    if not isinstance(entries, list):
        return False
    return any(_is_our_hook(entry) for entry in entries)


def _event_has_ours(groups: list[Any]) -> bool:
    return any(_group_has_ours(group) for group in groups)


def _remove_our_hooks(groups: list[Any]) -> tuple[list[Any], int]:
    """Return the event list without our hooks and the number removed.

    Foreign groups, their order and their other keys are preserved. An empty
    group created only to hold our hook is dropped; a pre-existing empty group
    with no hooks of ours is left alone.
    """

    kept_groups: list[Any] = []
    removed = 0
    for group in groups:
        if not isinstance(group, dict):
            kept_groups.append(group)
            continue
        entries = group.get("hooks")
        if not isinstance(entries, list):
            kept_groups.append(group)
            continue
        kept_entries = [entry for entry in entries if not _is_our_hook(entry)]
        removed += len(entries) - len(kept_entries)
        if kept_entries:
            clone = dict(group)
            clone["hooks"] = kept_entries
            kept_groups.append(clone)
        elif not entries:
            kept_groups.append(group)
        # else: the group existed only for our hook, so drop it.
    return kept_groups, removed


def _session_start_group(command: str) -> dict[str, Any]:
    return {"hooks": [{"type": "command", "command": command}]}


def _pre_tool_use_group(command: str) -> dict[str, Any]:
    return {
        "matcher": ".*",
        "hooks": [{"type": "command", "command": command}],
    }


def _merge_settings(
    settings: dict[str, Any], command: str, *, force: bool
) -> dict[str, Any]:
    """Return settings with our hooks merged; never mutate the input."""

    result = copy.deepcopy(settings)
    hooks = result.get("hooks")
    if hooks is None:
        hooks = {}
        result["hooks"] = hooks
    elif not isinstance(hooks, dict):
        raise AdapterError("Claude settings key 'hooks' must be an object")

    factories: tuple[tuple[str, Callable[[str], dict[str, Any]]], ...] = (
        ("SessionStart", _session_start_group),
        ("PreToolUse", _pre_tool_use_group),
    )
    for event, factory in factories:
        groups = hooks.get(event)
        if groups is None:
            groups = []
            hooks[event] = groups
        elif not isinstance(groups, list):
            raise AdapterError(
                f"Claude settings hooks.{event} must be a list of hook groups"
            )
        if force:
            cleaned, _removed = _remove_our_hooks(groups)
            hooks[event] = cleaned + [factory(command)]
        elif _event_has_ours(groups):
            # Idempotent: an existing Aegis Claude hook is left exactly as it is.
            continue
        else:
            hooks[event] = groups + [factory(command)]
    return result


def _write_bytes(path: Path, data: bytes) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    except (OSError, ValueError) as exc:
        detail = getattr(exc, "strerror", None) or str(exc)
        raise AdapterError(f"cannot write {path}: {detail}") from None


def _write_settings(path: Path, settings: dict[str, Any]) -> None:
    try:
        text = json.dumps(settings, indent=2, ensure_ascii=False) + "\n"
    except (TypeError, ValueError) as exc:
        raise AdapterError(f"cannot encode Claude settings: {exc}") from None
    _write_bytes(path, text.encode("utf-8"))


def _write_default_policy(path: Path) -> None:
    try:
        text = json.dumps(default_policy(), indent=2, ensure_ascii=False) + "\n"
    except (TypeError, ValueError) as exc:
        raise AdapterError(f"cannot encode default policy: {exc}") from None
    _write_bytes(path, text.encode("utf-8"))


def _write_line_policy(path: Path, data: bytes, entries: Sequence[Any]) -> None:
    """Write the line file, read it back, validate it, then replace atomically.

    The temporary file is read back, parsed and compared before calling
    os.replace, so a failed write, read-back, parse or projection leaves any
    previous line file untouched. The previous file is the last known good
    projection; deleting it on a failed write would turn a failed install into
    a missing projection that doctor used to report as information.
    """

    temporary: str | None = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary = tempfile.mkstemp(
            dir=path.parent, prefix=path.name + ".", suffix=".tmp"
        )
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        readback = Path(temporary).read_bytes()
        if readback != data:
            raise AdapterError(
                "line policy: read-back bytes differ from the projection"
            )
        try:
            parsed = line_policy.parse(readback)
        except line_policy.LinePolicyError as exc:
            raise AdapterError(
                f"line policy: read-back is not a valid line file: {exc}"
            ) from None
        if parsed.allow_bash != tuple(entries):
            raise AdapterError(
                "line policy: read-back projection differs from the JSON allow list"
            )
        os.replace(temporary, path)
        temporary = None
    except AdapterError:
        raise
    except (OSError, ValueError) as exc:
        detail = getattr(exc, "strerror", None) or str(exc)
        raise AdapterError(f"cannot write line policy {path}: {detail}") from None
    finally:
        if temporary is not None:
            try:
                os.unlink(temporary)
            except OSError:
                pass


def _remove_line_policy(path: Path) -> str | None:
    """Remove a line file; return an error detail, or None when it is gone."""

    try:
        path.unlink()
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as exc:
        return getattr(exc, "strerror", None) or str(exc)
    return None


def _remove_stale_line_policy(line_path: Path, message: str) -> None:
    """Remove a stale line file; inability to remove it is fatal.

    An invalid or unprojectable policy is otherwise handled as before, but a
    leftover line file would keep its old allow rules active for the ports, so
    a removal failure raises instead of warning and returning.
    """

    detail = _remove_line_policy(line_path)
    if detail is not None:
        raise AdapterError(
            f"{message}; could not remove stale line file: {detail}"
        )


def _regenerate_line_policy(policy: Path, data: dict[str, Any]) -> None:
    """Render, write, read back and pair-validate the line file.

    When the line-policy module is unavailable this warns and leaves any
    existing line file alone: absence of the generator is not evidence that the
    file is stale, and deleting a working file would disable line support. An
    unprojectable allow list is a warning, not an install failure, but only
    when the stale line file is actually removed; a removal failure raises
    because leaving it behind would keep its old allow rules active. A failure
    of the generated artefact itself (write, read-back, parse or projection
    mismatch) raises and leaves any previous line file untouched; the write is
    validated in its temporary file before the atomic replace, so a failed
    write cannot delete the last known good projection.
    """

    line_path = line_policy_path(policy)
    if line_policy is None:
        message = (
            "line policy not emitted: the line policy module is unavailable; "
            "any existing line file is left intact"
        )
        print(message, file=sys.stderr)
        return
    entries = data.get("bash_allowlist", [])
    try:
        rendered = line_policy.render(entries)
    except line_policy.ProjectionError as exc:
        message = f"line policy not emitted: {exc}"
        _remove_stale_line_policy(line_path, message)
        print(message, file=sys.stderr)
        return
    try:
        _write_line_policy(line_path, rendered, entries)
    except AdapterError as exc:
        raise AdapterError(
            f"{exc}; any previous line file was left unchanged"
        ) from None


def _timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def _backup_settings(repo: Path, settings_path: Path) -> Path:
    directory = repo / BACKUP_DIR_REL
    try:
        directory.mkdir(parents=True, exist_ok=True)
    except (OSError, ValueError) as exc:
        detail = getattr(exc, "strerror", None) or str(exc)
        raise AdapterError(
            f"cannot create backup directory {directory}: {detail}"
        ) from None
    if not directory.is_dir():
        raise AdapterError(f"backup path is not a directory: {directory}")
    candidate = directory / f"claude-settings.json.{_timestamp()}"
    suffix = 1
    while candidate.exists():
        candidate = directory / f"claude-settings.json.{_timestamp()}.{suffix}"
        suffix += 1
    try:
        data = settings_path.read_bytes()
    except (OSError, ValueError) as exc:
        detail = getattr(exc, "strerror", None) or str(exc)
        raise AdapterError(f"cannot read settings for backup: {detail}") from None
    _write_bytes(candidate, data)
    return candidate


def _existing_directory(raw: str, label: str) -> Path:
    try:
        path = Path(raw).expanduser().resolve(strict=True)
    except FileNotFoundError:
        raise AdapterError(f"{label} not found: {raw}") from None
    except (OSError, ValueError) as exc:
        raise AdapterError(f"cannot resolve {label} {raw}: {exc}") from None
    if not path.is_dir():
        raise AdapterError(f"{label} is not a directory: {raw}")
    return path


def _target_path(raw: str, label: str) -> Path:
    try:
        return Path(raw).expanduser().resolve(strict=False)
    except (OSError, ValueError) as exc:
        raise AdapterError(f"cannot resolve {label} {raw}: {exc}") from None


def _read_policy_bytes(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except (OSError, ValueError) as exc:
        detail = getattr(exc, "strerror", None) or str(exc)
        raise AdapterError(f"policy file is unreadable: {path}: {detail}") from None


def install(
    repo_raw: str,
    aegis_raw: str,
    policy_raw: str,
    *,
    force: bool = False,
) -> int:
    """Create the default policy if absent and merge the two hooks."""

    repo = _existing_directory(repo_raw, "repository")
    aegis = _existing_directory(aegis_raw, "Aegis checkout")
    if _is_inside_path(aegis, repo):
        raise AdapterError(
            "Aegis checkout must be outside the repository: "
            f"--aegis-path {aegis} is inside --repo {repo}"
        )
    guard_main = aegis / GUARD_MAIN_REL
    if not guard_main.is_file():
        raise AdapterError(
            "Aegis checkout does not contain "
            f"{GUARD_MAIN_REL.as_posix()}: {aegis}"
        )
    policy = _target_path(policy_raw, "policy")
    if _line_policy_is_policy(policy):
        raise UsageError(
            "a *.lines policy path is not supported: install derives the "
            f"generated line file by replacing the suffix with "
            f"'{LINE_POLICY_SUFFIX}', so this path is the line file itself: "
            f"{policy}; use a JSON policy name such as .aegis/policy.json"
        )
    policy_bytes: bytes | None = None
    if policy.exists():
        if not policy.is_file():
            raise AdapterError(f"policy path is not a file: {policy}")
        policy_bytes = _read_policy_bytes(policy)

    # Settle the generated line file before reading or building anything for
    # settings. The ports read the line file, so a later settings failure must
    # not leave a stale projection behind (and a changed policy must be
    # projected even when the settings file is malformed).
    policy_created = not policy.exists()
    if policy_created:
        _write_default_policy(policy)
        policy_data = default_policy()
        policy_problem = None
    else:
        if policy_bytes is None:
            # The policy appeared after the probe above. Read it once here with
            # the same fatal I/O semantics rather than treating a read failure
            # as a content problem.
            policy_bytes = _read_policy_bytes(policy)
        try:
            policy_data = _decode_json_object(policy_bytes, policy, "policy")
        except AdapterError as exc:
            policy_data = None
            policy_problem = str(exc)
        else:
            policy_problem = _policy_data_problem(policy_data, policy)

    line_path = line_policy_path(policy)
    if policy_problem is not None:
        message = f"line policy not emitted: {policy_problem}"
        _remove_stale_line_policy(line_path, message)
        print(message, file=sys.stderr)
    else:
        _regenerate_line_policy(policy, policy_data)

    settings_path = repo / SETTINGS_REL
    settings = _load_settings(settings_path)
    command = build_hook_command(aegis, repo, policy)
    merged = _merge_settings(settings, command, force=force)
    changed = merged != settings

    backup: Path | None = None
    if changed:
        if settings_path.exists():
            backup = _backup_settings(repo, settings_path)
        _write_settings(settings_path, merged)

    if policy_created:
        _say(f"{TOOL_NAME}: created default policy: {policy}")
    else:
        _say(f"{TOOL_NAME}: policy kept: {policy}")
    if backup is not None:
        _say(f"{TOOL_NAME}: settings backup: {backup}")
    if changed:
        _say(f"{TOOL_NAME}: settings updated: {settings_path}")
    else:
        _say(f"{TOOL_NAME}: settings already up to date: {settings_path}")
    _say(f"{TOOL_NAME}: hooks: SessionStart, PreToolUse")
    return EXIT_OK


def _collect_our_refs(settings: dict[str, Any], event: str) -> list[HookRef]:
    hooks = settings.get("hooks")
    if not isinstance(hooks, dict):
        return []
    groups = hooks.get(event)
    if not isinstance(groups, list):
        return []
    refs: list[HookRef] = []
    for group in groups:
        if not isinstance(group, dict):
            continue
        entries = group.get("hooks")
        if not isinstance(entries, list):
            continue
        matcher = group.get("matcher")
        matcher_value = matcher if isinstance(matcher, str) else None
        for entry in entries:
            if _is_our_hook(entry):
                refs.append(
                    HookRef(
                        event=event,
                        matcher=matcher_value,
                        command=entry["command"],
                    )
                )
    return refs


def uninstall(repo_raw: str) -> int:
    """Remove only hook commands that contain tools.aegis_claude.hook."""

    repo = _existing_directory(repo_raw, "repository")
    settings_path = repo / SETTINGS_REL
    settings = _load_settings(settings_path)
    hooks = settings.get("hooks")
    if hooks is None:
        _say(f"{TOOL_NAME}: no Claude settings hooks to remove: {settings_path}")
        return EXIT_OK
    if not isinstance(hooks, dict):
        raise AdapterError("Claude settings key 'hooks' must be an object")

    changed = False
    removed_total = 0
    for event in list(hooks):
        groups = hooks.get(event)
        if not isinstance(groups, list):
            continue
        cleaned, removed = _remove_our_hooks(groups)
        if not removed:
            continue
        changed = True
        removed_total += removed
        if cleaned:
            hooks[event] = cleaned
        else:
            del hooks[event]

    if not changed:
        _say(f"{TOOL_NAME}: no Aegis Claude hooks found: {settings_path}")
        return EXIT_OK

    if not hooks:
        del settings["hooks"]
    _write_settings(settings_path, settings)
    _say(
        f"{TOOL_NAME}: removed {removed_total} Aegis Claude hook(s): "
        f"{settings_path}"
    )
    _say(
        f"{TOOL_NAME}: settings backups are retained under "
        f"{BACKUP_DIR_REL}"
    )
    return EXIT_OK


def _policy_data_problem(data: dict[str, Any], path: Path) -> str | None:
    """The adapter's policy checks, without three stricter guard checks.

    Omits the guard loader's V7 check (a ``bash_allowlist`` entry that is blank
    after strip), V9 (``denied_paths`` glob compilation) and V10
    (``required_session_files`` normalisation). The omission is observable: a
    policy with ``"bash_allowlist": ["   "]`` installs with exit 0 and projects
    the blank entry, but the guard rejects it when it loads the policy.
    """

    if data.get("schema") != POLICY_SCHEMA:
        return f"policy schema is not {POLICY_SCHEMA}: {path}"
    missing = [field for field in REQUIRED_POLICY_FIELDS if field not in data]
    if missing:
        return "policy is missing field(s): " + ", ".join(missing)
    allowed = set(REQUIRED_POLICY_FIELDS) | set(OPTIONAL_POLICY_FIELDS)
    unknown = sorted(field for field in data if field not in allowed)
    if unknown:
        return "policy has unknown field(s): " + ", ".join(unknown)
    if type(data.get("deny_outside_repo")) is not bool:
        return "policy field 'deny_outside_repo' must be a boolean"
    for field in LIST_POLICY_FIELDS:
        if field not in data:
            continue
        value = data[field]
        if type(value) is not list:
            return f"policy field '{field}' must be a list of strings"
        for index, item in enumerate(value):
            if type(item) is not str or item == "":
                return (
                    f"policy field '{field}' item {index} must be a "
                    "non-empty string"
                )
            if "\x00" in item:
                return f"policy field '{field}' item {index} must not contain NUL"
    return None


def _policy_problem(path: Path) -> str | None:
    try:
        if not path.is_file():
            return f"policy is missing or not a file: {path}"
        data = _read_json_object(path, "policy")
    except AdapterError as exc:
        return str(exc)
    return _policy_data_problem(data, path)


def _same_path(left: Path, right: Path) -> bool:
    try:
        left_value = os.path.normcase(os.path.realpath(os.fspath(left)))
        right_value = os.path.normcase(os.path.realpath(os.fspath(right)))
    except (OSError, ValueError):
        return False
    return left_value == right_value


def _is_inside_path(path: Path, root: Path) -> bool:
    """Case-folded containment for the install-time checkout check."""

    try:
        child = os.path.normcase(os.path.realpath(os.fspath(path))).casefold()
        parent = os.path.normcase(os.path.realpath(os.fspath(root))).casefold()
    except (OSError, ValueError):
        return False
    if child == parent:
        return True
    try:
        return os.path.commonpath([child, parent]) == parent
    except ValueError:
        return False


@dataclass(frozen=True)
class ParsedHook:
    aegis_path: Path
    repo: Path
    policy: Path


def _next_value(tokens: list[str], index: int, flag: str) -> str:
    if index + 1 >= len(tokens):
        raise AdapterError(f"hook command ends after {flag}")
    value = tokens[index + 1]
    if value == "" or value.startswith("-"):
        raise AdapterError(f"hook command has no value for {flag}")
    return value


def _parse_hook_command(command: str) -> ParsedHook:
    try:
        tokens = shlex.split(command, posix=True)
    except ValueError as exc:
        raise AdapterError(f"hook command cannot be parsed: {exc}") from None
    if not tokens:
        raise AdapterError("hook command is empty")
    if HOOK_MODULE not in tokens:
        raise AdapterError(f"hook command does not name {HOOK_MODULE}")
    if "-P" not in tokens:
        raise AdapterError("hook command does not pass -P to python")

    pythonpath: str | None = None
    repo_value: str | None = None
    policy_value: str | None = None
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token.startswith("PYTHONPATH="):
            pythonpath = token.split("=", 1)[1]
        elif token == "--repo":
            repo_value = _next_value(tokens, index, "--repo")
            index += 1
        elif token.startswith("--repo="):
            repo_value = token.split("=", 1)[1]
        elif token == "--policy":
            policy_value = _next_value(tokens, index, "--policy")
            index += 1
        elif token.startswith("--policy="):
            policy_value = token.split("=", 1)[1]
        index += 1

    if pythonpath is None or pythonpath == "":
        raise AdapterError("hook command does not set PYTHONPATH")
    if repo_value is None or repo_value == "":
        raise AdapterError("hook command does not pass --repo")
    if policy_value is None or policy_value == "":
        raise AdapterError("hook command does not pass --policy")

    candidates = [
        Path(entry).expanduser().resolve(strict=False)
        for entry in pythonpath.split(os.pathsep)
        if entry
    ]
    if not candidates:
        raise AdapterError("hook command PYTHONPATH is empty")
    aegis_path = candidates[0]
    for candidate in candidates:
        if (candidate / GUARD_MAIN_REL).is_file():
            aegis_path = candidate
            break

    return ParsedHook(
        aegis_path=aegis_path,
        repo=Path(repo_value).expanduser().resolve(strict=False),
        policy=Path(policy_value).expanduser().resolve(strict=False),
    )


def _session_reason(stdout: str, stderr: str, returncode: int) -> str:
    """Return the one-line reason from a Guard session decision."""

    for stream in (stdout, stderr):
        if not stream.strip():
            continue
        try:
            value = json.loads(stream)
        except (json.JSONDecodeError, ValueError):
            value = None
        if isinstance(value, dict):
            for key in ("reason", "error"):
                reason = value.get(key)
                if isinstance(reason, str) and reason.strip():
                    return " ".join(reason.split())
        return " ".join(stream.split())
    return f"aegis_guard session exited {returncode}"


def _session_text(value: str, limit: int = 500) -> str:
    """Strip C0/C1 control characters from one stderr fragment."""

    stripped = "".join(
        character
        for character in value
        if not (ord(character) < 0x20 or 0x7F <= ord(character) <= 0x9F)
    )
    collapsed = " ".join(stripped.split())
    if len(collapsed) > limit:
        collapsed = collapsed[: limit - 3] + "..."
    return collapsed


def _session_recovery(reason: str) -> str:
    """Return one safe owner-run recovery action for a session denial.

    The line names the plan's placeholders (R for the repository, A for the
    Aegis checkout, P for the policy) and never interpolates a raw path, so a
    path with spaces or shell metacharacters cannot reach the command. The
    printed command sets PYTHONPATH and uses -P, so it runs from any directory.
    Doctor only prints this line; it never runs setup or repair.
    """

    reason = _session_text(reason)
    lowered = reason.lower()
    if "timed out" in lowered or "cannot run" in lowered:
        return "confirm the Aegis checkout and Python used by the hook are available"
    if "missing session file:" in lowered:
        name = (
            reason.split(":", 1)[1].strip()
            if ":" in reason
            else "F"
        )
        return f"restore the required session file {_session_text(name, 120)}"
    if "session marker" in lowered:
        return (
            f'run "PYTHONPATH=A python -P -m {ADOPT_MODULE} adopt '
            '--repo R --aegis-path A" (POSIX) or '
            f'"$env:PYTHONPATH=A; python -P -m {ADOPT_MODULE} adopt '
            '--repo R --aegis-path A" (PowerShell) from any directory'
        )
    if "session file" in lowered:
        return "repair the required_session_files entries in policy P"
    return "repair policy P"


def _doctor_hooks_problem(
    parsed_hooks: list[tuple[str, ParsedHook]],
    multiple_refs: list[tuple[str, int]],
    trusted_aegis: Path,
    repo: Path,
) -> tuple[str, str] | None:
    """Describe every untrusted or ambiguous configured hook.

    The second value is the recovery kind:

    * "install_trusted" - install from the trusted running checkout so every
      hook names it (any hook that does not name the running checkout,
      including a uniform set of hooks naming one different-but-trusted
      checkout, a multi-hook event, or a policy mismatch).
    * "install_external" - the running checkout is inside the repository, so
      the operator must install from an independently trusted external
      checkout and re-run doctor from it.

    Doctor never tells the operator to run doctor from a settings-named
    checkout: that would let the configuration under test choose the validator
    that judges it.
    """

    problems: list[str] = []
    trusted_shown = _session_text(str(trusted_aegis))
    inside_running = _is_inside_path(trusted_aegis, repo)
    if inside_running:
        problems.append(
            f"the running Aegis checkout {trusted_shown} is inside the repository"
        )
    policies: set[str] = set()
    for event, count in multiple_refs:
        problems.append(
            f"the {event} event has {count} Aegis Claude hooks; expected one"
        )
    for event, parsed in parsed_hooks:
        shown = _session_text(str(parsed.aegis_path))
        policies.add(str(parsed.policy))
        if _is_inside_path(parsed.aegis_path, repo):
            problems.append(
                f"the {event} hook checkout {shown} is inside the repository"
            )
        elif not _same_path(parsed.aegis_path, trusted_aegis):
            problems.append(
                f"the {event} hook checkout {shown} is not the running Aegis "
                f"checkout {trusted_shown}"
            )
    if len(policies) > 1:
        problems.append("the configured hooks name different policies")
    if not problems:
        return None
    if inside_running:
        return "; ".join(problems), "install_external"
    return "; ".join(problems), "install_trusted"


def _run_session_check(
    repo: Path, aegis_path: Path, policy: Path
) -> tuple[int, str, str]:
    """Run Guard's read-only session command with a bounded timeout."""

    command = [
        sys.executable or "python",
        "-P",
        "-m",
        GUARD_MODULE,
        "session",
        "--policy",
        str(policy),
        "--repo",
        str(repo),
    ]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(aegis_path)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        result = subprocess.run(
            command,
            cwd=str(aegis_path),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=SESSION_TIMEOUT_SECONDS,
            check=False,
            shell=False,
        )
    except subprocess.TimeoutExpired:
        raise AdapterError(
            f"session check timed out after {SESSION_TIMEOUT_SECONDS} seconds"
        ) from None
    except OSError as exc:
        raise AdapterError(f"cannot run the session check: {exc}") from None
    return result.returncode, result.stdout or "", result.stderr or ""


def _line_policy_finding(
    policy: Path, policy_problem: str | None
) -> tuple[str, str] | None:
    """Compare the generated line file with the JSON policy's projection.

    Returns (kind, message) where kind is ``ok``, ``info`` or ``fail``, or None
    when there is nothing to report. Presence is tested with
    :func:`os.path.lexists`, so a dangling symlink is a present but unusable
    file (a failure), not an absent one. An absent line file is information
    when the policy projects no bash entries, and a failure when it projects
    some; an unprojectable policy is information when no line file exists and
    a failure when one does; a parsed line file must equal the projection
    exactly.
    """

    line_path = line_policy_path(policy)
    exists = os.path.lexists(line_path)
    if policy_problem is not None:
        if exists:
            return "fail", f"line policy: stale or unverifiable: {line_path}"
        return None
    if line_policy is None:
        if exists:
            return (
                "fail",
                f"line policy: unverifiable: {line_path}: "
                "the line policy module is unavailable",
            )
        return "info", "line policy: unavailable: the line policy module is missing"
    try:
        data = _read_json_object(policy, "policy")
    except AdapterError as exc:
        if exists:
            return "fail", f"line policy: stale or unverifiable: {exc}"
        return None
    problem = _policy_data_problem(data, policy)
    if problem is not None:
        if exists:
            return "fail", f"line policy: stale or unverifiable: {problem}"
        return None
    entries = data.get("bash_allowlist", [])
    try:
        expected = line_policy.render(entries)
    except line_policy.ProjectionError as exc:
        message = f"line policy: not projectable: {exc}"
        return ("fail" if exists else "info"), message
    if not exists:
        if entries:
            return (
                "fail",
                f"line policy: missing for a non-empty allow list: {line_path}",
            )
        return "info", f"line policy not installed: {line_path}"
    if not line_path.is_file():
        return "fail", f"line policy: not a file: {line_path}"
    try:
        actual = line_path.read_bytes()
    except (OSError, ValueError) as exc:
        detail = getattr(exc, "strerror", None) or str(exc)
        return "fail", f"line policy: unreadable: {line_path}: {detail}"
    try:
        parsed = line_policy.parse(actual)
    except line_policy.LinePolicyError as exc:
        return "fail", f"line policy: parse error: {exc}"
    expected_entries = tuple(entries)
    if parsed.allow_bash != expected_entries:
        only_line = sorted(
            (Counter(parsed.allow_bash) - Counter(expected_entries)).elements()
        )
        only_json = sorted(
            (Counter(expected_entries) - Counter(parsed.allow_bash)).elements()
        )
        parts: list[str] = []
        if only_line:
            parts.append(
                "entries only in the line file: "
                + ", ".join(repr(value) for value in only_line)
            )
        if only_json:
            parts.append(
                "entries only in the JSON: "
                + ", ".join(repr(value) for value in only_json)
            )
        if not parts:
            parts.append("the allow-list order differs")
        return "fail", "line policy: pair drift: " + "; ".join(parts)
    if actual != expected:
        return (
            "fail",
            "line policy: pair drift: the line file bytes are not the "
            f"projection: {line_path}",
        )
    return "ok", f"line policy: {line_path}"


def doctor(repo_raw: str) -> int:
    """Read-only checks. Print OK/WARN/FAIL lines and return 0 or 1."""

    failures = 0

    def fail(message: str) -> None:
        nonlocal failures
        failures += 1
        _fail(message)

    try:
        repo = _existing_directory(repo_raw, "repository")
    except AdapterError as exc:
        fail(str(exc))
        return EXIT_FAIL
    _say(f"OK   repository: {repo}")

    settings_path = repo / SETTINGS_REL
    if not settings_path.is_file():
        fail(f"settings: missing {settings_path}")
        return EXIT_FAIL
    try:
        settings = _load_settings(settings_path)
    except AdapterError as exc:
        fail(f"settings: {exc}")
        return EXIT_FAIL
    _say(f"OK   settings: {settings_path}")

    reported_guards: set[Path] = set()
    reported_hooks: set[Path] = set()
    reported_policies: set[Path] = set()
    reported_line_policies: set[str] = set()
    parsed_hooks: list[tuple[str, ParsedHook]] = []
    multiple_refs: list[tuple[str, int]] = []
    for event in ("SessionStart", "PreToolUse"):
        refs = _collect_our_refs(settings, event)
        if not refs:
            fail(f"hook[{event}]: no command containing {HOOK_MODULE}")
            continue
        if len(refs) > 1:
            multiple_refs.append((event, len(refs)))
        for ref in refs:
            if event == "PreToolUse" and ref.matcher != ".*":
                fail(
                    f"hook[PreToolUse]: matcher is {ref.matcher!r}; expected '.*'"
                )
            if event == "SessionStart" and ref.matcher is not None:
                _warn("hook[SessionStart]: a matcher is present but unused")
            try:
                parsed = _parse_hook_command(ref.command)
            except AdapterError as exc:
                fail(f"hook[{event}]: {exc}")
                continue
            parsed_hooks.append((event, parsed))
            if not _same_path(parsed.repo, repo):
                fail(f"hook[{event}]: --repo {parsed.repo} does not match {repo}")
            guard_main = parsed.aegis_path / GUARD_MAIN_REL
            if not guard_main.is_file():
                fail(f"guard: missing {guard_main}")
            elif guard_main not in reported_guards:
                reported_guards.add(guard_main)
                _say(f"OK   guard: {guard_main}")
            hook_module = parsed.aegis_path / HOOK_MODULE_REL
            if not hook_module.is_file():
                fail(f"hook: missing {hook_module}")
            elif hook_module not in reported_hooks:
                reported_hooks.add(hook_module)
                _say(f"OK   hook module: {hook_module}")
            policy_problem = _policy_problem(parsed.policy)
            if policy_problem is not None:
                fail(f"policy: {policy_problem}")
            elif parsed.policy not in reported_policies:
                reported_policies.add(parsed.policy)
                _say(f"OK   policy: {parsed.policy}")
            line_key = str(parsed.policy)
            if line_key not in reported_line_policies:
                reported_line_policies.add(line_key)
                finding = _line_policy_finding(parsed.policy, policy_problem)
                if finding is not None:
                    kind, message = finding
                    if kind == "fail":
                        fail(message)
                    elif kind == "info":
                        _say(f"INFO {message}")
                    else:
                        _say(f"OK   {message}")

    _warn(
        "SessionStart: advisory and may be ignored; observed Claude Code "
        "2.1.311 continued after exit 2, so L1 is UNRUN (not achieved)"
    )

    if failures:
        print(
            f"{TOOL_NAME}: configuration invalid; "
            f"doctor found {failures} problem(s)"
        )
        return EXIT_FAIL

    trusted_aegis = Path(__file__).resolve().parents[2]
    hooks_problem = _doctor_hooks_problem(
        parsed_hooks, multiple_refs, trusted_aegis, repo
    )
    if hooks_problem is not None:
        problem, recovery_kind = hooks_problem
        _fail("session prerequisite could not be evaluated: " + problem)
        if recovery_kind == "install_external":
            print(
                f"{TOOL_NAME}: recovery: run from A (an independently trusted "
                "Aegis checkout outside the repository; this doctor is running "
                "from a checkout inside the repository): PYTHONPATH=A python -P "
                f"-m tools.aegis_claude install --repo R --aegis-path A --policy "
                "P --force so every hook names the external checkout A, then "
                "re-run doctor from A; run it outside the guarded session "
                "(doctor never runs setup or repair)"
            )
        else:
            print(
                f"{TOOL_NAME}: recovery: run from A (the trusted checkout this "
                "doctor is running from): PYTHONPATH=A python -P -m "
                "tools.aegis_claude install --repo R --aegis-path A --policy P "
                "--force so every hook names the trusted checkout, then re-run "
                "doctor; run it outside the guarded session (doctor never runs "
                "setup or repair)"
            )
        print(
            f"{TOOL_NAME}: configuration valid; session prerequisite not satisfied"
        )
        return EXIT_FAIL

    if not parsed_hooks:
        _fail(
            "session prerequisite could not be evaluated: no Aegis hook "
            "command identified the checkout and policy"
        )
        print(
            f"{TOOL_NAME}: configuration valid; session prerequisite not satisfied"
        )
        return EXIT_FAIL

    session_aegis = trusted_aegis
    session_policy = parsed_hooks[0][1].policy

    try:
        returncode, stdout, stderr = _run_session_check(
            repo, session_aegis, session_policy
        )
    except AdapterError as exc:
        reason = _session_text(str(exc))
        _fail(f"session prerequisite could not be evaluated: {reason}")
        recovery = _session_recovery(reason)
        print(
            f"{TOOL_NAME}: recovery: {recovery}; run it outside the guarded "
            "session (doctor never runs setup or repair)"
        )
        print(
            f"{TOOL_NAME}: configuration valid; session prerequisite not satisfied"
        )
        return EXIT_FAIL

    reason = _session_text(_session_reason(stdout, stderr, returncode))
    if returncode == 0:
        _say(f"OK   session prerequisite: {reason}")
        print(f"{TOOL_NAME}: configuration valid; session prerequisites satisfied")
        return EXIT_OK

    _fail(f"session prerequisite: {reason}")
    recovery = _session_recovery(reason)
    print(
        f"{TOOL_NAME}: recovery: {recovery}; run it outside the guarded session "
        "(doctor never runs setup or repair)"
    )
    print(f"{TOOL_NAME}: configuration valid; session prerequisite not satisfied")
    return EXIT_FAIL


class AdapterParser(argparse.ArgumentParser):
    """Argument parser that exits 2 for usage errors."""

    def error(self, message: str) -> None:
        self.print_usage(sys.stderr)
        self.exit(EXIT_USAGE, f"{self.prog}: error: {message}\n")


def build_parser() -> argparse.ArgumentParser:
    parser = AdapterParser(
        prog="aegis_claude",
        description=(
            "Repository-local Claude Code hooks for Aegis Guard. This is an L2 "
            "policy adapter, not an operating-system sandbox."
        ),
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    commands = parser.add_subparsers(
        dest="command", required=True, metavar="COMMAND"
    )

    install_parser = commands.add_parser(
        "install",
        help="create a default policy and merge repository-local hooks",
        description=(
            "Create the policy when absent, then merge SessionStart and "
            "PreToolUse hooks into <repo>/.claude/settings.json."
        ),
    )
    install_parser.add_argument("--repo", required=True, metavar="PATH")
    install_parser.add_argument(
        "--aegis-path", required=True, metavar="PATH", dest="aegis_path"
    )
    install_parser.add_argument("--policy", required=True, metavar="PATH")
    install_parser.add_argument(
        "--force",
        action="store_true",
        help="replace existing Aegis Claude hooks; foreign hooks are preserved",
    )

    uninstall_parser = commands.add_parser(
        "uninstall",
        help="remove only Aegis Claude hooks",
        description=(
            "Remove only hook commands containing tools.aegis_claude.hook; "
            "foreign hooks and backups are left in place."
        ),
    )
    uninstall_parser.add_argument("--repo", required=True, metavar="PATH")

    doctor_parser = commands.add_parser(
        "doctor",
        help="read-only check of the installed configuration",
        description=(
            "Check settings, both hooks, the policy and the Aegis Guard path "
            "without writing anything."
        ),
    )
    doctor_parser.add_argument("--repo", required=True, metavar="PATH")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    try:
        namespace = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 0

    try:
        if namespace.command == "install":
            return install(
                namespace.repo,
                namespace.aegis_path,
                namespace.policy,
                force=bool(namespace.force),
            )
        if namespace.command == "uninstall":
            return uninstall(namespace.repo)
        if namespace.command == "doctor":
            return doctor(namespace.repo)
        raise AdapterError(f"unknown command: {namespace.command}")
    except UsageError as exc:
        print(f"{TOOL_NAME}: error: {exc}", file=sys.stderr)
        return EXIT_USAGE
    except AdapterError as exc:
        print(f"{TOOL_NAME}: error: {exc}", file=sys.stderr)
        return EXIT_FAIL
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"{TOOL_NAME}: unexpected error: {exc}", file=sys.stderr)
        return EXIT_FAIL


if __name__ == "__main__":
    raise SystemExit(main())
