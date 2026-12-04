#!/usr/bin/env python3
"""Detect prohibited identifiers in commit and pull-request metadata (CP-09).

WHAT THIS IS
    A repository-owned prevention control for identifiers that must not become
    public. It scans the metadata that publication makes visible - every
    non-merge commit in a range (full message, including trailers, plus author
    and committer name/email) and optional pull-request metadata (title, body,
    head ref, author login).

WHY IT EXISTS
    TECH-03 reproduced that no repository-owned rule existed: publication-time
    checking was manual. CP-09 is a historical FAIL; this control is
    prospective and does not rescan or repair public history.

CONFIG, AND WHY IT LIVES OUTSIDE THE CHECKOUT
    The production config is a JSON file owned outside this repository:

        {"schema": "aegis.prohibited-identifiers/1",
         "entries": [{"id": "consumer-product",
                      "kind": "literal",
                      "values": ["..."]}]}

    Entry ids are the classes reported in output. Kinds are:
      literal          token-boundary match (emails, paths, account ids too)
      number           only beside #, PR, pull/, pull request, or a GitHub
                       /pull/N URL
      name             multi-token sequence
    Matching normalizes NFKC, removes invisible format characters and
    casefolds. A config inside the work tree is refused unless --self-test is
    given, so the production config cannot be committed by accident.

OUTPUT AND MASKING
    Findings name the class, field and item only. The matched value is NEVER
    printed to stdout or stderr. --explain prints local debugging context to
    stderr only; it is not for captured logs or published output. --json
    carries sorted fields and no values or timestamps.

EXIT CODES
    0  clean
    1  finding(s)
    2  usage, config, empty/equal/unresolvable range (fail closed)
    3  environment failure (git or read)

Run:
    python -P scripts/ci/check_prohibited_identifiers.py
        --repo . --range origin/main..HEAD --config <outside-checkout.json>

Self-test:
    python -P scripts/tests/test_check_prohibited_identifiers.py -v
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path

CONFIG_SCHEMA = "aegis.prohibited-identifiers/1"
KINDS = ("literal", "number", "name")

EXIT_OK = 0
EXIT_FINDINGS = 1
EXIT_USAGE = 2
EXIT_ENVIRONMENT = 3

GIT_LOG_FORMAT = "%H%x00%an%x00%ae%x00%cn%x00%ce%x00%B"
RECORD_CHUNKS = 6
# Environment variables that redirect git to another repository or work tree.
# A hook or wrapper can export them, so the checker clears them before every
# git call; -C and an explicit work-tree root must be the only redirection.
GIT_ENV_LEAKS = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR",
)
SHA_RE = re.compile(r"^[0-9a-f]{40,64}$")
CLASS_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
NUMBER_RE = re.compile(r"^[0-9]+$")
# GitHub's public number contexts. The prefix is matched immediately before
# the digits, so a bare number is not a match. A context token may abut the
# digits (PR99999, pull/99999, pull request99999) or be separated from them.
NUMBER_CONTEXT_RE = re.compile(
    r"(?:#|\bpr[\s:#-]*|\bpull/|"
    r"\bpull[\s-]+request[\s:#-]*|/pull/[\s:#-]*)\s*$"
)


class UsageError(Exception):
    """Bad invocation or config: exit 2, fail closed."""


class EnvironmentFailure(Exception):
    """Git or read failure: exit 3."""


@dataclass(frozen=True)
class Entry:
    class_id: str
    kind: str
    values: tuple[str, ...]
    normalized: tuple[str, ...]


@dataclass(frozen=True)
class Finding:
    class_id: str
    field: str
    item: str


@dataclass(frozen=True)
class Commit:
    sha: str
    author_name: str
    author_email: str
    committer_name: str
    committer_email: str
    message: str

    @property
    def short(self) -> str:
        return self.sha[:12]

    def fields(self) -> tuple[tuple[str, str], ...]:
        return (
            ("message", self.message),
            ("author_name", self.author_name),
            ("author_email", self.author_email),
            ("committer_name", self.committer_name),
            ("committer_email", self.committer_email),
        )


def normalize(text: str) -> str:
    """NFKC, invisible-format removal, casefold - one comparison form."""
    normalized = unicodedata.normalize("NFKC", text)
    visible = "".join(
        char for char in normalized
        if unicodedata.category(char) != "Cf"
    )
    return visible.casefold()


def _configure_streams() -> None:
    """Deterministic UTF-8 output; --explain must not crash on a locale."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(
                encoding="utf-8", errors="backslashreplace", newline="\n"
            )
        except (AttributeError, OSError):
            pass


