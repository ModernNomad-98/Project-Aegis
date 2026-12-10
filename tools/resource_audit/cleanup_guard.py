#!/usr/bin/env python3
"""AEGIS-DESTRUCTIVE-CLEANUP-001: a read-only-first guard for destructive cleanup.

The rule is stated in AGENTS.md and in .claude/skills/ai-closeout-reporter/SKILL.md:
a destructive cleanup may only target resources identified by an explicit
immutable project ID and resource list, verified against a pre-cleanup
inventory and approved by the coordinator.

This module is dependency-free (Python standard library only). Docker and
Supabase are reached only through injected callables, so the tests use fake
runners and executors and never touch a real engine. The issuer comment is also
reached through an injectable fetcher; production fetches the GitHub issue
comment and the tests inject a fake, so no test uses the network. The default
commands are read-only: 'inventory' and 'audit' inspect; 'run' executes only
with a valid, execution-time-verified permit and re-validates the exact command
and inventory immediately before the call.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import hmac
import json
import os
import re
import secrets
import shlex
import subprocess
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

# 'python -P' does not prepend this directory to sys.path. Add the trusted
# sibling directory explicitly so the isolated signing module always imports,
# whether the guard is run as a script or loaded by the test harness.
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import cleanup_signing as signing  # noqa: E402  (path is prepared above)

RULE_ID = "AEGIS-DESTRUCTIVE-CLEANUP-001"
LEDGER_SCHEMA = "aegis.cleanup-ledger/3"
SNAPSHOT_SCHEMA = "aegis.cleanup-snapshot/1"
PERMIT_SCHEMA = "aegis.cleanup-permit/3"
TRUSTED_LEDGER_NAME = "cleanup-ledger.json"
TRUSTED_STATE_ENV = "AEGIS_CLEANUP_STATE_DIR"
COORDINATOR_KEYS_ENV = "AEGIS_COORDINATOR_KEYS"
COORDINATOR_SEED_ENV = "AEGIS_COORDINATOR_SEED_FILE"
ANCHOR_SCHEMA = "aegis.cleanup-ledger-anchor/1"
ANCHOR_KEY_NAME = "cleanup-ledger-anchor.key"
ANCHOR_DIR_NAME = "cleanup-anchors"
ANCHOR_SUFFIX = ".anchor.json"
GENESIS_RECORD_HASH = "0" * 64
IDENTITY_RE = re.compile(r"^[0-9a-f]{64}$")
# Test-only hook: the suite needs disposable state roots. Production code never
# sets this, and the guard CLI has no option that can. A caller that can execute
# Python in the checkout is already able to edit the checkout, so this switch is
# not the security boundary; the fixed CLI paths and the coordinator trust
# anchor are.
_ALLOW_TEST_STATE_ROOT = False

ALLOWED_STATUSES = frozenset({"owned"})
REQUIRED_LABELS = ("aegis.project", "aegis.item", "aegis.owner")
HARD_DENY_VERBS = frozenset({"system-prune", "volume-prune"})
WILDCARD_RE = re.compile(r"[*?\[\]{}]")
SHELL_META_RE = re.compile(r"[;&|\x60$<>\n\r]")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
CONTAINER_ID_RE = re.compile(r"^[0-9a-f]{12,64}$")
VOLUME_FLAGS = frozenset({"--no-backup", "--volumes", "-v"})

# A GitHub login is the provenance handle, not the authorization. The record
# URL is an immutable issue/PR comment link: the numeric comment ID is the
# stable part, and it must match issuer.record_id exactly. The authorization is
# the coordinator-only Ed25519 signature over the exact operation.
GITHUB_LOGIN_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")
ISSUER_RECORD_RE = re.compile(
    r"^https://github\.com/(?P<owner>[A-Za-z0-9_.-]+)/(?P<repo>[A-Za-z0-9_.-]+)/"
    r"(?:issues|pull)/(?P<number>[1-9][0-9]*)#issuecomment-(?P<comment>[1-9][0-9]*)$"
)
# The only repository whose issue/PR comments can authorize a cleanup in this
# project. A comment in any other repository is not this project's record,
# even when its author matches the permit's issuer login.
ISSUER_REPO = "ModernNomad-98/Project-Aegis"
ISSUER_API_ROOT = "https://api.github.com"
ISSUER_API_VERSION = "2022-11-28"
ISSUER_FETCH_TIMEOUT = 15.0
MAX_ISSUER_RECORD_BYTES = 1024 * 1024
# The fetched comment must carry exactly one canonical binding block naming the
# exact operation the permit authorizes. A comment whose author, repository and
# URL are genuine can still approve a different target, resource list or volume
# policy; the body block closes that gap. There is no second parser: the guard
# and the hook both call verify_issuer, which calls binding_errors.
PERMIT_BINDING_MARKER = "AEGIS-CLEANUP-PERMIT"
PERMIT_BINDING_FIELDS = ("permit_id", "target", "resources", "volumes")
LEDGER_LOCK_SUFFIX = ".lock"
NONCE_RE = re.compile(r"^[A-Za-z0-9._~-]{16,128}$")
PLACEHOLDER_RE = re.compile(
    r"[<>]|placeholder|changeme|change-me|your[-_ ]?name|not-a-grant|"
    r"(?<![A-Za-z0-9])(?:example|todo|tbd)(?![A-Za-z0-9])",
    re.IGNORECASE,
)
PLACEHOLDER_ROLE_VALUES = frozenset({"self", "lane", "agent", "unknown", "none"})

Runner = Callable[[Sequence[str]], str]
Executor = Callable[[Sequence[str]], int]
# A fetcher receives the GitHub API URL for one issue comment and returns the
# decoded JSON object. Tests inject a fake so no test reaches the network.
IssuerFetcher = Callable[[str], Mapping[str, Any]]


class PermitError(ValueError):
    """A permit is malformed or cannot be read."""


class InventoryError(RuntimeError):
    """The inventory runner failed or returned unreadable data."""


class IssuerFetchError(RuntimeError):
    """The issuer record could not be fetched or decoded; cleanup denies."""


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def parse_instant(value: str) -> datetime:
    """Parse an ISO-8601 instant; naive values are treated as UTC."""
    text = str(value).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _labels(raw: Any) -> dict[str, str]:
    if isinstance(raw, Mapping):
        return {str(key): str(value) for key, value in raw.items()}
    result: dict[str, str] = {}
    if isinstance(raw, str):
        for part in raw.split(","):
            if "=" in part:
                key, value = part.split("=", 1)
                result[key.strip()] = value.strip()
    return result


def _strip_quotes(token: str) -> str:
    if len(token) >= 2 and token[0] == token[-1] and token[0] in "\"'":
        return token[1:-1]
    return token


def split_command(command: str) -> tuple[list[str], str | None]:
    """Split a command string into argv without invoking a shell.

    Shell metacharacters are rejected: the guard executes argv directly, so a
    command that needs a shell would not be the command that was approved.
    """
    if not isinstance(command, str) or not command.strip():
        return [], "empty command"
    if SHELL_META_RE.search(command):
        return [], "shell metacharacters are not accepted; pass the command as argv"
    try:
        if os.name == "nt":
            lexer = shlex.shlex(command, posix=False)
            lexer.whitespace_split = True
            lexer.commenters = ""
            argv = [_strip_quotes(token) for token in lexer]
        else:
            argv = shlex.split(command)
    except ValueError as exc:
        return [], f"cannot parse command: {exc}"
    return argv, None


@dataclass(frozen=True)
class Policy:
    """The approved app prefix and lane for this cleanup."""

    project_prefix: str
    lane: str
    config_default: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "project_prefix", str(self.project_prefix or "").strip().lower())
        object.__setattr__(self, "lane", str(self.lane or "").strip().lower())
        if self.config_default is not None:
            object.__setattr__(self, "config_default", str(self.config_default).strip().lower() or None)


def _normalized_resource_keys(
    pairs: "Iterable[tuple[str, str]] | Mapping[str, str]",
    field_name: str,
) -> tuple[tuple[str, str], ...]:
    """Canonicalize a resource-keyed permit map and refuse ambiguity.

    Keys are stripped once; resource IDs are case-sensitive, so the stored key
    is not case-folded. Duplicate detection compares the case-folded form so a
    case-only variant cannot carry a second value. A permit that names one
    resource twice could otherwise sign one value (the collapsed dict) while
    looking up another (the first tuple match).
    """

    entries = pairs.items() if isinstance(pairs, Mapping) else pairs
    normalized: list[tuple[str, str]] = []
    seen: set[str] = set()
    for resource_id, value in entries:
        key = str(resource_id).strip()
        if not key:
            raise PermitError(f"{field_name} has an empty resource ID")
        folded = key.casefold()
        if folded in seen:
            raise PermitError(
                f"{field_name} has a duplicate normalized resource ID "
                f"{key!r}; each resource may carry only one value"
            )
        seen.add(folded)
        normalized.append((key, value))
    return tuple(normalized)


@dataclass(frozen=True)
class Permit:
    """A permit v3: a one-use, coordinator-signed approval for one operation.

    'approver' and 'issuer' are provenance and display labels; they are not the
    authorization. The authorization is the coordinator-only Ed25519 signature
    over the exact operation (permit_id, target, ordered resource IDs, volume
    consent, scope, expiry and nonce). The guard trusts a public key only when
    the coordinator trust store lists its fingerprint; a permit that carries a
    self-generated key is rejected.
    """

    permit_id: str
    target: str
    resources: tuple[str, ...]
    volumes: bool
    expiry: str
    # Expected object identity at issuance, keyed by the exact resource ID.
    # Docker volume rm addresses a name, so a volume permit without the
    # inspect-derived identity could delete a replacement created before the
    # guard's first inventory read. Container IDs are immutable and may omit it.
    resource_identities: tuple[tuple[str, str], ...] = ()
    # The inventory-derived object type for each resource, keyed by the exact
    # resource ID. A name that looks like a 12-64 hex container ID is a volume
    # when the inventory says it is; a name is never the classifier.
    resource_kinds: tuple[tuple[str, str], ...] = ()
    issuer_login: str = ""
    issuer_record_url: str = ""
    issuer_record_id: int = 0
    nonce: str = ""
    one_use: bool = False
    checkout: str = ""
    project_prefix: str = ""
    lane: str = ""
    command: str | None = None
    created_at: str = ""
    approver: str = ""
    signature_algorithm: str = ""
    signing_public_key: str = ""
    signing_fingerprint: str = ""
    signature_value: str = ""

    def __post_init__(self) -> None:
        # Normalize once, for every construction path (including
        # dataclasses.replace and the permit CLI), so the mapping that is
        # signed and the mapping that is looked up cannot differ.
        object.__setattr__(
            self,
            "resource_identities",
            _normalized_resource_keys(
                self.resource_identities, "permit.resource_identities"
            ),
        )
        object.__setattr__(
            self,
            "resource_kinds",
            _normalized_resource_keys(
                self.resource_kinds, "permit.resource_kinds"
            ),
        )

    def _identity_map(self) -> dict[str, str]:
        return dict(self.resource_identities)

    def _kind_map(self) -> dict[str, str]:
        return dict(self.resource_kinds)

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> "Permit":
        if not isinstance(data, Mapping):
            raise PermitError("permit must be a JSON object")
        schema = data.get("schema")
        if schema != PERMIT_SCHEMA:
            raise PermitError(
                f"permit.schema must be {PERMIT_SCHEMA!r}; a v1 or v2 permit "
                "cannot carry the coordinator signature that authorizes the "
                "exact operation, so it must be re-issued and re-signed"
            )
        resources = data.get("resources", [])
        if isinstance(resources, str):
            resources = [resources]
        if not isinstance(resources, (list, tuple)):
            raise PermitError("permit.resources must be a list of exact IDs")
        volumes = data.get("volumes")
        if not isinstance(volumes, bool):
            raise PermitError("permit.volumes must be a JSON boolean")
        target = data.get("target")
        expiry = data.get("expiry")
        if not isinstance(target, str) or not target.strip():
            raise PermitError("permit.target must be a non-empty string")
        if not isinstance(expiry, str) or not expiry.strip():
            raise PermitError("permit.expiry must be an ISO-8601 instant")
        permit_id = data.get("permit_id") or data.get("id") or ""
        if not isinstance(permit_id, str) or not permit_id.strip():
            raise PermitError("permit.permit_id must be a non-empty string")

        scope = data.get("scope")
        if not isinstance(scope, Mapping):
            raise PermitError(
                "permit.scope must be an object with 'project_prefix', 'lane', "
                "'checkout' and 'command'; the signed operation includes it"
            )
        unknown_scope = sorted(set(scope) - {"project_prefix", "lane", "checkout", "command"})
        if unknown_scope:
            raise PermitError(
                "permit.scope has unknown field(s): " + ", ".join(unknown_scope)
                + "; every signed field must be explicit"
            )
        scoped_checkout = scope.get("checkout")
        scoped_prefix = scope.get("project_prefix")
        scoped_lane = scope.get("lane")
        scoped_command = scope.get("command")
        if not isinstance(scoped_checkout, str):
            raise PermitError("permit.scope.checkout must be an absolute path string")
        if not isinstance(scoped_prefix, str):
            raise PermitError("permit.scope.project_prefix must be a string")
        if not isinstance(scoped_lane, str):
            raise PermitError("permit.scope.lane must be a string")
        if scoped_command is not None and not isinstance(scoped_command, str):
            raise PermitError("permit.scope.command must be a string or null")
        legacy = sorted(
            key for key in ("checkout", "project_prefix", "lane", "command")
            if key in data
        )
        if legacy:
            raise PermitError(
                "permit field(s) " + ", ".join(legacy) + " must be inside "
                "'scope'; a top-level duplicate would not be unambiguous"
            )

        issuer = data.get("issuer")
        if not isinstance(issuer, Mapping):
            raise PermitError(
                "permit.issuer must be an object with 'login', 'record_url' "
                "and 'record_id'; an approver name alone is not an identity"
            )
        login = issuer.get("login")
        if not isinstance(login, str):
            raise PermitError("permit.issuer.login must be a GitHub login string")
        record_url = issuer.get("record_url")
        if not isinstance(record_url, str):
            raise PermitError("permit.issuer.record_url must be an immutable GitHub comment URL")
        record_id = issuer.get("record_id")
        if isinstance(record_id, bool) or not isinstance(record_id, (int, str)):
            raise PermitError("permit.issuer.record_id must be the numeric comment ID")
        if isinstance(record_id, str):
            text = record_id.strip()
            if not text.isdigit():
                raise PermitError("permit.issuer.record_id must be the numeric comment ID")
            record_id = int(text)
        else:
            record_id = int(record_id)

        signature = data.get("signature")
        if not isinstance(signature, Mapping):
            raise PermitError(
                "permit.signature must be an object with 'algorithm', "
                "'public_key', 'fingerprint' and 'value'; an unsigned permit "
                "cannot establish coordinator authorization"
            )
        unknown_signature = sorted(
            set(signature) - {"algorithm", "public_key", "fingerprint", "value"}
        )
        if unknown_signature:
            raise PermitError(
                "permit.signature has unknown field(s): "
                + ", ".join(unknown_signature)
            )
        algorithm = signature.get("algorithm")
        public_key = signature.get("public_key")
        key_fingerprint = signature.get("fingerprint")
        signature_value = signature.get("value")
        for label, value in (
            ("algorithm", algorithm),
            ("public_key", public_key),
            ("fingerprint", key_fingerprint),
            ("value", signature_value),
        ):
            if not isinstance(value, str) or not value.strip():
                raise PermitError(f"permit.signature.{label} must be a non-empty string")

        nonce = data.get("nonce")
        if not isinstance(nonce, str):
            raise PermitError("permit.nonce must be a string")
        one_use = data.get("one_use")
        if not isinstance(one_use, bool):
            raise PermitError("permit.one_use must be the JSON boolean true")
        created_at = data.get("created_at")
        if created_at is None:
            created_at = ""
        elif not isinstance(created_at, str):
            raise PermitError("permit.created_at must be an ISO-8601 instant")
        approver = data.get("approver")
        if approver is None:
            approver = ""
        elif not isinstance(approver, str):
            raise PermitError("permit.approver must be a string when present")

        raw_kinds = data.get("resource_kinds", {})
        if raw_kinds is None:
            raw_kinds = {}
        if not isinstance(raw_kinds, Mapping):
            raise PermitError(
                "permit.resource_kinds must be an object mapping an exact "
                "resource ID to 'container' or 'volume'"
            )
        resource_set = {str(item).strip() for item in resources}
        kinds: list[tuple[str, str]] = []
        for resource_id, kind in raw_kinds.items():
            key = str(resource_id).strip()
            value = str(kind).strip().lower()
            if not key:
                raise PermitError("permit.resource_kinds has an empty resource ID")
            if key not in resource_set:
                raise PermitError(
                    f"permit.resource_kinds names {key!r}, which is not in resources"
                )
            if value not in {"container", "volume"}:
                raise PermitError(
                    "permit.resource_kinds values must be 'container' or 'volume' "
                    f"(got {value!r} for {key!r})"
                )
            kinds.append((key, value))

        raw_identities = data.get("resource_identities", {})
        if raw_identities is None:
            raw_identities = {}
        if not isinstance(raw_identities, Mapping):
            raise PermitError(
                "permit.resource_identities must be an object mapping an exact "
                "resource ID to its expected identity hash"
            )
        identities: list[tuple[str, str]] = []
        for resource_id, identity_hash in raw_identities.items():
            key = str(resource_id).strip()
            value = str(identity_hash).strip().lower()
            if not key:
                raise PermitError("permit.resource_identities has an empty resource ID")
            if not IDENTITY_RE.fullmatch(value):
                raise PermitError(
                    "permit.resource_identities values must be 64 lower-case hex "
                    f"characters (got {value!r})"
                )
            identities.append((key, value))

        return cls(
            permit_id=permit_id.strip(),
            target=target.strip(),
            resources=tuple(str(item).strip() for item in resources),
            volumes=volumes,
            expiry=expiry.strip(),
            resource_identities=tuple(identities),
            resource_kinds=tuple(kinds),
            issuer_login=login.strip(),
            issuer_record_url=record_url.strip(),
            issuer_record_id=record_id,
            nonce=nonce.strip(),
            one_use=one_use,
            checkout=scoped_checkout.strip(),
            project_prefix=scoped_prefix.strip().lower(),
            lane=scoped_lane.strip().lower(),
            command=str(scoped_command) if scoped_command else None,
            created_at=created_at.strip(),
            approver=approver.strip(),
            signature_algorithm=algorithm.strip().lower(),
            signing_public_key=public_key.strip(),
            signing_fingerprint=key_fingerprint.strip(),
            signature_value=signature_value.strip(),
        )

    def signed_scope(self) -> dict[str, Any]:
        return {
            "checkout": self.checkout,
            "command": self.command,
            "lane": self.lane,
            "project_prefix": self.project_prefix,
        }

    def identity_for(self, resource_id: str) -> str:
        """The expected identity hash captured at issuance, or ''."""

        return self._identity_map().get(str(resource_id).strip(), "")

    def kind_for(self, resource_id: str) -> str:
        """The inventory-derived resource kind, or '' when undeclared."""

        return self._kind_map().get(str(resource_id).strip(), "")

    def signing_fields(self) -> dict[str, Any]:
        """The exact operation the coordinator signature covers."""

        return {
            "schema": PERMIT_SCHEMA,
            "permit_id": self.permit_id,
            "target": self.target,
            "resources": list(self.resources),
            "resource_identities": self._identity_map(),
            "resource_kinds": self._kind_map(),
            "volumes": self.volumes,
            "scope": self.signed_scope(),
            "expiry": self.expiry,
            "nonce": self.nonce,
        }

    def sign(self, seed: bytes) -> "Permit":
        """Return a copy of this permit signed by a coordinator private seed."""

        public = signing.public_key_from_seed(seed)
        payload = signing.canonical_signing_payload(self.signing_fields())
        value = signing.sign_message(seed, payload)
        return replace(
            self,
            signature_algorithm=signing.SIGNING_ALGORITHM,
            signing_public_key=signing.encode_key(public),
            signing_fingerprint=signing.fingerprint(public),
            signature_value=signing.encode_signature(value),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": PERMIT_SCHEMA,
            "rule_id": RULE_ID,
            "permit_id": self.permit_id,
            "nonce": self.nonce,
            "one_use": self.one_use,
            "issuer": {
                "login": self.issuer_login,
                "record_url": self.issuer_record_url,
                "record_id": self.issuer_record_id,
            },
            "approver": self.approver,
            "target": self.target,
            "resources": list(self.resources),
            "resource_identities": self._identity_map(),
            "resource_kinds": self._kind_map(),
            "volumes": self.volumes,
            "scope": self.signed_scope(),
            "expiry": self.expiry,
            "created_at": self.created_at,
            "signature": {
                "algorithm": self.signature_algorithm,
                "public_key": self.signing_public_key,
                "fingerprint": self.signing_fingerprint,
                "value": self.signature_value,
            },
        }


def load_permit(source: "Permit | Mapping[str, Any] | str | Path") -> Permit:
    if isinstance(source, Permit):
        return source
    if isinstance(source, Mapping):
        return Permit.from_mapping(source)
    path = Path(source)
    if not path.is_file():
        raise PermitError(f"permit file not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PermitError(f"cannot read permit {path}: {exc}") from exc
    return Permit.from_mapping(data)


def policy_errors(policy: Policy) -> list[str]:
    errors: list[str] = []
    if not SLUG_RE.fullmatch(policy.project_prefix):
        errors.append(
            "project prefix must be one lower-case slug matching "
            "^[a-z0-9]+(?:-[a-z0-9]+)*$"
        )
    if not SLUG_RE.fullmatch(policy.lane):
        errors.append("lane must be one lower-case slug (for example 563-p16qa)")
    return errors


def target_matches(target: str, policy: Policy) -> bool:
    """True only for an explicit <prefix>-<lane>[-<purpose>] target."""
    if not target or not policy.project_prefix or not policy.lane:
        return False
    text = target.strip().lower()
    if not SLUG_RE.fullmatch(text):
        return False
    if policy.config_default and text == policy.config_default:
        return False
    expected = f"{policy.project_prefix}-{policy.lane}"
    return text == expected or text.startswith(expected + "-")


def _is_placeholder(value: str) -> bool:
    text = str(value).strip()
    return not text or bool(PLACEHOLDER_RE.search(text))


def checkout_key(value: "str | Path") -> str:
    """Canonical comparison key for a checkout path (case-folded on Windows)."""

    try:
        return os.path.normcase(
            os.path.realpath(os.path.abspath(os.path.expanduser(str(value))))
        )
    except (OSError, ValueError):
        return ""


def checkout_errors(permit: Permit, checkout: "str | Path | None" = None) -> list[str]:
    """Validate the permit's checkout and, when supplied, the intended checkout.

    The permit must name an existing absolute checkout. A permit is bound to
    that checkout: an operator running from a different directory must pass the
    matching --checkout explicitly, and a mismatched value denies.
    """

    errors: list[str] = []
    named = permit.checkout.strip()
    if not named:
        errors.append(
            "permit.checkout is required: name the absolute intended checkout"
        )
        named_path: Path | None = None
    else:
        try:
            named_path = Path(named)
            named_is_absolute = named_path.is_absolute()
        except (OSError, ValueError):
            named_path = None
            named_is_absolute = False
        named_is_directory = False
        if named_is_absolute and named_path is not None:
            try:
                named_is_directory = named_path.is_dir()
            except (OSError, ValueError):
                named_is_directory = False
        if not named_is_absolute:
            errors.append(
                f"permit.checkout {named!r} must be an absolute path, not a "
                "working-directory-relative one"
            )
            named_path = None
        elif not named_is_directory:
            errors.append(
                f"permit.checkout {named!r} does not exist as a directory"
            )
    if checkout is not None:
        intended = str(checkout).strip()
        try:
            intended_path = Path(intended)
            intended_is_absolute = intended_path.is_absolute()
        except (OSError, ValueError):
            intended_is_absolute = False
            intended_path = Path(".")
        if not intended:
            errors.append("the intended checkout path is empty")
        elif not intended_is_absolute:
            errors.append(
                f"the intended checkout {intended!r} must be an absolute path"
            )
        elif named_path is not None and checkout_key(named_path) != checkout_key(intended_path):
            errors.append(
                f"permit.checkout {named!r} does not match the intended checkout "
                f"{intended!r}; a permit is bound to one checkout"
            )
    return errors


def validate_permit(
    permit: Permit,
    policy: Policy,
    now: datetime,
    require_target_policy: bool = True,
) -> list[str]:
    errors: list[str] = []
    if not permit.permit_id.strip():
        errors.append("permit_id is required")
    elif _is_placeholder(permit.permit_id):
        errors.append(f"permit_id {permit.permit_id!r} is a placeholder, not a real permit")

    if permit.approver.strip().lower() in PLACEHOLDER_ROLE_VALUES:
        errors.append(
            "approver names the lane or an unknown role; approver is a display "
            "label only and the issuer identity below is what authorizes"
        )

    login = permit.issuer_login.strip()
    if not login:
        errors.append(
            "issuer.login is required: an approver name is not a verifiable identity"
        )
    elif _is_placeholder(login) or not GITHUB_LOGIN_RE.fullmatch(login):
        errors.append(
            f"issuer.login {permit.issuer_login!r} is not a verifiable GitHub login"
        )

    record_url = permit.issuer_record_url.strip()
    record_match = ISSUER_RECORD_RE.fullmatch(record_url) if record_url else None
    if not record_url:
        errors.append(
            "issuer.record_url is required: link the immutable issue/PR comment "
            "that records the approval"
        )
    elif _is_placeholder(record_url) or record_match is None:
        errors.append(
            f"issuer.record_url {permit.issuer_record_url!r} must be an immutable "
            "https://github.com/<owner>/<repo>/issues/<n>#issuecomment-<id> "
            "or /pull/<n>#issuecomment-<id> URL"
        )
    else:
        if permit.issuer_record_id <= 0:
            errors.append(
                "issuer.record_id must be the positive numeric comment ID"
            )
        elif int(record_match.group("comment")) != permit.issuer_record_id:
            errors.append(
                "issuer.record_id must equal the comment ID in issuer.record_url"
            )

    nonce = permit.nonce.strip()
    if not nonce:
        errors.append("nonce is required: a one-use permit needs a unique nonce")
    elif _is_placeholder(nonce) or not NONCE_RE.fullmatch(nonce):
        errors.append(
            f"nonce {permit.nonce!r} is not a unique 16-128 character token"
        )

    if permit.one_use is not True:
        errors.append(
            "permit.one_use must be the JSON boolean true; a reusable permit is "
            "not accepted"
        )

    errors.extend(checkout_errors(permit))

    created: datetime | None = None
    if not permit.created_at.strip():
        errors.append("created_at is required: record when the permit was issued")
    else:
        try:
            created = parse_instant(permit.created_at)
        except (TypeError, ValueError):
            errors.append(
                f"created_at {permit.created_at!r} is not an ISO-8601 instant"
            )
        else:
            if created > now + timedelta(minutes=5):
                errors.append(f"created_at {permit.created_at!r} is in the future")

    if require_target_policy:
        if not target_matches(permit.target, policy):
            errors.append(
                f"permit target {permit.target!r} is not an explicit "
                f"{policy.project_prefix}-{policy.lane}[-purpose] target"
            )
        if policy.config_default and permit.target.strip().lower() == policy.config_default:
            errors.append("permit target is the configured default, not an explicit lane target")
    if permit.project_prefix and permit.project_prefix != policy.project_prefix:
        errors.append("permit.project_prefix does not match the approved prefix")
    if permit.lane and permit.lane != policy.lane:
        errors.append("permit.lane does not match the approved lane")
    if not permit.resources:
        errors.append("resources is required: name the exact container/volume IDs")
    seen: set[str] = set()
    for resource in permit.resources:
        if not resource:
            errors.append("resources contains an empty ID")
            continue
        if resource in seen:
            errors.append(f"resources contains duplicate ID {resource!r}")
        seen.add(resource)
        if WILDCARD_RE.search(resource):
            errors.append(f"resources contains a wildcard {resource!r}; exact IDs only")
        if any(character.isspace() for character in resource):
            errors.append(f"resources contains whitespace in {resource!r}")
    identity_ids = {key for key, _ in permit.resource_identities}
    undeclared_identities = sorted(identity_ids - seen)
    if undeclared_identities:
        errors.append(
            "resource_identities names resource(s) that are not in resources: "
            + ", ".join(undeclared_identities)
        )
    kind_ids = {key for key, _ in permit.resource_kinds}
    undeclared_kinds = sorted(kind_ids - seen)
    if undeclared_kinds:
        errors.append(
            "resource_kinds names resource(s) that are not in resources: "
            + ", ".join(undeclared_kinds)
        )
    for resource in permit.resources:
        expected = permit.identity_for(resource)
        declared = permit.kind_for(resource)
        if not declared:
            if require_target_policy:
                errors.append(
                    f"resource {resource!r} has no declared inventory kind; a "
                    "permit must classify every resource as a container or a "
                    "volume from the read-only inventory, never from its name"
                )
        elif declared == "volume":
            if not expected:
                errors.append(
                    f"volume {resource!r} has no expected identity hash; a "
                    "volume name is not an identity, so the permit must bind "
                    "the inspect-derived identity captured at issuance"
                )
        elif declared == "container" and expected:
            errors.append(
                f"container {resource!r} carries an identity hash; a container "
                "ID is the immutable object address and its status is mutable, "
                "so only a name-addressed volume may bind an identity"
            )
        if expected and not IDENTITY_RE.fullmatch(expected):
            errors.append(
                f"resource {resource!r} has a malformed identity hash"
            )
    if not isinstance(permit.volumes, bool):
        errors.append("volumes must be an explicit boolean")
    expiry: datetime | None = None
    try:
        expiry = parse_instant(permit.expiry)
    except (TypeError, ValueError):
        errors.append(f"expiry {permit.expiry!r} is not an ISO-8601 instant")
    else:
        if expiry <= now:
            errors.append(f"permit expired at {permit.expiry}")
        if created is not None and expiry <= created:
            errors.append("expiry must be after created_at")
    return errors


def default_coordinator_dir() -> Path:
    """The fixed coordinator directory, outside every checkout.

    The location is a constant, not an environment lookup. A lane that can set
    PROGRAMDATA, AEGIS_COORDINATOR_KEYS or a command-line flag could otherwise
    point the trust anchor at a store it created.
    """

    if os.name == "nt":
        return Path(r"C:\ProgramData") / "Aegis"
    return Path("/etc/aegis")


def default_coordinator_keys_path() -> Path:
    """The fixed coordinator trust store location, outside every checkout."""

    return default_coordinator_dir() / "coordinator-keys.json"


def coordinator_keys_path(explicit: "str | Path | None" = None) -> Path:
    """Return the one fixed coordinator trust store, or refuse a selection.

    A caller-supplied path, whether from a command-line option or the
    AEGIS_COORDINATOR_KEYS environment variable, attempts to select the trust
    anchor. That is exactly the v5.3 blocker: a lane can create a store holding
    its own self-signed key. Such a selection is refused, never honoured.
    """

    if explicit is not None and str(explicit).strip():
        raise PermitError(
            "a caller-selected coordinator key store is refused: the trust "
            "anchor is fixed at "
            f"{str(default_coordinator_keys_path())!r} and cannot be chosen by "
            "the lane"
        )
    selected = os.environ.get(COORDINATOR_KEYS_ENV)
    if selected and selected.strip():
        raise PermitError(
            f"the {COORDINATOR_KEYS_ENV} environment variable is refused: an "
            "environment-selected trust anchor is lane-controlled; the fixed "
            f"store is {str(default_coordinator_keys_path())!r}"
        )
    path = default_coordinator_keys_path()
    if not path.is_absolute():
        raise PermitError(
            f"the coordinator key store {str(path)!r} must be an absolute path"
        )
    return path


def load_trusted_store(
    checkout: "str | Path | None" = None,
) -> dict[str, bytes]:
    """Load the fixed trust store after proving the lane cannot control it.

    The store must exist, must not be a symlink, must be outside the checkout,
    and must be owned by the coordinator (Administrators/SYSTEM on Windows,
    uid 0 on POSIX) with no lane-writable ACL, mode or parent directory. Any
    uncertainty denies; there is no fallback to an empty or self-declared set.
    """

    path = coordinator_keys_path(None)
    security = signing.secure_path_errors(path)
    if security:
        raise PermitError("; ".join(security))
    if checkout is not None:
        store_key = checkout_key(path)
        checkout_root = checkout_key(checkout)
        try:
            inside = bool(store_key) and bool(checkout_root) and Path(
                store_key
            ).is_relative_to(Path(checkout_root))
        except (OSError, ValueError):
            inside = False
        if inside:
            raise PermitError(
                f"the coordinator key store {str(path)!r} resolves inside the "
                f"checkout {str(checkout)!r}; a lane-controlled key store cannot "
                "establish coordinator authorization"
            )
    return signing.read_trust_store(path)


def signing_errors(
    permit: Permit,
    checkout: "str | Path | None" = None,
) -> list[str]:
    """Verify the coordinator signature over the exact operation, or deny.

    A permit that carries its own public key proves nothing: anyone can create a
    key pair. The signature is trusted only when the permit's fingerprint is an
    active entry in the fixed coordinator trust store, which lives outside every
    checkout and is refused if the lane owns or can write it. The store is
    re-read on every verification so a revoked key stops authorizing
    immediately.
    """

    errors: list[str] = []
    if permit.signature_algorithm.strip().lower() != signing.SIGNING_ALGORITHM:
        errors.append(
            "permit.signature.algorithm must be "
            f"{signing.SIGNING_ALGORITHM!r}; an unsigned or unknown-algorithm "
            "permit cannot establish coordinator authorization"
        )
        return errors

    try:
        public = signing.decode_key(permit.signing_public_key)
    except signing.SigningError as exc:
        return [f"permit.signing_public_key is not a usable Ed25519 key: {exc}"]
    actual_fingerprint = signing.fingerprint(public)
    declared = permit.signing_fingerprint.strip().casefold()
    if declared != actual_fingerprint:
        return [
            f"permit.signing_fingerprint {permit.signing_fingerprint!r} does not "
            f"match its public key ({actual_fingerprint}); denying"
        ]

    try:
        trusted_keys = load_trusted_store(checkout)
    except (PermitError, signing.SigningError) as exc:
        return [
            f"the coordinator key store could not be used ({exc}); denying "
            "because authorization cannot be established"
        ]
    if actual_fingerprint not in trusted_keys:
        return [
            f"permit signing key {actual_fingerprint} is not an active "
            "coordinator key in the trust store; denying"
        ]
    if trusted_keys[actual_fingerprint] != public:
        return [
            f"the trust store entry for {actual_fingerprint} does not match the "
            "permit's public key; denying"
        ]

    try:
        payload = signing.canonical_signing_payload(permit.signing_fields())
        signature = signing.decode_signature(permit.signature_value)
    except signing.SigningError as exc:
        return [f"permit.signature.value is not a usable Ed25519 signature: {exc}"]
    if len(signature) != 64:
        return ["permit.signature.value must be exactly 64 bytes (base64)"]
    if not signing.verify_message(public, payload, signature):
        return [
            "permit.signature.value does not match the exact operation "
            "(permit_id, target, ordered resources, volumes, scope, expiry and "
            "nonce); denying"
        ]
    return errors


def resource_scope_key(permit: Permit) -> str:
    """A stable digest for the resources one operation addresses."""

    payload = json.dumps(
        {"target": permit.target, "resources": sorted(permit.resources)},
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def issuer_api_url(owner: str, repo: str, comment_id: int) -> str:
    """The GitHub API URL for one issue/PR conversation comment."""

    return f"{ISSUER_API_ROOT}/repos/{owner}/{repo}/issues/comments/{comment_id}"


def github_issuer_fetcher(url: str, timeout: float = ISSUER_FETCH_TIMEOUT) -> Mapping[str, Any]:
    """Fetch one GitHub issue comment; every failure is an IssuerFetchError.

    This is the production fetcher. It uses the GitHub REST API endpoint
    'repos/<owner>/<repo>/issues/comments/<id>' (which also serves pull-request
    conversation comments). A token in GITHUB_TOKEN or GH_TOKEN is used when
    present; no token is required for a public repository. No caller may treat
    a failed fetch as an approval: the verifier turns every error into a deny.
    """

    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "aegis-cleanup-guard/1",
        "X-GitHub-Api-Version": ISSUER_API_VERSION,
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = "Bearer " + token
    try:
        request = urllib.request.Request(url, headers=headers, method="GET")
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status = getattr(response, "status", None)
            if status is not None and int(status) != 200:
                raise IssuerFetchError(f"GitHub returned HTTP {status} for the issuer record")
            raw = response.read(MAX_ISSUER_RECORD_BYTES + 1)
    except IssuerFetchError:
        raise
    except urllib.error.HTTPError as exc:
        try:
            exc.close()
        except Exception:
            pass
        raise IssuerFetchError(
            f"GitHub returned HTTP {exc.code} for the issuer record"
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        raise IssuerFetchError(f"the issuer record fetch failed: {exc}") from exc
    if len(raw) > MAX_ISSUER_RECORD_BYTES:
        raise IssuerFetchError("the issuer record response is too large")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise IssuerFetchError(f"the issuer record is not valid JSON: {exc}") from exc
    if not isinstance(payload, Mapping):
        raise IssuerFetchError("the issuer record is not a JSON object")
    return payload


def permit_binding_block(permit: Permit) -> str:
    """Render the canonical binding block a permit's issuer comment must hold.

    The block is five lines: the marker, then permit_id, target, resources and
    volumes in that order. The resources line carries the permit's exact IDs in
    the permit's order, and volumes is the literal true or false. An issuer
    pastes this block into the approval comment; binding_errors parses it back
    and requires an exact match to the permit.
    """

    return "\n".join(
        (
            PERMIT_BINDING_MARKER,
            f"permit_id: {permit.permit_id}",
            f"target: {permit.target}",
            f"resources: {', '.join(permit.resources)}",
            f"volumes: {'true' if permit.volumes else 'false'}",
        )
    )


def _binding_line_value(line: str, field: str) -> str | None:
    """Return the value of one canonical 'field: value' line, or None."""

    prefix = f"{field}: "
    text = line.strip()
    if not text.startswith(prefix):
        return None
    return text[len(prefix):].strip()


def binding_errors(permit: Permit, body: Any) -> list[str]:
    """Require one canonical binding block in the fetched comment body.

    The body must contain the marker exactly once, followed immediately by the
    four canonical lines. Those lines must name this permit's permit_id, its
    target, its exact resource IDs in the permit's order, and its volumes
    boolean. A missing or unreadable body, a missing or duplicate block, a
    placeholder, an unparseable line and any mismatch return a denial reason.
    The caller denies on any non-empty result before an inventory read or an
    executor call, so a comment reused for a different operation cannot
    authorize this one.
    """

    if not isinstance(body, str) or not body.strip():
        return [
            "issuer record body is missing or empty; the canonical "
            f"{PERMIT_BINDING_MARKER} binding block is required; denying"
        ]
    lines = body.splitlines()
    marker_indexes = [
        index for index, line in enumerate(lines)
        if line.strip() == PERMIT_BINDING_MARKER
    ]
    if not marker_indexes:
        return [
            "issuer record body does not contain the canonical "
            f"{PERMIT_BINDING_MARKER} binding block; denying"
        ]
    if len(marker_indexes) > 1:
        return [
            "issuer record body contains the canonical "
            f"{PERMIT_BINDING_MARKER} binding block {len(marker_indexes)} times; "
            "exactly one is required; denying"
        ]
    start = marker_indexes[0]
    block_lines = lines[start + 1:start + 1 + len(PERMIT_BINDING_FIELDS)]
    if len(block_lines) < len(PERMIT_BINDING_FIELDS):
        return [
            "issuer record body binding block cannot be parsed: the block is "
            "incomplete; denying"
        ]
    values: dict[str, str] = {}
    for offset, field in enumerate(PERMIT_BINDING_FIELDS):
        value = _binding_line_value(block_lines[offset], field)
        if value is None:
            return [
                "issuer record body binding block cannot be parsed: expected "
                f"'{field}: <value>' on line {start + offset + 2} of the "
                "comment; denying"
            ]
        if not value:
            return [
                "issuer record body binding block cannot be parsed: "
                f"'{field}' is empty; denying"
            ]
        if _is_placeholder(value):
            return [
                "issuer record body binding block uses a placeholder for "
                f"{field}; denying"
            ]
        values[field] = value

    volumes_text = values["volumes"]
    if volumes_text not in {"true", "false"}:
        return [
            "issuer record body binding block cannot be parsed: volumes must "
            "be exactly 'true' or 'false'; denying"
        ]
    volume_value = volumes_text == "true"

    resource_items = [item.strip() for item in values["resources"].split(",")]
    if any(not item for item in resource_items):
        return [
            "issuer record body binding block cannot be parsed: resources "
            "contains an empty ID; denying"
        ]
    for item in resource_items:
        if _is_placeholder(item):
            return [
                "issuer record body binding block uses a placeholder for "
                "resources; denying"
            ]
    resource_tuple = tuple(resource_items)

    errors: list[str] = []
    if values["permit_id"] != permit.permit_id.strip():
        errors.append(
            f"issuer record body binds permit_id {values['permit_id']!r}, not "
            f"permit.permit_id {permit.permit_id!r}; denying"
        )
    if values["target"] != permit.target.strip():
        errors.append(
            f"issuer record body binds target {values['target']!r}, not "
            f"permit.target {permit.target!r}; denying"
        )
    if resource_tuple != tuple(permit.resources):
        errors.append(
            "issuer record body binds resources "
            f"{resource_tuple!r}, not permit.resources "
            f"{tuple(permit.resources)!r}; denying"
        )
    if volume_value is not permit.volumes:
        errors.append(
            f"issuer record body binds volumes {volume_value!r}, not "
            f"permit.volumes {permit.volumes!r}; denying"
        )
    return errors


def verify_issuer(
    permit: Permit,
    fetcher: IssuerFetcher | None = None,
    expected_repo: str = ISSUER_REPO,
) -> list[str]:
    """Verify the permit's issuer record at execution time, or deny.

    The URL shape and the matching numeric IDs are structural checks only; a
    caller can forge them. This function fetches the comment the permit names
    and requires: the comment exists, its numeric ID is the permit's record ID,
    its author is issuer.login, and both its repository and its HTML URL are
    this project's repository. It then requires exactly one canonical binding
    block whose permit_id, target, exact resource list and volumes equal the
    permit's. Any fetch error returns a denial reason (fail closed); an
    unavailable fetch never passes.
    """

    record_url = permit.issuer_record_url.strip()
    match = ISSUER_RECORD_RE.fullmatch(record_url)
    if match is None:
        return [
            "issuer.record_url is not the immutable GitHub issue/PR comment "
            "URL required for execution-time verification"
        ]
    owner = match.group("owner")
    repo = match.group("repo")
    number = int(match.group("number"))
    comment_id = int(match.group("comment"))
    expected = expected_repo.strip()
    if f"{owner}/{repo}".casefold() != expected.casefold():
        return [
            f"issuer record repository {owner}/{repo!r} is not this project's "
            f"repository {expected!r}; denying"
        ]
    if comment_id != permit.issuer_record_id:
        return ["issuer.record_id must equal the comment ID in issuer.record_url"]
    login = permit.issuer_login.strip()
    if not login:
        return ["issuer.login is required before the issuer record can be verified"]

    active = fetcher if fetcher is not None else github_issuer_fetcher
    try:
        payload = active(issuer_api_url(owner, repo, comment_id))
    except Exception as exc:  # fail closed on any fetch/injection failure
        detail = str(exc).strip() or type(exc).__name__
        return [
            "issuer record could not be verified at execution time "
            f"({detail}); denying because the fetch is unavailable"
        ]
    if not isinstance(payload, Mapping):
        return ["issuer record verification returned a malformed payload; denying"]

    returned_id = payload.get("id")
    if isinstance(returned_id, bool) or not isinstance(returned_id, int) or returned_id != comment_id:
        return [
            f"issuer record verification returned comment ID {returned_id!r}, "
            f"not {comment_id}; denying"
        ]
    user = payload.get("user")
    author = user.get("login") if isinstance(user, Mapping) else None
    if not isinstance(author, str) or author.strip().casefold() != login.casefold():
        return [
            f"issuer record author {author!r} does not match issuer.login "
            f"{permit.issuer_login!r}; denying"
        ]

    # The real issue-comment REST payload has no 'repository_url' field (it
    # carries url, html_url, issue_url, id, user, body and timestamps). Require
    # the fields that do exist; validate repository_url only when a proxy or a
    # future API adds it.
    repository_url = payload.get("repository_url")
    if repository_url is not None:
        expected_api_repo = f"{ISSUER_API_ROOT}/repos/{owner}/{repo}".casefold()
        if (
            not isinstance(repository_url, str)
            or repository_url.strip().rstrip("/").casefold() != expected_api_repo
        ):
            return [
                f"issuer record repository_url {repository_url!r} is not "
                f"{owner}/{repo}; denying"
            ]

    html_url = payload.get("html_url")
    if not isinstance(html_url, str) or not html_url.strip():
        return ["issuer record html_url is missing; denying"]
    html = html_url.strip()
    html_match = re.fullmatch(
        r"https://github\.com/(?P<owner>[^/]+)/(?P<repo>[^/]+)/"
        r"(?:issues|pull)/(?P<number>[1-9][0-9]*)#issuecomment-(?P<comment>[1-9][0-9]*)",
        html,
        re.IGNORECASE,
    )
    if html_match is None:
        return [
            f"issuer record html_url {html_url!r} is not an issue/PR comment URL; denying"
        ]
    if f"{html_match.group('owner')}/{html_match.group('repo')}".casefold() != expected.casefold():
        return [
            f"issuer record html_url {html_url!r} is not in this project's "
            f"repository {expected!r}; denying"
        ]
    if int(html_match.group("comment")) != comment_id:
        return [
            f"issuer record html_url {html_url!r} does not name comment {comment_id}; denying"
        ]
    if int(html_match.group("number")) != number:
        return [
            f"issuer record html_url {html_url!r} does not name the permitted "
            f"issue/PR {number}; denying"
        ]

    issue_url = payload.get("issue_url")
    expected_issue = f"{ISSUER_API_ROOT}/repos/{owner}/{repo}/issues/{number}".casefold()
    if (
        not isinstance(issue_url, str)
        or issue_url.strip().rstrip("/").casefold() != expected_issue
    ):
        return [
            f"issuer record issue_url {issue_url!r} does not name the permitted "
            f"issue/PR {number}; denying"
        ]

    # The identity checks above can be satisfied by a genuine comment that
    # approves a different operation. Bind the fetched body itself to this
    # permit's permit_id, target, exact resource list and volumes.
    return binding_errors(permit, payload.get("body"))


def _options_text(raw: Any) -> str:
    """Canonical text for Docker's volume Options field (None is empty)."""

    if raw is None:
        return ""
    if isinstance(raw, Mapping):
        return json.dumps(dict(raw), sort_keys=True, separators=(",", ":"))
    return str(raw)


