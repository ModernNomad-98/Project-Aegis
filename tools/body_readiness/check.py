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
import secrets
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


class CheckError(Exception):
    """A controlled body-readiness failure: main() prints it and returns 2."""


class TrustBoundaryError(CheckError):
    """A path used by the trust boundary could not be resolved."""


MAX_AT_TOKENS = 8

GIT_ENV_OVERRIDES = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_INDEX_FILE",
    "GIT_CEILING_DIRECTORIES",
)
GIT_TIMEOUT_SECONDS = 10

REQUIRED_CHECKER_API = (
    "ROW_SOURCE_RE",
    "OWED_NOTE_RE",
    "SKILLS_MARKER",
    "END_MARKER",
    "SECURITY_MARKER",
    "WITNESS_MARKER",
    "_split_markdown_lines",
    "_strip_fenced_code",
    "_strip_indented_code",
    "_strip_html_comments",
    "_field_pairs_ok",
    "_strip_field_comments",
    "_tables",
    "_row_source_fields",
)


def _resolve_trust_path(path, label: str) -> Path:
    """Resolve a trust-boundary path. Any failure is a controlled refusal (fail
    closed), including Path.resolve()'s RuntimeError on symlink loops."""
    try:
        return Path(path).resolve(strict=False)
    except (OSError, RuntimeError):
        raise TrustBoundaryError(
            "cannot resolve " + label + " path: " + str(path)
        ) from None


def _stat_identity(path: Path):
    """(device, inode) for an existing path, None when it does not exist, and a
    controlled refusal for any other stat failure (permissions, I/O)."""
    try:
        result = os.stat(path)
    except FileNotFoundError:
        return None
    except OSError:
        raise TrustBoundaryError(
            "cannot inspect path: " + str(path)
        ) from None
    return (result.st_dev, result.st_ino)


def _same_path(left: Path, right: Path) -> bool:
    """Filesystem identity (device+inode), not string equality, with a lexical
    fallback only when a path does not exist yet. Case-varied paths to the same
    directory compare equal on a case-insensitive filesystem."""
    left_id = _stat_identity(left)
    right_id = _stat_identity(right)
    if left_id is not None and right_id is not None:
        return left_id == right_id
    return Path(left) == Path(right)


def _path_is_within(child: Path, parent: Path) -> bool:
    """True when child is parent or under it, by filesystem identity over every
    ancestor. Not a string-prefix test: a sibling prefix and a case-varied path
    to the same directory do not fool it."""
    child = _resolve_trust_path(child, "checker")
    parent = _resolve_trust_path(parent, "repository")
    current = child
    while True:
        if _same_path(current, parent):
            return True
        parent_dir = current.parent
        if parent_dir == current:
            return False
        current = parent_dir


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


def _comment_start_states(lines: list) -> list:
    """True for each line that starts inside an HTML comment (multiline state)."""
    states = []
    in_comment = False
    for line in lines:
        states.append(in_comment)
        index = 0
        while index < len(line):
            if not in_comment:
                start = line.find("<!--", index)
                if start == -1:
                    break
                in_comment = True
                index = start + 4
            else:
                end = line.find("-->", index)
                if end == -1:
                    break
                in_comment = False
                index = end + 3
    return states


def _checker_view(checker, lines: list) -> tuple:
    """One checker-visible view of the body with a raw-line mapping.

    A Row source record is protected with a per-line nonce only when its line
    STARTS outside another HTML comment. A record-looking line inside a larger
    comment is part of that comment: protecting it would remove the "-->" that
    closes the outer comment and change the checker's boundaries. Markers are
    not protected here; field bounds are read from the raw lines, as the
    checker reads them. Returns (visible_lines, raw_indices): raw_indices[i] is
    the index in lines for a protected record line, else None.
    """
    starts_inside = _comment_start_states(lines)
    nonce = "view" + secrets.token_hex(8)
    protected = {}
    prepared = []
    for index, line in enumerate(lines):
        stripped = line.strip()
        if not starts_inside[index] and checker.ROW_SOURCE_RE.match(stripped):
            token = "@@" + nonce + "@@" + str(index) + "@@"
            protected[token] = index
            prepared.append(token)
        else:
            prepared.append(line)
    cleaned = checker._strip_html_comments("\n".join(prepared)).split("\n")
    visible = []
    raw_indices = []
    for line in cleaned:
        token = line.strip()
        if token in protected:
            raw_index = protected[token]
            visible.append(lines[raw_index])
            raw_indices.append(raw_index)
        else:
            visible.append(line)
            raw_indices.append(None)
    return visible, raw_indices


