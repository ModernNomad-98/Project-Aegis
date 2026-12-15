"""Source-library rule presence and host-registry tests."""

from __future__ import annotations

import unittest
from pathlib import Path

from tools.aegis_revision import hosts


ROOT = Path(__file__).resolve().parents[3]


class RuleAndRegistryTests(unittest.TestCase):
    def test_agents_md_contains_the_canonical_shared_rule(self):
        agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        rule = (ROOT / "tools" / "aegis_revision" / "shared-rule.md").read_text(encoding="utf-8").strip()
        self.assertEqual(agents.count("<!-- AEGIS-REVISION-RULE:BEGIN v1 -->"), 1)
        self.assertEqual(agents.count("<!-- AEGIS-REVISION-RULE:END -->"), 1)
        self.assertIn(rule, agents)
        self.assertIn("revision four is the stop and revision five is one counted", rule)
        self.assertIn("a plan may not pass revision five", rule)
        self.assertIn("The initial enforcement build is itself the deliverable", rule)
        self.assertNotIn("later plan revisions also need a verified scoped ruling", rule)

    def test_shipped_build_seed_is_importable(self):
        import json
        import tempfile

        from tools.aegis_revision.admin import import_seed
        from tools.aegis_revision.store import StateStore

        seed = json.loads(
            (ROOT / "docs" / "aegis-enforcement" / "aegis-automatic-revision-enforcement-seed.json").read_text(
                encoding="utf-8"
            )
        )
        with tempfile.TemporaryDirectory(prefix="aegis-revision-test-") as tmp:
            store = StateStore.initialize(Path(tmp) / "state.sqlite", seed["project_id"])
            result = import_seed(store, seed)
            self.assertTrue(result["ok"], result)
            self.assertEqual(store.item(seed["key"])["revision"], 1)
            self.assertEqual(store.project_id, "github.com/ModernNomad-98/Project-Aegis")
            store.close()

    def test_dsh_is_registered_unverified(self):
        row = hosts.describe("dsh-desktop")
        self.assertEqual(row["status"], "unverified")
        self.assertFalse(row["installed"])
        self.assertEqual(row["verified_routes"], [])
        self.assertEqual(hosts.describe("unknown-host")["status"], "unverified")
        self.assertEqual(hosts.describe("reference-adapter")["status"], "reference-only")
        self.assertTrue(hosts.HOSTS["dsh-desktop"]["runtime"].startswith("@deepseek-ai/dsh-desktop-runtime 0.2.2-rc.5"))


if __name__ == "__main__":
    unittest.main()