@dataclass(frozen=True)
class Resource:
    kind: str
    id: str
    name: str
    labels: Mapping[str, str] = field(default_factory=dict)
    status: str = "unknown"
    target: str | None = None
    # Docker's CreatedAt, Driver, Mountpoint, Options and Scope are part of a
    # volume's identity: a re-created volume can keep its name and every label
    # and still be a different object. Containers leave these empty.
    created_at: str = ""
    driver: str = ""
    mountpoint: str = ""
    options: str = ""
    scope: str = ""

    def identity(self) -> str:
        payload = json.dumps(
            {
                "kind": self.kind,
                "id": self.id,
                "name": self.name,
                "labels": dict(sorted(self.labels.items())),
                "status": self.status,
                "created_at": self.created_at,
                "driver": self.driver,
                "mountpoint": self.mountpoint,
                "options": self.options,
                "scope": self.scope,
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "id": self.id,
            "name": self.name,
            "labels": dict(sorted(self.labels.items())),
            "status": self.status,
            "target": self.target,
            "created_at": self.created_at,
            "driver": self.driver,
            "mountpoint": self.mountpoint,
            "options": self.options,
            "scope": self.scope,
            "identity": self.identity(),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Resource":
        return cls(
            kind=str(data.get("kind") or "container"),
            id=str(data.get("id") or data.get("ID") or data.get("name") or ""),
            name=str(data.get("name") or data.get("ID") or ""),
            labels=_labels(data.get("labels")),
            status=str(data.get("status") or "unknown"),
            target=data.get("target"),
            created_at=str(data.get("created_at") or data.get("CreatedAt") or ""),
            driver=str(data.get("driver") or data.get("Driver") or ""),
            mountpoint=str(data.get("mountpoint") or data.get("Mountpoint") or ""),
            options=_options_text(data.get("options") or data.get("Options")),
            scope=str(data.get("scope") or data.get("Scope") or ""),
        )


def classify_resource(name: str, labels: Mapping[str, str], target: str, policy: Policy) -> str:
    """Classify one target-filtered row as owned, foreign, shared or UNKNOWN.

    Only a row carrying all three required labels (REQUIRED_LABELS) can be
    owned. A row that carries some but not all of them is UNKNOWN and retained:
    a matching name, or 'aegis.lane' alone, is never an ownership proof. A row
    with no aegis label is UNKNOWN as well; cli-named is not an allowed status.
    """
    if not policy.project_prefix or not policy.lane:
        return "unknown"
    normalized = {
        str(key).strip().lower(): str(value).strip().lower()
        for key, value in labels.items()
    }
    scope = normalized.get("aegis.scope", "")
    compose_project = normalized.get("com.docker.compose.project", "")
    if scope in {"shared", "default"} or compose_project in {"shared", "default"}:
        return "shared"
    project = normalized.get("aegis.project") or None
    lane_label = normalized.get("aegis.lane") or None
    target_label = (
        normalized.get("aegis.target")
        or normalized.get("com.supabase.project_id")
        or None
    )
    if project is not None and project != policy.project_prefix:
        return "foreign"
    if target_label is not None and target_label != target.strip().lower():
        return "foreign"
    if lane_label is not None and policy.lane not in lane_label:
        return "foreign"
    if any(not normalized.get(label) for label in REQUIRED_LABELS):
        return "unknown"
    lowered_name = name.lower()
    name_carries_all = (
        policy.project_prefix in lowered_name
        and policy.lane in lowered_name
        and target.strip().lower() in lowered_name
    )
    target_is_named = (
        name_carries_all
        or str(target_label or "").strip().lower() == target.strip().lower()
    )
    return "owned" if target_is_named else "unknown"


def _row_target(
    row: Mapping[str, Any],
) -> tuple[str, str, str, dict[str, str], str, str, str, str, str]:
    kind = str(row.get("kind") or "container")
    labels = _labels(row.get("labels") or row.get("Labels"))
    rid = row.get("id") or row.get("ID") or row.get("Name") or row.get("name")
    name = row.get("name") or row.get("Names") or row.get("Name") or rid
    created_at = str(row.get("created_at") or row.get("CreatedAt") or "")
    driver = str(row.get("driver") or row.get("Driver") or "")
    mountpoint = str(row.get("mountpoint") or row.get("Mountpoint") or "")
    options = _options_text(row.get("options") or row.get("Options"))
    scope = str(row.get("scope") or row.get("Scope") or "")
    return (
        kind, str(rid or ""), str(name or ""), labels, created_at, driver,
        mountpoint, options, scope,
    )


def _references_target(name: str, labels: Mapping[str, str], target: str) -> bool:
    needle = target.strip().lower()
    if needle and needle in name.lower():
        return True
    return any(str(value).strip().lower() == needle for value in labels.values())


def build_inventory(rows: Iterable[Mapping[str, Any]], target: str, policy: Policy) -> tuple[Resource, ...]:
    resources: list[Resource] = []
    for row in rows:
        (
            kind, rid, name, labels, created_at, driver,
            mountpoint, options, scope,
        ) = _row_target(row)
        if not rid:
            continue
        if not _references_target(name, labels, target):
            continue
        status = classify_resource(name, labels, target, policy)
        resources.append(
            Resource(
                kind=kind,
                id=rid,
                name=name,
                labels=labels,
                status=status,
                target=target,
                created_at=created_at,
                driver=driver,
                mountpoint=mountpoint,
                options=options,
                scope=scope,
            )
        )
    return tuple(sorted(resources, key=lambda item: (item.kind, item.id)))


def _decode_inventory(text: str, kind: str) -> list[dict[str, Any]]:
    stripped = text.strip()
    if not stripped:
        return []
    try:
        parsed = json.loads(stripped)
    except json.JSONDecodeError:
        rows: list[dict[str, Any]] = []
        for line in stripped.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                parsed_line = json.loads(line)
            except json.JSONDecodeError as exc:
                raise InventoryError(f"inventory output is not JSON: {line[:120]!r}") from exc
            if not isinstance(parsed_line, Mapping):
                raise InventoryError("inventory row is not a JSON object")
            row = dict(parsed_line)
            row.setdefault("kind", kind)
            rows.append(row)
        return rows
    if isinstance(parsed, Mapping):
        parsed = [parsed]
    if not isinstance(parsed, list):
        raise InventoryError("inventory output is not a JSON object or array")
    rows = []
    for item in parsed:
        if not isinstance(item, Mapping):
            raise InventoryError("inventory row is not a JSON object")
        row = dict(item)
        row.setdefault("kind", kind)
        rows.append(row)
    return rows


class SubprocessRunner:
    """Real read-only Docker inventory runner; never used by the tests."""

    def __init__(self, timeout: int = 60) -> None:
        self.timeout = timeout

    def __call__(self, argv: Sequence[str]) -> str:
        completed = subprocess.run(
            list(argv),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=self.timeout,
            check=False,
        )
        if completed.returncode != 0:
            detail = completed.stderr.strip() or completed.stdout.strip()
            raise InventoryError(
                f"inventory command failed ({completed.returncode}): "
                f"{' '.join(argv)}: {detail}"
            )
        return completed.stdout


class SubprocessExecutor:
    """Real executor used only by the CLI after every guard check has passed."""

    def __call__(self, argv: Sequence[str]) -> int:
        return subprocess.run(list(argv), check=False).returncode


@dataclass(frozen=True)
class CommandPlan:
    argv: tuple[str, ...]
    tool: str
    verb: str
    project_id: str | None = None
    resource_args: tuple[str, ...] = ()
    all_flag: bool = False
    volume_flag: bool = False
    prune: bool = False
    remove_orphans: bool = False
    workdir: str | None = None
    parse_error: str | None = None


def _option(argv: Sequence[str], name: str) -> str | None:
    for index, token in enumerate(argv):
        if token == name and index + 1 < len(argv):
            return argv[index + 1]
        prefix = name + "="
        if token.startswith(prefix):
            return token[len(prefix):]
    return None


def _has_remove_orphans(tokens: Sequence[str]) -> bool:
    """True for the Compose flag that removes containers outside the project."""
    return any(
        token == "--remove-orphans" or token.startswith("--remove-orphans=")
        for token in tokens
    )


def _positional(tokens: Sequence[str], value_options: frozenset[str] = frozenset()) -> list[str]:
    result: list[str] = []
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token in value_options:
            index += 2
            continue
        if token.startswith("-"):
            index += 1
            continue
        result.append(token)
        index += 1
    return result


def _classify_supabase(argv: Sequence[str]) -> CommandPlan:
    verb = ""
    for token in argv[1:]:
        if not token.startswith("-"):
            verb = token.lower()
            break
    if verb != "stop":
        return CommandPlan(
            argv=tuple(argv),
            tool="supabase",
            verb=verb or "unknown",
            parse_error=f"unsupported supabase command {verb or '(none)'!r}; only 'stop' is in scope",
        )
    return CommandPlan(
        argv=tuple(argv),
        tool="supabase",
        verb="stop",
        project_id=_option(argv, "--project-id"),
        all_flag="--all" in argv,
        volume_flag=any(token in VOLUME_FLAGS for token in argv),
        prune=any(
            token == "--prune" or token.startswith("--prune=")
            for token in argv
        ),
        workdir=_option(argv, "--workdir"),
    )


def _classify_compose(argv: Sequence[str]) -> CommandPlan:
    rest = list(argv[1:])
    if rest and rest[0] == "compose":
        rest = rest[1:]
    subcommand = ""
    index = 0
    value_options = frozenset({"-f", "--file", "--env-file", "--profile", "-p", "--project-name"})
    while index < len(rest):
        token = rest[index]
        if token in value_options:
            index += 2
            continue
        if token.startswith("-"):
            index += 1
            continue
        subcommand = token.lower()
        break
    project_id = _option(argv, "--project-name") or _option(argv, "-p")
    if subcommand != "down":
        return CommandPlan(
            argv=tuple(argv),
            tool="docker",
            verb=f"compose-{subcommand or 'unknown'}",
            remove_orphans=_has_remove_orphans(rest),
            parse_error=f"unsupported compose command {subcommand or '(none)'!r}; only 'down' is in scope",
        )
    return CommandPlan(
        argv=tuple(argv),
        tool="docker",
        verb="compose-down",
        project_id=project_id,
        all_flag="--all" in rest,
        volume_flag=any(token in {"-v", "--volumes"} for token in rest),
        remove_orphans=_has_remove_orphans(rest),
    )


def _classify_docker(argv: Sequence[str]) -> CommandPlan:
    tokens = list(argv[1:])
    if not tokens:
        return CommandPlan(argv=tuple(argv), tool="docker", verb="unknown", parse_error="empty docker command")
    if tokens[0] == "compose":
        return _classify_compose(argv)
    verb = tokens[0].lower()
    if (
        verb == "container"
        and len(tokens) > 1
        and tokens[1].lower() == "rm"
    ):
        # 'docker container rm' is the explicit form of 'docker rm'. Accept it
        # as the same cleanup so a valid permit can authorize it.
        resources = tuple(_positional(tokens[2:]))
        return CommandPlan(
            argv=tuple(argv),
            tool="docker",
            verb="rm",
            resource_args=resources,
            all_flag="--all" in tokens or "-a" in tokens,
            volume_flag=any(
                token in {"-v", "--volumes"} for token in tokens
            ),
        )
    if verb == "rm":
        resources = tuple(_positional(tokens[1:]))
        return CommandPlan(
            argv=tuple(argv),
            tool="docker",
            verb="rm",
            resource_args=resources,
            all_flag="--all" in tokens or "-a" in tokens,
            volume_flag=any(token in {"-v", "--volumes"} for token in tokens),
        )
    if verb == "volume" and len(tokens) > 1 and tokens[1].lower() == "rm":
        resources = tuple(_positional(tokens[2:]))
        return CommandPlan(
            argv=tuple(argv),
            tool="docker",
            verb="volume-rm",
            resource_args=resources,
            all_flag="--all" in tokens,
            volume_flag=True,
        )
    prune_verbs = {
        "system": "system-prune",
        "volume": "volume-prune",
        "container": "container-prune",
        "network": "network-prune",
        "image": "image-prune",
    }
    if verb in prune_verbs and "prune" in [token.lower() for token in tokens]:
        prune_verb = prune_verbs[verb]
        return CommandPlan(
            argv=tuple(argv),
            tool="docker",
            verb=prune_verb,
            all_flag="--all" in tokens or "-a" in tokens,
            volume_flag=prune_verb in {"system-prune", "volume-prune"}
            or any(token in {"-v", "--volumes"} for token in tokens),
            prune=True,
        )
    if verb == "prune":
        return CommandPlan(
            argv=tuple(argv), tool="docker", verb="prune", prune=True,
            volume_flag=any(token in {"-v", "--volumes"} for token in tokens),
            all_flag="--all" in tokens or "-a" in tokens,
        )
    return CommandPlan(
        argv=tuple(argv),
        tool="docker",
        verb=verb,
        parse_error=f"unsupported docker command {verb!r}; only cleanup commands are in scope",
    )


def classify_command(command: "str | Sequence[str]") -> CommandPlan:
    if isinstance(command, str):
        argv, error = split_command(command)
    else:
        argv, error = [str(token) for token in command], None
    if error:
        return CommandPlan(argv=tuple(argv), tool="", verb="", parse_error=error)
    if not argv:
        return CommandPlan(argv=(), tool="", verb="", parse_error="empty command")
    program = os.path.basename(argv[0]).lower()
    if program.endswith(".exe"):
        program = program[:-4]
    if program == "supabase":
        return _classify_supabase(argv)
    if program == "docker":
        return _classify_docker(argv)
    return CommandPlan(
        argv=tuple(argv),
        tool=program,
        verb="",
        parse_error=f"unsupported tool {program!r}; only docker and supabase cleanup commands are in scope",
    )


@dataclass(frozen=True)
class Verdict:
    allowed: bool
    reasons: tuple[str, ...]
    stop_allowed: bool = False
    volume_deletion_allowed: bool = False
    plan: CommandPlan | None = None
    inventory: tuple[Resource, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "allowed": self.allowed,
            "stop_allowed": self.stop_allowed,
            "volume_deletion_allowed": self.volume_deletion_allowed,
            "reasons": list(self.reasons),
            "command": {
                "tool": self.plan.tool if self.plan else "",
                "verb": self.plan.verb if self.plan else "",
                "project_id": self.plan.project_id if self.plan else None,
                "resource_args": list(self.plan.resource_args) if self.plan else [],
                "all_flag": self.plan.all_flag if self.plan else False,
                "volume_flag": self.plan.volume_flag if self.plan else False,
                "prune": self.plan.prune if self.plan else False,
                "remove_orphans": self.plan.remove_orphans if self.plan else False,
            },
            "inventory": [resource.to_dict() for resource in self.inventory],
        }


@dataclass(frozen=True)
class SnapshotDiff:
    before: tuple[Resource, ...]
    after: tuple[Resource, ...]
    disappeared: tuple[str, ...]
    appeared: tuple[str, ...]
    changed: tuple[str, ...]
    errors: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "disappeared": list(self.disappeared),
            "appeared": list(self.appeared),
            "changed": list(self.changed),
            "errors": list(self.errors),
            "ok": self.ok,
        }


def compare_snapshots(
    before: Sequence[Resource],
    after: Sequence[Resource],
    permit: Permit,
    volumes_allowed: bool,
    required_disappeared: Sequence[str] = (),
) -> SnapshotDiff:
    before_map = {resource.id: resource for resource in before}
    after_map = {resource.id: resource for resource in after}
    disappeared = tuple(sorted(set(before_map) - set(after_map)))
    appeared = tuple(sorted(set(after_map) - set(before_map)))
    changed = tuple(
        sorted(
            resource_id
            for resource_id in set(before_map) & set(after_map)
            if before_map[resource_id].identity() != after_map[resource_id].identity()
        )
    )
    errors: list[str] = []
    undeclared = [resource_id for resource_id in disappeared if resource_id not in permit.resources]
    if undeclared:
        errors.append(
            "resources disappeared that the permit does not name: " + ", ".join(undeclared)
        )
    if not disappeared:
        errors.append("no named resource disappeared; the cleanup is unproven")
    survived = [resource_id for resource_id in required_disappeared if resource_id not in disappeared]
    if survived:
        errors.append(
            "named resources did not disappear; the cleanup is incomplete: "
            + ", ".join(survived)
        )
    if appeared:
        errors.append("unexpected resources appeared during the cleanup: " + ", ".join(appeared))
    if changed:
        errors.append("resource identity changed during the cleanup: " + ", ".join(changed))
    if not volumes_allowed:
        removed_volumes = [
            resource_id for resource_id in disappeared
            if before_map[resource_id].kind == "volume"
        ]
        if removed_volumes:
            errors.append(
                "volumes disappeared without permit.volumes=true: " + ", ".join(removed_volumes)
            )
    return SnapshotDiff(
        before=tuple(before),
        after=tuple(after),
        disappeared=disappeared,
        appeared=appeared,
        changed=changed,
        errors=tuple(errors),
    )


def write_snapshot(path: "str | Path", resources: Sequence[Resource]) -> Path:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": SNAPSHOT_SCHEMA,
        "rule_id": RULE_ID,
        "resources": [resource.to_dict() for resource in resources],
    }
    destination.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return destination


