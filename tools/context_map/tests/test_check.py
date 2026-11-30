import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
CHECK = REPO / "tools" / "context_map" / "check.py"
INDEX = REPO / "docs" / "context" / "INDEX.md"
SPEC = REPO / "docs" / "context" / "GATE-SPEC.md"

spec = importlib.util.spec_from_file_location("context_map_check", CHECK)
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def base_text() -> str:
    return INDEX.read_text(encoding="utf-8")


def replace_once(text: str, old: str, new: str) -> str:
    assert old in text, "fixture anchor not found: " + old
    return text.replace(old, new, 1)


def empty_section(text: str, heading: str) -> str:
    out, skipping = [], False
    for line in text.split("\n"):
        if line.startswith("## "):
            skipping = line.strip() == "## " + heading
            out.append(line)
            continue
        if not skipping:
            out.append(line)
    return "\n".join(out)


def problems(text: str):
    errors, _summary = check.validate_text(REPO, text)
    return errors


def cli():
    return subprocess.run(
        [sys.executable, str(CHECK), "--repo", str(REPO)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )


class ValidatorTests(unittest.TestCase):
    def test_01_real_map_passes(self):
        result = cli()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("5 domains", result.stdout)

    def test_02_marker_only_fails(self):
        text = empty_section(empty_section(empty_section(base_text(), "Purpose"), "Important paths"), "Known unknowns")
        text = "\n".join(ln for ln in text.split("\n") if not ln.startswith("### Domain:"))
        text = empty_section(text, "Domains")
        self.assertTrue(problems(text))

    def test_03_nonexistent_path_fails_and_is_named(self):
        text = replace_once(base_text(), "tools/plan_preservation/", "tools/does-not-exist/")
        errors = problems(text)
        self.assertTrue(any("does-not-exist" in e for e in errors), errors)

    def test_04_missing_owner_fails(self):
        text = replace_once(base_text(), "- owner: lead (coordinator)\n- root: tools/", "- root: tools/")
        errors = problems(text)
        self.assertTrue(any("owner" in e for e in errors), errors)

    def test_05_missing_scanned_commit_fails(self):
        text = "\n".join(ln for ln in base_text().split("\n") if not ln.startswith("scanned-commit:"))
        self.assertTrue(any("scanned-commit" in e for e in problems(text)))

    def test_06_missing_date_fails(self):
        text = "\n".join(ln for ln in base_text().split("\n") if not ln.startswith("date:"))
        self.assertTrue(any("date" in e for e in problems(text)))

    def test_07_non_ancestor_commit_fails(self):
        made = subprocess.run(
            ["git", "-C", str(REPO), "commit-tree", "HEAD^{tree}", "-m", "context-map fixture"],
            capture_output=True, text=True,
        )
        if made.returncode != 0:
            self.skipTest("cannot create fixture commit: " + made.stderr)
        sha = made.stdout.strip()
        text = replace_once(base_text(), "12c48ec6d8622b8ebbed6b3f9df3832685caf3cc", sha)
        self.assertTrue(any("not an ancestor" in e for e in problems(text)), problems(text))

    def test_08_path_outside_root_fails(self):
        text = replace_once(
            base_text(),
            "  - tools/behavioral_eval_runner/",
            "  - tools/behavioral_eval_runner/\n  - docs/delivery-workflow.md",
        )
        self.assertTrue(any("outside its root" in e for e in problems(text)), problems(text))

    def test_09_prose_backticks_ignored(self):
        text = replace_once(
            base_text(),
            "the source files, the approval register and",
            "the source files (see `git`, `INDEX.md`, `scanned-commit`), the approval register and",
        )
        self.assertEqual(problems(text), [])

    def test_10_empty_required_section_fails(self):
        self.assertTrue(any("Purpose" in e for e in problems(empty_section(base_text(), "Purpose"))))

    def test_11_output_is_deterministic(self):
        first, second = cli(), cli()
        self.assertEqual(first.returncode, second.returncode)
        self.assertEqual(first.stdout, second.stdout)

    def test_12_reports_distance_from_head(self):
        self.assertIn("commits behind HEAD", cli().stdout)


class GateSpecTests(unittest.TestCase):
    def test_20_eight_fields_present_and_non_empty(self):
        text = SPEC.read_text(encoding="utf-8")
        blocks = [b for b in text.split("\n## ") if b[:1].isdigit() and b[1:3] == ". "]
        self.assertEqual(len(blocks), 8, "expected 8 numbered fields, found " + str(len(blocks)))
        for block in blocks:
            heading, _, body = block.partition("\n")
            self.assertGreaterEqual(len(body.strip()), 40, "field is hollow: " + heading)

    def test_21_wiring_names_manual_only_skill(self):
        text = SPEC.read_text(encoding="utf-8")
        self.assertIn("ci-pipeline-architect", text)
        self.assertIn("MANUAL-ONLY", text)

    def test_22_at_least_one_glob_resolves(self):
        text = SPEC.read_text(encoding="utf-8")
        candidates = [
            line.split("`")[1].replace("/**", "")
            for line in text.split("\n")
            if line.startswith("- `") and "/**" in line
        ]
        self.assertTrue(candidates, "no globs found in the gate spec")
        self.assertTrue(
            any((REPO / candidate).exists() for candidate in candidates),
            "no glob resolves to a real path: " + ", ".join(candidates),
        )


if __name__ == "__main__":
    unittest.main()
