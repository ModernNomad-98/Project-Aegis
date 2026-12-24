#!/usr/bin/env python3
"""Read-only text-conformance check for the consumer presentation obligations.

WHY THIS EXISTS
    Five tracked documents make specific presentation claims: eight CS display
    obligations (CS-0..CS-7), six consumer states, twelve bounded support claims
    plus two meta rows, six honesty rules, and a starter section with seven
    readiness rows, seven verification rows (five `P8:` + two `P9:` lines),
    six P8 checks and fourteen exit codes. No check verified their presence,
    order, cardinality or internal consistency, so an edit could drop a row, a
    claim, a rule or a code while the prose still read as authoritative.

WHAT IT DOES, AND WHAT IT DOES NOT
    It reads the five documents under --root and parses only the anchored
    tables, lists and paragraphs. It is read-only: it edits nothing, renders
    nothing, executes no code fence and no installer, and makes no readiness,
    UI, delivery or conformance claim. It does not prove the claims are true,
    that the installer works, that the aggregate is reproducible or that links
    resolve.

    Exit 0 CONFORMANT, exit 1 NON-CONFORMANT (findings name document, line and
    rule), exit 2 ERROR (a required file is missing or unreadable).

    python -P scripts/ci/check_consumer_text_conformance.py --root .
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

STARTER = "docs/consumer-starter-package.md"
MATRIX = "docs/consumer-readiness/compatibility-matrix-v1.md"
PRESENTATION = "docs/consumer-status-presentation-v1.md"
CLAIMS = "docs/consumer-readiness/support-claims-v1.md"
GUIDE = "docs/consumer-readiness/consumer-guide-v1.md"
DOCUMENTS = (STARTER, MATRIX, PRESENTATION, CLAIMS, GUIDE)

CS_IDS = [f"CS-{n}" for n in range(8)]
STATES = ["frozen", "awaiting review", "budget exhausted", "blocked",
          "residual accepted", "evidence reused"]
STATE_NAMES = {"frozen", "awaiting review", "budget exhausted", "blocked",
               "residual accepted", "evidence reused"}
# E2/E4 C3/C4 accepted the presentation page as docs-only; PROPOSED remains
# valid for a page that has not been accepted.
PRESENTATION_STATUSES = ("PROPOSED", "accepted docs-only")
# E2/E4 C2 replaced the old four-state list with this canonical five-state order.
PREREQUISITE_STATES = ["MET", "UNMET", "UNKNOWN", "NOT APPLICABLE", "UNRUN"]
CLAIM_IDS = [f"CL-{n:02d}" for n in range(1, 15)]
EXIT_CODES = {1, 20, 21, 22, 23, 24, 25, 30, 31, 32, 40, 41, 42, 43}
CONFORMANT_LINE = ("CONFORMANT: 8 CS, 6 states, 12 bounded claims + 2 meta, "
                   "6 rules; starter 7/7 rows, 5 P8 + 2 P9, 6 P8 checks, "
                   "14 exit codes")


class Findings:
    def __init__(self) -> None:
        self.items: list[tuple[str, int, str]] = []

    def add(self, document: str, line: int, rule: str) -> None:
        self.items.append((document, line, rule))

    def fail(self, document: str, rule: str) -> None:
        self.add(document, 0, rule)


def _lines(text: str) -> list[str]:
    return text.splitlines()


def _section(lines: list[str], heading_prefix: str) -> list[int]:
    """Line indexes from a heading that starts with the prefix to the next heading."""
    for start, line in enumerate(lines):
        if line.startswith(heading_prefix):
            end = start + 1
            while end < len(lines):
                candidate = lines[end]
                if candidate.startswith("## ") or candidate.startswith("### "):
                    if not candidate.startswith(heading_prefix):
                        break
                end += 1
            return list(range(start, end))
    return []


def _cells(line: str) -> list[str]:
    stripped = line.strip()
    if not stripped.startswith("|"):
        return []
    return [cell.strip() for cell in stripped.strip("|").split("|")]


def _strip_markup(text: str) -> str:
    return text.replace("*", "").replace("`", "").strip()


def check_matrix(lines: list[str], findings: Findings) -> int:
    indexes = _section(lines, "## 5. Status-vocabulary compatibility")
    if not indexes:
        findings.fail(MATRIX, "the status-vocabulary section (## 5.) is missing")
        return 0
    rows = []
    for index in indexes:
        match = re.match(r"^\|\s*(CS-(\d))\s*\(", lines[index])
        if match:
            cells = _cells(lines[index])
            rows.append((match.group(1), index + 1, cells))
    seen = [row[0] for row in rows]
    if seen != CS_IDS:
        findings.add(MATRIX, rows[0][1] if rows else 0,
                     f"CS rows are {seen}, expected CS-0..CS-7 in order")
    for identifier, number, cells in rows:
        if len(cells) != 4:
            findings.add(MATRIX, number,
                         f"{identifier} has {len(cells)} cells, expected 4")
            continue
        if not _strip_markup(cells[1]):
            findings.add(MATRIX, number, f"{identifier} has an empty display obligation")
        status = _strip_markup(cells[3])
        if not status.lower().startswith("proposed"):
            findings.add(MATRIX, number,
                         f"{identifier} current status does not begin with Proposed")
        positive = re.sub(r"not delivered", "", status.lower())
        if re.search(r"\b(met|pass|supported|delivered)\b", positive):
            findings.add(MATRIX, number,
                         f"{identifier} asserts a positive supported/delivered state")
    result_line = 0
    result_text = ""
    for index, line in enumerate(lines):
        if "Matrix result:" in line:
            result_line = index + 1
            result_text = line
            break
    match = re.search(r"Matrix result:\s*\**\s*(\d+)\s+qualified cells",
                      result_text)
    if match is None:
        findings.add(MATRIX, result_line,
                     "the anchored 'Matrix result: N qualified cells' statement is missing")
    elif int(match.group(1)) != 0:
        findings.add(MATRIX, result_line,
                     f"the matrix result states {match.group(1)} qualified cell(s), "
                     "expected exactly 0")
    return len(rows)


def check_presentation(lines: list[str], findings: Findings) -> tuple[int, int]:
    indexes = _section(lines, "## 4. The six consumer states")
    if not indexes:
        findings.fail(PRESENTATION, "the six states section (## 4.) is missing")
        state_count = 0
    else:
        rows = []
        for index in indexes:
            cells = _cells(lines[index])
            if len(cells) != 5:
                continue
            label = _strip_markup(cells[0]).strip().lower()
            if not label or label == "state":
                continue
            if all(set(char) <= {"-", ":", " "} for char in label):
                continue
            rows.append((label, index + 1, cells))
        names = [row[0] for row in rows]
        if names != STATES:
            findings.add(PRESENTATION, rows[0][1] if rows else 0,
                         f"state rows are {names}, expected the six named states in order")
        for name, number, cells in rows:
            if len(cells) != 5:
                findings.add(PRESENTATION, number,
                             f"state {name} has {len(cells)} cells, expected 5")
                continue
            for column in (2, 3, 4):
                if not _strip_markup(cells[column]):
                    findings.add(PRESENTATION, number,
                                 f"state {name} has an empty obligation cell")
            if name not in STATE_NAMES:
                findings.add(PRESENTATION, number, f"unexpected state row {name}")
        state_count = len(rows)
        section_text = "\n".join(lines[indexes[0]:indexes[-1] + 1])
        if "Permitted next action contract (not a seventh state)" not in section_text:
            findings.fail(PRESENTATION,
                          "the 'not a seventh state' contract paragraph is missing")
    rule_indexes = _section(lines, "## 7. Rules that keep the display honest")
    rules = []
    if not rule_indexes:
        findings.fail(PRESENTATION, "the honesty-rules section (## 7.) is missing")
    else:
        for index in rule_indexes:
            match = re.match(r"^(\d+)\.\s+(.+)$", lines[index])
            if match:
                rules.append((int(match.group(1)), index + 1, match.group(2)))
        numbers = [number for number, _, _ in rules]
        if numbers != [1, 2, 3, 4, 5, 6]:
            findings.add(PRESENTATION, rules[0][1] if rules else 0,
                         f"honesty rules are numbered {numbers}, expected 1..6 in order")
        for number, line_number, text in rules:
            if not text.strip():
                findings.add(PRESENTATION, line_number, f"rule {number} is empty")
            if number == 3 and "The UI cannot grant authority" not in text:
                findings.add(PRESENTATION, line_number,
                             "rule 3 does not contain 'The UI cannot grant authority'")
            if number == 5 and "No delivery or conformance claim" not in text:
                findings.add(PRESENTATION, line_number,
                             "rule 5 does not contain 'No delivery or conformance claim'")
    first = "\n".join(lines[:4])
    if not any(status in first for status in PRESENTATION_STATUSES):
        findings.fail(PRESENTATION,
                      "the document status is neither PROPOSED nor accepted docs-only")
    if "no renderer" not in first:
        findings.fail(PRESENTATION, "the status does not state that no renderer exists")
    return state_count, len(rules)


def check_claims(lines: list[str], findings: Findings) -> tuple[int, int]:
    rows = []
    for index, line in enumerate(lines):
        match = re.match(r"^\|\s*(CL-(\d{2}))\s*\|", line)
        if match:
            rows.append((match.group(1), index + 1, _cells(line)))
    ids = [row[0] for row in rows]
    if ids != CLAIM_IDS:
        findings.add(CLAIMS, rows[0][1] if rows else 0,
                     f"claim rows are {ids}, expected CL-01..CL-14 in order")
    bounded = meta = 0
    for identifier, number, cells in rows:
        if len(cells) != 7:
            findings.add(CLAIMS, number, f"{identifier} has {len(cells)} cells, expected 7")
            continue
        if identifier <= "CL-12":
            bounded += 1
        else:
            meta += 1
        for column in range(1, 7):
            if not _strip_markup(cells[column]):
                findings.add(CLAIMS, number,
                             f"{identifier} has an empty required cell")
        state = _strip_markup(cells[6])
        expected = {"CL-12": "WITHHELD", "CL-13": "WITHHELD",
                    "CL-14": "PROPOSED"}.get(identifier)
        if expected and state != expected:
            findings.add(CLAIMS, number,
                         f"{identifier} state is {state!r}, expected {expected}")
    if (bounded, meta) != (12, 2):
        findings.fail(CLAIMS, f"claims split is {bounded} bounded + {meta} meta, expected 12 + 2")
    return bounded, meta


def check_starter(lines: list[str], findings: Findings) -> dict[str, int]:
    stats = {"readiness": 0, "p8_lines": 0, "p9_lines": 0, "p8_checks": 0,
             "exit_codes": 0}
    indexes = _section(lines, "## Setup readiness and verification")
    if not indexes:
        findings.fail(STARTER, "the 'Setup readiness and verification' section is missing")
        return stats
    text = "\n".join(lines[index] for index in indexes)
    state_order = []
    for index in indexes:
        match = re.match(r"^- \*\*(.+?)\*\*", lines[index])
        if match:
            state_order.append(match.group(1))
    if state_order != PREREQUISITE_STATES:
        findings.add(STARTER, indexes[0] + 1,
                     f"the prerequisite states are {state_order}, expected "
                     + ", ".join(PREREQUISITE_STATES))
    readiness = []
    for index in indexes:
        match = re.match(r"^\|\s*(\d)\s*\|", lines[index])
        if match:
            cells = _cells(lines[index])
            if len(cells) == 5:
                readiness.append((int(match.group(1)), index + 1, cells))
    stats["readiness"] = len(readiness)
    if [item[0] for item in readiness] != [1, 2, 3, 4, 5, 6, 7]:
        findings.add(STARTER, readiness[0][1] if readiness else 0,
                     f"readiness rows are {[item[0] for item in readiness]}, expected 1..7")
    for number, line_number, cells in readiness:
        if _strip_markup(cells[2]).upper() != "UNRUN":
            findings.add(STARTER, line_number,
                         f"readiness row {number} state is {cells[2]!r}, expected UNRUN")
    if "no row is MET for your host" not in text:
        findings.fail(STARTER, "the 'no row is MET for your host' limitation is missing")
    if "Installation success vs full-route completion" not in text:
        findings.fail(STARTER, "the installation-success-vs-readiness paragraph is missing")
    verification = _section(lines, "**The verification rows.**")
    if not verification:
        findings.fail(STARTER, "the verification-rows block is missing")
    else:
        p8 = [index for index in verification if lines[index].startswith("| `P8:")]
        p9 = [index for index in verification if lines[index].startswith("| `P9:")]
        stats["p8_lines"], stats["p9_lines"] = len(p8), len(p9)
        if len(p8) != 5:
            findings.add(STARTER, p8[0] + 1 if p8 else 0,
                         f"verification rows carry {len(p8)} P8 lines, expected 5")
        if len(p9) != 2:
            findings.add(STARTER, p9[0] + 1 if p9 else 0,
                         f"verification rows carry {len(p9)} P9 lines, expected 2")
        if p8 and p9 and max(p8) > min(p9):
            findings.add(STARTER, p9[0] + 1, "P9 lines precede P8 lines")
    if "five `P8:` lines" not in text:
        findings.fail(STARTER, "the text does not say 'five P8: lines'")
    if "two `P9:` lines" not in text:
        findings.fail(STARTER, "the text does not say 'two P9: lines'")
    lowered = text.lower()
    for forbidden in ("eight p8", "six refusals"):
        if forbidden in lowered:
            findings.fail(STARTER, f"the text carries the unsupported phrase {forbidden!r}")
    p8_indexes = _section(lines, "### P8 —")
    checks = [index for index in p8_indexes
              if re.match(r"^\d+\.\s+\*\*", lines[index])]
    stats["p8_checks"] = len(checks)
    if len(checks) != 6:
        findings.add(STARTER, checks[0] + 1 if checks else 0,
                     f"the P8 section has {len(checks)} numbered checks, expected 6")
    exit_indexes = _section(lines, "### 7.2 Exit codes")
    codes = []
    if not exit_indexes:
        findings.fail(STARTER, "the exit-code table (### 7.2) is missing")
    else:
        for index in exit_indexes:
            match = re.match(r"^\|\s*(\d+)\s*\|", lines[index])
            if match:
                cells = _cells(lines[index])
                codes.append(int(match.group(1)))
                if len(cells) != 4:
                    findings.add(STARTER, index + 1,
                                 f"exit code {match.group(1)} has {len(cells)} cells, expected 4")
                elif not _strip_markup(cells[3]):
                    findings.add(STARTER, index + 1,
                                 f"exit code {match.group(1)} has no Next permitted action")
        stats["exit_codes"] = len(codes)
        if codes != sorted(set(codes)) or set(codes) != EXIT_CODES:
            findings.add(STARTER, exit_indexes[0] + 1,
                         f"exit codes are {codes}, expected the 14 unique codes "
                         "1, 20, 21, 22, 23, 24, 25, 30, 31, 32, 40, 41, 42, 43")
    return stats


def check_cross_document(documents: dict[str, list[str]], findings: Findings) -> None:
    guide = "\n".join(documents[GUIDE])
    if "Consumer status UI:** not delivered; only design exists" not in guide:
        findings.fail(GUIDE, "the consumer status UI 'not delivered; only design exists' line is missing")
    matrix = "\n".join(documents[MATRIX])
    if "consumer UI not delivered" not in matrix:
        findings.fail(MATRIX, "the matrix no longer states that the consumer UI is not delivered")
    presentation = "\n".join(documents[PRESENTATION][:4])
    if not any(status in presentation for status in PRESENTATION_STATUSES):
        findings.fail(PRESENTATION,
                      "the presentation document is neither PROPOSED nor marked "
                      "accepted docs-only")


def run(root: Path) -> tuple[int, list[str], str]:
    documents: dict[str, list[str]] = {}
    for relative in DOCUMENTS:
        path = root / relative
        try:
            documents[relative] = _lines(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError) as error:
            return 2, [], f"ERROR: cannot read {relative}: {error}"
    findings = Findings()
    cs = check_matrix(documents[MATRIX], findings)
    states, rules = check_presentation(documents[PRESENTATION], findings)
    bounded, meta = check_claims(documents[CLAIMS], findings)
    starter = check_starter(documents[STARTER], findings)
    check_cross_document(documents, findings)
    counts = (f"8 CS ({cs}), 6 states ({states}), {bounded} bounded claims + "
              f"{meta} meta, {rules} rules; starter {starter['readiness']}/7 rows, "
              f"{starter['p8_lines']} P8 + {starter['p9_lines']} P9, "
              f"{starter['p8_checks']} P8 checks, {starter['exit_codes']} exit codes")
    if findings.items:
        return 1, findings.items, counts
    return 0, [], counts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only text-conformance check of the consumer "
                    "presentation obligations.")
    parser.add_argument("--root", default=".", help="repository root (default: .)")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    if not (root / STARTER).is_file() and not (root / "docs").is_dir():
        print(f"ERROR: {root} is not a repository root", file=sys.stderr)
        return 2
    status, findings, counts = run(root)
    if status == 2:
        print(counts or "ERROR: a required document is missing", file=sys.stderr)
        return 2
    if status == 1:
        for document, line, rule in findings:
            print(f"NON-CONFORMANT: {document}:{line}: {rule}")
        print(f"NON-CONFORMANT: {len(findings)} finding(s); {counts}")
        return 1
    print(CONFORMANT_LINE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
