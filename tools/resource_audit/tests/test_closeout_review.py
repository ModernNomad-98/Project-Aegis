"""R3: a missing review date retains a resource, and evidence is supplied or unverified."""

import atexit
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "closeout_review.py"
_spec = importlib.util.spec_from_file_location("closeout_review_tested", MODULE)
review = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = review
_spec.loader.exec_module(review)

TODAY = date(2026, 12, 9)
REPO = Path(tempfile.mkdtemp(prefix="aegis-cleanup-v55-closeout-repo-")).resolve()
atexit.register(shutil.rmtree, REPO, True)
POINTER = (
    str(Path(tempfile.gettempdir()).resolve() / "evidence" / "aegis-cleanup-ledger.json")
    + "#sha256:"
    + "a" * 64
)


def exception_row(**overrides):
    row = {
        "item": "api",
        "exact_id": "abcdef123456",
        "container_name": "aegis-api-7f3a",
        "tool": "docker",
        "why_labels_cannot_be_set": "the tool ignores labels",
        "owner": "coordinator/session-1",
        "review_date": "2026-12-20",
    }
    row.update(overrides)
    return row


class LabelExceptionCases(unittest.TestCase):
    def test_missing_review_date_retains_the_resource(self):
        status = review.label_exception_status(
            exception_row(review_date=""), TODAY
        )
        self.assertEqual(status["status"], review.UNKNOWN)
        self.assertTrue(status["retained"])
        self.assertFalse(status["deletion_permitted"])
        self.assertFalse(status["reviewed"])
        self.assertIn("review date is missing", " | ".join(status["reasons"]))

    def test_invalid_or_absent_review_date_retains_the_resource(self):
        for value in (None, "not-a-date", "2026-13-40", "<review-date>"):
            with self.subTest(value=value):
                row = exception_row()
                if value is None:
                    row.pop("review_date")
                else:
                    row["review_date"] = value
                status = review.label_exception_status(row, TODAY)
                self.assertFalse(status["reviewed"])
                self.assertTrue(status["retained"])
                self.assertFalse(status["deletion_permitted"])

    def test_valid_review_date_still_never_permits_deletion(self):
        status = review.label_exception_status(
            exception_row(review_date="2026-12-20"), TODAY
        )
        self.assertTrue(status["reviewed"])
        self.assertTrue(status["retained"])
        self.assertFalse(status["deletion_permitted"])
        self.assertFalse(status["review_due"])
        self.assertEqual(status["status"], review.UNKNOWN)

    def test_due_review_date_adds_a_retention_reason(self):
        status = review.label_exception_status(
            exception_row(review_date="2026-12-01"), TODAY
        )
        self.assertTrue(status["review_due"])
        self.assertIn("is due", " | ".join(status["reasons"]))
        self.assertTrue(status["retained"])

    def test_incomplete_identity_rows_are_retained(self):
        status = review.label_exception_status(
            {"item": "", "review_date": "2026-12-20"}, TODAY
        )
        self.assertTrue(status["retained"])
        reasons = " | ".join(status["reasons"])
        self.assertIn("does not name the item", reasons)
        self.assertIn("exact object ID", reasons)
        self.assertIn("no owner", reasons)

    def test_non_mapping_row_is_rejected(self):
        with self.assertRaises(ValueError):
            review.label_exception_status(["not", "a", "row"], TODAY)


