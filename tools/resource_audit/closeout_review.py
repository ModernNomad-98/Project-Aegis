#!/usr/bin/env python3
"""R3 closeout checks for retained Docker resources.

Two recording rules are made explicit and testable here:

* A label-only exception (a correctly named resource that cannot carry the
  audit labels) is always UNKNOWN and retained. A missing or unparseable review
  date is not a detail to fill in later: the resource stays retained, and the
  review date must be supplied before anyone may even schedule the review that
  could change that status.
* The source-library evidence ledger lives outside the repository. The
  evidence custodian supplies exactly one pointer (an absolute location plus a
  SHA-256 digest) or records the ledger as unverified. An absent or malformed
  pointer never counts as evidence.

This module is read-only and dependency-free. It parses a small JSON excerpt of
the Local resources section and never reads or writes a Docker object, a
network record or a project-state file.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

UNKNOWN = "UNKNOWN"
RETAINED = "retained"
SUPPLIED = "supplied"
UNVERIFIED = "unverified"

REVIEW_DATE_FIELD = "review_date"
EXTERNAL_LEDGER_FIELD = "external_ledger_pointer"
CUSTODIAN_FIELD = "custodian"

_DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
# A UNC/network path and a Windows device path are absolute-looking aliases to
# another location (\\localhost\C$\... reaches the local C: drive). They are
# refused before any path comparison: realpath keeps the UNC form, so a string
# prefix check would otherwise report an inside-checkout file as supplied.
_UNC_RE = re.compile(r"^(?:\\\\|//)")
_WIN_DEVICE_RE = re.compile(r"^\\\\[?.]")
# An 8.3 short component (for example CLEANU~2) is a second name for the same
# path; refuse it rather than risk an unresolved alias.
_SHORT_NAME_RE = re.compile(r"(?:^|[\\/])[^\\/]*~[0-9]")
_PLACEHOLDER_RE = re.compile(
    r"[<>]|placeholder|changeme|change-me|todo|tbd|unverified|none",
    re.IGNORECASE,
)


def _is_placeholder(value: Any) -> bool:
    if value is None:
        return True
    text = str(value).strip()
    return not text or bool(_PLACEHOLDER_RE.search(text))


def parse_review_date(value: Any) -> date | None:
    """Parse a review date; None means missing or unusable, never 'today'."""

    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not isinstance(value, str) or _is_placeholder(value):
        return None
    text = value.strip()
    try:
        return date.fromisoformat(text)
    except ValueError:
        pass
    try:
        normalized = text[:-1] + "+00:00" if text.endswith("Z") else text
        return datetime.fromisoformat(normalized).date()
    except ValueError:
        return None


def label_exception_status(
    row: Mapping[str, Any], today: date | None = None
) -> dict[str, Any]:
    """Classify one label-only exception row.

    The status is always UNKNOWN and the object is always retained: a review
    date schedules a review, it never authorizes deletion. A missing review
    date adds an explicit retention reason and blocks the row from being
    treated as reviewed.
    """

    if not isinstance(row, Mapping):
        raise ValueError("a label-only exception row must be a JSON object")
    current = today or datetime.now(timezone.utc).date()
    reasons: list[str] = []
    item = str(row.get("item") or "").strip()
    exact_id = str(row.get("exact_id") or row.get("exact_container_id") or "").strip()
    owner = str(row.get("owner") or "").strip()
    why = str(
        row.get("why_labels_cannot_be_set") or row.get("why") or ""
    ).strip()
    if not item:
        reasons.append("the row does not name the item; it cannot be reviewed")
    if not exact_id:
        reasons.append("the row does not record the exact object ID; it is retained")
    if not owner:
        reasons.append("the row has no owner; it is retained")
    if not why:
        reasons.append("the row does not say why labels cannot be set; it is retained")

    review = parse_review_date(row.get(REVIEW_DATE_FIELD))
    if review is None:
        reasons.append(
            "the review date is missing or unparseable; the resource is "
            "UNKNOWN and retained until the date is recorded"
        )
    elif review <= current:
        reasons.append(
            f"the review date {review.isoformat()} is due; the resource stays "
            "retained until a review records a new disposition"
        )

    return {
        "item": item,
        "exact_id": exact_id,
        "status": UNKNOWN,
        "retained": True,
        "deletion_permitted": False,
        "review_date": review.isoformat() if review else None,
        "reviewed": review is not None,
        "review_due": bool(review is not None and review <= current),
        "reasons": reasons,
    }


def _path_alias_reason(location: str) -> str | None:
    """Return a refusal reason for a non-local or aliased path form."""

    text = location.strip()
    if _WIN_DEVICE_RE.match(text):
        return (
            "the external evidence ledger pointer is a Windows device path; "
            "it is unverified"
        )
    if _UNC_RE.match(text):
        return (
            "the external evidence ledger pointer is a UNC or network alias "
            "path; it is not a local external path, so the pointer is unverified"
        )
    if _SHORT_NAME_RE.search(text):
        return (
            "the external evidence ledger pointer contains an 8.3 short-name "
            "component; an unresolved path alias is unverified"
        )
    return None


def _repository_root_problem(repository_root: "str | Path | None") -> str | None:
    if repository_root is None:
        return "the repository root was not supplied"
    root = Path(repository_root).expanduser()
    if not root.is_absolute():
        return f"the repository root {str(root)!r} is not absolute"
    try:
        if not root.is_dir():
            return f"the repository root {str(root)!r} does not exist as a directory"
    except OSError as exc:
        return f"the repository root {str(root)!r} cannot be read: {exc}"
    return None


def _canonical_path(value: "str | Path") -> Path | None:
    try:
        return Path(os.path.realpath(os.path.abspath(os.path.expanduser(str(value)))))
    except (OSError, ValueError):
        return None


def _inside_repository(candidate: Path, repository_root: "str | Path") -> bool:
    root = _canonical_path(repository_root)
    if root is None:
        return True  # cannot prove containment: fail closed
    try:
        return os.path.normcase(str(candidate)).startswith(
            os.path.normcase(str(root)) + os.sep
        ) or os.path.normcase(str(candidate)) == os.path.normcase(str(root))
    except (OSError, ValueError):
        return True


def evidence_ledger_status(
    pointer: Any,
    custodian: Any = None,
    repository_root: "str | Path | None" = None,
) -> dict[str, Any]:
    """Return the external-ledger pointer state, defaulting to unverified.

    The pointer is either a string of the form '<absolute path or https URL>'
    plus a separate 'sha256:<64 hex>' digest, or an object with 'location' and
    'sha256' fields. The custodian must be named. Anything incomplete is
    recorded as unverified rather than silently accepted.

    R3 containment: the source-library evidence ledger must live outside the
    repository checkout. An absolute path inside the repository, or a relative
    path that resolves inside it, is unverified even when its digest looks
    valid, because a lane could write the evidence it is citing.
    """

    location = ""
    digest = ""
    if isinstance(pointer, Mapping):
        location = str(pointer.get("location") or "").strip()
        digest = str(pointer.get("sha256") or "").strip().lower()
    elif isinstance(pointer, str):
        text = pointer.strip()
        if "#" in text:
            location, digest = text.split("#", 1)
            location = location.strip()
            digest = digest.strip().lower()
        else:
            location = text
    custodian_name = str(custodian or "").strip()

    reasons: list[str] = []
    if not location or _is_placeholder(location):
        reasons.append(
            "the external evidence ledger pointer is missing; the ledger is unverified"
        )
    else:
        alias_reason = _path_alias_reason(location)
        if alias_reason:
            reasons.append(alias_reason)
        else:
            path = Path(location).expanduser()
            is_absolute_path = path.is_absolute()
            is_https = location.startswith("https://") and len(location) > len("https://")
            if not (is_absolute_path or is_https):
                reasons.append(
                    "the external evidence ledger pointer must be an absolute path "
                    "or an https URL; it is unverified"
                )
                if repository_root is not None:
                    relative_candidate = _canonical_path(Path(repository_root) / path)
                    if relative_candidate is not None and _inside_repository(
                        relative_candidate, repository_root
                    ):
                        reasons.append(
                            "the relative external evidence ledger pointer resolves "
                            "inside the repository checkout; it is unverified"
                        )
            elif is_absolute_path:
                root_problem = _repository_root_problem(repository_root)
                if root_problem:
                    reasons.append(
                        "the external evidence ledger pointer's containment cannot "
                        f"be proven ({root_problem}); it is unverified"
                    )
                else:
                    candidate = _canonical_path(path)
                    if candidate is None:
                        reasons.append(
                            "the external evidence ledger pointer cannot be resolved; "
                            "it is unverified"
                        )
                    elif _inside_repository(candidate, repository_root):
                        reasons.append(
                            "the external evidence ledger pointer resolves inside the "
                            "repository checkout; a lane-controlled evidence file is "
                            "not external evidence, so the pointer is unverified"
                        )
    if not digest:
        reasons.append(
            "the external evidence ledger digest is missing; the pointer is unverified"
        )
    elif not _DIGEST_RE.fullmatch(digest):
        reasons.append(
            "the external evidence ledger digest must be 'sha256:' followed by "
            "64 lower-case hex characters; the pointer is unverified"
        )
    if not custodian_name or _is_placeholder(custodian_name):
        reasons.append(
            "the evidence custodian is not named; the pointer is unverified"
        )

    if reasons:
        return {
            "state": UNVERIFIED,
            "supplied": False,
            "location": location or None,
            "sha256": digest or None,
            "custodian": custodian_name or None,
            "reasons": reasons,
            "verification": "form-only",
            "digest_form_checked": bool(digest and _DIGEST_RE.fullmatch(digest)),
            "content_verified": False,
        }
    return {
        "state": SUPPLIED,
        "supplied": True,
        "location": location,
        "sha256": digest,
        "custodian": custodian_name,
        "reasons": [],
        "verification": "form-only",
        "digest_form_checked": True,
        "content_verified": False,
    }


def review_state(
    payload: Mapping[str, Any],
    today: date | None = None,
    repository_root: "str | Path | None" = None,
) -> dict[str, Any]:
    """Review one Local-resources excerpt and report whether it is complete."""

    if not isinstance(payload, Mapping):
        raise ValueError("the closeout review payload must be a JSON object")
    rows = payload.get("label_only_exceptions", [])
    if not isinstance(rows, list):
        raise ValueError("label_only_exceptions must be a list")
    statuses = [label_exception_status(row, today) for row in rows]
    evidence = evidence_ledger_status(
        payload.get(EXTERNAL_LEDGER_FIELD, payload.get("evidence_ledger")),
        payload.get(CUSTODIAN_FIELD),
        repository_root,
    )
    missing_review = [
        status["item"] or f"row {index}"
        for index, status in enumerate(statuses, 1)
        if not status["reviewed"]
    ]
    due_review = [
        status["item"] or f"row {index}"
        for index, status in enumerate(statuses, 1)
        if status["review_due"]
    ]
    ok = not missing_review and not due_review and evidence["supplied"]
    return {
        "label_only_exceptions": statuses,
        "evidence_ledger": evidence,
        "missing_review_dates": missing_review,
        "due_review_dates": due_review,
        "ok": ok,
    }


def main(argv: "list[str] | None" = None) -> int:
    parser = argparse.ArgumentParser(
        prog="closeout_review.py",
        description=(
            "Read-only R3 check: label-only exceptions stay retained (a "
            "missing review date retains them), and the external evidence "
            "ledger pointer is supplied by the custodian or marked unverified."
        ),
    )
    parser.add_argument("--state", required=True, help="JSON excerpt of the Local resources section")
    parser.add_argument(
        "--repository-root",
        required=True,
        help="absolute repository checkout the external ledger must be outside",
    )
    parser.add_argument("--today", help="override today's date (YYYY-MM-DD) for a deterministic check")
    args = parser.parse_args(argv)
    today = None
    if args.today:
        try:
            today = date.fromisoformat(args.today)
        except ValueError:
            print(f"closeout_review: --today {args.today!r} is not YYYY-MM-DD", file=sys.stderr)
            return 1
    try:
        repository_root = Path(args.repository_root).expanduser()
        if not repository_root.is_absolute():
            print(
                "closeout_review: --repository-root must be an absolute path",
                file=sys.stderr,
            )
            return 1
        try:
            root_is_directory = repository_root.is_dir()
        except OSError:
            root_is_directory = False
        if not root_is_directory:
            print(
                "closeout_review: --repository-root must be an existing directory",
                file=sys.stderr,
            )
            return 1
        payload = json.loads(Path(args.state).read_text(encoding="utf-8"))
        result = review_state(payload, today, repository_root)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"closeout_review: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
