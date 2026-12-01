"""Flag detached Row source records and unrecognisable sources in a PR body.

Narrow by design: this tool never applies a rule to the row= token. It answers two
questions only -- is every Row source record attached to a real skills table, and does
every source= value contain a recognised, retrievable form. Coverage counting and
ordinal rules are deliberately absent; the repository checker owns those and its
semantics (row= names source rows) must not be reinterpreted here.

The skills bound field is a precondition. A record outside the field is reported, and a
missing or unterminated field is a finding; the tool does not duplicate the repository
checker's emptiness, coverage or table rules.

Recognised source forms:
  issuecomment-<digits>       must exist in --comments-file (JSON keyed by the numeric id
                              or by issuecomment-<digits>); ANY supplied id resolves
  at <7-40 hex>               resolved with: git rev-parse --verify <token>^{commit}
  SD-[A-G]                    a stage reference; named, not resolved
  sha256:<64 hex> locator ... a retained capture: digest and locator together

A source passes when any recognised form resolves. The tool prints findings and a
summary only; it never prints "verified": only the Stage F reviewer judges whether a
source supports the claim it is attached to.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

TOOL_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CHECKER = TOOL_ROOT / "scripts" / "ci" / "check_pr_body_skills.py"
CHECKER_MODULE_NAME = "aegis_body_checker"

AT_TOKEN = re.compile(r"\bat\s+([0-9a-fA-F]{7,40})\b")
ISSUE_COMMENT = re.compile(r"(?<![\w-])issuecomment-(\d+)(?![\w-])")
STAGE_REF = re.compile(r"\bSD-[A-G]\b")
CAPTURE = re.compile(r"\bsha256:[0-9a-fA-F]{64}\s+locator\s+\S+")

_MISSING = object()


def _path_is_within(child: Path, parent: Path) -> bool:
    """True when child resolves inside parent. Case-normalized on Windows and
    not a string-prefix test, so a sibling such as 'repo-other' does not match."""
    try:
        child_norm = Path(os.path.normcase(str(Path(child).resolve())))
        parent_norm = Path(os.path.normcase(str(Path(parent).resolve())))
    except OSError:
        return False
    return child_norm == parent_norm or child_norm.is_relative_to(parent_norm)


def load_checker(path: Path):
    """Load executable checker code from a trusted path.

    The caller decides the path; this function never consults --repo. The module
    is registered under a stable name in sys.modules before exec_module (so
    @dataclass and other module-lookup-dependent code works) and the previous
    entry is restored in a finally block, including when exec_module raises.
    Bytecode writing is suppressed around exec_module so the trusted checkout
    stays clean, and the flag is restored afterwards.
    """
    path = Path(path).resolve()
    if not path.is_file():
        raise SystemExit("checker not found: " + str(path))
    spec = importlib.util.spec_from_file_location(CHECKER_MODULE_NAME, path)
    if spec is None or spec.loader is None:
        raise SystemExit("checker is not importable: " + str(path))
    module = importlib.util.module_from_spec(spec)
    previous_module = sys.modules.get(CHECKER_MODULE_NAME, _MISSING)
    previous_bytecode = sys.dont_write_bytecode
    sys.modules[CHECKER_MODULE_NAME] = module
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    except SystemExit:
        raise
    except Exception as exc:
        raise SystemExit(
            "checker could not be loaded: " + str(path) + ": " + str(exc)
        ) from None
    finally:
        sys.dont_write_bytecode = previous_bytecode
        if previous_module is _MISSING:
            sys.modules.pop(CHECKER_MODULE_NAME, None)
        else:
            sys.modules[CHECKER_MODULE_NAME] = previous_module
    return module


def _preprocess(checker, body: str) -> list:
    """The checker's own line pipeline. Fenced and indented code become blank
    lines, so a 0-based index here maps to a 1-based body line index + 1."""
    lines = checker._split_markdown_lines(body)
    lines = checker._strip_fenced_code(lines)
    lines = checker._strip_indented_code(lines)
    return lines


def _field_bounds(checker, lines: list) -> tuple:
    """(valid, start, end) using the checker's first-valid-pair rule.

    valid mirrors checker._field_pairs_ok(lines)[SKILLS_MARKER]; start and end
    are the first whole-line skills marker and the matching whole-line end
    marker (no other field's start marker between them).
    """
    pairs = checker._field_pairs_ok(lines)
    valid = bool(pairs.get(checker.SKILLS_MARKER))
    markers = {}
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped in (
            checker.SKILLS_MARKER,
            checker.SECURITY_MARKER,
            checker.WITNESS_MARKER,
            checker.END_MARKER,
        ):
            markers.setdefault(stripped, []).append(index)
    starts = markers.get(checker.SKILLS_MARKER, [])
    if not starts:
        return False, None, None
    start = starts[0]
    if not valid:
        return False, start, None
    other_starts = markers.get(checker.SECURITY_MARKER, []) + markers.get(
        checker.WITNESS_MARKER, []
    )
    for end in markers.get(checker.END_MARKER, []):
        if end <= start:
            continue
        if any(start < index < end for index in other_starts):
            continue
        return True, start, end
    return False, start, None


def _field_findings(checker, valid: bool, start) -> list:
    if valid:
        return []
    if start is None:
        return [
            "skills bound field not found: no whole-line "
            + checker.SKILLS_MARKER
            + " marker"
        ]
    return [
        "skills bound field not terminated: no "
        + checker.END_MARKER
        + " after the marker at body line "
        + str(start + 1)
    ]


def _attached_payload_indices(checker, payload: list) -> list:
    """Indices into the RAW payload of the records the checker attaches.

    Attachment is computed with the checker's own _strip_field_comments, _tables
    and consecutive-run rule (blank lines and OWED_NOTE_RE tolerated; any other
    non-record stops the run). A table with no data rows attaches nothing. The
    attached records are matched back to the raw payload in order; if the two
    record counts disagree the tool stops rather than report a wrong line.
    """
    cleaned = checker._strip_field_comments(list(payload))
    cleaned_records = [
        index
        for index, line in enumerate(cleaned)
        if checker.ROW_SOURCE_RE.match(line.strip())
    ]
    raw_records = [
        index
        for index, line in enumerate(payload)
        if checker.ROW_SOURCE_RE.match(line.strip())
    ]
    if len(cleaned_records) != len(raw_records):
        raise SystemExit(
            "cannot map Row source records back to body lines: "
            + str(len(cleaned_records))
            + " record(s) after comment stripping for "
            + str(len(raw_records))
            + " body record(s)"
        )
    for cleaned_index, raw_index in zip(cleaned_records, raw_records):
        if cleaned[cleaned_index] != payload[raw_index]:
            raise SystemExit(
                "cannot map Row source records back to body lines"
            )
    attached_cleaned = set()
    for rows, _start, end in checker._tables(cleaned):
        if not rows:
            continue
        index = end
        while index < len(cleaned):
            stripped = cleaned[index].strip()
            if not stripped or checker.OWED_NOTE_RE.match(stripped):
                index += 1
                continue
            if checker.ROW_SOURCE_RE.match(stripped):
                attached_cleaned.add(index)
                index += 1
                continue
            break
    mapping = dict(zip(cleaned_records, raw_records))
    return [mapping[index] for index in sorted(attached_cleaned)]


def _run_git(args: list) -> subprocess.CompletedProcess:
    """Run one git command. This is the tool's only subprocess call and the
    test seam for it: args is the complete argv, including the -C <repo> pair,
    so a test can record every invocation and prove the candidate --repo, never
    the project checkout, supplies the object-resolution root."""
    return subprocess.run(args, capture_output=True, text=True)


def commit_exists(repo: Path, token: str) -> bool:
    result = _run_git(
        ["git", "-C", str(repo), "rev-parse", "--verify", token + "^{commit}"]
    )
    return result.returncode == 0


def _comment_supplied(comments: dict, comment_id: str) -> bool:
    return comment_id in comments or ("issuecomment-" + comment_id) in comments


def _source_findings(
    source: str, repo: Path, comments: dict, line_number: int
) -> list:
    source = (source or "").strip()
    if not source:
        return ["source= missing at body line " + str(line_number)]
    resolved = False
    failures = []
    comment_ids = [match.group(1) for match in ISSUE_COMMENT.finditer(source)]
    if comment_ids:
        if any(_comment_supplied(comments, comment_id) for comment_id in comment_ids):
            resolved = True
        else:
            labels = ["issuecomment-" + comment_id for comment_id in comment_ids]
            verb = " is" if len(labels) == 1 else " are"
            failures.append(", ".join(labels) + verb + " not supplied")
    for match in AT_TOKEN.finditer(source):
        token = match.group(1)
        if commit_exists(repo, token):
            resolved = True
        else:
            failures.append("at " + token + " is not a commit")
    if STAGE_REF.search(source):
        resolved = True
    if CAPTURE.search(source):
        resolved = True
    if resolved:
        return []
    if failures:
        return [
            "; ".join(failures) + " at body line " + str(line_number)
        ]
    return [
        "no recognised source form at body line "
        + str(line_number)
        + ": "
        + source
    ]


def inspect(body: str, repo: Path, comments: dict, checker) -> list:
    """Return the findings for body. The already-loaded checker decides the line
    pipeline, field validity, table shape, record parser and attachment run."""
    lines = _preprocess(checker, body)
    valid, start, end = _field_bounds(checker, lines)
    findings = _field_findings(checker, valid, start)

    attached_body = set()
    if valid and start is not None and end is not None:
        payload = lines[start + 1:end]
        for payload_index in _attached_payload_indices(checker, payload):
            attached_body.add(start + 1 + payload_index)

    for index, line in enumerate(lines):
        stripped = line.strip()
        if not checker.ROW_SOURCE_RE.match(stripped):
            continue
        number = index + 1
        inside = (
            valid
            and start is not None
            and end is not None
            and start < index < end
        )
        if not inside:
            findings.append(
                "Row source record outside the skills bound field at body line "
                + str(number)
            )
        elif index not in attached_body:
            findings.append(
                "detached Row source record at body line " + str(number)
            )
        fields, _row = checker._row_source_fields(stripped)
        findings.extend(
            _source_findings(
                fields.get("source") or "", repo, comments, number
            )
        )
    return findings


def _read_body(path: str) -> str:
    try:
        return Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise SystemExit("cannot read body: " + str(path) + ": " + str(exc)) from None


def _read_comments(path: str) -> dict:
    try:
        comments = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SystemExit(
            "cannot read comments file: " + str(path) + ": " + str(exc)
        ) from None
    if not isinstance(comments, dict):
        raise SystemExit(
            "comments file must contain a JSON object: " + str(path)
        )
    return comments


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--body", required=True, help="markdown body file to inspect")
    parser.add_argument(
        "--repo",
        default=".",
        help="candidate repository used ONLY for git object resolution "
        "(default: .); no code is ever loaded from it",
    )
    parser.add_argument(
        "--comments-file",
        default="",
        help="JSON object of supplied issue comment ids",
    )
    parser.add_argument(
        "--checker",
        default="",
        help="trusted checker module (default: this checkout's "
        "scripts/ci/check_pr_body_skills.py); the checkout must be a "
        "trusted revision",
    )
    args = parser.parse_args(argv)

    try:
        body = _read_body(args.body)
        comments = _read_comments(args.comments_file) if args.comments_file else {}
    except SystemExit as exc:
        print(str(exc), file=sys.stderr)
        return 2

    repo = Path(args.repo).resolve()
    checker_path = (
        Path(args.checker).resolve() if args.checker else DEFAULT_CHECKER.resolve()
    )
    if _path_is_within(checker_path, repo) and repo != TOOL_ROOT:
        print(
            "refusing to load checker code from --repo: "
            + str(checker_path)
            + "; pass --checker pointing at a trusted copy",
            file=sys.stderr,
        )
        return 2
    try:
        checker = load_checker(checker_path)
    except SystemExit as exc:
        print(str(exc), file=sys.stderr)
        return 2

    findings = inspect(body, repo, comments, checker)
    if findings:
        for finding in findings:
            print(finding)
        print("BODY READINESS: FAIL (" + str(len(findings)) + " finding(s))")
        return 1
    print("BODY READINESS: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
