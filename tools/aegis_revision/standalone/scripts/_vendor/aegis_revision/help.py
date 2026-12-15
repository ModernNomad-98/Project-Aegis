"""One-shot help requests and local, privacy-preserving transport."""

from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol


HELP_FIELDS = ("blocker", "cause", "batch_correction", "test")
HELP_SCHEMA = "aegis.revision-help/1"


class HelpError(ValueError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def validate_help(details: Any) -> dict[str, str]:
    """Copy only the four approved fields, with bounds; reject extras."""
    if not isinstance(details, dict):
        raise HelpError("HELP_REQUIRED")
    if set(details) != set(HELP_FIELDS):
        raise HelpError("HELP_MALFORMED")
    clean: dict[str, str] = {}
    for field in HELP_FIELDS:
        value = details[field]
        if not isinstance(value, str):
            raise HelpError("HELP_MALFORMED")
        if "\x00" in value:
            raise HelpError("HELP_MALFORMED")
        text = value.strip()
        if not text or len(text) > 2000:
            raise HelpError("HELP_MALFORMED")
        clean[field] = text
    return clean


def request_id_for(key: str, revision: int) -> str:
    payload = json.dumps([key, revision, "help"], separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:32]


@dataclass(frozen=True)
class HelpRequest:
    key: str
    kind: str
    revision: int
    request_id: str
    blocker: str
    cause: str
    batch_correction: str
    test: str
    created_at: int

    def to_json(self) -> dict[str, Any]:
        return {
            "schema": HELP_SCHEMA,
            "request_id": self.request_id,
            "deliverable": {"key": self.key, "kind": self.kind},
            "revision": self.revision,
            "blocker": self.blocker,
            "cause": self.cause,
            "batch_correction": self.batch_correction,
            "test": self.test,
        }

    def to_bytes(self) -> bytes:
        return (
            json.dumps(self.to_json(), ensure_ascii=False, sort_keys=True, indent=2)
            + "\n"
        ).encode("utf-8")


class HelpTransport(Protocol):
    def send(self, request: HelpRequest) -> str:  # returns a non-secret anchor
        ...


class FileHelpTransport:
    """Durable one-shot outbox in a host-owned directory outside checkouts.

    Request bytes are deterministic and the filename is derived from the stable
    key, revision and request id. A retry of the same request is idempotent; a
    second distinct request for the same revision is refused.
    """

    def __init__(self, directory: str | os.PathLike[str]):
        self.directory = Path(directory)
        if not self.directory.is_dir():
            raise HelpError("HELP_OUTBOX_MISSING")

    def _filename(self, request: HelpRequest) -> str:
        return f"help-{request.key}-r{request.revision}-{request.request_id}.json"

    def send(self, request: HelpRequest) -> str:
        target = self.directory / self._filename(request)
        data = request.to_bytes()
        try:
            fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            try:
                existing = target.read_bytes()
            except OSError as exc:
                raise HelpError("HELP_DELIVERY_UNAVAILABLE") from exc
            if existing != data:
                raise HelpError("HELP_CONFLICT")
            return "file:" + self._filename(request)
        except OSError as exc:
            raise HelpError("HELP_DELIVERY_UNAVAILABLE") from exc
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
        except OSError as exc:
            raise HelpError("HELP_DELIVERY_UNAVAILABLE") from exc
        return "file:" + self._filename(request)


def make_request(
    key: str, kind: str, revision: int, details: dict[str, str], created_at: int | None = None
) -> HelpRequest:
    clean = validate_help(details)
    return HelpRequest(
        key=key,
        kind=kind,
        revision=revision,
        request_id=request_id_for(key, revision),
        blocker=clean["blocker"],
        cause=clean["cause"],
        batch_correction=clean["batch_correction"],
        test=clean["test"],
        created_at=created_at if created_at is not None else int(time.time()),
    )