def read_snapshot(path: "str | Path") -> tuple[Resource, ...]:
    source = Path(path)
    try:
        payload = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise InventoryError(f"cannot read snapshot {source}: {exc}") from exc
    if isinstance(payload, Mapping):
        payload = payload.get("resources", [])
    if not isinstance(payload, list):
        raise InventoryError("snapshot must be a resource list or an object with a resources list")
    return tuple(sorted((Resource.from_dict(item) for item in payload), key=lambda item: (item.kind, item.id)))


def default_state_root(checkout: "str | Path | None" = None) -> Path:
    """The one fixed coordinator-controlled state directory.

    It is deliberately outside every checkout and is a constant, not an
    environment lookup. v5.3 allowed AEGIS_CLEANUP_STATE_DIR and --state-dir to
    select another root; the same signed permit could then reserve in root A and
    root B. The root is now fixed, its owner/ACL is checked, and the ledger is
    anchored from a separate coordinator directory (see reserve_permit) so a
    truncated tail is detected even if the file is edited.
    """

    if os.name == "nt":
        return Path(r"C:\ProgramData") / "Aegis" / "cleanup-state"
    return Path("/var/lib/aegis/cleanup-state")


def resolve_state_root(
    explicit: "str | Path | None" = None,
    checkout: "str | Path | None" = None,
) -> Path:
    """Return the fixed state root, refusing any alternate selection.

    A caller-supplied or environment-supplied root is exactly the v5.3 bypass:
    the guard would reserve the same permit in a different ledger. Both are
    refused. The test suite sets _ALLOW_TEST_STATE_ROOT and uses disposable
    paths; production has no command-line option that reaches this branch.
    """

    selected = os.environ.get(TRUSTED_STATE_ENV)
    if selected and selected.strip():
        raise PermitError(
            f"the {TRUSTED_STATE_ENV} environment variable is refused: an "
            "environment-selected state root would let one permit reserve in "
            "more than one ledger; the fixed root is "
            f"{str(default_state_root())!r}"
        )
    if explicit is not None and str(explicit).strip():
        if not _ALLOW_TEST_STATE_ROOT:
            raise PermitError(
                "an alternate cleanup state root is refused: the trusted ledger "
                f"is fixed at {str(default_state_root() / TRUSTED_LEDGER_NAME)!r} "
                "and cannot be chosen per lane or per run"
            )
        path = Path(explicit).expanduser()
        if not path.is_absolute():
            raise PermitError(
                f"the trusted cleanup state directory {str(path)!r} must be an "
                "absolute path; a relative value would resolve from the lane's "
                "working directory"
            )
        try:
            resolved = Path(
                os.path.realpath(os.path.abspath(os.path.expanduser(str(path))))
            )
        except (OSError, ValueError):
            resolved = Path("")
        if not str(resolved):
            raise PermitError(
                f"the trusted cleanup state directory {str(path)!r} cannot be resolved"
            )
        return resolved
    path = default_state_root(checkout)
    if not path.is_absolute():
        raise PermitError(
            f"the trusted cleanup state directory {str(path)!r} must be an "
            "absolute path"
        )
    try:
        resolved = Path(
            os.path.realpath(os.path.abspath(os.path.expanduser(str(path))))
        )
    except (OSError, ValueError):
        resolved = Path("")
    if not str(resolved):
        raise PermitError(
            f"the trusted cleanup state directory {str(path)!r} cannot be resolved"
        )
    return resolved