def _has_control(text: str) -> bool:
    return any(ord(char) < 32 or ord(char) == 127 for char in text)


def _load_config(path: Path) -> list[Entry]:
    # The config lives under an owner-controlled directory, whose path can
    # itself contain a personal name. Never echo it: report <config> instead.
    try:
        raw = path.read_bytes()
    except FileNotFoundError as exc:
        raise UsageError("config not found: <config>") from exc
    except IsADirectoryError as exc:
        raise UsageError("config path is a directory: <config>") from exc
    except OSError as exc:
        raise EnvironmentFailure(
            "cannot read config: " + (exc.strerror or "OS error")
        ) from exc

    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except UnicodeDecodeError as exc:
        raise UsageError("config is not valid UTF-8") from exc
    except json.JSONDecodeError as exc:
        raise UsageError(
            "config is not valid JSON (line " + str(exc.lineno) + ")"
        ) from exc

    if not isinstance(data, dict):
        raise UsageError("config must be a JSON object")
    if data.get("schema") != CONFIG_SCHEMA:
        raise UsageError("config schema must be " + CONFIG_SCHEMA)
    raw_entries = data.get("entries")
    if not isinstance(raw_entries, list) or not raw_entries:
        raise UsageError("config entries must be a non-empty list")

    entries: list[Entry] = []
    seen: set[str] = set()
    for index, item in enumerate(raw_entries, start=1):
        where = "config entry " + str(index)
        if not isinstance(item, dict):
            raise UsageError(where + " must be an object")
        class_id = item.get("id")
        kind = item.get("kind")
        values = item.get("values")
        if not isinstance(class_id, str) or not CLASS_ID_RE.fullmatch(class_id):
            raise UsageError(where + " id must match " + CLASS_ID_RE.pattern)
        if class_id in seen:
            raise UsageError("config has a duplicate id: " + class_id)
        seen.add(class_id)
        if kind not in KINDS:
            raise UsageError(where + " kind must be one of " + ", ".join(KINDS))
        if not isinstance(values, list) or not values:
            raise UsageError(where + " values must be a non-empty list")
        normalized: list[str] = []
        for value in values:
            if not isinstance(value, str) or not value.strip():
                raise UsageError(where + " values must be non-empty strings")
            if _has_control(value):
                raise UsageError(
                    where + " values must not contain control characters"
                )
            norm = normalize(value)
            if not norm:
                raise UsageError(where + " value is empty after normalization")
            if kind == "literal":
                # A configured path may end in its separator. Match the path
                # itself so ".../private/" still finds ".../private/file";
                # the word boundary then falls on the separator.
                trimmed = norm.rstrip("/\\")
                if trimmed:
                    norm = trimmed
            if kind == "number" and not NUMBER_RE.fullmatch(norm):
                raise UsageError(where + " number values must be decimal digits")
            if kind == "name" and len(norm.split()) < 2:
                raise UsageError(where + " name values must be multi-token")
            normalized.append(norm)
        entries.append(Entry(class_id, kind, tuple(values), tuple(normalized)))
    return entries


def _git_env() -> dict[str, str]:
    env = os.environ.copy()
    for key in GIT_ENV_LEAKS:
        env.pop(key, None)
    return env


def _git(repo: Path, arguments: list[str]) -> subprocess.CompletedProcess[bytes]:
    try:
        return subprocess.run(
            ["git", "-C", str(repo), *arguments],
            capture_output=True,
            env=_git_env(),
        )
    except FileNotFoundError as exc:
        raise EnvironmentFailure("git executable not found") from exc
    except OSError as exc:
        raise EnvironmentFailure(
            "git could not run: " + (exc.strerror or "OS error")
        ) from exc


def _resolve_repo(raw: str) -> Path:
    try:
        repo = Path(raw).expanduser().resolve()
    except OSError as exc:
        raise EnvironmentFailure("cannot resolve --repo") from exc
    if not repo.is_dir():
        raise EnvironmentFailure("--repo is not a directory")
    return repo