class EvidenceLedgerCases(unittest.TestCase):
    def test_missing_pointer_is_unverified(self):
        status = review.evidence_ledger_status(None, "custodian", REPO)
        self.assertEqual(status["state"], review.UNVERIFIED)
        self.assertFalse(status["supplied"])
        self.assertIn("pointer is missing", " | ".join(status["reasons"]))

    def test_relative_pointer_is_unverified(self):
        status = review.evidence_ledger_status(
            "relative/ledger.json#sha256:" + "a" * 64, "custodian", REPO
        )
        self.assertFalse(status["supplied"])
        self.assertIn("absolute path", " | ".join(status["reasons"]))

    def test_missing_or_malformed_digest_is_unverified(self):
        for pointer in (
            "C:\\evidence\\ledger.json",
            "C:\\evidence\\ledger.json#sha256:abc",
            "C:\\evidence\\ledger.json#sha256:" + "g" * 64,
        ):
            with self.subTest(pointer=pointer):
                status = review.evidence_ledger_status(pointer, "custodian", REPO)
                self.assertFalse(status["supplied"])
                self.assertIn("digest", " | ".join(status["reasons"]))

    def test_unnamed_custodian_is_unverified(self):
        status = review.evidence_ledger_status(POINTER, "", REPO)
        self.assertFalse(status["supplied"])
        self.assertIn("custodian", " | ".join(status["reasons"]))

    def test_valid_pointer_is_supplied(self):
        status = review.evidence_ledger_status(POINTER, "coordinator/session-1", REPO)
        self.assertEqual(status["state"], review.SUPPLIED)
        self.assertTrue(status["supplied"])
        self.assertEqual(status["sha256"], "sha256:" + "a" * 64)

    def test_absolute_pointer_inside_the_repository_is_unverified(self):
        inside = REPO / "artifacts" / "cleanup-ledger.json"
        status = review.evidence_ledger_status(
            str(inside) + "#sha256:" + "c" * 64,
            "custodian",
            REPO,
        )
        self.assertFalse(status["supplied"])
        self.assertIn(
            "inside the repository", " | ".join(status["reasons"])
        )

    def test_relative_pointer_inside_the_repository_is_unverified(self):
        status = review.evidence_ledger_status(
            "artifacts/cleanup-ledger.json#sha256:" + "d" * 64,
            "custodian",
            REPO,
        )
        self.assertFalse(status["supplied"])
        self.assertIn(
            "inside the repository", " | ".join(status["reasons"])
        )

    def test_missing_repository_root_leaves_an_absolute_pointer_unverified(self):
        status = review.evidence_ledger_status(POINTER, "custodian")
        self.assertFalse(status["supplied"])
        self.assertIn(
            "containment cannot be proven", " | ".join(status["reasons"])
        )

    def test_unc_admin_share_alias_is_unverified(self):
        for location in (
            "//localhost/C$/src/repo/docs/project-state.md",
            r"\\localhost\C$\src\repo\docs\project-state.md",
            r"\\?\C:\src\repo\docs\project-state.md",
            r"\\.\C:\src\repo\docs\project-state.md",
        ):
            with self.subTest(location=location):
                status = review.evidence_ledger_status(
                    location + "#sha256:" + "a" * 64, "custodian", REPO
                )
                self.assertFalse(status["supplied"])
                is_device = location.startswith(("\\\\?\\", "\\\\.\\"))
                self.assertIn(
                    "device path" if is_device else "UNC or network alias",
                    " | ".join(status["reasons"]),
                )

    def test_8_3_short_name_alias_is_unverified(self):
        status = review.evidence_ledger_status(
            "C:\\src\\CLEANU~2\\docs\\project-state.md#sha256:" + "a" * 64,
            "custodian",
            REPO,
        )
        self.assertFalse(status["supplied"])
        self.assertIn("8.3 short-name", " | ".join(status["reasons"]))


    def test_junction_alias_inside_repository_is_unverified(self):
        if os.name != "nt":
            self.skipTest("a junction is a Windows filesystem alias")
        with tempfile.TemporaryDirectory() as tmp:
            link = Path(tmp).resolve() / "repository-link"
            try:
                created = subprocess.run(
                    ["cmd", "/c", "mklink", "/J", str(link), str(REPO)],
                    capture_output=True,
                    text=True,
                )
            except OSError:
                self.skipTest("this host cannot create a junction")
            if created.returncode != 0:
                self.skipTest("this host cannot create a junction")
            try:
                status = review.evidence_ledger_status(
                    str(link / "docs" / "project-state.md")
                    + "#sha256:"
                    + "a" * 64,
                    "custodian",
                    REPO,
                )
            finally:
                os.rmdir(link)
        self.assertFalse(status["supplied"])
        self.assertIn("inside the repository", " | ".join(status["reasons"]))

    def test_repository_root_must_exist_and_be_a_directory(self):
        missing = REPO.parent / "aegis-cleanup-v55-absent-repository"
        status = review.evidence_ledger_status(POINTER, "custodian", missing)
        self.assertFalse(status["supplied"])
        self.assertIn("does not exist", " | ".join(status["reasons"]))
        self.assertEqual(
            review.main([
                "--state", str(REPO / "absent-state.json"),
                "--repository-root", str(missing),
                "--today", TODAY.isoformat(),
            ]),
            1,
        )

    def test_nonexistent_outside_path_and_https_are_form_only(self):
        cases = (
            str(REPO.parent / "aegis-cleanup-v55-absent-ledger.json")
            + "#sha256:" + "a" * 64,
            "https://evidence.invalid/aegis-cleanup-v55-ledger.json#sha256:"
            + "a" * 64,
        )
        for pointer in cases:
            with self.subTest(pointer=pointer):
                status = review.evidence_ledger_status(pointer, "custodian", REPO)
                self.assertTrue(status["supplied"])
                self.assertEqual(status["verification"], "form-only")
                self.assertFalse(status["content_verified"])

    def test_mapping_pointer_is_accepted(self):
        status = review.evidence_ledger_status(
            {"location": "https://example.invalid/ledger.json", "sha256": "sha256:" + "b" * 64},
            "custodian",
            REPO,
        )
        self.assertTrue(status["supplied"])