def state_root_errors(path: "str | Path") -> list[str]:
    """Require the trusted state root to exist and be coordinator-owned.

    The ledger lives here, but the anchor does not. The state root is still
    checked because a lane-owned root can replace the ledger file; the separate
    anchor is what makes a truncation or ledger replacement detectable. The
    check is bounded to the fixed coordinator root and its descendants, and the
    root's immediate parent is checked only for a delete-child grant.
    """

    source = Path(path)
    if source.is_symlink():
        return [f"the trusted state root {str(source)!r} is a symlink; denying"]
    if not source.exists():
        return [
            f"the trusted state root {str(source)!r} is absent; a coordinator "
            "must provision it with a coordinator-owned ACL before use"
        ]
    if not source.is_dir():
        return [f"the trusted state root {str(source)!r} is not a directory"]
    return signing.secure_path_errors(source)


def _paths_overlap(left: Path, right: Path) -> bool:
    try:
        return left == right or left.is_relative_to(right) or right.is_relative_to(left)
    except (OSError, ValueError):
        return True


def resolve_trusted_ledger(
    checkout: "str | Path",
    ledger_path: "str | Path | None" = None,
    state_dir: "str | Path | None" = None,
) -> Path:
    """Resolve the one shared, trusted ledger for an operation, or deny.

    R2: the ledger is not per checkout. It lives in a coordinator-controlled
    state directory outside every checkout, and checkouts that address the same
    resources therefore read and write the same file. A ledger argument may only
    restate that exact path; a redirect into a checkout, a relative escape, a
    symlink or junction that resolves outside the root, and any root that
    overlaps the checkout all deny.
    """

    checkout_root = checkout_key(checkout)
    if not checkout_root:
        raise PermitError(f"the checkout {str(checkout)!r} cannot be resolved")
    checkout_path = Path(checkout_root)
    root = resolve_state_root(state_dir, checkout_path)
    if _paths_overlap(root, checkout_path):
        raise PermitError(
            "the trusted cleanup state directory "
            f"{str(root)!r} overlaps the checkout {str(checkout_path)!r}; the "
            "shared ledger must live outside lane-controlled checkout paths"
        )
    root_errors = state_root_errors(root)
    if root_errors:
        raise PermitError("; ".join(root_errors))
    canonical = root / TRUSTED_LEDGER_NAME
    canonical_key = checkout_key(canonical)
    if not canonical_key or not Path(canonical_key).is_relative_to(
        Path(checkout_key(root))
    ):
        raise PermitError(
            "the shared cleanup ledger "
            f"{str(canonical)!r} resolves outside the trusted state directory "
            f"{str(root)!r}; a redirected ledger cannot prove one use or be "
            "shared across checkouts"
        )
    canonical_real = Path(
        os.path.realpath(os.path.abspath(os.path.expanduser(str(canonical))))
    )
    if ledger_path is not None and str(ledger_path).strip():
        candidate = Path(ledger_path).expanduser()
        if not candidate.is_absolute():
            candidate = root / candidate
        candidate_key = checkout_key(candidate)
        if not candidate_key or candidate_key != canonical_key:
            raise PermitError(
                "the one-use ledger must be the shared trusted ledger "
                f"{str(Path(canonical_key))!r}; {str(candidate)!r} is a "
                "different file or resolves outside the trusted root, so it "
                "cannot prove one use"
            )
    return canonical_real