def _work_tree_root(repo: Path) -> Path:
    result = _git(repo, ["rev-parse", "--show-toplevel"])
    if result.returncode != 0:
        raise EnvironmentFailure("--repo is not a readable git work tree")
    # Remove the record terminator only. A path may legitimately begin or end
    # with a space, and .strip() would move the root out from under the config.
    text = result.stdout.decode("utf-8", "replace")
    text = text.removesuffix("\n").removesuffix("\r")
    if not text:
        raise EnvironmentFailure("git returned an empty work-tree root")
    try:
        return Path(os.path.realpath(text))
    except OSError:
        return Path(os.path.abspath(text))


def _is_within(path: Path, root: Path) -> bool:
    try:
        resolved = os.path.normcase(os.path.realpath(path))
        resolved_root = os.path.normcase(os.path.realpath(root))
    except OSError:
        resolved = os.path.normcase(os.path.abspath(path))
        resolved_root = os.path.normcase(os.path.abspath(root))
    try:
        # commonpath compares components; a sibling such as /repo-other does
        # not share /repo as a path component, so it is not contained.
        return os.path.commonpath((resolved, resolved_root)) == resolved_root
    except ValueError:
        return False


def _resolve_range(repo: Path, raw: str) -> str:
    spec = (raw or "").strip()
    if not spec:
        raise UsageError("--range is required and must be REV..REV")
    if any(char.isspace() for char in spec):
        raise UsageError("--range must not contain whitespace")
    if spec.startswith("-"):
        raise UsageError("--range must not start with '-'")
    parts = spec.split("..")
    if len(parts) != 2:
        raise UsageError("--range must be exactly REV..REV")
    left, right = parts
    if not left or not right:
        raise UsageError("--range must be exactly REV..REV")
    if left.startswith("-") or right.startswith("-"):
        raise UsageError("--range revisions must not start with '-'")
    if left == right:
        raise UsageError("empty range: REV..REV names the same revision")
    resolved: list[str] = []
    for revision in (left, right):
        result = _git(
            repo,
            [
                "rev-parse",
                "--verify",
                "--quiet",
                "--end-of-options",
                revision + "^{commit}",
            ],
        )
        if result.returncode != 0:
            raise UsageError("cannot resolve --range (fail closed)")
        sha = result.stdout.decode("ascii", "replace").strip()
        if not SHA_RE.fullmatch(sha):
            raise EnvironmentFailure("git returned an unexpected revision")
        resolved.append(sha)
    if resolved[0] == resolved[1]:
        raise UsageError("empty range: REV..REV resolves to the same commit")
    return left + ".." + right


def _load_commits(repo: Path, rev_range: str) -> list[Commit]:
    # Force UTF-8 output: i18n.logOutputEncoding is repository configuration
    # and a non-UTF-8 value would otherwise hide a variant behind mojibake.
    result = _git(
        repo,
        [
            "-c", "i18n.logOutputEncoding=UTF-8",
            "log", "--encoding=UTF-8", "--no-merges", "-z",
            "--format=" + GIT_LOG_FORMAT, rev_range,
        ],
    )
    if result.returncode != 0:
        raise EnvironmentFailure(
            "git log failed (exit " + str(result.returncode) + ")"
        )
    chunks = result.stdout.split(b"\x00")
    if chunks and chunks[-1] == b"":
        chunks.pop()
    if not chunks:
        raise UsageError(
            "range contains no non-merge commits; refusing to pass a check "
            "that examined nothing"
        )
    if len(chunks) % RECORD_CHUNKS != 0:
        raise EnvironmentFailure("unexpected git log record shape")
    commits: list[Commit] = []
    for offset in range(0, len(chunks), RECORD_CHUNKS):
        group = chunks[offset:offset + RECORD_CHUNKS]
        sha = group[0].decode("ascii", "replace").strip()
        if not SHA_RE.fullmatch(sha):
            raise EnvironmentFailure("git log returned an unexpected commit id")
        commits.append(
            Commit(
                sha=sha,
                author_name=group[1].decode("utf-8", "replace"),
                author_email=group[2].decode("utf-8", "replace"),
                committer_name=group[3].decode("utf-8", "replace"),
                committer_email=group[4].decode("utf-8", "replace"),
                message=group[5].decode("utf-8", "replace"),
            )
        )
    return commits


