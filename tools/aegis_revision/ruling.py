"""Scoped ruling records and verification.

A ruling is an authority record that names a stable deliverable key, an action
(continue or reopen), the stop revision (at) and the highest revision allowed
(through). The guard accepts a ruling only from a configured verifier:

* GithubRulingVerifier fetches the exact owner-authored comment in the
  configured inbox and requires a machine-readable ruling block inside it.
* TrustedHostRulingVerifier is for an in-process host supervisor that has
  already verified a project-local (possibly private) authority record. The
  host, not the agent, constructs it.

The default verifier denies everything, so an unverified or self-asserted
ruling never allows a revision.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import time
from dataclasses import dataclass
from typing import Any, Callable


RULING_BLOCK_RE = re.compile(
    r"<aegis-revision-ruling>\s*(\{.*?\})\s*</aegis-revision-ruling>", re.S
)
_RULING_FIELDS = {"key", "action", "at", "through"}
_RAW_FIELDS = {
    "key",
    "action",
    "at",
    "through",
    "comment_id",
    "verified_by",
    "verified_at",
    "digest",
}


class RulingError(ValueError):
    def __init__(self, code: str, message: str = ""):
        super().__init__(message or code)
        self.code = code


@dataclass(frozen=True)
class RulingExpectation:
    key: str
    action: str
    at: int
    through_min: int
    through_max: int


@dataclass(frozen=True)
class VerifiedRuling:
    key: str
    action: str
    at: int
    through: int
    source: str
    verified_by: str
    verified_at: int
    digest: str
    record_json: str


class RulingVerifier:
    name = "deny"

    def verify(self, raw: Any, expected: RulingExpectation) -> VerifiedRuling:
        raise RulingError("RULING_UNVERIFIED")


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _need_str(raw: dict[str, Any], name: str) -> str:
    value = raw.get(name)
    if not isinstance(value, str) or not value or len(value) > 2048 or "\x00" in value:
        raise RulingError("RULING_MALFORMED")
    return value


def _need_int(raw: dict[str, Any], name: str) -> int:
    value = raw.get(name)
    if type(value) is not int:
        raise RulingError("RULING_MALFORMED")
    return value


def parse_ruling_record(raw: Any, expected: RulingExpectation) -> dict[str, Any]:
    """Validate raw ruling scope against the expected stop and limits."""
    if not isinstance(raw, dict):
        raise RulingError("RULING_MALFORMED")
    key = _need_str(raw, "key")
    action = _need_str(raw, "action")
    at = _need_int(raw, "at")
    through = _need_int(raw, "through")
    if key != expected.key:
        raise RulingError("RULING_WRONG_DELIVERABLE")
    if action != expected.action:
        raise RulingError("RULING_WRONG_ACTION")
    if at != expected.at:
        raise RulingError("RULING_WRONG_STOP")
    if through < expected.through_min or through > expected.through_max:
        raise RulingError("RULING_OUT_OF_SCOPE")
    if through < at + 1:
        raise RulingError("RULING_OUT_OF_SCOPE")
    known = set(raw) - _RAW_FIELDS
    # A caller may include extra display text, but never a second scope.
    for field in ("key", "action", "at", "through"):
        if field in known:
            raise RulingError("RULING_MALFORMED")
    return {"key": key, "action": action, "at": at, "through": through}


def extract_ruling_block(body: Any) -> dict[str, Any]:
    if not isinstance(body, str) or len(body) > 200_000:
        raise RulingError("RULING_MALFORMED")
    blocks = RULING_BLOCK_RE.findall(body)
    if len(blocks) != 1:
        raise RulingError("RULING_MALFORMED")
    try:
        value = json.loads(blocks[0])
    except json.JSONDecodeError as exc:
        raise RulingError("RULING_MALFORMED") from exc
    if not isinstance(value, dict) or set(value) != _RULING_FIELDS:
        raise RulingError("RULING_MALFORMED")
    return value


def _default_gh_fetch(repository: str, comment_id: int) -> Any:
    proc = subprocess.run(
        [
            "gh",
            "api",
            f"repos/{repository}/issues/comments/{comment_id}",
            "-H",
            "Accept: application/vnd.github+json",
        ],
        capture_output=True,
        text=True,
        timeout=20,
        encoding="utf-8",
        errors="strict",
        shell=False,
    )
    if proc.returncode != 0:
        raise RulingError("RULING_UNAVAILABLE")
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise RulingError("RULING_UNAVAILABLE") from exc


class GithubRulingVerifier(RulingVerifier):
    """Verify an owner-authored comment in one configured inbox issue."""

    name = "github"

    def __init__(
        self,
        repository: str,
        inbox_issue: int,
        owner_login: str,
        *,
        fetch: Callable[[str, int], Any] | None = None,
        now: Callable[[], int] | None = None,
        max_age_seconds: int | None = None,
    ):
        self.repository = repository
        self.inbox_issue = inbox_issue
        self.owner_login = owner_login
        self.fetch = fetch or _default_gh_fetch
        self.now = now or (lambda: int(time.time()))
        self.max_age_seconds = max_age_seconds

    def verify(self, raw: Any, expected: RulingExpectation) -> VerifiedRuling:
        if not isinstance(raw, dict):
            raise RulingError("RULING_MALFORMED")
        comment_id = raw.get("comment_id")
        if type(comment_id) is not int or comment_id <= 0:
            raise RulingError("RULING_MALFORMED")
        scope = parse_ruling_record(raw, expected)
        comment = self.fetch(self.repository, comment_id)
        if not isinstance(comment, dict):
            raise RulingError("RULING_MALFORMED")
        if comment.get("id") != comment_id:
            raise RulingError("RULING_MISMATCH")
        user = comment.get("user")
        if not isinstance(user, dict) or user.get("login") != self.owner_login:
            raise RulingError("RULING_UNAUTHORIZED")
        if comment.get("author_association") != "OWNER":
            raise RulingError("RULING_UNAUTHORIZED")
        issue_url = f"https://api.github.com/repos/{self.repository}/issues/{self.inbox_issue}"
        if comment.get("issue_url") != issue_url:
            raise RulingError("RULING_WRONG_INBOX")
        html_url = f"https://github.com/{self.repository}/issues/{self.inbox_issue}#issuecomment-{comment_id}"
        if comment.get("html_url") != html_url:
            raise RulingError("RULING_WRONG_INBOX")
        block = extract_ruling_block(comment.get("body"))
        if block != scope:
            raise RulingError("RULING_MISMATCH")
        updated_at = comment.get("updated_at") or comment.get("created_at")
        # The fetch is live. An optional maximum age can additionally reject an
        # old record, but no age is inferred from an unparseable timestamp.
        if self.max_age_seconds is not None:
            if not isinstance(updated_at, str):
                raise RulingError("RULING_STALE")
            try:
                from datetime import datetime

                stamp = datetime.fromisoformat(updated_at.replace("Z", "+00:00")).timestamp()
            except ValueError as exc:
                raise RulingError("RULING_STALE") from exc
            if self.now() - stamp > self.max_age_seconds:
                raise RulingError("RULING_STALE")
        verified_at = self.now()
        source = html_url
        record = dict(scope)
        digest = hashlib.sha256(
            canonical_json(
                {
                    "record": record,
                    "source": source,
                    "repository": self.repository,
                    "comment_id": comment_id,
                }
            ).encode("utf-8")
        ).hexdigest()
        return VerifiedRuling(
            key=scope["key"],
            action=scope["action"],
            at=scope["at"],
            through=scope["through"],
            source=source,
            verified_by=f"github:{self.owner_login}",
            verified_at=verified_at,
            digest=digest,
            record_json=canonical_json(
                {
                    "key": scope["key"],
                    "action": scope["action"],
                    "at": scope["at"],
                    "through": scope["through"],
                    "source": source,
                    "comment_id": comment_id,
                }
            ),
        )


class TrustedHostRulingVerifier(RulingVerifier):
    """Accept an authority record already verified by the in-process host.

    Only a trusted host supervisor constructs this object for its own private
    authority source. The raw record must carry the host identity, a fresh
    verification timestamp and a digest over the scoped record and source.
    """

    name = "host"

    def __init__(
        self,
        identity: str,
        *,
        source_re: str = r"^(local|https)://",
        now: Callable[[], int] | None = None,
        max_age_seconds: int = 3600,
    ):
        if not identity or "/" not in identity:
            raise ValueError("identity must look like host/route")
        self.identity = identity
        self.source_pattern = re.compile(source_re)
        self.now = now or (lambda: int(time.time()))
        self.max_age_seconds = max_age_seconds

    def verify(self, raw: Any, expected: RulingExpectation) -> VerifiedRuling:
        if not isinstance(raw, dict):
            raise RulingError("RULING_MALFORMED")
        scope = parse_ruling_record(raw, expected)
        if raw.get("verified_by") != self.identity:
            raise RulingError("RULING_UNVERIFIED")
        verified_at = raw.get("verified_at")
        now = self.now()
        if type(verified_at) is not int or verified_at > now + 300:
            raise RulingError("RULING_UNVERIFIED")
        if now - verified_at > self.max_age_seconds:
            raise RulingError("RULING_STALE")
        source = _need_str(raw, "source")
        if not self.source_pattern.match(source):
            raise RulingError("RULING_MALFORMED")
        digest = hashlib.sha256(
            canonical_json({"record": scope, "source": source, "verified_by": self.identity}).encode(
                "utf-8"
            )
        ).hexdigest()
        if raw.get("digest") != digest:
            raise RulingError("RULING_UNVERIFIED")
        return VerifiedRuling(
            key=scope["key"],
            action=scope["action"],
            at=scope["at"],
            through=scope["through"],
            source=source,
            verified_by=self.identity,
            verified_at=verified_at,
            digest=digest,
            record_json=canonical_json(
                {**scope, "source": source, "verified_by": self.identity}
            ),
        )
