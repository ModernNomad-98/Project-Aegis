import importlib.util
import re
import subprocess
import sys
import unittest
from pathlib import PurePosixPath
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
CHECK = REPO / "tools" / "context_map" / "check.py"
INDEX = REPO / "docs" / "context" / "INDEX.md"
SPEC = REPO / "docs" / "context" / "GATE-SPEC.md"
FIXTURES = Path(__file__).resolve().parent / "fixtures"

_spec = importlib.util.spec_from_file_location("context_map_check", CHECK)
check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check)

EXPECTED_GATE_FIELDS = [
    "Protected context artifacts",
    "Important paths (globs)",
    "Co-update rule",
    "Escape hatch mechanics",
    "Gate check logic",
    "Failure message (verbatim)",
    "Update protocol",
    "Wiring handoff",
]


def fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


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


def gate_spec_problems(text: str):
    problems = []
    blocks = [b for b in text.split("\n## ") if b[:1].isdigit() and b[1:3] == ". "]
    if len(blocks) != 8:
        problems.append("expected 8 numbered fields, found " + str(len(blocks)))
    for index, block in enumerate(blocks):
        heading, _, body = block.partition("\n")
        name = heading.split(". ", 1)[1].strip() if ". " in heading else heading.strip()
        if index < len(EXPECTED_GATE_FIELDS) and name != EXPECTED_GATE_FIELDS[index]:
            problems.append("field " + str(index + 1) + " is '" + name + "', expected '" + EXPECTED_GATE_FIELDS[index] + "'")
        if len(body.strip()) < 40:
            problems.append("field is hollow: " + name)
    return problems


class MapArtifactTests(unittest.TestCase):
    """Assert the artifact directly, so deleting a validator check cannot hide a bad map."""

    def test_30_index_declares_five_domains_with_required_fields(self):
        parsed = check.parse(INDEX.read_text(encoding="utf-8"))
        domains = parsed["domains"]
        self.assertGreaterEqual(len(domains), 5)
        for domain in domains:
            name = domain.get("name", "?")
            self.assertTrue(domain.get("owner"), name + " has no owner")
            root = domain.get("root", "")
            self.assertTrue(root, name + " has no root")
            self.assertTrue(domain.get("entry_point"), name + " has no entry point")
            self.assertTrue(domain.get("map"), name + " has no map page")
            paths = domain.get("paths") or []
            self.assertTrue(paths, name + " has no paths")
            root_parts = PurePosixPath(root.rstrip("/")).parts
            for path in paths:
                parts = PurePosixPath(path.rstrip("/")).parts
                self.assertEqual(parts[: len(root_parts)], root_parts, name + " path outside root: " + path)

    def test_31_map_pages_exist(self):
        parsed = check.parse(INDEX.read_text(encoding="utf-8"))
        for domain in parsed["domains"]:
            mapfile = REPO / "docs" / "context" / domain["map"]
            self.assertTrue(mapfile.is_file(), str(mapfile))

    def test_32_important_paths_are_listed(self):
        parsed = check.parse(INDEX.read_text(encoding="utf-8"))
        bullets = [ln for ln in parsed["sections"].get("Important paths", []) if ln.strip().startswith("- ")]
        self.assertGreaterEqual(len(bullets), 1)

    def test_33_every_domain_has_an_owner(self):
        parsed = check.parse(INDEX.read_text(encoding="utf-8"))
        owners = {d.get("owner", "") for d in parsed["domains"]}
        self.assertNotIn("", owners)


class RequiredSectionTests(unittest.TestCase):
    SECTIONS = ("Purpose", "Domains", "Important paths", "Known unknowns")

    def test_40_each_missing_heading_is_named(self):
        for name in self.SECTIONS:
            text = "\n".join(
                ln for ln in fixture("valid-minimal.md").split("\n") if ln.strip() != "## " + name
            )
            self.assertIn("required section missing: " + name, problems(text), name)

    def test_41_each_empty_section_is_named(self):
        self.assertIn("required section is empty: Purpose", problems(fixture("empty-purpose.md")))
        known = replace_once(fixture("valid-minimal.md"), "Fixture only.", "")
        self.assertIn("required section is empty: Known unknowns", problems(known))
        paths = replace_once(
            fixture("valid-minimal.md"),
            "## Important paths\n\n- docs/delivery-workflow.md",
            "## Important paths\n",
        )
        self.assertIn("required section is empty: Important paths", problems(paths))

    def test_44_empty_domains_is_named(self):
        self.assertIn("required section is empty: Domains", problems(empty_section(fixture("valid-minimal.md"), "Domains")))