def default_ledger_path(
    checkout: "str | Path", state_dir: "str | Path | None" = None
) -> Path:
    """The shared trusted ledger path for a checkout (read-only resolution)."""

    return resolve_trusted_ledger(checkout, None, state_dir)


def ledger_lock_path(path: "str | Path") -> Path:
    """The O_CREAT|O_EXCL reservation lock file beside one ledger."""

    destination = Path(path)
    return destination.with_name(destination.name + LEDGER_LOCK_SUFFIX)


@contextlib.contextmanager
def ledger_lock(path: "str | Path") -> Iterable[Path]:
    """Hold the atomic reservation lock for one ledger, or deny.

    The lock file is created with O_CREAT|O_EXCL, which is atomic: a second
    process (or a stale lock left by a crashed one) gets FileExistsError and
    denies instead of racing the replay check and the append. The lock is
    removed only after the reservation row is written. A stale lock is not
    stolen automatically: deleting it requires a human to prove no cleanup is
    in progress, because silently stealing it would reopen the race.
    """

    lock = ledger_lock_path(path)
    try:
        lock.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise PermitError(f"cannot create the ledger lock directory {lock.parent}: {exc}") from exc
    try:
        descriptor = os.open(
            str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600
        )
    except FileExistsError:
        raise PermitError(
            f"the one-use ledger {str(Path(path))!r} is locked by a concurrent "
            f"reservation ({str(lock)!r}); denying rather than racing it"
        ) from None
    except OSError as exc:
        raise PermitError(f"cannot create the ledger lock {str(lock)!r}: {exc}") from exc
    try:
        payload = json.dumps(
            {"pid": os.getpid(), "created_at": utc_now().isoformat()},
            sort_keys=True,
            separators=(",", ":"),
        )
        try:
            os.write(descriptor, payload.encode("utf-8"))
        finally:
            os.close(descriptor)
        descriptor = -1
        yield lock
    finally:
        if descriptor >= 0:
            try:
                os.close(descriptor)
            except OSError:
                pass
        try:
            lock.unlink()
        except FileNotFoundError:
            pass
        except OSError:
            pass


def default_anchor_key_path() -> Path:
    """The coordinator-only HMAC key for the ledger's forward-integrity anchor."""

    return default_coordinator_dir() / ANCHOR_KEY_NAME


def default_anchor_dir() -> Path:
    """The fixed coordinator-only directory that holds ledger anchors.

    v5.4 stored the anchor beside the ledger in the same state root. A writer of
    that root could truncate the ledger, restore the matching old anchor and
    replay the permit. The anchor now lives in a separate fixed coordinator
    directory, outside every lane-writable state root; the directory's owner and
    ACL are checked before a read or write.
    """

    return default_coordinator_dir() / ANCHOR_DIR_NAME


def anchor_path(path: "str | Path") -> Path:
    """The fixed coordinator-side anchor file for one ledger.

    The filename is a digest of the ledger's canonical path, so one anchor
    directory serves the single trusted ledger without trusting a lane-chosen
    name, and a copied anchor still names a different ledger.
    """

    ledger_key = checkout_key(path) or str(Path(path))
    digest = hashlib.sha256(ledger_key.encode("utf-8")).hexdigest()
    return default_anchor_dir() / (digest + ANCHOR_SUFFIX)


def coordinator_dir_errors(path: "str | Path") -> list[str]:
    """Require an existing, coordinator-owned directory under the fixed root.

    Used for the fixed anchor directory and the anchor key's parent. The
    directory must already be provisioned: the guard never creates a
    coordinator path because a lane-created directory cannot become a
    coordinator-owned one merely by being used. The check covers the fixed
    coordinator root and its descendants, plus only the root's immediate parent
    for a delete-child grant; it never walks up to the drive root.
    """

    source = Path(path)
    if source.is_symlink():
        return [f"the coordinator directory {str(source)!r} is a symlink; denying"]
    if not source.exists():
        return [
            f"the coordinator directory {str(source)!r} is absent; a coordinator "
            "must provision it with a coordinator-owned ACL before use"
        ]
    if not source.is_dir():
        return [f"the coordinator directory {str(source)!r} is not a directory"]
    return signing.secure_path_errors(source)


def anchor_path_errors(path: "str | Path") -> list[str]:
    """Security check for one anchor file and its fixed directory."""

    destination = Path(path)
    errors = coordinator_dir_errors(destination.parent)
    if destination.is_symlink():
        errors.append(f"the ledger anchor {str(destination)!r} is a symlink; denying")
    elif destination.exists():
        errors.extend(
            signing.secure_path_errors(destination)
        )
    return list(dict.fromkeys(errors))


def anchor_key_errors(path: "str | Path") -> list[str]:
    """Security check for the anchor key, including read confidentiality."""

    return signing.secure_path_errors(path, require_private_read=True)


def read_anchor_key() -> bytes:
    """Read, or first-provision, the coordinator-only anchor HMAC key.

    The parent directory is a fixed coordinator path and must already be
    provisioned and pass the owner/ACL check *before* anything is created; a
    lane-owned directory is refused without leaving a lane-created key behind.
    The key is an HMAC secret, so it is also refused when a non-coordinator
    account can read it.
    """

    path = default_anchor_key_path()
    directory_errors = coordinator_dir_errors(path.parent)
    if directory_errors:
        raise PermitError("; ".join(directory_errors))
    created_here = False
    try:
        if not path.exists():
            descriptor = os.open(
                str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600
            )
            created_here = True
            try:
                os.write(descriptor, os.urandom(32).hex().encode("ascii"))
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
    except FileExistsError:
        pass
    except OSError as exc:
        raise PermitError(
            f"the ledger anchor key {str(path)!r} cannot be provisioned: {exc}"
        ) from exc
    errors = anchor_key_errors(path)
    if errors:
        if created_here:
            # Do not leave a freshly created secret with an inherited
            # lane-readable ACL behind; the coordinator must provision it
            # explicitly instead.
            try:
                path.unlink()
            except OSError:
                pass
        raise PermitError("; ".join(errors))
    try:
        text = path.read_text(encoding="ascii").strip()
    except OSError as exc:
        raise PermitError(f"cannot read the ledger anchor key {str(path)!r}: {exc}") from exc
    try:
        key = bytes.fromhex(text)
    except ValueError as exc:
        raise PermitError(f"the ledger anchor key is not hex: {exc}") from exc
    if len(key) != 32:
        raise PermitError("the ledger anchor key must be exactly 32 bytes (64 hex)")
    return key


def _anchor_payload(
    ledger: "str | Path",
    head: str,
    sequence: int,
    updated_at: str,
    origin: str = "append",
) -> dict[str, Any]:
    return {
        "schema": ANCHOR_SCHEMA,
        "ledger": checkout_key(ledger),
        "head_sha256": head,
        "sequence": sequence,
        "updated_at": updated_at,
        "origin": origin,
    }