def _field_bounds(checker, lines: list) -> tuple:
    """(valid, start, end) on the raw preprocessed lines, as the checker reads
    them.

    valid is checker._field_pairs_ok(lines)[SKILLS_MARKER]; start/end are the
    first whole-line skills marker and the matching end marker (no other field's
    start marker between them). If the checker says the pair is valid but it
    cannot be located, raise CheckError instead of reporting every record as
    outside.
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
    start = starts[0] if starts else None
    if not valid:
        return False, start, None
    if start is None:
        raise CheckError(
            "skills bound field is valid but its opening marker is missing"
        )
    other_starts = markers.get(checker.SECURITY_MARKER, []) + markers.get(
        checker.WITNESS_MARKER, []
    )
    for end in markers.get(checker.END_MARKER, []):
        if end <= start:
            continue
        if any(start < index < end for index in other_starts):
            continue
        return True, start, end
    raise CheckError(
        "skills bound field is valid but its end marker is missing"
    )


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


def _attached_visible_indices(checker, payload: list) -> set:
    """Visible indices of the records the checker's consecutive-run rule
    attaches. payload is already the checker-visible field slice, so HTML
    comments are stripped and only real records remain."""
    attached = set()
    for rows, _start, end in checker._tables(payload):
        if not rows:
            continue
        index = end
        while index < len(payload):
            stripped = payload[index].strip()
            if not stripped or checker.OWED_NOTE_RE.match(stripped):
                index += 1
                continue
            if checker.ROW_SOURCE_RE.match(stripped):
                attached.add(index)
                index += 1
                continue
            break
    return attached


def _attached_payload_indices(checker, payload: list) -> list:
    """Indices into the RAW payload of the records the checker attaches. Uses
    the same comment-stripped view as inspect(); a record-looking line inside a
    larger HTML comment is not a record and cannot attach."""
    visible, raw_indices = _checker_view(checker, payload)
    return [
        raw_indices[index]
        for index in sorted(_attached_visible_indices(checker, visible))
    ]


def _git_environment() -> dict:
    """The process environment minus git repository overrides, with terminal
    prompts disabled, so git -C <repo> resolves only against the candidate."""
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in GIT_ENV_OVERRIDES
    }
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def _run_git(args: list) -> subprocess.CompletedProcess:
    """Run one git command. This is the tool's only subprocess call and the
    test seam for it: args is the complete argv, including the -C <repo> pair,
    so a test can record every invocation and prove the candidate --repo, never
    the project checkout, supplies the object-resolution root."""
    return subprocess.run(
        args,
        capture_output=True,
        text=True,
        env=_git_environment(),
        timeout=GIT_TIMEOUT_SECONDS,
    )


def commit_exists(repo: Path, token: str) -> bool:
    try:
        result = _run_git(
            ["git", "-C", str(repo), "rev-parse", "--verify",
             token + "^{commit}"]
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return result.returncode == 0


def _enclosing_repo_root(repo: Path) -> Path:
    """The root of the repository git -C repo belongs to, or repo itself when
    git reports it is not a repository. Used only for the trust comparison, so
    --repo naming a subdirectory cannot hide a checker elsewhere in the same
    candidate repository."""
    try:
        result = _run_git(
            ["git", "-C", str(repo), "rev-parse", "--show-toplevel"]
        )
        if result.returncode == 0 and result.stdout.strip():
            return Path(result.stdout.strip()).resolve()
        result = _run_git(
            ["git", "-C", str(repo), "rev-parse", "--git-common-dir"]
        )
        if result.returncode == 0 and result.stdout.strip():
            common = Path(result.stdout.strip())
            if not common.is_absolute():
                common = (repo / common).resolve()
            if common.name == ".git":
                return common.parent
            return common
    except (OSError, subprocess.SubprocessError):
        raise TrustBoundaryError(
            "cannot determine the repository root for --repo: " + str(repo)
        ) from None
    return repo


def validate_checker(checker) -> None:
    """Refuse a checker module that does not expose the private API this tool
    reuses, with a controlled error instead of an AttributeError traceback."""
    missing = [name for name in REQUIRED_CHECKER_API if not hasattr(checker, name)]
    if missing:
        raise CheckError(
            "checker is missing required API: " + ", ".join(missing)
        )


def _comment_supplied(comments: dict, comment_id: str) -> bool:
    return comment_id in comments or ("issuecomment-" + comment_id) in comments


def _source_findings(
    source: str, repo: Path, comments: dict, line_number: int
) -> list:
    source = (source or "").strip()
    if not source:
        return ["source= missing at body line " + str(line_number)]
    failures = []
    # Cheapest forms first: no subprocess and no git dependency. Return on the
    # first form that resolves, so an at token is evaluated only when needed.
    comment_ids = [match.group(1) for match in ISSUE_COMMENT.finditer(source)]
    if comment_ids:
        if any(_comment_supplied(comments, comment_id) for comment_id in comment_ids):
            return []
        labels = ["issuecomment-" + comment_id for comment_id in comment_ids]
        verb = " is" if len(labels) == 1 else " are"
        failures.append(", ".join(labels) + verb + " not supplied")
    if STAGE_REF.search(source):
        return []
    if CAPTURE.search(source):
        return []
    at_tokens = list(
        dict.fromkeys(match.group(1) for match in AT_TOKEN.finditer(source))
    )
    if len(at_tokens) > MAX_AT_TOKENS:
        return [
            "too many distinct at tokens at body line "
            + str(line_number)
            + ": "
            + str(len(at_tokens))
            + " (maximum "
            + str(MAX_AT_TOKENS)
            + ")"
        ]
    for token in at_tokens:
        if commit_exists(repo, token):
            return []
        failures.append("at " + token + " is not a commit")
    if failures:
        return ["; ".join(failures) + " at body line " + str(line_number)]
    return [
        "no recognised source form at body line "
        + str(line_number)
        + ": "
        + repr(source)
    ]


def inspect(body: str, repo: Path, comments: dict, checker) -> list:
    """Return the findings for body. The checker owns field pairing on the raw
    lines; one comment-stripped view with a raw-line mapping supplies the real
    Row source records and their attachment."""
    lines = _preprocess(checker, body)
    valid, start, end = _field_bounds(checker, lines)
    findings = _field_findings(checker, valid, start)

    attached_body = set()
    if valid and start is not None and end is not None:
        payload = lines[start + 1:end]
        for payload_index in _attached_payload_indices(checker, payload):
            attached_body.add(start + 1 + payload_index)

    visible, raw_indices = _checker_view(checker, lines)
    for visible_index, line in enumerate(visible):
        stripped = line.strip()
        if not checker.ROW_SOURCE_RE.match(stripped):
            continue
        raw_index = raw_indices[visible_index]
        if raw_index is None:
            continue
        number = raw_index + 1
        inside = (
            valid
            and start is not None
            and end is not None
            and start < raw_index < end
        )
        if not inside:
            findings.append(
                "Row source record outside the skills bound field at body line "
                + str(number)
            )
        elif raw_index not in attached_body:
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
    except (OSError, ValueError, RecursionError) as exc:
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

    try:
        repo = _resolve_trust_path(args.repo, "--repo")
        checker_path = _resolve_trust_path(
            args.checker if args.checker else DEFAULT_CHECKER, "checker"
        )
        trust_repo = _enclosing_repo_root(repo)
        inside_repo = _path_is_within(checker_path, trust_repo)
        repo_is_tool_root = (
            _same_path(trust_repo, TOOL_ROOT) or _same_path(repo, TOOL_ROOT)
        )
    except TrustBoundaryError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if inside_repo and not repo_is_tool_root:
        print(
            "refusing to load checker code from --repo: "
            + str(checker_path)
            + "; pass --checker pointing at a trusted copy",
            file=sys.stderr,
        )
        return 2
    try:
        checker = load_checker(checker_path)
        validate_checker(checker)
    except SystemExit as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except CheckError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    try:
        findings = inspect(body, repo, comments, checker)
    except CheckError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except Exception as exc:
        print("body readiness error: " + str(exc), file=sys.stderr)
        return 2
    if findings:
        for finding in findings:
            print(finding)
        print("BODY READINESS: FAIL (" + str(len(findings)) + " finding(s))")
        return 1
    print("BODY READINESS: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
