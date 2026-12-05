#!/usr/bin/env python3
"""Self-tests for scripts/ci/check_consumer_text_conformance.py.

WHY THIS EXISTS
    The checker reads five tracked documents and enforces their presentation
    obligations (8 CS display obligations, 6 consumer states, 12 bounded claims
    + 2 meta rows, 6 honesty rules, and the starter section's 7 readiness rows,
    7 verification rows = 5 P8 + 2 P9, 6 P8 checks and 14 exit codes). A test
    that only ran it against the current tree would pass even if the checker
    silently stopped checking anything, so these tests mutate temporary copies
    of the documents and require each mutation to be detected.

FIVE METHODS AND THE CONTROLS THEY CARRY (Stage B minor 2)
    1. test_current_documents_conform            negative control (AC3): the
       unmutated five documents print CONFORMANT and exit 0, and code fences,
       links and the P8:/P9: example lines are not false positives.
    2. test_matrix_cs_obligation_removal_detected positive control (AC2):
       remove CS-7 -> exit 1, the CS-row finding names the changed sequence.
    3. test_presentation_state_and_rule_mutations_detected positive control
       (AC2, two subtests): add a seventh state row; remove rule 6 -> exit 1
       with the state-sequence and rule-number findings.
    4. test_support_claim_removal_detected        positive control (AC2):
       remove CL-12 -> exit 1 with the claim-sequence finding.
    5. test_starter_counts_detected               positive control (AC2, three
       subtests): set readiness row 1 to MET; change "five P8: lines" to
       "eight P8: lines"; remove exit code 31 -> exit 1 with the readiness,
       phrase/count and exit-code findings.

    Every mutation is written under tempfile.TemporaryDirectory(); no tracked
    document is edited. The checker is read-only: it never writes, renders or
    executes anything it reads.

PROTECTED PATH
    scripts/** is gate-guard controlled. This change uses the standing
    AEGIS-APR-140 route for protected paths under scripts/; the PR records
    gate-guard RED with that authorised disposition, never green.

RUN
    python -P scripts/tests/test_consumer_text_conformance.py -v
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

TESTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TESTS_DIR.parent.parent
CHECKER = REPO_ROOT / "scripts" / "ci" / "check_consumer_text_conformance.py"

STARTER = "docs/consumer-starter-package.md"
MATRIX = "docs/consumer-readiness/compatibility-matrix-v1.md"
PRESENTATION = "docs/consumer-status-presentation-v1.md"
CLAIMS = "docs/consumer-readiness/support-claims-v1.md"
GUIDE = "docs/consumer-readiness/consumer-guide-v1.md"
DOCUMENTS = (STARTER, MATRIX, PRESENTATION, CLAIMS, GUIDE)


def _copy_documents(root: Path) -> None:
    for relative in DOCUMENTS:
        source = REPO_ROOT / relative
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)


def _run(root: Path) -> tuple[int, str]:
    completed = subprocess.run(
        [sys.executable, "-P", str(CHECKER), "--root", str(root)],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    return completed.returncode, completed.stdout + completed.stderr


def _read(root: Path, relative: str) -> list[str]:
    return (root / relative).read_text(encoding="utf-8").splitlines()


def _write(root: Path, relative: str, lines: list[str]) -> None:
    (root / relative).write_text("\n".join(lines) + "\n",
                                 encoding="utf-8", newline="\n")


class TestConsumerTextConformance(unittest.TestCase):
    """Mutation controls for the five-document text-conformance checker."""

    def _mutation_root(self) -> Path:
        root = Path(tempfile.mkdtemp(prefix="aegis-text-conformance-"))
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        _copy_documents(root)
        return root

    # 1. negative control
    def test_current_documents_conform(self):
        root = self._mutation_root()
        code, output = _run(root)
        self.assertEqual(0, code, f"the current documents are not CONFORMANT:\n{output}")
        self.assertIn("CONFORMANT: 8 CS, 6 states, 12 bounded claims + 2 meta, "
                      "6 rules; starter 7/7 rows, 5 P8 + 2 P9, 6 P8 checks, "
                      "14 exit codes", output)

    # 2. matrix positive control
    def test_matrix_cs_obligation_removal_detected(self):
        root = self._mutation_root()
        lines = [line for line in _read(root, MATRIX)
                 if not line.startswith("| CS-7 ")]
        _write(root, MATRIX, lines)
        code, output = _run(root)
        self.assertEqual(1, code, f"the missing CS-7 was not detected:\n{output}")
        self.assertIn("CS rows are", output)
        self.assertIn("NON-CONFORMANT", output)

    # 3. presentation positive controls (two subtests)
    def test_presentation_state_and_rule_mutations_detected(self):
        with self.subTest(mutation="seventh state"):
            root = self._mutation_root()
            lines = _read(root, PRESENTATION)
            for index, line in enumerate(lines):
                if line.startswith("| **evidence reused**"):
                    lines.insert(index + 1,
                                 "| **ready** | An invented seventh state. | A | B | C |")
                    break
            else:
                self.fail("the evidence-reused state row was not found")
            _write(root, PRESENTATION, lines)
            code, output = _run(root)
            self.assertEqual(1, code, f"the seventh state was not detected:\n{output}")
            self.assertIn("state rows are", output)
        with self.subTest(mutation="rule 6 removed"):
            root = self._mutation_root()
            lines = [line for line in _read(root, PRESENTATION)
                     if not line.startswith("6. **Display-only request records")]
            _write(root, PRESENTATION, lines)
            code, output = _run(root)
            self.assertEqual(1, code, f"the missing rule 6 was not detected:\n{output}")
            self.assertIn("honesty rules are numbered", output)

    # 4. claims positive control
    def test_support_claim_removal_detected(self):
        root = self._mutation_root()
        lines = [line for line in _read(root, CLAIMS)
                 if not line.startswith("| CL-12 ")]
        _write(root, CLAIMS, lines)
        code, output = _run(root)
        self.assertEqual(1, code, f"the missing CL-12 was not detected:\n{output}")
        self.assertIn("claim rows are", output)

    # 5. starter positive controls (three subtests)
    def test_starter_counts_detected(self):
        with self.subTest(mutation="readiness row set MET"):
            root = self._mutation_root()
            lines = _read(root, STARTER)
            for index, line in enumerate(lines):
                if line.startswith("| 1 | Host, OS and host-agent capability"):
                    lines[index] = line.replace("**UNRUN**", "**MET**")
                    break
            else:
                self.fail("readiness row 1 was not found")
            _write(root, STARTER, lines)
            code, output = _run(root)
            self.assertEqual(1, code, f"a MET readiness row was not detected:\n{output}")
            self.assertIn("expected UNRUN", output)
        with self.subTest(mutation="eight P8 lines"):
            root = self._mutation_root()
            text = "\n".join(_read(root, STARTER))
            self.assertIn("five `P8:` lines", text)
            _write(root, STARTER, text.replace(
                "five `P8:` lines", "eight `P8:` lines").splitlines())
            code, output = _run(root)
            self.assertEqual(1, code, f"'eight P8' was not detected:\n{output}")
            self.assertIn("five P8: lines", output)
        with self.subTest(mutation="exit code 31 removed"):
            root = self._mutation_root()
            lines = [line for line in _read(root, STARTER)
                     if not line.startswith("| 31 |")]
            _write(root, STARTER, lines)
            code, output = _run(root)
            self.assertEqual(1, code, f"the missing exit code 31 was not detected:\n{output}")
            self.assertIn("exit codes are", output)

    # 6. Stage F REVISE gaps (three subtests, one per verified false negative)
    def test_stage_f_false_negatives_detected(self):
        """Unbolded seventh state, blanked CL-13 cell, and a non-zero matrix count."""
        with self.subTest(mutation="unbolded seventh state"):
            root = self._mutation_root()
            lines = _read(root, PRESENTATION)
            for index, line in enumerate(lines):
                if line.startswith("| **evidence reused**"):
                    lines.insert(index + 1,
                                 "| ready | An invented seventh state. | A | B | C |")
                    break
            else:
                self.fail("the evidence-reused state row was not found")
            _write(root, PRESENTATION, lines)
            code, output = _run(root)
            self.assertEqual(1, code, f"the unbolded seventh state was not detected:\n{output}")
            self.assertIn("state rows are", output)
        with self.subTest(mutation="blanked CL-13 meta cell"):
            root = self._mutation_root()
            lines = _read(root, CLAIMS)
            for index, line in enumerate(lines):
                if line.startswith("| CL-13 |"):
                    parts = line.split("|")
                    self.assertGreater(len(parts), 6, parts)
                    parts[5] = " "
                    lines[index] = "|".join(parts)
                    break
            else:
                self.fail("the CL-13 row was not found")
            _write(root, CLAIMS, lines)
            code, output = _run(root)
            self.assertEqual(1, code, f"the blanked CL-13 cell was not detected:\n{output}")
            self.assertIn("CL-13 has an empty required cell", output)
        with self.subTest(mutation="10 qualified cells"):
            root = self._mutation_root()
            text = "\n".join(_read(root, MATRIX))
            self.assertIn("Matrix result: 0 qualified cells", text)
            _write(root, MATRIX, text.replace(
                "Matrix result: 0 qualified cells",
                "Matrix result: 10 qualified cells").splitlines())
            code, output = _run(root)
            self.assertEqual(1, code, f"the non-zero matrix count was not detected:\n{output}")
            self.assertIn("expected exactly 0", output)


if __name__ == "__main__":
    unittest.main(verbosity=2)