class GateSpecTests(unittest.TestCase):
    def test_50_real_spec_is_complete(self):
        self.assertEqual(gate_spec_problems(SPEC.read_text(encoding="utf-8")), [])

    def test_51_hollow_spec_is_rejected(self):
        found = gate_spec_problems(fixture("hollow-gate-spec.md"))
        self.assertEqual(len(found), 8, found)
        self.assertTrue(all("hollow" in item for item in found), found)

    def test_52_renamed_field_is_rejected(self):
        text = replace_once(SPEC.read_text(encoding="utf-8"), "## 3. Co-update rule", "## 3. Something else")
        self.assertTrue(any("expected 'Co-update rule'" in item for item in gate_spec_problems(text)))

    def test_53_wiring_section_names_manual_only_skill(self):
        text = SPEC.read_text(encoding="utf-8")
        section = text.split("## 8. Wiring handoff", 1)[1]
        self.assertIn("ci-pipeline-architect", section)
        self.assertIn("MANUAL-ONLY", section)

    def test_54_all_globs_resolve(self):
        text = SPEC.read_text(encoding="utf-8")
        candidates = [
            line.split("`")[1].replace("/**", "")
            for line in text.split("\n")
            if line.startswith("- `") and "/**" in line
        ]
        # The four known globs must survive; extra resolving globs are allowed.
        known = {"docs/context", ".claude/skills", "tools", ".github/workflows"}
        self.assertTrue(known.issubset(set(candidates)), candidates)
        for candidate in candidates:
            self.assertTrue((REPO / candidate).exists(), candidate)

    def test_55_gate_fields_match_skill_template(self):
        skill = REPO / ".claude" / "skills" / "context-co-update-ci-gate" / "SKILL.md"
        block = skill.read_text(encoding="utf-8").split("CONTEXT CO-UPDATE GATE DESIGN", 1)[1].split("```", 1)[0]
        names = [line.split(":", 1)[0].strip() for line in block.split("\n") if ":" in line]
        self.assertEqual(names, EXPECTED_GATE_FIELDS)


class ValidatorTests(unittest.TestCase):
    def test_60_valid_fixture_passes(self):
        self.assertEqual(problems(fixture("valid-minimal.md")), [])

    def test_61_nonexistent_path_fails_and_is_named(self):
        text = replace_once(fixture("valid-minimal.md"), "  - tools/", "  - tools/does-not-exist/")
        self.assertTrue(any("does-not-exist" in e for e in problems(text)), problems(text))

    def test_62_missing_owner_fails(self):
        text = replace_once(fixture("valid-minimal.md"), "- owner: fixture\n- root: tools/", "- root: tools/")
        self.assertTrue(any("missing 'owner'" in e for e in problems(text)), problems(text))

    def test_63_each_domain_field_is_required(self):
        base = fixture("valid-minimal.md")
        for field in ("owner", "root", "entry_point", "map"):
            text = "\n".join(
                ln for ln in base.split("\n") if not ln.strip().startswith("- " + field + ":")
            )
            self.assertTrue(any("missing '" + field + "'" in e for e in problems(text)), field)
        no_paths = replace_once(base, "- paths:\n  - docs/\n", "")
        self.assertTrue(any("has no paths" in e for e in problems(no_paths)))

    def test_64_missing_scanned_commit_fails(self):
        text = "\n".join(ln for ln in fixture("valid-minimal.md").split("\n") if not ln.startswith("scanned-commit:"))
        self.assertTrue(any("scanned-commit" in e for e in problems(text)), problems(text))

    def test_65_missing_date_fails(self):
        text = "\n".join(ln for ln in fixture("valid-minimal.md").split("\n") if not ln.startswith("date:"))
        self.assertTrue(any("missing 'date'" in e for e in problems(text)), problems(text))

    def test_66_bad_date_format_fails(self):
        text = replace_once(fixture("valid-minimal.md"), "date: 2026-11-30", "date: not-a-date")
        self.assertTrue(any("YYYY-MM-DD" in e for e in problems(text)), problems(text))

    def test_67_non_ancestor_commit_fails(self):
        made = subprocess.run(
            ["git", "-C", str(REPO),
             "-c", "user.name=context-map-test",
             "-c", "user.email=context-map-test@example.invalid",
             "commit-tree", "HEAD^{tree}", "-m", "context-map fixture"],
            capture_output=True, text=True,
        )
        if made.returncode != 0:
            self.fail("cannot create fixture commit: " + made.stderr)
        sha = made.stdout.strip()
        text = replace_once(fixture("valid-minimal.md"), "12c48ec6d8622b8ebbed6b3f9df3832685caf3cc", sha)
        self.assertTrue(any("not an ancestor" in e for e in problems(text)), problems(text))

    def test_68_path_outside_root_fails(self):
        text = replace_once(fixture("valid-minimal.md"), "root: tools/", "root: tool")
        self.assertTrue(any("outside its root" in e for e in problems(text)), problems(text))

    def test_69_missing_domain_map_page_fails(self):
        text = replace_once(fixture("valid-minimal.md"), "map: map/governance-docs.md", "map: map/does-not-exist.md")
        self.assertTrue(any("map file not found" in e for e in problems(text)), problems(text))

    def test_70_dotdot_path_is_rejected(self):
        text = replace_once(fixture("valid-minimal.md"), "  - tools/", "  - tools/../docs/")
        self.assertTrue(any("escapes the repository" in e for e in problems(text)), problems(text))

    def test_71_prose_backticks_ignored(self):
        text = replace_once(
            fixture("valid-minimal.md"),
            "Minimal valid fixture.",
            "Minimal valid fixture; see `git`, `INDEX.md`, `scanned-commit`.",
        )
        self.assertEqual(problems(text), [])

    def test_72_important_paths_prose_only_fails(self):
        text = replace_once(fixture("valid-minimal.md"), "- docs/delivery-workflow.md", "Nothing recorded.")
        self.assertTrue(any("names no path" in e for e in problems(text)), problems(text))

    def test_73_cli_reports_at_least_five_domains(self):
        result = cli()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        match = re.search(r"OK: (\d+) domains", result.stdout)
        self.assertIsNotNone(match, result.stdout)
        self.assertGreaterEqual(int(match.group(1)), 5)

    def test_74_output_is_deterministic(self):
        first, second = cli(), cli()
        self.assertEqual(first.returncode, second.returncode)
        self.assertEqual(first.stdout, second.stdout)

    def test_75_reports_distance_from_head(self):
        self.assertIn("commits behind HEAD", cli().stdout)


if __name__ == "__main__":
    unittest.main()