def _first_string(mapping: dict, keys: tuple[str, ...]) -> str | None:
    for key in keys:
        value = mapping.get(key)
        if isinstance(value, str) and value.strip():
            return value
    return None


def _load_pr_fields(raw: str) -> tuple[tuple[str, str], ...]:
    if raw == "-":
        try:
            data = sys.stdin.buffer.read()
        except OSError as exc:
            raise EnvironmentFailure(
                "cannot read PR metadata from stdin: "
                + (exc.strerror or "OS error")
            ) from exc
    else:
        try:
            data = Path(raw).expanduser().read_bytes()
        except FileNotFoundError as exc:
            raise UsageError("PR metadata file not found") from exc
        except IsADirectoryError as exc:
            raise UsageError("PR metadata path is a directory") from exc
        except OSError as exc:
            raise EnvironmentFailure(
                "cannot read PR metadata: " + (exc.strerror or "OS error")
            ) from exc

    try:
        payload = json.loads(data.decode("utf-8-sig"))
    except UnicodeDecodeError as exc:
        raise UsageError("PR metadata is not valid UTF-8") from exc
    except json.JSONDecodeError as exc:
        raise UsageError(
            "PR metadata is not valid JSON (line " + str(exc.lineno) + ")"
        ) from exc
    if not isinstance(payload, dict):
        raise UsageError("PR metadata must be a JSON object")

    fields: list[tuple[str, str]] = []

    def add(name: str, value: object) -> None:
        if isinstance(value, str) and value.strip():
            fields.append((name, value))

    add("title", payload.get("title"))
    add("body", payload.get("body"))
    add("head_ref", _first_string(
        payload, ("head_ref", "headRefName", "headRef")))
    author = payload.get("author")
    if isinstance(author, dict):
        author = author.get("login")
    if not (isinstance(author, str) and author.strip()):
        author = payload.get("author_login", payload.get("authorLogin"))
    add("author", author)
    if not fields:
        raise UsageError(
            "PR metadata has none of title, body, head_ref/headRefName, author"
        )
    return tuple(fields)


def _first_match(entry: Entry, norm_text: str) -> tuple[str, int, int] | None:
    """The original matched value and normalized span, or None."""
    for original, value in zip(entry.values, entry.normalized):
        if entry.kind == "name":
            tokens = value.split()
            pattern = (
                r"(?<!\w)" + r"\s+".join(re.escape(t) for t in tokens) + r"(?!\w)"
            )
        elif entry.kind == "number":
            # The context token may abut the digits (PR99999), so the digit
            # run has no leading word boundary; NUMBER_CONTEXT_RE still has
            # to match the prefix for the finding to count.
            pattern = re.escape(value) + r"(?!\w)"
        else:
            pattern = r"(?<!\w)" + re.escape(value) + r"(?!\w)"
        for match in re.finditer(pattern, norm_text):
            if entry.kind != "number":
                return original, match.start(), match.end()
            prefix = norm_text[max(0, match.start() - 64):match.start()]
            if NUMBER_CONTEXT_RE.search(prefix):
                return original, match.start(), match.end()
    return None


def _scan(
    entries: list[Entry],
    commits: list[Commit],
    pr_fields: tuple[tuple[str, str], ...],
) -> tuple[
    list[Finding],
    int,
    dict[tuple[str, str, str], tuple[str, int, int, str]],
]:
    findings: dict[tuple[str, str, str], Finding] = {}
    explain: dict[tuple[str, str, str], tuple[str, int, int, str]] = {}
    fields_scanned = 0

    def scan_field(field: str, value: str, item: str) -> None:
        nonlocal fields_scanned
        fields_scanned += 1
        norm_text = normalize(value)
        for entry in entries:
            match = _first_match(entry, norm_text)
            if match is None:
                continue
            key = (entry.class_id, field, item)
            findings.setdefault(key, Finding(entry.class_id, field, item))
            explain.setdefault(key, (match[0], match[1], match[2], norm_text))

    for commit in commits:
        for field, value in commit.fields():
            scan_field(field, value, commit.short)
    for field, value in pr_fields:
        scan_field(field, value, "pr")

    ordered = [findings[key] for key in sorted(findings)]
    return ordered, fields_scanned, explain


