"""Flag detached Row source records and unrecognisable sources in a PR body.

Narrow by design: this tool never applies a rule to the row= token. It answers two
questions only -- is every Row source record attached to a table, and does every
source= value contain a recognised, retrievable form. Coverage counting and ordinal
rules are deliberately absent; the repository checker owns those and its semantics
(row= names source rows) must not be reinterpreted here.

Recognised source forms:
  issuecomment-<digits>       must exist in --comments-file (JSON keyed by the numeric id)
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
import re
import subprocess
import sys
from pathlib import Path

AT_TOKEN = re.compile(r"\bat\s+([0-9a-fA-F]{7,40})\b")
ISSUE_COMMENT = re.compile(r"issuecomment-(\d+)")
STAGE_REF = re.compile(r"\bSD-[A-G]\b")
CAPTURE = re.compile(r"\bsha256:[0-9a-fA-F]{64}\s+locator\s+\S+")


def load_checker(repo: Path):
    path = repo / "scripts" / "ci" / "check_pr_body_skills.py"
    if not path.is_file():
        raise SystemExit("checker not found: " + str(path))
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("aegis_body_checker", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


def skills_field(checker, text: str):
    lines = checker._split_markdown_lines(text)
    lines = checker._strip_fenced_code(lines)
    lines = checker._strip_indented_code(lines)
    start = None
    for index, line in enumerate(lines):
        if line.strip() == checker.SKILLS_MARKER:
            start = index
            break
    if start is None:
        return [], None
    end = None
    for index in range(start + 1, len(lines)):
        if lines[index].strip() == checker.END_MARKER:
            end = index
            break
    if end is None:
        return [], None
    return checker._strip_field_comments(lines[start + 1:end]), start


def commit_exists(repo: Path, token: str) -> bool:
    result = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "--verify", token + "^{commit}"],
        capture_output=True,
        text=True,
    )
    return result.returncode == 0


def inspect(body: str, repo: Path, comments: dict) -> list:
    checker = load_checker(repo)
    field, start = skills_field(checker, body)
    findings = []

    def line_number(field_index: int) -> int:
        # field[i] is line start+1+i in the preprocessed body (0-based); +1 for 1-based.
        return (start + 2 + field_index) if start is not None else 0

    consumed = set()
    for _rows, _start, end in checker._tables(field):
        index = end
        while index < len(field):
            stripped = field[index].strip()
            if not stripped or checker.OWED_NOTE_RE.match(stripped):
                index += 1
                continue
            if checker.ROW_SOURCE_RE.match(stripped):
                consumed.add(index)
                index += 1
                continue
            break

    for index, line in enumerate(field):
        stripped = line.strip()
        if not checker.ROW_SOURCE_RE.match(stripped):
            continue
        number = line_number(index)
        if index not in consumed:
            findings.append("detached Row source record at body line " + str(number))
        fields, _row = checker._row_source_fields(line)
        source = (fields.get("source") or "").strip()
        if not source:
            findings.append("source= missing at body line " + str(number))
            continue
        resolved = False
        failure = ""
        comment = ISSUE_COMMENT.search(source)
        if comment:
            comment_id = comment.group(1)
            if comment_id in comments or ("issuecomment-" + comment_id) in comments:
                resolved = True
            else:
                failure = "issuecomment-" + comment_id + " is not supplied"
        for at in AT_TOKEN.finditer(source):
            if commit_exists(repo, at.group(1)):
                resolved = True
            elif not failure:
                failure = "at " + at.group(1) + " is not a commit"
        if STAGE_REF.search(source):
            resolved = True
        if CAPTURE.search(source):
            resolved = True
        if resolved:
            continue
        if failure:
            findings.append(failure + " at body line " + str(number))
        else:
            findings.append("no recognised source form at body line " + str(number) + ": " + source)
    return findings


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--body", required=True)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--comments-file", default="")
    args = parser.parse_args(argv)

    body = Path(args.body).read_text(encoding="utf-8")
    comments = {}
    if args.comments_file:
        comments = json.loads(Path(args.comments_file).read_text(encoding="utf-8"))
    findings = inspect(body, Path(args.repo).resolve(), comments)
    if findings:
        for finding in findings:
            print(finding)
        print("BODY READINESS: FAIL (" + str(len(findings)) + " finding(s))")
        return 1
    print("BODY READINESS: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