def _anchor_mac(key: bytes, payload: Mapping[str, Any]) -> str:
    encoded = json.dumps(
        dict(payload), sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hmac.new(key, encoded, hashlib.sha256).hexdigest()


def write_ledger_anchor(
    ledger: "str | Path",
    head: str,
    sequence: int,
    key: bytes,
    now: datetime,
    origin: str = "append",
) -> Path:
    """Atomically replace the anchor with a MAC over the new ledger head."""

    destination = anchor_path(ledger)
    security = anchor_path_errors(destination)
    if security:
        raise PermitError("; ".join(security))
    payload = _anchor_payload(ledger, head, sequence, now.isoformat(), origin)
    record = dict(payload)
    record["mac"] = _anchor_mac(key, payload)
    temporary = destination.with_name(destination.name + ".tmp")
    try:
        temporary.write_text(
            json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        os.replace(temporary, destination)
    except OSError as exc:
        raise PermitError(
            f"cannot write the ledger anchor {str(destination)!r}: {exc}"
        ) from exc
    return destination


def _ledger_anchor_plan(
    ledger: "str | Path",
    *,
    expect_rows: int | None,
    allow_empty_genesis: bool,
) -> tuple[tuple[dict[str, Any], ...], Path, bytes, str]:
    """Run every migrate-ledger precondition without writing anything.

    The dry run and the real run share this function, so a dry run cannot
    report success where the real run would refuse (for example an existing
    anchor, a lane-owned state root or a missing anchor key).
    """

    records = read_ledger(ledger)
    if expect_rows is None:
        raise PermitError(
            "expect_rows is required: migrate-ledger must name the exact row "
            "count it is anchoring"
        )
    if not records:
        if not allow_empty_genesis:
            raise PermitError(
                f"the ledger {str(ledger)!r} is missing or empty; migrate-ledger "
                "backfills an existing hash-chain-verified ledger and will not "
                "create a genesis anchor implicitly (pass --allow-empty-genesis "
                "only for a deliberate fresh deployment)"
            )
        if expect_rows != 0:
            raise PermitError(
                "an empty ledger has 0 row(s), not the expected "
                f"{expect_rows}; refusing to anchor a different ledger"
            )
    elif len(records) != expect_rows:
        raise PermitError(
            f"the ledger has {len(records)} row(s), not the expected "
            f"{expect_rows}; refusing to anchor a different ledger"
        )
    destination = anchor_path(ledger)
    if destination.exists():
        raise PermitError(
            f"the ledger anchor {str(destination)!r} already exists; a ledger is "
            "initialized once, and a replacement anchor would hide a rollback"
        )
    security = anchor_path_errors(destination)
    if security:
        raise PermitError("; ".join(security))
    root_errors = state_root_errors(Path(ledger).parent)
    if root_errors:
        raise PermitError("; ".join(root_errors))
    key = read_anchor_key()
    head = records[-1]["record_sha256"] if records else GENESIS_RECORD_HASH
    return records, destination, key, head


def initialize_ledger_anchor(
    ledger: "str | Path",
    *,
    origin: str = "initialize",
    expect_rows: int | None = None,
    allow_empty_genesis: bool = False,
    now: datetime | None = None,
) -> Path:
    """Backfill the fixed anchor for an existing, hash-chain-verified ledger.

    This is the migration path for a ledger written before the fixed anchor
    existed (for example the retained 70-row test ledger). It never deletes or
    rewrites a ledger row. It refuses an existing anchor, a lane-owned state
    root or anchor directory, an unnamed row count, and a row count different
    from expect_rows. A missing or empty ledger is refused even with
    expect_rows=0: a genesis anchor is written only when the caller passes the
    explicit allow_empty_genesis=True for a deliberate fresh deployment.
    """

    records, _, key, head = _ledger_anchor_plan(
        ledger,
        expect_rows=expect_rows,
        allow_empty_genesis=allow_empty_genesis,
    )
    return write_ledger_anchor(
        ledger, head, len(records), key, now or utc_now(), origin=origin
    )


def verify_ledger_anchor(
    ledger: "str | Path", records: Sequence[Mapping[str, Any]], key: bytes
) -> int:
    """Prove the ledger's tail is the anchored tail; return its row count.

    The anchor is written by the coordinator-side HMAC key, not by the ledger
    rows themselves. Truncating the last permit-use row changes the ledger head
    and row count, so the next reservation denies before it can replay the
    permit. A missing anchor on a non-empty ledger, a bad MAC, a copy of another
    ledger's anchor and a non-contiguous chain all deny.
    """

    destination = anchor_path(ledger)
    head = records[-1]["record_sha256"] if records else GENESIS_RECORD_HASH
    security = anchor_path_errors(destination)
    if security:
        raise PermitError("; ".join(security))
    if not destination.exists():
        # No genesis is created implicitly: a lane that deletes both the ledger
        # and its anchor must not reset the one-use history. The coordinator
        # backfills with initialize_ledger_anchor / the migrate-ledger command.
        raise PermitError(
            "the shared ledger has no forward-integrity anchor; refusing the "
            "ledger because its tail cannot be proven (a coordinator must "
            "initialize it with migrate-ledger)"
        )
    try:
        raw = destination.read_text(encoding="utf-8")
    except OSError as exc:
        raise PermitError(f"cannot read the ledger anchor {str(destination)!r}: {exc}") from exc
    try:
        record = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise PermitError(f"the ledger anchor is not valid JSON: {exc}") from exc
    if not isinstance(record, Mapping):
        raise PermitError("the ledger anchor is not a JSON object")
    supplied_mac = record.get("mac")
    payload = {key_name: value for key_name, value in record.items() if key_name != "mac"}
    if not isinstance(supplied_mac, str) or not hmac.compare_digest(
        supplied_mac, _anchor_mac(key, payload)
    ):
        raise PermitError(
            "the ledger anchor failed its coordinator HMAC; the ledger tail "
            "cannot be trusted and the permit is denied"
        )
    if payload.get("schema") != ANCHOR_SCHEMA:
        raise PermitError("the ledger anchor schema is not recognised")
    if payload.get("ledger") != checkout_key(ledger):
        raise PermitError(
            "the ledger anchor names a different ledger; a copied or alternate "
            "anchor cannot prove this ledger's tail"
        )
    if payload.get("head_sha256") != head:
        raise PermitError(
            "the ledger head does not match its forward-integrity anchor; the "
            "last row was truncated, removed or replaced, so replay is denied"
        )
    if payload.get("sequence") != len(records):
        raise PermitError(
            "the ledger row count does not match its forward-integrity anchor; "
            "rows were added or removed, so replay is denied"
        )
    return len(records)


def _ledger_record_digest(record: Mapping[str, Any]) -> str:
    payload = {key: value for key, value in record.items() if key != "record_sha256"}
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def read_ledger(path: "str | Path") -> tuple[dict[str, Any], ...]:
    """Read and verify the append-only ledger chain.

    A missing file is an empty ledger. A malformed row, a missing hash, a
    changed hash or a broken previous-hash link raises PermitError: a ledger
    that cannot be verified must deny, never be treated as empty.
    """

    source = Path(path)
    try:
        text = source.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ()
    except OSError as exc:
        raise PermitError(f"cannot read the permit ledger {source}: {exc}") from exc
    records: list[dict[str, Any]] = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            parsed = json.loads(line)
        except json.JSONDecodeError as exc:
            raise PermitError(
                f"permit ledger row {number} is not JSON: {exc}"
            ) from exc
        if not isinstance(parsed, Mapping):
            raise PermitError(f"permit ledger row {number} is not a JSON object")
        record = dict(parsed)
        stored = record.get("record_sha256")
        if not isinstance(stored, str) or len(stored) != 64:
            raise PermitError(f"permit ledger row {number} has no integrity hash")
        if _ledger_record_digest(record) != stored:
            raise PermitError(
                f"permit ledger row {number} failed its integrity check"
            )
        records.append(record)
    previous = GENESIS_RECORD_HASH
    for number, record in enumerate(records, 1):
        if record.get("previous_record_sha256") != previous:
            raise PermitError(
                f"permit ledger row {number} breaks the append-only hash chain"
            )
        previous = str(record["record_sha256"])
    return tuple(records)


def _append_ledger_record(path: "str | Path", record: Mapping[str, Any]) -> Path:
    """Append one hash-chained record; caller holds the reservation lock."""

    destination = Path(path)
    records = read_ledger(destination)
    previous = records[-1]["record_sha256"] if records else GENESIS_RECORD_HASH
    payload = dict(record)
    payload["previous_record_sha256"] = previous
    payload["record_sha256"] = _ledger_record_digest(payload)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(payload, sort_keys=True, separators=(",", ":")) + "\n")
    return destination


def append_ledger(path: "str | Path", record: Mapping[str, Any]) -> Path:
    """Append one hash-chained record under the ledger reservation lock.

    Every append advances the forward-integrity anchor as well, so a denied
    run's row is anchored before a later reservation reads the ledger. A ledger
    that already has rows but no anchor is refused by verify_ledger_anchor.
    """

    root_errors = state_root_errors(Path(path).parent)
    if root_errors:
        raise PermitError("; ".join(root_errors))
    with ledger_lock(path):
        key = read_anchor_key()
        verify_ledger_anchor(path, read_ledger(path), key)
        result = _append_ledger_record(path, record)
        records = read_ledger(path)
        write_ledger_anchor(
            path, records[-1]["record_sha256"], len(records), key, utc_now()
        )
        return result


def write_ledger(path: "str | Path", record: Mapping[str, Any]) -> Path:
    """Backward-compatible name for append_ledger."""

    return append_ledger(path, record)


def permit_use_errors(path: "str | Path", permit: Permit) -> list[str]:
    """Deny a permit whose permit_id or nonce already has a consumption row."""

    try:
        records = read_ledger(path)
    except PermitError as exc:
        return [str(exc)]
    errors: list[str] = []
    for number, record in enumerate(records, 1):
        if record.get("action") != "permit-use":
            continue
        used_permit = record.get("permit_id")
        used_nonce = record.get("nonce")
        when = record.get("recorded_at") or "an earlier record"
        if used_permit == permit.permit_id:
            errors.append(
                f"permit {permit.permit_id!r} was already used at {when} "
                f"(ledger row {number}); a permit is one-use"
            )
        elif used_nonce == permit.nonce:
            errors.append(
                f"permit nonce {permit.nonce!r} was already used at {when} "
                f"(ledger row {number}); a nonce is one-use"
            )
    return errors


def reserve_permit(
    path: "str | Path",
    permit: Permit,
    command: str,
    checkout: "str | Path",
    now: datetime,
    source: str = "cleanup_guard",
) -> Path:
    """Record the permit's permit_id and nonce immediately before execution.

    The reservation is the one-use claim. It is appended before the side
    effect, so a crash after the claim burns the permit instead of allowing a
    second attempt.
    """

    root_errors = state_root_errors(Path(path).parent)
    if root_errors:
        raise PermitError("; ".join(root_errors))
    # The replay check and the append happen inside the O_CREAT|O_EXCL lock,
    # so two processes cannot both observe an unused permit and both consume
    # it. A second process denies at the lock (or, after the first releases it,
    # at the replay check) instead of racing the write.
    with ledger_lock(path):
        errors = permit_use_errors(path, permit)
        if errors:
            raise PermitError("; ".join(errors))
        if permit.one_use is not True:
            raise PermitError("permit.one_use must be true before it can be consumed")
        anchor_key = read_anchor_key()
        verify_ledger_anchor(path, read_ledger(path), anchor_key)
        try:
            expiry = parse_instant(permit.expiry)
        except (TypeError, ValueError) as exc:
            raise PermitError(f"permit.expiry is not an ISO-8601 instant: {exc}") from exc
        if expiry <= now:
            raise PermitError(f"permit expired at {permit.expiry}")
        record = {
            "schema": LEDGER_SCHEMA,
            "rule_id": RULE_ID,
            "action": "permit-use",
            "status": "consumed",
            "recorded_at": now.isoformat(),
            "permit_id": permit.permit_id,
            "nonce": permit.nonce,
            "issuer": {
                "login": permit.issuer_login,
                "record_url": permit.issuer_record_url,
                "record_id": permit.issuer_record_id,
            },
            "approver": permit.approver,
            "target": permit.target,
            "resources": list(permit.resources),
            "volumes": permit.volumes,
            "checkout": str(checkout),
            "command": command,
            "resource_scope": resource_scope_key(permit),
            "signing_fingerprint": permit.signing_fingerprint,
            "trusted_state_root": str(Path(path).parent),
            "permit_created_at": permit.created_at,
            "expiry": permit.expiry,
            "source": source,
            "ledger_lock": str(ledger_lock_path(path)),
        }
        _append_ledger_record(path, record)
        records = read_ledger(path)
        write_ledger_anchor(
            path, records[-1]["record_sha256"], len(records), anchor_key, now
        )
        return path


def identity_ambiguity_errors(resources: Sequence["Resource"]) -> tuple[str, ...]:
    """Retain an inventory whose object identity is ambiguous.

    Two rows sharing a container ID, or two rows sharing a kind and name,
    cannot be told apart. A later replacement check could then match the wrong
    row, so cleanup is denied and every object is retained rather than guessed.
    """

    errors: list[str] = []
    by_id: dict[str, list[Resource]] = {}
    by_name: dict[tuple[str, str], list[Resource]] = {}
    for resource in resources:
        by_id.setdefault(resource.id, []).append(resource)
        by_name.setdefault((resource.kind, resource.name), []).append(resource)
    for resource_id, rows in by_id.items():
        if len(rows) > 1:
            errors.append(
                f"inventory identity is ambiguous: {len(rows)} rows share ID "
                f"{resource_id!r}; every object is retained"
            )
    for (kind, name), rows in by_name.items():
        if len(rows) > 1:
            ids = ", ".join(sorted(resource.id for resource in rows))
            errors.append(
                f"inventory identity is ambiguous: {len(rows)} {kind} rows share "
                f"the name {name!r} ({ids}); a replacement cannot be "
                "distinguished, so every object is retained"
            )
    return tuple(dict.fromkeys(errors))


def permit_identity_errors(
    permit: Permit, resources: Sequence["Resource"]
) -> tuple[str, ...]:
    """Compare the permit's inventory-typed resources with the first inventory.

    A permit binds the inspect-derived identity of each name-addressed volume
    at issuance. If the volume was replaced before the guard's very first
    inventory read, there is no before/after difference to detect; this
    comparison is the only proof that the object about to be deleted is the
    object the coordinator approved. The inventory's own kind decides what is a
    volume: a hex-looking name is not treated as a container ID. The check runs
    on the first inventory and again on the immediate pre-execution read.
    """

    errors: list[str] = []
    by_id = {resource.id: resource for resource in resources}
    for resource_id in permit.resources:
        found = by_id.get(resource_id)
        if found is None:
            continue
        declared = permit.kind_for(resource_id)
        expected = permit.identity_for(resource_id)
        if found.kind == "volume":
            if declared != "volume":
                errors.append(
                    f"volume {resource_id!r} is not declared as a volume in the "
                    "permit; the inventory classifies it as a volume, so a name "
                    "that looks like a container ID cannot bypass the identity "
                    "binding; cleanup is denied and every object is retained"
                )
                continue
            if not expected:
                errors.append(
                    f"volume {resource_id!r} has no expected identity hash in "
                    "the permit; a replacement before the first inventory "
                    "cannot be distinguished, so cleanup is denied and every "
                    "object is retained"
                )
                continue
            actual = found.identity()
            if actual != expected:
                errors.append(
                    f"volume {resource_id!r} in the pre-cleanup inventory is "
                    "not the object the permit was issued for (expected identity "
                    f"{expected}, found {actual}); it was replaced before the "
                    "first inventory, so cleanup is denied and every object is "
                    "retained"
                )
        elif found.kind == "container":
            if declared not in {"", "container"}:
                errors.append(
                    f"inventory classifies {resource_id!r} as a container but "
                    f"the permit declares it as {declared!r}; cleanup is denied "
                    "and every object is retained"
                )
        else:
            errors.append(
                f"inventory classifies {resource_id!r} as {found.kind!r}, which "
                "is not a container or a volume; cleanup is denied and every "
                "object is retained"
            )
    return tuple(dict.fromkeys(errors))


def replacement_errors(
    before: Sequence["Resource"],
    after: Sequence["Resource"],
    permit: Permit | None = None,
) -> tuple[str, ...]:
    """Detect an object replaced or changed between two inventory reads.

    A container can be replaced by a new container with the same name and a
    different ID, and a volume name can survive while its identity changes.
    Either denies: the permit and inventory described the earlier object, not
    the one the executor is about to touch.
    """

    errors: list[str] = []
    before_by_id = {resource.id: resource for resource in before}
    after_by_id = {resource.id: resource for resource in after}
    permit_ids = tuple(permit.resources) if permit is not None else ()
    for resource_id in permit_ids:
        old = before_by_id.get(resource_id)
        if old is None:
            continue
        new = after_by_id.get(resource_id)
        if new is None:
            same_name = [
                resource
                for resource in after
                if resource.kind == old.kind and resource.name == old.name
            ]
            if same_name:
                replacements = ", ".join(
                    f"{resource.id} (same name, different ID)"
                    for resource in same_name
                )
                errors.append(
                    f"{old.kind} {old.name!r} was replaced between inventory and "
                    f"execution: {old.id} -> {replacements}"
                )
            else:
                errors.append(
                    f"{old.kind} {resource_id} disappeared between inventory and "
                    "execution; the permitted object is no longer the same object"
                )
        elif new.identity() != old.identity():
            errors.append(
                f"{old.kind} {resource_id} changed identity between inventory and "
                "execution; the permitted object is no longer the same object"
            )
    before_by_key: dict[tuple[str, str], list[Resource]] = {}
    after_by_key: dict[tuple[str, str], list[Resource]] = {}
    for resource in before:
        before_by_key.setdefault((resource.kind, resource.name), []).append(resource)
    for resource in after:
        after_by_key.setdefault((resource.kind, resource.name), []).append(resource)
    for key, olds in before_by_key.items():
        news = after_by_key.get(key, [])
        old_ids = {resource.id for resource in olds}
        new_ids = {resource.id for resource in news}
        if old_ids and new_ids and old_ids != new_ids:
            for old in olds:
                for new in news:
                    if old.id != new.id:
                        errors.append(
                            f"{old.kind} {old.name!r} was replaced between inventory "
                            f"and execution: {old.id} -> {new.id} (same name, "
                            "different ID)"
                        )
    for resource_id in set(before_by_id) & set(after_by_id):
        old = before_by_id[resource_id]
        new = after_by_id[resource_id]
        if old.identity() != new.identity():
            errors.append(
                f"{old.kind} {resource_id} changed identity between inventory and "
                "execution"
            )
    return tuple(dict.fromkeys(errors))


@dataclass(frozen=True)
class RunResult:
    allowed: bool
    executed: bool
    exit_code: int | None
    verdict: Verdict
    diff: SnapshotDiff | None
    ledger_path: str | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": RULE_ID,
            "allowed": self.allowed,
            "executed": self.executed,
            "exit_code": self.exit_code,
            "verdict": self.verdict.to_dict(),
            "diff": self.diff.to_dict() if self.diff else None,
            "ledger_path": self.ledger_path,
        }


