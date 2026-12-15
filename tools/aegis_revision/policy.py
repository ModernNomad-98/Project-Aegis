"""Strict policy loading for automatic revision enforcement.

Policy files may only tighten the built-in limits. Unknown fields, unknown
kinds, looser limits, malformed regular expressions and unsafe values are
rejected before a guard is constructed.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


POLICY_SCHEMA = "aegis.revision-policy/1"
KEY_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,127}$")


class PolicyError(ValueError):
    """Raised when a policy is malformed or attempts to loosen a limit."""


@dataclass(frozen=True)
class KindLimit:
    max_revision: int
    continue_at: int | None
    help_at: int | None
    reopen_at: int | None = None
    reopen_through: int | None = None
    frozen: bool = False

    def to_json(self) -> dict[str, Any]:
        return {
            "max": self.max_revision,
            "continue_at": self.continue_at,
            "help_at": self.help_at,
            "reopen_at": self.reopen_at,
            "reopen_through": self.reopen_through,
            "frozen": self.frozen,
        }


DEFAULT_KINDS: dict[str, KindLimit] = {
    "work": KindLimit(7, 5, 5),
    "plan": KindLimit(5, None, 5, 4, 5),
    # A specification instrument that already exists is frozen; it cannot gain
    # a new revision through this guard.
    "ws7-spec": KindLimit(0, None, None, None, None, True),
    # Strict legacy instrument: revision four is the last; failure stops for
    # help and never creates revision five.
    "ws7-strict": KindLimit(4, None, 4),
}

_ALLOWED_TOP = {
    "schema",
    "kinds",
    "frozen",
    "authority_source_patterns",
    "rulings",
    "permit_ttl_seconds",
    "description",
}

_KIND_FIELDS = {
    "max",
    "continue_at",
    "help_at",
    "reopen_at",
    "reopen_through",
    "frozen",
}


def normalize_key(value: Any) -> str:
    """Return a canonical stable deliverable key or raise PolicyError."""
    if not isinstance(value, str):
        raise PolicyError("deliverable key must be a string")
    key = value.strip().lower()
    if key != value or not KEY_RE.match(key):
        raise PolicyError(
            "deliverable key must be lower-case and match "
            "^[a-z0-9][a-z0-9._-]{1,127}$"
        )
    return key


def _int_or_none(value: Any, name: str) -> int | None:
    if value is None:
        return None
    if type(value) is not int or value < 0:
        raise PolicyError(f"{name} must be a non-negative integer or null")
    return value


def _tighten_kind(name: str, raw: Any, default: KindLimit) -> KindLimit:
    if not isinstance(raw, dict):
        raise PolicyError(f"kind {name!r} must be an object")
    unknown = set(raw) - _KIND_FIELDS
    if unknown:
        raise PolicyError(f"kind {name!r} has unknown fields: {sorted(unknown)}")
    mx = _int_or_none(raw.get("max", default.max_revision), f"{name}.max")
    assert mx is not None
    if mx > default.max_revision:
        raise PolicyError(f"{name}.max may only be tightened")
    cont = _int_or_none(raw.get("continue_at", default.continue_at), f"{name}.continue_at")
    if cont is not None:
        if default.continue_at is None:
            raise PolicyError(f"{name}.continue_at cannot be added by a policy")
        if cont > default.continue_at or cont < 1:
            raise PolicyError(f"{name}.continue_at may only be lowered")
        if cont > mx:
            raise PolicyError(f"{name}.continue_at cannot exceed {name}.max")
    help_at = _int_or_none(raw.get("help_at", default.help_at), f"{name}.help_at")
    if help_at is not None:
        if help_at < 1 or help_at > mx:
            raise PolicyError(f"{name}.help_at must be between 1 and {name}.max")
        if default.help_at is not None and help_at > default.help_at:
            raise PolicyError(f"{name}.help_at may only be lowered")
        if default.help_at is None:
            raise PolicyError(f"{name}.help_at cannot be added by a policy")
    reopen_at = _int_or_none(raw.get("reopen_at", default.reopen_at), f"{name}.reopen_at")
    reopen_through = _int_or_none(
        raw.get("reopen_through", default.reopen_through), f"{name}.reopen_through"
    )
    if default.reopen_at is None:
        if reopen_at is not None or reopen_through is not None:
            raise PolicyError(f"{name} has no reopening rule to override")
    else:
        if reopen_at is None or reopen_through is None:
            if reopen_at is not None or reopen_through is not None:
                raise PolicyError(f"{name} reopening must be disabled in full or kept")
        else:
            if reopen_at != default.reopen_at:
                raise PolicyError(f"{name}.reopen_at cannot be changed")
            if reopen_through > default.reopen_through or reopen_through <= reopen_at:
                raise PolicyError(f"{name}.reopen_through may only be lowered, above reopen_at")
            if reopen_through > mx:
                raise PolicyError(f"{name}.reopen_through cannot exceed {name}.max")
    frozen = raw.get("frozen", default.frozen)
    if type(frozen) is not bool:
        raise PolicyError(f"{name}.frozen must be a boolean")
    if default.frozen and not frozen:
        raise PolicyError(f"{name} cannot be unfrozen by a policy")
    return KindLimit(mx, cont, help_at, reopen_at, reopen_through, frozen)


@dataclass(frozen=True)
class Policy:
    kinds: dict[str, KindLimit]
    frozen: frozenset[str]
    authority_source_patterns: tuple[re.Pattern[str], ...]
    authority_source_regexes: tuple[str, ...]
    rulings: dict[str, Any] = field(default_factory=lambda: {"mode": "deny"})
    permit_ttl_seconds: int = 86400
    description: str | None = None

    @classmethod
    def default(cls) -> "Policy":
        """The built-in policy with no authority sources: denies all starts."""
        return cls(
            kinds=dict(DEFAULT_KINDS),
            frozen=frozenset(),
            authority_source_patterns=(),
            authority_source_regexes=(),
            rulings={"mode": "deny"},
        )

    @classmethod
    def from_dict(cls, raw: Any) -> "Policy":
        if not isinstance(raw, dict):
            raise PolicyError("policy must be a JSON object")
        unknown = set(raw) - _ALLOWED_TOP
        if unknown:
            raise PolicyError(f"unknown policy fields: {sorted(unknown)}")
        if raw.get("schema") != POLICY_SCHEMA:
            raise PolicyError(f"policy schema must be {POLICY_SCHEMA!r}")
        kinds = dict(DEFAULT_KINDS)
        raw_kinds = raw.get("kinds", {})
        if not isinstance(raw_kinds, dict):
            raise PolicyError("kinds must be an object")
        for name, value in raw_kinds.items():
            if name not in DEFAULT_KINDS:
                raise PolicyError(f"unknown deliverable kind: {name!r}")
            kinds[name] = _tighten_kind(name, value, DEFAULT_KINDS[name])
        frozen_raw = raw.get("frozen", [])
        if not isinstance(frozen_raw, list) or len(frozen_raw) > 2000:
            raise PolicyError("frozen must be a list of at most 2000 keys")
        frozen = frozenset(normalize_key(k) for k in frozen_raw)
        patterns_raw = raw.get("authority_source_patterns", [])
        if not isinstance(patterns_raw, list) or len(patterns_raw) > 16:
            raise PolicyError("authority_source_patterns must be a list of at most 16 regexes")
        compiled: list[re.Pattern[str]] = []
        regexes: list[str] = []
        for pat in patterns_raw:
            if not isinstance(pat, str) or not pat or len(pat) > 512:
                raise PolicyError("each authority source pattern must be a non-empty string <= 512")
            if "\n" in pat or "\r" in pat:
                raise PolicyError("authority source patterns must not contain newlines")
            try:
                compiled.append(re.compile(pat))
            except re.error as exc:
                raise PolicyError(f"invalid authority source regex: {exc}") from exc
            regexes.append(pat)
        rulings = raw.get("rulings", {"mode": "deny"})
        if not isinstance(rulings, dict):
            raise PolicyError("rulings must be an object")
        mode = rulings.get("mode", "deny")
        if mode not in {"deny", "host", "github"}:
            raise PolicyError("rulings.mode must be deny, host or github")
        allowed_ruling = {
            "mode",
            "repository",
            "inbox_issue",
            "owner_login",
            "allowed_actions",
        }
        if set(rulings) - allowed_ruling:
            raise PolicyError("unknown rulings fields")
        clean_rulings: dict[str, Any] = {"mode": mode}
        if mode == "github":
            repo = rulings.get("repository")
            issue = rulings.get("inbox_issue")
            owner = rulings.get("owner_login")
            if not isinstance(repo, str) or not re.match(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$", repo):
                raise PolicyError("rulings.repository must be owner/name")
            if type(issue) is not int or issue < 1:
                raise PolicyError("rulings.inbox_issue must be a positive integer")
            if not isinstance(owner, str) or not re.match(r"^[A-Za-z0-9-]+$", owner):
                raise PolicyError("rulings.owner_login is invalid")
            clean_rulings.update(repository=repo, inbox_issue=issue, owner_login=owner)
        ttl = raw.get("permit_ttl_seconds", 86400)
        if type(ttl) is not int or ttl < 60 or ttl > 2592000:
            raise PolicyError("permit_ttl_seconds must be an integer from 60 to 2592000")
        description = raw.get("description")
        if description is not None and (not isinstance(description, str) or len(description) > 1000):
            raise PolicyError("description must be a short string")
        return cls(
            kinds=kinds,
            frozen=frozen,
            authority_source_patterns=tuple(compiled),
            authority_source_regexes=tuple(regexes),
            rulings=clean_rulings,
            permit_ttl_seconds=ttl,
            description=description,
        )

    @classmethod
    def load(cls, path: Path) -> "Policy":
        try:
            raw = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise PolicyError(f"cannot read policy: {exc}") from exc
        return cls.from_dict(raw)

    def kind(self, name: str) -> KindLimit:
        try:
            return self.kinds[name]
        except KeyError as exc:
            raise PolicyError(f"unknown deliverable kind: {name!r}") from exc

    def authority_source_ok(self, source: str) -> bool:
        return any(regex.fullmatch(source) for regex in self.authority_source_patterns)