class ReviewStateCases(unittest.TestCase):
    def payload(self, **overrides):
        data = {
            "label_only_exceptions": [exception_row()],
            "external_ledger_pointer": POINTER,
            "custodian": "coordinator/session-1",
        }
        data.update(overrides)
        return data

    def test_complete_record_is_ok(self):
        result = review.review_state(self.payload(), TODAY, REPO)
        self.assertTrue(result["ok"])
        self.assertTrue(result["evidence_ledger"]["supplied"])
        self.assertEqual(result["missing_review_dates"], [])

    def test_missing_review_date_makes_the_record_not_ok(self):
        result = review.review_state(
            self.payload(label_only_exceptions=[exception_row(review_date="")]),
            TODAY,
            REPO,
        )
        self.assertFalse(result["ok"])
        self.assertEqual(result["missing_review_dates"], ["api"])

    def test_due_review_date_makes_the_record_not_ok(self):
        result = review.review_state(
            self.payload(
                label_only_exceptions=[exception_row(review_date="2026-12-01")]
            ),
            TODAY,
            REPO,
        )
        self.assertFalse(result["ok"])
        self.assertEqual(result["due_review_dates"], ["api"])
        self.assertEqual(result["missing_review_dates"], [])

    def test_missing_pointer_makes_the_record_not_ok(self):
        result = review.review_state(
            self.payload(external_ledger_pointer=None), TODAY, REPO
        )
        self.assertFalse(result["ok"])
        self.assertEqual(result["evidence_ledger"]["state"], review.UNVERIFIED)

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            good = Path(tmp) / "good.json"
            good.write_text(json.dumps(self.payload()), encoding="utf-8")
            bad = Path(tmp) / "bad.json"
            bad.write_text(
                json.dumps(
                    self.payload(
                        label_only_exceptions=[exception_row(review_date="")]
                    )
                ),
                encoding="utf-8",
            )
            self.assertEqual(
                review.main([
                    "--state", str(good),
                    "--repository-root", str(REPO),
                    "--today", TODAY.isoformat(),
                ]),
                0,
            )
            self.assertEqual(
                review.main([
                    "--state", str(bad),
                    "--repository-root", str(REPO),
                    "--today", TODAY.isoformat(),
                ]),
                2,
            )


if __name__ == "__main__":
    unittest.main()