class Guard:
    """Classify, validate, inventory, execute and prove a destructive cleanup."""

    def __init__(
        self,
        runner: Runner,
        executor: Executor | None = None,
        now: Callable[[], datetime] | None = None,
        checkout: "str | Path | None" = None,
        issuer_fetcher: IssuerFetcher | None = None,
        issuer_repo: str = ISSUER_REPO,
        state_dir: "str | Path | None" = None,
    ) -> None:
        self.runner = runner
        self.executor = executor
        self.now = now or utc_now
        self.checkout = Path(checkout) if checkout is not None else None
        # None means the production GitHub fetcher. Tests inject a fake so no
        # test process reaches the network.
        self.issuer_fetcher = issuer_fetcher
        self.issuer_repo = issuer_repo
        # The coordinator trust store is fixed by the guard, never supplied by
        # the caller; the shared ledger root is likewise fixed. Tests inject
        # module-level disposable paths, not a constructor argument.
        self.state_dir = state_dir

    def inventory(self, target: str, policy: Policy) -> tuple[Resource, ...]:
        rows: list[dict[str, Any]] = []
        rows.extend(
            _decode_inventory(
                self.runner(["docker", "ps", "-a", "--format", "{{json .}}"]),
                "container",
            )
        )
        volume_rows = _decode_inventory(
            self.runner(["docker", "volume", "ls", "--format", "{{json .}}"]),
            "volume",
        )
        # A volume name is not an identity: docker volume rm addresses the name,
        # so a lane can delete a volume and create another with the same name,
        # labels and mountpoint. docker volume inspect supplies CreatedAt (and
        # the authoritative label set); a missing CreatedAt denies rather than
        # falling back to the name-only identity.
        for row in volume_rows:
            name = str(row.get("Name") or row.get("name") or row.get("id") or "")
            if not name:
                raise InventoryError("a docker volume row has no name; retaining every object")
            detail_rows = _decode_inventory(
                self.runner(["docker", "volume", "inspect", name]), "volume"
            )
            if not detail_rows:
                raise InventoryError(
                    f"docker volume inspect returned nothing for {name!r}; "
                    "the volume's identity cannot be proved"
                )
            detail = detail_rows[0]
            created_at = str(
                detail.get("CreatedAt")
                or detail.get("created_at")
                or row.get("CreatedAt")
                or row.get("created_at")
                or ""
            ).strip()
            if not created_at:
                raise InventoryError(
                    f"docker volume inspect did not report CreatedAt for {name!r}; "
                    "a name-and-label-only identity is not accepted"
                )
            merged = dict(row)
            # Docker's volume ls has no separate ID; its name is the address a
            # later volume rm uses. Fixtures may carry an explicit id, which is
            # preserved for the permit binding; production rows fall back to the
            # name.
            merged["id"] = str(row.get("id") or row.get("ID") or name)
            merged["name"] = str(detail.get("Name") or row.get("Name") or name)
            merged["created_at"] = created_at
            merged["driver"] = str(
                detail.get("Driver") or row.get("Driver") or row.get("driver") or ""
            )
            merged["labels"] = _labels(
                detail.get("Labels")
                or row.get("Labels")
                or row.get("labels")
            )
            merged["mountpoint"] = str(
                detail.get("Mountpoint") or row.get("Mountpoint") or row.get("mountpoint") or ""
            )
            merged["options"] = _options_text(
                detail.get("Options")
                if "Options" in detail
                else row.get("Options") or row.get("options")
            )
            merged["scope"] = str(
                detail.get("Scope") or row.get("Scope") or row.get("scope") or ""
            )
            rows.append(merged)
        return build_inventory(rows, target, policy)

    def _static_errors(
        self,
        permit: Permit,
        policy: Policy,
        ledger_path: "str | Path | None" = None,
    ) -> list[str]:
        errors = policy_errors(policy)
        errors.extend(validate_permit(permit, policy, self.now()))
        errors.extend(checkout_errors(permit, self.checkout))
        # The signature over the exact operation is the authorization. Verify
        # it against the coordinator trust store before any network fetch,
        # inventory read or executor call. A self-issued permit dies here.
        signature_issues = signing_errors(permit, self.checkout)
        errors.extend(signature_issues)
        # Structural issuer fields are provenance, not authorization. Fetch the
        # comment the permit names only after the signature holds; an
        # unreachable or mismatched record denies here too, before any
        # inventory read or executor call.
        if not signature_issues:
            errors.extend(
                verify_issuer(permit, self.issuer_fetcher, self.issuer_repo)
            )
        if ledger_path is not None:
            errors.extend(permit_use_errors(ledger_path, permit))
        return errors

    def check(
        self,
        command: "str | Sequence[str]",
        permit: Permit,
        policy: Policy,
        inventory: Sequence[Resource] | None = None,
        ledger_path: "str | Path | None" = None,
    ) -> Verdict:
        plan = classify_command(command)
        # Static permit, signature, provenance, checkout and replay errors deny
        # before an inventory read, even when check() is called without one.
        static_errors = self._static_errors(permit, policy, ledger_path)
        if static_errors:
            return Verdict(
                False,
                tuple(dict.fromkeys(static_errors)),
                plan=plan,
                inventory=tuple(inventory or ()),
            )
        if inventory is None:
            inventory = self.inventory(permit.target, policy)
        resources = tuple(inventory)

        hard_reasons: list[str] = []
        volume_reasons: list[str] = []
        stop_allowed = False

        hard_reasons.extend(identity_ambiguity_errors(resources))
        hard_reasons.extend(permit_identity_errors(permit, resources))

        if plan.parse_error:
            hard_reasons.append(plan.parse_error)
        if plan.all_flag:
            hard_reasons.append("--all is prohibited regardless of any permit")
        if plan.prune:
            hard_reasons.append(
                "prune cannot name exact IDs and is prohibited; use the exact IDs "
                "of the resources to delete"
            )
        if plan.remove_orphans:
            hard_reasons.append(
                "--remove-orphans can remove resources outside the named inventory "
                "and is prohibited regardless of any permit"
            )
        if plan.verb in HARD_DENY_VERBS:
            hard_reasons.append(f"{plan.verb} is a hard denial regardless of any permit")

        if plan.tool == "supabase" and plan.verb == "stop":
            stop_allowed = True
            if not plan.project_id:
                hard_reasons.append(
                    "no explicit --project-id: the target would come from config.toml, "
                    "an environment variable or a default"
                )
            else:
                if not target_matches(plan.project_id, policy):
                    hard_reasons.append(
                        f"target {plan.project_id!r} does not match the approved prefix "
                        f"{policy.project_prefix!r} and lane {policy.lane!r}"
                    )
                if policy.config_default and plan.project_id.strip().lower() == policy.config_default:
                    hard_reasons.append(
                        f"target {plan.project_id!r} is the configured default, not the lane target"
                    )
                if permit.target.strip().lower() != plan.project_id.strip().lower():
                    hard_reasons.append("command target does not match permit.target")
            if set(permit.resources) != {resource.id for resource in resources}:
                hard_reasons.append(
                    "permit.resources must equal the target inventory exactly for a stop"
                )
        elif plan.verb in {"rm", "volume-rm"}:
            if not plan.resource_args:
                hard_reasons.append("no exact container/volume IDs were named")
            for resource_id in plan.resource_args:
                if plan.verb == "rm" and not CONTAINER_ID_RE.fullmatch(resource_id):
                    hard_reasons.append(
                        f"{resource_id!r} is not an exact container ID (12-64 hex characters); "
                        "a name is not an exact ID"
                    )
                if WILDCARD_RE.search(resource_id):
                    hard_reasons.append(
                        f"wildcard {resource_id!r} is prohibited; exact IDs only"
                    )
                if resource_id not in permit.resources:
                    hard_reasons.append(f"{resource_id!r} is not in permit.resources")
            if set(plan.resource_args) != set(permit.resources):
                hard_reasons.append(
                    "the command's IDs must equal permit.resources exactly"
                )
        elif plan.verb == "compose-down":
            if not plan.project_id:
                hard_reasons.append(
                    "no explicit --project-name/-p: the Compose project would come from "
                    "the directory name or an environment default"
                )
            elif not target_matches(plan.project_id, policy):
                hard_reasons.append(
                    f"Compose project {plan.project_id!r} does not match the approved "
                    f"prefix {policy.project_prefix!r} and lane {policy.lane!r}"
                )
            if permit.target.strip().lower() != (plan.project_id or "").strip().lower():
                hard_reasons.append("command target does not match permit.target")
            if set(permit.resources) != {resource.id for resource in resources}:
                hard_reasons.append(
                    "permit.resources must equal the target inventory exactly for compose down"
                )
        elif not plan.parse_error:
            hard_reasons.append(f"unsupported cleanup command: {plan.tool} {plan.verb}")

        if not resources:
            hard_reasons.append("the pre-cleanup inventory is empty; nothing may be deleted")
        bad_rows = [resource for resource in resources if resource.status not in ALLOWED_STATUSES]
        if bad_rows:
            detail = ", ".join(
                f"{resource.id} ({resource.name}) is {resource.status}"
                for resource in bad_rows
            )
            hard_reasons.append(
                "inventory contains foreign, shared or UNKNOWN rows and cleanup is denied: "
                + detail
            )
        inventory_ids = {resource.id for resource in resources}
        for resource_id in permit.resources:
            if resource_id not in inventory_ids:
                hard_reasons.append(
                    f"permit resource {resource_id!r} is absent from the pre-cleanup inventory"
                )
        for resource_id in plan.resource_args:
            if resource_id not in inventory_ids:
                hard_reasons.append(
                    f"{resource_id!r} is absent from the pre-cleanup inventory"
                )

        if permit.command:
            permitted_argv, permitted_error = split_command(permit.command)
            if permitted_error:
                hard_reasons.append(f"permit.command cannot be parsed: {permitted_error}")
            elif list(permitted_argv) != list(plan.argv):
                hard_reasons.append(
                    "the command does not match the exact command recorded in the permit"
                )

        volume_deletion_allowed = False
        if plan.volume_flag:
            if permit.volumes:
                volume_deletion_allowed = True
            else:
                volume_reasons.append(
                    "volume deletion requires permit.volumes=true; stop may proceed only "
                    "with volumes preserved"
                )
        elif plan.verb == "volume-rm":
            volume_reasons.append("volume removal requires permit.volumes=true")

        reasons = tuple(dict.fromkeys(hard_reasons + volume_reasons))
        return Verdict(
            allowed=not reasons,
            reasons=reasons,
            stop_allowed=stop_allowed and not hard_reasons,
            volume_deletion_allowed=volume_deletion_allowed and not reasons,
            plan=plan,
            inventory=resources,
        )

    def _ledger_path(self, ledger_path: "str | Path | None") -> Path | None:
        if self.checkout is None:
            if ledger_path is None:
                return None
            raise PermitError(
                "the shared trusted ledger requires an explicit --checkout "
                "(the permit's checkout binding) before a ledger can be named"
            )
        return resolve_trusted_ledger(self.checkout, ledger_path, self.state_dir)

    def run(
        self,
        command: str,
        permit: Permit,
        policy: Policy,
        dry_run: bool = False,
        snapshot_dir: "str | Path | None" = None,
        ledger_path: "str | Path | None" = None,
    ) -> RunResult:
        plan = classify_command(command)
        try:
            ledger = self._ledger_path(ledger_path)
        except PermitError as exc:
            verdict = Verdict(False, (str(exc),), plan=plan)
            return RunResult(False, False, None, verdict, None, None)
        ledger_text = str(ledger) if ledger is not None else None

        # Static permit fields, the issuer record, the checkout binding and a
        # replayed permit are checked before the first inventory read, so a bad
        # permit never even reaches Docker.
        pre_errors = self._static_errors(permit, policy, ledger)
        if pre_errors:
            verdict = Verdict(False, tuple(dict.fromkeys(pre_errors)), plan=plan)
            self._ledger(ledger, command, permit, verdict, None, False, None)
            return RunResult(False, False, None, verdict, None, ledger_text)

        try:
            before = self.inventory(permit.target, policy)
        except InventoryError as exc:
            verdict = Verdict(
                False,
                (
                    "the pre-cleanup inventory could not be read "
                    f"({exc}); denying and retaining every object",
                ),
                plan=plan,
            )
            self._ledger(ledger, command, permit, verdict, None, False, None)
            return RunResult(False, False, None, verdict, None, ledger_text)
        verdict = self.check(command, permit, policy, inventory=before, ledger_path=ledger)
        if not verdict.allowed:
            self._ledger(ledger, command, permit, verdict, None, False, None)
            return RunResult(False, False, None, verdict, None, ledger_text)

        # Re-read the exact target identity and re-check the exact command
        # immediately before execution; a permit issued earlier does not
        # authorise a replaced or changed object.
        try:
            immediate = self.inventory(permit.target, policy)
        except InventoryError as exc:
            verdict = Verdict(
                False,
                (
                    "the immediate pre-execution inventory re-read failed "
                    f"({exc}); the permitted objects' identity cannot be "
                    "distinguished, so every object is retained",
                ),
                plan=plan,
            )
            self._ledger(ledger, command, permit, verdict, None, False, None)
            return RunResult(False, False, None, verdict, None, ledger_text)
        immediate_verdict = self.check(
            command, permit, policy, inventory=immediate, ledger_path=ledger
        )
        replacement = replacement_errors(before, immediate, permit)
        if not immediate_verdict.allowed or replacement:
            reasons = tuple(
                dict.fromkeys(immediate_verdict.reasons + replacement)
            )
            verdict = Verdict(False, reasons, plan=immediate_verdict.plan)
            self._ledger(ledger, command, permit, verdict, None, False, None)
            return RunResult(False, False, None, verdict, None, ledger_text)

        before = immediate
        verdict = immediate_verdict
        if snapshot_dir is not None:
            write_snapshot(Path(snapshot_dir) / "before.json", before)
        if dry_run:
            return RunResult(True, False, None, verdict, None, None)

        if self.executor is None:
            raise RuntimeError("no executor configured for a non-dry run")
        argv, error = split_command(command)
        if error:
            raise RuntimeError(error)
        if ledger is None:
            reason = (
                "a one-use permit requires the append-only ledger: pass "
                "--ledger or --checkout so the permit claim is recorded "
                "immediately before execution"
            )
            denied = Verdict(False, (reason,), plan=verdict.plan, inventory=before)
            return RunResult(False, False, None, denied, None, None)
        try:
            reserve_permit(
                ledger,
                permit,
                command,
                self.checkout if self.checkout is not None else permit.checkout,
                self.now(),
            )
        except PermitError as exc:
            denied = Verdict(False, (str(exc),), plan=verdict.plan, inventory=before)
            self._ledger(ledger, command, permit, denied, None, False, None)
            return RunResult(False, False, None, denied, None, ledger_text)

        exit_code = self.executor(argv)
        try:
            after = self.inventory(permit.target, policy)
        except InventoryError as exc:
            diff = SnapshotDiff(
                before=before,
                after=(),
                disappeared=(),
                appeared=(),
                changed=(),
                errors=(
                    "the post-cleanup inventory could not be read "
                    f"({exc}); the cleanup cannot be proven and every "
                    "remaining object is retained",
                ),
            )
            self._ledger(ledger, command, permit, verdict, diff, True, exit_code)
            return RunResult(False, True, exit_code, verdict, diff, ledger_text)
        required = (
            tuple(verdict.plan.resource_args)
            if verdict.plan is not None and verdict.plan.verb in {"rm", "volume-rm"}
            else ()
        )
        diff = compare_snapshots(
            before, after, permit, permit.volumes, required_disappeared=required
        )
        if snapshot_dir is not None:
            write_snapshot(Path(snapshot_dir) / "after.json", after)
        self._ledger(ledger, command, permit, verdict, diff, True, exit_code)
        return RunResult(
            allowed=diff.ok and exit_code == 0,
            executed=True,
            exit_code=exit_code,
            verdict=verdict,
            diff=diff,
            ledger_path=ledger_text,
        )

    def _ledger(
        self,
        path: "str | Path | None",
        command: str,
        permit: Permit,
        verdict: Verdict,
        diff: SnapshotDiff | None,
        executed: bool,
        exit_code: int | None,
    ) -> None:
        if path is None:
            return
        record = {
            "schema": LEDGER_SCHEMA,
            "rule_id": RULE_ID,
            "action": "cleanup-run",
            "recorded_at": self.now().isoformat(),
            "permit_id": permit.permit_id,
            "nonce": permit.nonce,
            "issuer": {
                "login": permit.issuer_login,
                "record_url": permit.issuer_record_url,
                "record_id": permit.issuer_record_id,
            },
            "approver": permit.approver,
            "checkout": permit.checkout,
            "target": permit.target,
            "command": command,
            "declared_resources": list(permit.resources),
            "signing_fingerprint": permit.signing_fingerprint,
            "resource_scope": resource_scope_key(permit),
            "trusted_state_root": str(Path(path).parent),
            "volumes_allowed": permit.volumes,
            "expiry": permit.expiry,
            "allowed": verdict.allowed,
            "stop_allowed": verdict.stop_allowed,
            "volume_deletion_allowed": verdict.volume_deletion_allowed,
            "reasons": list(verdict.reasons),
            "executed": executed,
            "exit_code": exit_code,
            "before": [resource.to_dict() for resource in (diff.before if diff else verdict.inventory)],
            "after": [resource.to_dict() for resource in (diff.after if diff else ())],
            "disappeared": list(diff.disappeared) if diff else [],
            "appeared": list(diff.appeared) if diff else [],
            "changed": list(diff.changed) if diff else [],
            "outcome_errors": list(diff.errors) if diff else [],
            "status": (
                "denied" if not verdict.allowed
                else "proved" if diff is not None and diff.ok
                else "failed" if diff is not None
                else "allowed-dry-run"
            ),
        }
        try:
            write_ledger(path, record)
        except PermitError:
            # A tampered or truncated ledger cannot accept a new row: its
            # forward-integrity anchor no longer matches. The verdict is already
            # a denial, so refuse the append rather than mask it with a crash.
            pass

    def audit(
        self,
        permit: Permit,
        before: Sequence[Resource],
        after: Sequence[Resource],
    ) -> SnapshotDiff:
        return compare_snapshots(before, after, permit, permit.volumes)


def read_config_default(path: "str | Path") -> str | None:
    """Read the repo-default project_id without ever using it to choose a target."""
    source = Path(path)
    try:
        raw = source.read_bytes()
    except OSError as exc:
        raise PermitError(f"cannot read config {source}: {exc}") from exc
    try:
        import tomllib  # Python 3.11+
    except ImportError:
        text = raw.decode("utf-8", errors="replace")
        match = re.search(r'^\s*project_id\s*=\s*["\']([^"\']+)["\']', text, re.MULTILINE)
        return match.group(1) if match else None
    try:
        data = tomllib.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        raise PermitError(f"cannot parse config {source}: {exc}") from exc
    value = data.get("project_id")
    if value is None and isinstance(data.get("project"), Mapping):
        value = data["project"].get("project_id")
    return str(value) if value else None


def _checkout_from_args(args: argparse.Namespace) -> Path:
    value = getattr(args, "checkout", None)
    path = Path(value) if value else Path.cwd()
    if not path.is_absolute():
        raise PermitError(f"--checkout {str(path)!r} must be an absolute path")
    return path


def _resolve_path(value: "str | Path", checkout: "str | Path") -> Path:
    path = Path(value)
    if not path.is_absolute():
        path = Path(checkout) / path
    return path


def _policy_from_args(
    args: argparse.Namespace,
    permit: Permit | None = None,
    config_path: "str | Path | None" = None,
) -> Policy:
    prefix = args.prefix or (permit.project_prefix if permit else "")
    lane = args.lane or (permit.lane if permit else "")
    config_default = getattr(args, "config_default", None)
    if config_path:
        config_default = read_config_default(config_path)
    return Policy(prefix, lane, config_default)


def _parse_resource_identities(values: Sequence[str]) -> dict[str, str]:
    identities: dict[str, str] = {}
    for value in values:
        text = str(value).strip()
        if "=" not in text:
            raise PermitError(
                f"--resource-identity {text!r} must be ID=<64 lower-case hex>"
            )
        resource_id, identity_hash = text.split("=", 1)
        resource_id = resource_id.strip()
        identity_hash = identity_hash.strip().lower()
        if not resource_id:
            raise PermitError("--resource-identity has an empty resource ID")
        if not IDENTITY_RE.fullmatch(identity_hash):
            raise PermitError(
                f"--resource-identity for {resource_id!r} must be 64 lower-case "
                "hex characters"
            )
        identities[resource_id] = identity_hash
    return identities


def _permit_from_args(args: argparse.Namespace, now: datetime) -> Permit:
    resources: list[str] = []
    for value in args.resources or []:
        resources.extend(item.strip() for item in value.split(",") if item.strip())
    identities = _parse_resource_identities(
        getattr(args, "resource_identity", []) or []
    )
    checkout = _checkout_from_args(args)
    record_url = args.issuer_record_url or ""
    record_id = args.issuer_record_id
    if record_id is None:
        match = ISSUER_RECORD_RE.fullmatch(record_url.strip())
        record_id = int(match.group("comment")) if match else 0
    return Permit(
        permit_id=args.permit_id or f"CP-{now.strftime('%Y%m%dT%H%M%SZ')}",
        target=args.target,
        resources=tuple(resources),
        resource_identities=tuple(
            (resource_id, identities[resource_id])
            for resource_id in resources
            if resource_id in identities
        ),
        volumes=args.volumes,  # None is rejected by validate_permit
        expiry=args.expiry or "",
        issuer_login=args.issuer_login or "",
        issuer_record_url=record_url,
        issuer_record_id=record_id,
        nonce=args.nonce or secrets.token_hex(16),
        one_use=True,
        checkout=str(checkout),
        project_prefix=args.prefix or "",
        lane=args.lane or "",
        command=args.command,
        created_at=now.isoformat(),
        approver=args.approver or "",
    )


