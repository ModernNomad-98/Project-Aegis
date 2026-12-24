#!/usr/bin/env python3
"""Build a deterministic, machine-readable review packet for one pull request.

The packet collects the mechanical facts a reviewer needs before reviewing a
change: which base and head commits the change runs between, the pull request
number when known, the body's byte/line/sha256 facts and its PROC-04
bound-fields hash, and the state of every reported check run with the required
checks resolved explicitly.

WHAT IT RECORDS
    schema "aegis.review-packet/2"; pr (or null); head; base; body (bytes,
    lines, sha256 and the bound_fields hash16/sha256/method/tool/version
    record); checks (required names with presence, raw success and
    candidate-bound success, every check-run entry, all_required_success,
    all_required_candidate_bound_success, and the unique sorted failures,
    skipped and cancelled name lists); and check_evidence (byte identities for
    the checks input and the optional envelope, repository identity, the
    requested candidate head, capture completeness, the aggregate identity
    result and reason, and the digest_scope limit).

CHECK SEMANTICS
    A conclusion of null is recorded as "pending". Only the literal conclusion
    "success" is a success: neutral, stale, queued, in_progress, cancelled,
    skipped and any unlisted conclusion are recorded as not success. The four
    failure conclusions (failure, timed_out, action_required, startup_failure)
    are also recorded as failures. Duplicate names are all kept; a name counts
    as success only when it has at least one entry and every entry for it is a
    success. all_required_success is true only when every required name is
    present and passes that duplicate rule. Those v1 fields keep their exact
    meaning; the identity verdict is recorded beside them and never replaces a
    raw conclusion, status or aggregate.

EVIDENCE IDENTITY
    A check entry is candidate-bound only when the supplied evidence names the
    requested --head, the expected check-run app for that required name, and a
    success conclusion, and when the optional envelope declares a complete
    capture for a known repository and that head. Identity is tri-state:
    CANDIDATE_BOUND, NOT_CANDIDATE_BOUND (a known contradiction) or UNVERIFIED
    (missing or unknown provenance). Any known contradiction dominates; an
    unknown never becomes success. Without --check-envelope the packet is
    normally UNVERIFIED, but a self-contradictory checks input (for example a
    declared total that differs from the supplied entries) can still be
    NOT_CANDIDATE_BOUND; legacy entries are always displayed. The aggregate is
    over the required names: a non-required entry is annotated but does not
    change it. app.id is authoritative; app.slug is compared only when both the
    entry and the expected producer supply it. The envelope is the caller's
    assertion: the packet proves the checks are consistent with it, not that the
    assertion is true. There is no authentication, signature or network fetch,
    and the digest is byte identity only.

SAFETY
    Offline and deterministic: no network, no subprocess and no writes except
    --out. The body is read as bytes and decoded as strict UTF-8. The
    repository's scripts/ci/bound_fields_hash.py is loaded in-process with
    importlib and its report(text) is reused rather than duplicated. The
    packet contains no generated timestamps or absolute repository paths; a
    check-run id supplied by the input is copied as run_id. Output is
    json.dump(indent=2, sort_keys=True) plus one LF newline, so two runs with
    the same inputs are byte-identical.

EXIT CODES
    0 the packet was written.
    2 the packet could not be built: a bad --head/--base/--pr, a missing or
      unreadable body/checks/envelope file, a body that is not strict UTF-8 or
      lacks a bound field, malformed checks JSON, a malformed envelope, a
      missing output parent, an existing output without --force, or a write
      failure. One line is printed to stderr. argparse usage errors also
      exit 2.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

SCHEMA = "aegis.review-packet/2"
ENVELOPE_SCHEMA = "aegis.check-evidence-envelope/1"
DEFAULT_REQUIRED = ("gate-guard", "validate-skills")
FAILURE_CONCLUSIONS = frozenset(
    {"failure", "timed_out", "action_required", "startup_failure"}
)
SHA_PATTERN = re.compile(r"[0-9a-f]{40}")
BOUND_FIELDS_KEYS = ("hash16", "sha256", "method", "tool", "version")
EXIT_OK = 0
EXIT_ERROR = 2

IDENTITY_BOUND = "CANDIDATE_BOUND"
IDENTITY_NOT_BOUND = "NOT_CANDIDATE_BOUND"
IDENTITY_UNVERIFIED = "UNVERIFIED"

# Ordered for deterministic selection. A reason is always chosen from the
# same identity class as the verdict it explains. DUPLICATE_AMBIGUOUS stays in
# the planned vocabulary; the observed different-app duplicate is classified as
# APP_MISMATCH on the offending entry, so no current shape selects that code.
REASONS = (
    "MATCH",
    "MISSING",
    "ENVELOPE_MISSING",
    "REPOSITORY_MISSING",
    "CAPTURE_INCOMPLETE",
    "CAPTURE_UNVERIFIED",
    "CANDIDATE_HEAD_MISMATCH",
    "HEAD_MISSING",
    "HEAD_MISMATCH",
    "APP_MISSING",
    "PRODUCER_UNKNOWN",
    "APP_MISMATCH",
    "DUPLICATE_AMBIGUOUS",
    "CONCLUSION_NOT_SUCCESS",
)
REASON_ORDER = {reason: index for index, reason in enumerate(REASONS)}

REPO_ROOT = Path(__file__).resolve().parents[1]
BOUND_FIELDS_PATH = REPO_ROOT / "scripts" / "ci" / "bound_fields_hash.py"


class PacketError(RuntimeError):
    """The packet could not be built; the message names the cause."""


class _Parser(argparse.ArgumentParser):
    """An argument parser whose errors become one-line PacketErrors."""

    def error(self, message: str) -> None:  # type: ignore[override]
        raise PacketError(message)


def _one_line(message: str) -> str:
    """Fold any embedded line breaks so an error never spans two lines."""
    return str(message).replace("\r", " ").replace("\n", " ")


def _write_error(message: str) -> None:
    sys.stderr.write("review packet: ERROR " + _one_line(message) + "\n")


def _positive_int(value: str) -> int:
    """argparse type for a strictly positive integer pull request number."""
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(
            "invalid positive integer: " + repr(value)
        ) from None
    if number <= 0:
        raise argparse.ArgumentTypeError(
            "invalid positive integer: " + repr(value)
        )
    return number


def _sha(label: str, value: str) -> str:
    """Require a 40-character lowercase hexadecimal commit id."""
    if not SHA_PATTERN.fullmatch(value):
        raise PacketError(
            label + " must be a 40-character lowercase hexadecimal commit id: "
            + repr(value)
        )
    return value


def _line_count(raw: bytes) -> int:
    """Count lines without decoding: complete newlines plus a final fragment."""
    if not raw:
        return 0
    return raw.count(b"\n") + (0 if raw.endswith(b"\n") else 1)


def _read_body(path_argument: str) -> tuple[bytes, str]:
    """Read the body as bytes and decode strict UTF-8; never the locale."""
    path = Path(path_argument)
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        raise PacketError("body file not found: " + path_argument) from None
    except OSError as error:
        raise PacketError(
            "cannot read body file " + path_argument + ": " + str(error)
        ) from None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise PacketError(
            "body is not valid UTF-8 (" + str(error) + ")"
        ) from None
    return raw, text


def _load_bound_fields():
    """Load scripts/ci/bound_fields_hash.py in-process by its file path."""
    spec = importlib.util.spec_from_file_location(
        "_aegis_bound_fields_hash_under_test", BOUND_FIELDS_PATH
    )
    if spec is None or spec.loader is None:
        raise PacketError(
            "cannot load " + str(BOUND_FIELDS_PATH)
        )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _bound_fields(text: str) -> dict[str, object]:
    """Reuse the bound-fields tool's report for the packet's five fields."""
    try:
        record = _load_bound_fields().report(text)
        return {key: record[key] for key in BOUND_FIELDS_KEYS}
    except PacketError:
        raise
    except Exception as error:  # report() may raise its own input error
        raise PacketError(
            "bound-fields report failed: " + _one_line(str(error))
        ) from None


def _is_int(value: object) -> bool:
    """True for a JSON integer; excludes bool, which is an int subclass."""
    return isinstance(value, int) and not isinstance(value, bool)


def _read_checks(path_argument: str) -> dict[str, object]:
    """Read check runs and retain their provenance and byte identity."""
    path = Path(path_argument)
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        raise PacketError("checks file not found: " + path_argument) from None
    except OSError as error:
        raise PacketError(
            "cannot read checks file " + path_argument + ": " + str(error)
        ) from None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise PacketError(
            "checks file is not valid UTF-8 (" + str(error) + ")"
        ) from None
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as error:
        raise PacketError(
            "checks file is not valid JSON: " + error.msg
            + " (line " + str(error.lineno) + " column " + str(error.colno) + ")"
        ) from None
    total_count = None
    if isinstance(payload, list):
        runs = payload
    elif isinstance(payload, dict):
        if "check_runs" not in payload:
            raise PacketError(
                "checks JSON object must contain a check_runs list"
            )
        runs = payload["check_runs"]
        if not isinstance(runs, list):
            raise PacketError("checks JSON check_runs must be a list")
        if "total_count" in payload:
            total_count = payload["total_count"]
            if not _is_int(total_count) or total_count < 0:
                raise PacketError(
                    "checks total_count must be a non-negative integer"
                )
    else:
        raise PacketError(
            "checks JSON must be a list or an object with a check_runs list"
        )
    entries: list[dict[str, object]] = []
    for index, item in enumerate(runs):
        where = "checks entry " + str(index)
        if not isinstance(item, dict):
            raise PacketError(where + " must be an object")
        if not isinstance(item.get("name"), str):
            raise PacketError(where + " must have a string name")
        for key in ("status", "conclusion"):
            if key not in item:
                raise PacketError(where + " must have a " + key + " field")
            value = item[key]
            if value is not None and not isinstance(value, str):
                raise PacketError(
                    where + " " + key + " must be a string or null"
                )
        head_sha = item.get("head_sha")
        if head_sha is not None and (
            not isinstance(head_sha, str) or not SHA_PATTERN.fullmatch(head_sha)
        ):
            raise PacketError(
                where + " head_sha must be a 40-character lowercase hexadecimal "
                "commit id or null"
            )
        run_id = item.get("id")
        if run_id is not None and not (
            isinstance(run_id, str) or _is_int(run_id)
        ):
            raise PacketError(where + " id must be an integer, a string or null")
        app_id = None
        app_slug = None
        app = item.get("app")
        if app is not None:
            if not isinstance(app, dict):
                raise PacketError(where + " app must be an object or null")
            app_id = app.get("id")
            if not _is_int(app_id):
                raise PacketError(where + " app.id must be an integer")
            app_slug = app.get("slug")
            if app_slug is not None and not isinstance(app_slug, str):
                raise PacketError(where + " app.slug must be a string or null")
        conclusion = item["conclusion"]
        if conclusion is None:
            conclusion = "pending"
        entries.append(
            {
                "name": item["name"],
                "status": item["status"],
                "conclusion": conclusion,
                "is_success": conclusion == "success",
                "is_failure": conclusion in FAILURE_CONCLUSIONS,
                "head_sha": head_sha,
                "run_id": run_id,
                "app_id": app_id,
                "app_slug": app_slug,
            }
        )
    return {
        "entries": entries,
        "total_count": total_count,
        "source": {
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        },
    }


def _read_envelope(path_argument: str) -> dict[str, object]:
    """Read and validate the optional check-evidence envelope."""
    path = Path(path_argument)
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        raise PacketError("check envelope file not found: " + path_argument) from None
    except OSError as error:
        raise PacketError(
            "cannot read check envelope " + path_argument + ": " + str(error)
        ) from None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise PacketError(
            "check envelope is not valid UTF-8 (" + str(error) + ")"
        ) from None
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as error:
        raise PacketError(
            "check envelope is not valid JSON: " + error.msg
            + " (line " + str(error.lineno) + " column " + str(error.colno) + ")"
        ) from None
    if not isinstance(payload, dict):
        raise PacketError("check envelope must be a JSON object")
    if payload.get("schema") != ENVELOPE_SCHEMA:
        raise PacketError(
            "check envelope schema must be " + repr(ENVELOPE_SCHEMA)
        )
    candidate_head = payload.get("candidate_head")
    if not isinstance(candidate_head, str) or not SHA_PATTERN.fullmatch(
        candidate_head
    ):
        raise PacketError(
            "check envelope candidate_head must be a 40-character lowercase "
            "hexadecimal commit id"
        )
    repository = None
    if payload.get("repository") is not None:
        raw_repository = payload["repository"]
        if not isinstance(raw_repository, dict):
            raise PacketError(
                "check envelope repository must be an object or null"
            )
        full_name = raw_repository.get("full_name")
        repository_id = raw_repository.get("id")
        if not isinstance(full_name, str) or not full_name:
            raise PacketError(
                "check envelope repository.full_name must be a non-empty string"
            )
        if not _is_int(repository_id):
            raise PacketError(
                "check envelope repository.id must be an integer"
            )
        repository = {"full_name": full_name, "id": repository_id}
    capture = None
    if payload.get("capture") is not None:
        raw_capture = payload["capture"]
        if not isinstance(raw_capture, dict):
            raise PacketError("check envelope capture must be an object or null")
        complete = raw_capture.get("complete")
        if not isinstance(complete, bool):
            raise PacketError(
                "check envelope capture.complete must be true or false"
            )
        capture = {"complete": complete}
    expected_producers = None
    if payload.get("expected_producers") is not None:
        raw_producers = payload["expected_producers"]
        if not isinstance(raw_producers, dict):
            raise PacketError(
                "check envelope expected_producers must be an object or null"
            )
        expected_producers = {}
        for name, raw_producer in raw_producers.items():
            if not isinstance(name, str) or not name:
                raise PacketError(
                    "check envelope expected_producers names must be non-empty "
                    "strings"
                )
            if raw_producer is None:
                expected_producers[name] = None
                continue
            if not isinstance(raw_producer, dict):
                raise PacketError(
                    "check envelope expected_producers." + name
                    + " must be an object or null"
                )
            producer_app_id = raw_producer.get("app_id")
            if not _is_int(producer_app_id):
                raise PacketError(
                    "check envelope expected_producers." + name
                    + ".app_id must be an integer"
                )
            producer_slug = raw_producer.get("slug")
            if producer_slug is not None and not isinstance(producer_slug, str):
                raise PacketError(
                    "check envelope expected_producers." + name
                    + ".slug must be a string or null"
                )
            expected_producers[name] = {
                "app_id": producer_app_id,
                "slug": producer_slug,
            }
    return {
        "candidate_head": candidate_head,
        "repository": repository,
        "capture": capture,
        "expected_producers": expected_producers,
        "source": {
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        },
    }


def _capture_problems(
    envelope: dict[str, object] | None,
    candidate_head: str,
    total_count: int | None,
    supplied_entries: int,
) -> list[tuple[str, str]]:
    """Return packet-wide identity problems; an empty list means entries decide."""
    problems: list[tuple[str, str]] = []
    if envelope is None:
        problems.append((IDENTITY_UNVERIFIED, "ENVELOPE_MISSING"))
        if total_count is not None and total_count != supplied_entries:
            problems.append((IDENTITY_NOT_BOUND, "CAPTURE_INCOMPLETE"))
        return problems
    if envelope["candidate_head"] != candidate_head:
        problems.append((IDENTITY_NOT_BOUND, "CANDIDATE_HEAD_MISMATCH"))
    if envelope["repository"] is None:
        problems.append((IDENTITY_UNVERIFIED, "REPOSITORY_MISSING"))
    capture = envelope["capture"]
    if capture is not None and not capture["complete"]:
        problems.append((IDENTITY_NOT_BOUND, "CAPTURE_INCOMPLETE"))
    if total_count is not None and total_count != supplied_entries:
        problems.append((IDENTITY_NOT_BOUND, "CAPTURE_INCOMPLETE"))
    if capture is None:
        problems.append((IDENTITY_UNVERIFIED, "CAPTURE_UNVERIFIED"))
    return problems


def _entry_problems(
    entry: dict[str, object],
    candidate_head: str,
    expected_producer: dict[str, object] | None,
) -> list[tuple[str, str]]:
    """Return every identity problem visible on one check entry."""
    problems: list[tuple[str, str]] = []
    head_sha = entry["head_sha"]
    if head_sha is None:
        problems.append((IDENTITY_UNVERIFIED, "HEAD_MISSING"))
    elif head_sha != candidate_head:
        problems.append((IDENTITY_NOT_BOUND, "HEAD_MISMATCH"))
    if entry["app_id"] is None:
        problems.append((IDENTITY_UNVERIFIED, "APP_MISSING"))
    elif expected_producer is None:
        problems.append((IDENTITY_UNVERIFIED, "PRODUCER_UNKNOWN"))
    else:
        if entry["app_id"] != expected_producer["app_id"]:
            problems.append((IDENTITY_NOT_BOUND, "APP_MISMATCH"))
        expected_slug = expected_producer.get("slug")
        if (
            entry["app_slug"] is not None
            and expected_slug is not None
            and entry["app_slug"] != expected_slug
        ):
            problems.append((IDENTITY_NOT_BOUND, "APP_MISMATCH"))
    if not entry["is_success"]:
        problems.append((IDENTITY_NOT_BOUND, "CONCLUSION_NOT_SUCCESS"))
    return problems


def _earliest_reason(reasons: list[str]) -> str:
    """Choose the earliest ordered reason; an empty list means MATCH."""
    if not reasons:
        return "MATCH"
    return min(reasons, key=lambda reason: REASON_ORDER[reason])


def _resolve_problems(
    problems: list[tuple[str, str]],
) -> tuple[str, str]:
    """Strongest identity wins; the reason is earliest within that class."""
    if not problems:
        return IDENTITY_BOUND, "MATCH"
    if any(identity == IDENTITY_NOT_BOUND for identity, _reason in problems):
        identity = IDENTITY_NOT_BOUND
    elif any(
        identity == IDENTITY_UNVERIFIED for identity, _reason in problems
    ):
        identity = IDENTITY_UNVERIFIED
    else:
        return IDENTITY_BOUND, "MATCH"
    return identity, _earliest_reason(
        [reason for problem_identity, reason in problems
         if problem_identity == identity]
    )


def _required_records(
    entries: list[dict[str, object]],
    names: list[str],
    envelope: dict[str, object] | None,
    candidate_head: str,
    total_count: int | None,
) -> tuple[list[dict[str, object]], str, str]:
    """Annotate entries and resolve each required name, then the aggregate."""
    packet_problems = _capture_problems(
        envelope, candidate_head, total_count, len(entries)
    )
    producers = envelope["expected_producers"] if envelope is not None else None
    for entry in entries:
        problems = list(packet_problems)
        expected = (
            producers.get(str(entry["name"]))
            if isinstance(producers, dict)
            else None
        )
        problems.extend(_entry_problems(entry, candidate_head, expected))
        identity, reason = _resolve_problems(problems)
        entry["candidate_bound_success"] = identity == IDENTITY_BOUND
        entry["identity"] = identity
        entry["reason"] = reason
    by_name: dict[str, list[dict[str, object]]] = {}
    for entry in entries:
        by_name.setdefault(str(entry["name"]), []).append(entry)
    records: list[dict[str, object]] = []
    for name in dict.fromkeys(names):
        matches = by_name.get(name, [])
        present = bool(matches)
        success = present and all(bool(entry["is_success"]) for entry in matches)
        if not matches:
            identity = IDENTITY_UNVERIFIED
            reason = "MISSING"
        elif any(entry["identity"] == IDENTITY_NOT_BOUND for entry in matches):
            identity = IDENTITY_NOT_BOUND
            reason = _earliest_reason(
                [
                    str(entry["reason"])
                    for entry in matches
                    if entry["identity"] == IDENTITY_NOT_BOUND
                ]
            )
        elif any(entry["identity"] == IDENTITY_UNVERIFIED for entry in matches):
            identity = IDENTITY_UNVERIFIED
            reason = _earliest_reason(
                [
                    str(entry["reason"])
                    for entry in matches
                    if entry["identity"] == IDENTITY_UNVERIFIED
                ]
            )
        else:
            identity = IDENTITY_BOUND
            reason = "MATCH"
        records.append(
            {
                "name": name,
                "present": present,
                "success": success,
                "candidate_bound_success": identity == IDENTITY_BOUND,
                "identity": identity,
                "reason": reason,
            }
        )
    aggregate_problems = list(packet_problems)
    for record in records:
        if record["identity"] == IDENTITY_NOT_BOUND:
            aggregate_problems.append(
                (IDENTITY_NOT_BOUND, str(record["reason"]))
            )
        elif record["identity"] == IDENTITY_UNVERIFIED:
            aggregate_problems.append(
                (IDENTITY_UNVERIFIED, str(record["reason"]))
            )
    if any(
        identity == IDENTITY_NOT_BOUND
        for identity, _reason in aggregate_problems
    ):
        aggregate_identity = IDENTITY_NOT_BOUND
        aggregate_reason = _earliest_reason(
            [
                reason
                for identity, reason in aggregate_problems
                if identity == IDENTITY_NOT_BOUND
            ]
        )
    elif any(
        identity == IDENTITY_UNVERIFIED
        for identity, _reason in aggregate_problems
    ):
        aggregate_identity = IDENTITY_UNVERIFIED
        aggregate_reason = _earliest_reason(
            [
                reason
                for identity, reason in aggregate_problems
                if identity == IDENTITY_UNVERIFIED
            ]
        )
    elif records:
        aggregate_identity = IDENTITY_BOUND
        aggregate_reason = "MATCH"
    else:
        aggregate_identity = IDENTITY_UNVERIFIED
        aggregate_reason = "MISSING"
    return records, aggregate_identity, aggregate_reason


def _build(args: argparse.Namespace) -> int:
    head = _sha("--head", args.head)
    base = _sha("--base", args.base)
    out_path = Path(args.out)
    if not out_path.parent.is_dir():
        raise PacketError(
            "output parent directory does not exist: " + str(out_path.parent)
        )
    if out_path.exists() and not args.force:
        raise PacketError(
            "output file already exists (use --force to overwrite): "
            + str(out_path)
        )
    raw, text = _read_body(args.body)
    checks = _read_checks(args.checks)
    entries = checks["entries"]
    envelope = (
        _read_envelope(args.check_envelope)
        if args.check_envelope is not None
        else None
    )
    bound_fields = _bound_fields(text)
    required_names = list(args.required) if args.required else list(DEFAULT_REQUIRED)
    required, identity, reason = _required_records(
        entries,
        required_names,
        envelope,
        head,
        checks["total_count"],
    )
    capture = envelope["capture"] if envelope is not None else None
    packet = {
        "schema": SCHEMA,
        "pr": args.pr,
        "head": head,
        "base": base,
        "body": {
            "bytes": len(raw),
            "lines": _line_count(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "bound_fields": bound_fields,
        },
        "checks": {
            "required": required,
            "entries": entries,
            "all_required_success": all(
                bool(record["success"]) for record in required
            ),
            "all_required_candidate_bound_success": (
                identity == IDENTITY_BOUND
            ),
            "failures": sorted(
                {str(entry["name"]) for entry in entries if entry["is_failure"]}
            ),
            "skipped": sorted(
                {
                    str(entry["name"])
                    for entry in entries
                    if entry["conclusion"] == "skipped"
                }
            ),
            "cancelled": sorted(
                {
                    str(entry["name"])
                    for entry in entries
                    if entry["conclusion"] == "cancelled"
                }
            ),
        },
        "check_evidence": {
            "source": checks["source"],
            "envelope": envelope["source"] if envelope is not None else None,
            "repository": (
                envelope["repository"] if envelope is not None else None
            ),
            "candidate_head": head,
            "capture": {
                "complete": capture["complete"] if capture is not None else None,
                "declared_total": checks["total_count"],
                "supplied_entries": len(entries),
            },
            "identity": identity,
            "reason": reason,
            "digest_scope": (
                "SHA-256 byte identity of the supplied inputs only; "
                "not authentication"
            ),
        },
    }
    data = (json.dumps(packet, indent=2, sort_keys=True) + "\n").encode("utf-8")
    try:
        out_path.write_bytes(data)
    except OSError as error:
        raise PacketError(
            "cannot write output file " + str(out_path) + ": " + str(error)
        ) from None
    return EXIT_OK


def _parser() -> _Parser:
    parser = _Parser(
        description="Build the deterministic aegis.review-packet/2 JSON packet."
    )
    parser.add_argument("--body", required=True, help="pull request body file")
    parser.add_argument("--head", required=True, help="40-char lowercase hex head")
    parser.add_argument("--base", required=True, help="40-char lowercase hex base")
    parser.add_argument("--checks", required=True, help="check-runs JSON file")
    parser.add_argument(
        "--check-envelope",
        default=None,
        metavar="PATH",
        help="optional aegis.check-evidence-envelope/1 JSON file",
    )
    parser.add_argument(
        "--pr", type=_positive_int, default=None, help="positive pull request number"
    )
    parser.add_argument(
        "--required",
        action="append",
        default=None,
        metavar="NAME",
        help="required check name (repeatable; default: "
        + ", ".join(DEFAULT_REQUIRED) + ")",
    )
    parser.add_argument("--out", required=True, help="packet output file")
    parser.add_argument(
        "--force", action="store_true", help="overwrite an existing --out file"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    try:
        args = _parser().parse_args(argv)
        return _build(args)
    except PacketError as error:
        _write_error(str(error))
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