def _emit(
    args: argparse.Namespace,
    entries: list[Entry],
    commits: list[Commit],
    fields_scanned: int,
    findings: list[Finding],
    explain: dict[tuple[str, str, str], tuple[str, int, int, str]],
) -> None:
    item_count = len({finding.item for finding in findings})

    if args.explain:
        for finding in findings:
            value, start, end, norm_text = explain[
                (finding.class_id, finding.field, finding.item)
            ]
            context = " ".join(
                norm_text[max(0, start - 48):min(len(norm_text), end + 48)].split()
            )
            print(
                "EXPLAIN class=" + finding.class_id
                + " field=" + finding.field
                + " item=" + finding.item
                + " match=" + repr(value)
                + " context=" + repr(context),
                file=sys.stderr,
            )

    if args.json:
        payload = {
            "classes": len(entries),
            "commits": len(commits),
            "fields": fields_scanned,
            "findings": [
                {
                    "class": finding.class_id,
                    "field": finding.field,
                    "item": finding.item,
                }
                for finding in findings
            ],
            "items": item_count,
            "status": "failed" if findings else "ok",
        }
        sys.stdout.write(
            json.dumps(payload, indent=2, sort_keys=True) + "\n"
        )
        return

    if findings:
        for finding in findings:
            print(
                "FAIL class=" + finding.class_id
                + " field=" + finding.field
                + " item=" + finding.item
            )
        print(
            "FAILED: " + str(len(findings)) + " finding(s) in "
            + str(item_count) + " item(s)"
        )
        return

    print(
        "prohibited-identifiers: OK commits=" + str(len(commits))
        + " fields=" + str(fields_scanned)
        + " classes=" + str(len(entries))
    )


def main(argv: list[str] | None = None) -> int:
    _configure_streams()
    parser = argparse.ArgumentParser(
        description=(
            "Scan commit and pull-request metadata for configured prohibited "
            "identifiers (CP-09)."
        )
    )
    parser.add_argument("--repo", default=".", help="repository path (default: cwd)")
    parser.add_argument(
        "--range", dest="rev_range", required=True,
        help="git range to scan, for example origin/main..HEAD",
    )
    parser.add_argument(
        "--config", required=True,
        help="owner-side config JSON outside the work tree",
    )
    parser.add_argument(
        "--pr-metadata", default=None,
        help="PR metadata JSON path, or '-' to read it from stdin",
    )
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument(
        "--explain", action="store_true",
        help="print local debugging context to stderr (may show the value)",
    )
    parser.add_argument(
        "--self-test", action="store_true",
        help="allow a config inside the work tree (synthetic self-test only)",
    )
    args = parser.parse_args(argv)

    try:
        repo = _resolve_repo(args.repo)
        work_tree = _work_tree_root(repo)
        config_path = Path(args.config).expanduser()
        if not args.self_test and _is_within(config_path, work_tree):
            raise UsageError(
                "config path is inside the work tree; keep the production "
                "config outside the checkout (--self-test is for the "
                "synthetic self-test only)"
            )
        entries = _load_config(config_path)
        rev_range = _resolve_range(repo, args.rev_range)
        pr_fields = (
            _load_pr_fields(args.pr_metadata)
            if args.pr_metadata is not None else ()
        )
        commits = _load_commits(repo, rev_range)
        findings, fields_scanned, explain = _scan(entries, commits, pr_fields)
        _emit(args, entries, commits, fields_scanned, findings, explain)
    except UsageError as exc:
        print("prohibited-identifiers: ERROR " + str(exc), file=sys.stderr)
        return EXIT_USAGE
    except EnvironmentFailure as exc:
        print(
            "prohibited-identifiers: ERROR environment: " + str(exc),
            file=sys.stderr,
        )
        return EXIT_ENVIRONMENT
    except Exception as exc:  # fail closed, never traceback metadata
        print(
            "prohibited-identifiers: ERROR environment: unexpected "
            + type(exc).__name__,
            file=sys.stderr,
        )
        return EXIT_ENVIRONMENT

    return EXIT_FINDINGS if findings else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