def _print(payload: Mapping[str, Any]) -> None:
    print(json.dumps(payload, indent=2, sort_keys=True))


def capture_missing_identities(
    permit: Permit,
    policy: Policy,
    runner: Runner,
    checkout: "str | Path",
) -> Permit:
    """Classify every permitted resource from a read-only inventory.

    The permit command calls this at issuance. The inventory's own kind, not
    the resource name, decides whether an object is a container or a volume:
    a volume whose name is a 12-64 hex string is still a volume and gets the
    same inspect-derived identity binding as any other volume. The function
    only reads the inventory; it refuses when a resource is absent or
    ambiguous, so a permit can never be signed with an unclassified object.
    """

    guard = Guard(runner, checkout=Path(checkout))
    resources = guard.inventory(permit.target, policy)
    by_id: dict[str, list[Resource]] = {}
    for resource in resources:
        by_id.setdefault(resource.id, []).append(resource)
    kinds = dict(permit.resource_kinds)
    pairs = dict(permit.resource_identities)
    for resource_id in permit.resources:
        matches = by_id.get(resource_id) or []
        if not matches:
            raise PermitError(
                f"cannot classify {resource_id!r}: it is absent from the "
                "read-only inventory, so a permit for it cannot be signed"
            )
        if len(matches) > 1:
            raise PermitError(
                f"cannot classify {resource_id!r}: {len(matches)} inventory "
                "rows share that ID; the object is ambiguous and retained"
            )
        found = matches[0]
        declared = kinds.get(resource_id)
        if declared is not None and declared != found.kind:
            raise PermitError(
                f"permit declares {resource_id!r} as {declared!r} but the "
                f"inventory classifies it as {found.kind!r}"
            )
        kinds[resource_id] = found.kind
        if found.kind == "volume":
            expected = found.identity()
            if resource_id in pairs and pairs[resource_id] != expected:
                raise PermitError(
                    f"the supplied identity for volume {resource_id!r} is not "
                    "the inspect-derived identity in the read-only inventory"
                )
            pairs[resource_id] = expected
        elif resource_id in pairs:
            raise PermitError(
                f"container {resource_id!r} carries an identity hash; a "
                "container ID is the immutable address and only a "
                "name-addressed volume may bind an identity"
            )
    ordered_pairs = tuple(
        (resource_id, pairs[resource_id])
        for resource_id in permit.resources
        if resource_id in pairs
    )
    return replace(
        permit,
        resource_kinds=tuple(sorted(kinds.items())),
        resource_identities=ordered_pairs,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cleanup_guard.py",
        description=(
            f"{RULE_ID}: read-only-first guard for Docker/Supabase destructive cleanup. "
            "inventory and audit are read-only; run executes only with a valid permit."
        ),
    )
    subparsers = parser.add_subparsers(dest="action", required=True)

    inventory = subparsers.add_parser("inventory", help="read-only inventory filtered by target")
    inventory.add_argument("--target", required=True, help="explicit project ID or Compose project")
    inventory.add_argument("--prefix", help="approved app prefix")
    inventory.add_argument("--lane", help="approved lane")
    inventory.add_argument("--checkout", help="absolute intended checkout; resolves --config (default: cwd)")
    inventory.add_argument("--config", help="config.toml to detect a configured default (never used as a target)")

    permit = subparsers.add_parser("permit", help="write a one-use, issuer-bound cleanup permit")
    permit.add_argument("--target", required=True)
    permit.add_argument("--resources", action="append", default=[], help="exact ID; repeat or comma-separate")
    permit.add_argument(
        "--resource-identity",
        action="append",
        default=[],
        help=(
            "ID=<64 lower-case hex identity hash> captured from the object's "
            "inspect output at issuance; required for a volume name, and "
            "captured by a read-only inventory when omitted"
        ),
    )
    permit.add_argument("--volumes", action=argparse.BooleanOptionalAction, default=None, help="volumes allowed (required)")
    permit.add_argument("--checkout", help="absolute intended checkout the permit is bound to (default: cwd)")
    permit.add_argument("--issuer-login", required=True, help="GitHub login that issued the approval")
    permit.add_argument("--issuer-record-url", required=True, help="immutable issue/PR comment URL recording the approval")
    permit.add_argument("--issuer-record-id", type=int, help="numeric comment ID (parsed from the URL when omitted)")
    permit.add_argument("--nonce", help="one-use nonce (generated when omitted)")
    permit.add_argument("--approver", help="optional display label; an approver name is not an identity")
    permit.add_argument("--expiry", required=True, help="ISO-8601 expiry instant")
    permit.add_argument("--prefix", help="approved app prefix")
    permit.add_argument("--lane", help="approved lane")
    permit.add_argument("--command", help="optional exact command binding")
    permit.add_argument("--permit-id", help="optional permit ID")
    permit.add_argument(
        "--signing-key-file",
        help=(
            "coordinator-only Ed25519 seed file (default: the "
            "AEGIS_COORDINATOR_SEED_FILE environment variable); the permit is "
            "signed before it is written"
        ),
    )
    permit.add_argument("--out", help="write the permit here instead of stdout")
    permit.add_argument("--force", action="store_true", help="overwrite an existing permit file")

    run = subparsers.add_parser("run", help="re-validate and execute one permitted cleanup")
    run.add_argument("--permit", required=True, help="permit JSON file, resolved against --checkout when relative")
    run.add_argument("--command", required=True, help="exact command to execute")
    run.add_argument("--prefix", help="override/complete the permit prefix")
    run.add_argument("--lane", help="override/complete the permit lane")
    run.add_argument("--checkout", help="absolute intended checkout the permit is bound to (default: cwd)")
    run.add_argument("--config", help="config.toml; only its default target is detected, never used as a target")
    run.add_argument("--config-default", help="explicit configured default target, for detection")
    run.add_argument("--snapshot-dir", help="write before.json and after.json here")
    run.add_argument(
        "--ledger",
        help=(
            "the shared trusted ledger path; it may only restate the fixed "
            "state-root/cleanup-ledger.json location and never a "
            "checkout-local file"
        ),
    )
    run.add_argument("--dry-run", action="store_true", help="validate only; execute nothing")

    migrate = subparsers.add_parser(
        "migrate-ledger",
        help="backfill the fixed coordinator anchor for an existing verified ledger",
    )
    migrate.add_argument("--checkout", help="absolute intended checkout (default: cwd)")
    migrate.add_argument("--ledger", help="the shared trusted ledger path (may only restate the fixed path)")
    migrate.add_argument(
        "--expect-rows",
        type=int,
        help=(
            "exact row count to anchor; required in every mode, including a "
            "deliberate 0-row genesis"
        ),
    )
    migrate.add_argument(
        "--allow-empty-genesis",
        action="store_true",
        help=(
            "explicitly allow a 0-row genesis anchor for a deliberate fresh "
            "deployment; a missing or empty ledger is refused without it"
        ),
    )
    migrate.add_argument("--dry-run", action="store_true", help="report only; write no anchor")

    audit = subparsers.add_parser("audit", help="read-only before/after proof check")
    audit.add_argument("--permit", required=True)
    audit.add_argument("--before", required=True, help="before snapshot JSON")
    audit.add_argument("--after", required=True, help="after snapshot JSON")
    audit.add_argument("--checkout", help="absolute intended checkout the permit is bound to (default: cwd)")
    audit.add_argument(
        "--ledger",
        help="optional shared trusted ledger for the audit record",
    )
    return parser


def main(
    argv: Sequence[str] | None = None,
    runner: Runner | None = None,
    executor: Executor | None = None,
    now: datetime | None = None,
    issuer_fetcher: IssuerFetcher | None = None,
) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    current = now or utc_now()
    active_runner = runner or SubprocessRunner()
    try:
        checkout = _checkout_from_args(args)
        if args.action == "inventory":
            config_path = _resolve_path(args.config, checkout) if args.config else None
            policy = _policy_from_args(args, config_path=config_path)
            guard = Guard(active_runner, executor, now=lambda: current, checkout=checkout)
            resources = guard.inventory(args.target, policy)
            _print({
                "rule_id": RULE_ID,
                "action": "inventory",
                "target": args.target,
                "policy": {"project_prefix": policy.project_prefix, "lane": policy.lane},
                "complete_policy": bool(policy.project_prefix and policy.lane),
                "resources": [resource.to_dict() for resource in resources],
            })
            if not policy.project_prefix or not policy.lane:
                print("inventory: --prefix and --lane are required for a permit-grade inventory", file=sys.stderr)
                return 3
            return 0 if all(resource.status in ALLOWED_STATUSES for resource in resources) else 2

        if args.action == "permit":
            permit = _permit_from_args(args, current)
            policy = Policy(args.prefix or permit.project_prefix, args.lane or permit.lane)
            complete_policy = bool(policy.project_prefix and policy.lane)
            if args.volumes is None:
                # Validate the explicit consent before reading the inventory:
                # a structurally invalid permit must not depend on Docker being
                # reachable.
                _print({
                    "rule_id": RULE_ID,
                    "action": "permit",
                    "allowed": False,
                    "errors": ["volumes must be an explicit boolean"],
                })
                return 2
            if complete_policy:
                try:
                    permit = capture_missing_identities(
                        permit, policy, active_runner, checkout
                    )
                except (PermitError, InventoryError) as exc:
                    _print({
                        "rule_id": RULE_ID,
                        "action": "permit",
                        "allowed": False,
                        "errors": [
                            "the permit's volume identity could not be captured: "
                            f"{exc}"
                        ],
                    })
                    return 2
            errors = validate_permit(
                permit, policy, current, require_target_policy=complete_policy
            )
            errors.extend(checkout_errors(permit))
            errors = list(dict.fromkeys(errors))
            if not complete_policy:
                print(
                    "permit: project_prefix/lane are not recorded; run will require "
                    "--prefix and --lane before this permit can authorise anything",
                    file=sys.stderr,
                )
            if errors:
                _print({"rule_id": RULE_ID, "action": "permit", "allowed": False, "errors": errors})
                return 2
            seed_path = args.signing_key_file or os.environ.get(COORDINATOR_SEED_ENV)
            if not seed_path:
                _print({
                    "rule_id": RULE_ID,
                    "action": "permit",
                    "allowed": False,
                    "errors": [
                        "a coordinator-only signing key is required: pass "
                        "--signing-key-file or set AEGIS_COORDINATOR_SEED_FILE; "
                        "an unsigned permit cannot authorize a cleanup"
                    ],
                })
                return 2
            try:
                seed = signing.read_private_key(seed_path)
                permit = permit.sign(seed)
            except signing.SigningError as exc:
                _print({
                    "rule_id": RULE_ID,
                    "action": "permit",
                    "allowed": False,
                    "errors": [f"cannot sign the permit: {exc}"],
                })
                return 2
            key_errors = signing_errors(permit, checkout)
            if key_errors:
                _print({
                    "rule_id": RULE_ID,
                    "action": "permit",
                    "allowed": False,
                    "errors": key_errors,
                })
                return 2
            payload = permit.to_dict()
            if args.out:
                destination = Path(args.out)
                if destination.exists() and not args.force:
                    print(f"permit: refusing to overwrite {destination} (pass --force)", file=sys.stderr)
                    return 1
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_text(
                    json.dumps(payload, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8",
                    newline="\n",
                )
                _print({"rule_id": RULE_ID, "action": "permit", "allowed": True, "written": str(destination)})
            else:
                _print(payload)
            # The issuer must paste this exact block into the approval comment;
            # the verifier parses the fetched body and requires a match.
            print(
                "permit: paste this canonical binding block into the issuer "
                "comment exactly once:",
                file=sys.stderr,
            )
            print(permit_binding_block(permit), file=sys.stderr)
            return 0

        if args.action == "run":
            permit_path = _resolve_path(args.permit, checkout)
            permit = load_permit(permit_path)
            config_path = _resolve_path(args.config, checkout) if args.config else None
            policy = _policy_from_args(args, permit, config_path=config_path)
            guard = Guard(
                active_runner,
                executor or SubprocessExecutor(),
                now=lambda: current,
                checkout=checkout,
                issuer_fetcher=issuer_fetcher,
            )
            result = guard.run(
                args.command,
                permit,
                policy,
                dry_run=args.dry_run,
                snapshot_dir=args.snapshot_dir,
                ledger_path=args.ledger,
            )
            _print(result.to_dict())
            return 0 if result.allowed else 2

        if args.action == "migrate-ledger":
            ledger = resolve_trusted_ledger(checkout, args.ledger)
            records = read_ledger(ledger)
            expected = args.expect_rows
            errors: list[str] = []
            if not records:
                if not args.allow_empty_genesis:
                    errors.append(
                        f"the ledger {str(ledger)!r} is missing or empty; "
                        "migrate-ledger backfills an existing hash-chain-verified "
                        "ledger and will not create a genesis anchor implicitly "
                        "(pass --allow-empty-genesis only for a deliberate fresh "
                        "deployment)"
                    )
                elif expected is None:
                    errors.append(
                        "expect_rows is required: migrate-ledger must name the "
                        "exact row count it is anchoring (0 for a deliberate "
                        "empty genesis)"
                    )
                elif expected != 0:
                    errors.append(
                        "an empty ledger has 0 row(s), not the expected "
                        f"{expected}; refusing to anchor a different ledger"
                    )
            elif expected is None:
                errors.append(
                    "expect_rows is required: migrate-ledger must name the exact "
                    f"row count it is anchoring (the ledger has {len(records)})"
                )
            elif len(records) != expected:
                errors.append(
                    f"the ledger has {len(records)} row(s), not the expected "
                    f"{expected}; refusing to anchor a different ledger"
                )
            if errors:
                _print({
                    "rule_id": RULE_ID,
                    "action": "migrate-ledger",
                    "allowed": False,
                    "errors": errors,
                })
                return 2
            destination = anchor_path(ledger)
            head = records[-1]["record_sha256"] if records else GENESIS_RECORD_HASH
            if args.dry_run:
                # Run the same preconditions as the real path (including an
                # existing anchor, state-root ownership and anchor-key
                # availability) so an allowed dry run predicts an allowed write
                # and a refusal predicts the real exit status.
                _ledger_anchor_plan(
                    ledger,
                    expect_rows=expected,
                    allow_empty_genesis=args.allow_empty_genesis,
                )
                _print({
                    "rule_id": RULE_ID,
                    "action": "migrate-ledger",
                    "allowed": True,
                    "dry_run": True,
                    "ledger": str(ledger),
                    "rows": len(records),
                    "head_sha256": head,
                    "anchor": str(destination),
                    "written": False,
                })
                return 0
            written = initialize_ledger_anchor(
                ledger,
                origin=("genesis" if not records else "migration"),
                expect_rows=expected,
                allow_empty_genesis=args.allow_empty_genesis,
                now=current,
            )
            _print({
                "rule_id": RULE_ID,
                "action": "migrate-ledger",
                "allowed": True,
                "dry_run": False,
                "ledger": str(ledger),
                "rows": len(records),
                "head_sha256": head,
                "anchor": str(written),
                "written": True,
            })
            return 0

        if args.action == "audit":
            permit_path = _resolve_path(args.permit, checkout)
            permit = load_permit(permit_path)
            checkout_binding_errors = checkout_errors(permit, checkout)
            signature_issues = signing_errors(permit, checkout)
            if checkout_binding_errors or signature_issues:
                _print({
                    "rule_id": RULE_ID,
                    "action": "audit",
                    "allowed": False,
                    "errors": checkout_binding_errors + signature_issues,
                })
                return 2
            guard = Guard(active_runner, executor, now=lambda: current, checkout=checkout)
            before = read_snapshot(args.before)
            after = read_snapshot(args.after)
            diff = guard.audit(permit, before, after)
            if args.ledger:
                audit_ledger = resolve_trusted_ledger(checkout, args.ledger)
                write_ledger(audit_ledger, {
                    "schema": LEDGER_SCHEMA,
                    "rule_id": RULE_ID,
                    "recorded_at": current.isoformat(),
                    "permit_id": permit.permit_id,
                    "signing_fingerprint": permit.signing_fingerprint,
                    "resource_scope": resource_scope_key(permit),
                    "action": "audit",
                    "disappeared": list(diff.disappeared),
                    "appeared": list(diff.appeared),
                    "changed": list(diff.changed),
                    "errors": list(diff.errors),
                    "ok": diff.ok,
                })
            _print({
                "rule_id": RULE_ID,
                "action": "audit",
                "allowed": diff.ok,
                "diff": diff.to_dict(),
            })
            return 0 if diff.ok else 2

        parser.error("unknown action")
        return 1
    except (PermitError, InventoryError, RuntimeError, OSError) as exc:
        print(f"cleanup_guard: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
