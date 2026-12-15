"""Install, upgrade and doctor tests for the repository-local enforcement copy."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from tools.aegis_revision import __version__
from tools.aegis_revision import proof as P
from tools.aegis_revision.admin import import_seed
from tools.aegis_revision.install import (
    InstallError,
    POLICY_REL,
    RULE_BEGIN,
    RULE_END,
    _rule_text,
    doctor,
    install_repo,
    merge_rule_text,
)
from tools.aegis_revision.policy import Policy
from tools.aegis_revision.store import StateStore


class InstallTests(unittest.TestCase):
    def test_clean_install_and_doctor(self):
        with tempfile.TemporaryDirectory(prefix="aegis-revision-test-") as tmp:
            repo = Path(tmp) / "consumer"
            repo.mkdir()
            result = install_repo(repo)
            self.assertTrue(result["ok"])
            self.assertEqual(result["code"], "INSTALLED")
            self.assertTrue(result["policy_created"])
            self.assertEqual(result["state_created"], False)
            self.assertEqual(result["hooks_installed"], [])
            agents = (repo / "AGENTS.md").read_text(encoding="utf-8")
            claude = (repo / "CLAUDE.md").read_text(encoding="utf-8")
            for text in (agents, claude):
                self.assertEqual(text.count(RULE_BEGIN), 1)
                self.assertEqual(text.count(RULE_END), 1)
                self.assertIn(_rule_text().strip(), text)
            manifest = json.loads((repo / ".aegis/revision/manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["schema"], "aegis.revision-install/1")
            self.assertIn(".aegis/revision/aegis_revision/core.py", manifest["files"])
            self.assertIn(".aegis/revision/shared-rule.md", manifest["files"])
            policy = Policy.load(repo / POLICY_REL)
            self.assertEqual(policy.rulings["mode"], "host")
            self.assertEqual(policy.authority_source_regexes, (r"^local:aegis-receipt:[0-9a-f]{16,64}$",))
            self.assertFalse((repo / ".aegis/revision/state.sqlite").exists())
            ok, findings = doctor(repo)
            self.assertTrue(ok, findings)
            # Idempotent second install does not duplicate the rule block.
            install_repo(repo)
            again = (repo / "AGENTS.md").read_text(encoding="utf-8")
            self.assertEqual(again.count(RULE_BEGIN), 1)
            self.assertEqual(again.count(RULE_END), 1)
            ok, findings = doctor(repo)
            self.assertTrue(ok, findings)

    def test_existing_files_and_line_endings_are_preserved(self):
        with tempfile.TemporaryDirectory(prefix="aegis-revision-test-") as tmp:
            repo = Path(tmp) / "consumer"
            repo.mkdir()
            original_agents = "Product instructions\r\n\r\n## Rules\r\nKeep this byte-for-byte.\r\n"
            (repo / "AGENTS.md").write_bytes(original_agents.encode("utf-8"))
            (repo / "CLAUDE.md").write_bytes(b"Claude-only opening without a final newline")
            install_repo(repo)
            agents = (repo / "AGENTS.md").read_bytes().decode("utf-8")
            self.assertTrue(agents.startswith(original_agents))
            self.assertIn(RULE_BEGIN, agents.split("\r\n"))
            self.assertNotIn("\n", agents.replace("\r\n", ""))
            claude = (repo / "CLAUDE.md").read_bytes().decode("utf-8")
            self.assertTrue(claude.startswith("Claude-only opening without a final newline"))
            self.assertEqual(claude.count(RULE_BEGIN), 1)
            # A block with a later product line after it keeps that suffix.
            suffix = "\n\n## After the rule\nDo not lose this.\n"
            repo2 = Path(tmp) / "consumer2"
            repo2.mkdir()
            (repo2 / "AGENTS.md").write_text(
                "Opening\n\n" + RULE_BEGIN + "\nold rule text\n" + RULE_END + suffix, encoding="utf-8"
            )
            install_repo(repo2)
            merged = (repo2 / "AGENTS.md").read_text(encoding="utf-8")
            self.assertTrue(merged.startswith("Opening\n\n"))
            self.assertTrue(merged.endswith(suffix))
            self.assertEqual(merged.count(RULE_BEGIN), 1)
            self.assertIn(_rule_text().strip(), merged)

    def test_upgrade_preserves_existing_policy_and_external_state(self):
        with tempfile.TemporaryDirectory(prefix="aegis-revision-test-") as tmp:
            repo = Path(tmp) / "consumer"
            repo.mkdir()
            install_repo(repo)
            # The project tightens its policy locally after install.
            policy_path = repo / POLICY_REL
            policy = json.loads(policy_path.read_text(encoding="utf-8"))
            policy["kinds"] = {"work": {"max": 5, "continue_at": 4, "help_at": 4}}
            policy["frozen"] = ["legacy-deliverable"]
            policy_path.write_text(json.dumps(policy, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            policy_bytes = policy_path.read_bytes()
            # Host-owned state outside every checkout.
            state = Path(tmp) / "host-state" / "state.sqlite"
            state.parent.mkdir()
            store = StateStore.initialize(state, P.PROJECT_ID)
            self.assertTrue(import_seed(store, P._seed("legacy-deliverable", "work", 3))["ok"])
            store.close()
            before = hashlib.sha256(state.read_bytes()).hexdigest()
            result = install_repo(repo)
            self.assertTrue(result["ok"])
            self.assertEqual(policy_path.read_bytes(), policy_bytes)
            self.assertFalse(result["policy_created"])
            self.assertEqual(hashlib.sha256(state.read_bytes()).hexdigest(), before)
            store = StateStore(state)
            self.assertEqual(store.item("legacy-deliverable")["revision"], 3)
            store.close()
            ok, findings = doctor(repo)
            self.assertTrue(ok, findings)

    def test_invalid_existing_policy_is_not_overwritten(self):
        with tempfile.TemporaryDirectory(prefix="aegis-revision-test-") as tmp:
            repo = Path(tmp) / "consumer"
            repo.mkdir()
            policy_path = repo / POLICY_REL
            policy_path.parent.mkdir(parents=True)
            bad = {
                "schema": "aegis.revision-policy/1",
                "authority_source_patterns": ["^x$"],
                "rulings": {"mode": "deny"},
                "kinds": {"work": {"max": 99}},
            }
            policy_path.write_text(json.dumps(bad), encoding="utf-8")
            with self.assertRaises(InstallError):
                install_repo(repo)
            self.assertFalse((repo / "AGENTS.md").exists())
            self.assertFalse((repo / "CLAUDE.md").exists())
            self.assertEqual(json.loads(policy_path.read_text(encoding="utf-8")), bad)

    def test_duplicate_markers_abort_before_any_write(self):
        with tempfile.TemporaryDirectory(prefix="aegis-revision-test-") as tmp:
            repo = Path(tmp) / "consumer"
            repo.mkdir()
            content = RULE_BEGIN + "\nx\n" + RULE_END + "\n" + RULE_BEGIN + "\ny\n" + RULE_END
            (repo / "AGENTS.md").write_text(content, encoding="utf-8")
            with self.assertRaises(InstallError):
                install_repo(repo)
            self.assertEqual((repo / "AGENTS.md").read_text(encoding="utf-8"), content)
            self.assertFalse((repo / "CLAUDE.md").exists())
            self.assertFalse((repo / ".aegis").exists())
            with self.assertRaises(InstallError):
                merge_rule_text(RULE_END + "x" + RULE_BEGIN, "rule")
            with self.assertRaises(InstallError):
                merge_rule_text(RULE_BEGIN + "x", "rule")

    def test_doctor_detects_tampering_and_state_in_checkout(self):
        with tempfile.TemporaryDirectory(prefix="aegis-revision-test-") as tmp:
            repo = Path(tmp) / "consumer"
            repo.mkdir()
            install_repo(repo)
            core = repo / ".aegis/revision/aegis_revision/core.py"
            original = core.read_bytes()
            core.write_bytes(original + b"\n# tampered\n")
            ok, findings = doctor(repo)
            self.assertFalse(ok)
            self.assertTrue(any("installed file differs" in f for f in findings))
            core.write_bytes(original)
            agents = repo / "AGENTS.md"
            original_agents = agents.read_text(encoding="utf-8")
            agents.write_text(original_agents.replace("## Automatic revision enforcement", "## Automatic revision enforcement tampered"), encoding="utf-8")
            ok, findings = doctor(repo)
            self.assertFalse(ok)
            agents.write_text(original_agents, encoding="utf-8")
            (repo / ".aegis/revision/state.sqlite").write_bytes(b"x")
            ok, findings = doctor(repo)
            self.assertFalse(ok)
            self.assertTrue(any("inside the checkout" in f for f in findings))

    def test_authority_pattern_and_source_repository_guard(self):
        with tempfile.TemporaryDirectory(prefix="aegis-revision-test-") as tmp:
            repo = Path(tmp) / "consumer"
            repo.mkdir()
            pattern = r"^https://github\.com/acme/product/issues/[0-9]+#issuecomment-[0-9]+$"
            install_repo(repo, authority_regexes=[pattern])
            self.assertEqual(Policy.load(repo / POLICY_REL).authority_source_regexes, (pattern,))
            fake_library = Path(tmp) / "library"
            (fake_library / "tools" / "aegis_revision").mkdir(parents=True)
            (fake_library / "tools" / "aegis_revision" / "core.py").write_text("# marker", encoding="utf-8")
            (fake_library / "AGENTS.md").write_text("x", encoding="utf-8")
            (fake_library / ".claude" / "skills").mkdir(parents=True)
            (fake_library / "docs").mkdir()
            (fake_library / "docs" / "skills-catalog.md").write_text("x", encoding="utf-8")
            with self.assertRaises(InstallError):
                install_repo(fake_library)

    def test_standalone_skill_bundle_install_and_vendor_parity(self):
        with tempfile.TemporaryDirectory(prefix="aegis-revision-test-") as tmp:
            repo = Path(tmp) / "consumer"
            repo.mkdir()
            result = install_repo(repo, include_skill=True)
            self.assertTrue(result["ok"])
            self.assertTrue(result["skill_installed"])
            skill = repo / ".claude/skills/automatic-revision-enforcement"
            self.assertTrue((skill / "SKILL.md").is_file())
            self.assertTrue((skill / "scripts/run.py").is_file())
            self.assertTrue((skill / "scripts/_vendor/aegis_revision/core.py").is_file())
            manifest = json.loads((repo / ".aegis/revision/manifest.json").read_text(encoding="utf-8"))
            self.assertIn(".claude/skills/automatic-revision-enforcement/SKILL.md", manifest["files"])
            ok, findings = doctor(repo)
            self.assertTrue(ok, findings)
            # A later upgrade that omits the flag keeps the skill bundle.
            install_repo(repo)
            manifest2 = json.loads((repo / ".aegis/revision/manifest.json").read_text(encoding="utf-8"))
            self.assertIn(".claude/skills/automatic-revision-enforcement/SKILL.md", manifest2["files"])
            self.assertTrue((skill / "SKILL.md").is_file())
            # The bundled launcher runs from the installed skill copy.
            proc = subprocess.run(
                [sys.executable, "-B", str(skill / "scripts/run.py"), "--version"],
                capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout.strip(), __version__)
        # The vendored copy in the standalone bundle matches the source package.
        root = Path(__file__).resolve().parents[3]
        src = root / "tools" / "aegis_revision"
        vendor = src / "standalone" / "scripts" / "_vendor" / "aegis_revision"
        for path in sorted(src.iterdir()):
            if not path.is_file() or path.suffix not in {".py", ".md"}:
                continue
            with self.subTest(file=path.name):
                self.assertEqual(path.read_bytes(), (vendor / path.name).read_bytes())

    def test_doctor_reports_missing_install(self):
        with tempfile.TemporaryDirectory(prefix="aegis-revision-test-") as tmp:
            repo = Path(tmp) / "consumer"
            repo.mkdir()
            ok, findings = doctor(repo)
            self.assertFalse(ok)
            self.assertTrue(findings)


if __name__ == "__main__":
    unittest.main()
