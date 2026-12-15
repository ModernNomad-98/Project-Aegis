"""Policy, store, ruling verification and help one-shot tests."""

from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from tools.aegis_revision.help import (
    FileHelpTransport,
    HelpError,
    make_request,
    request_id_for,
    validate_help,
)
from tools.aegis_revision.policy import Policy, PolicyError, normalize_key
from tools.aegis_revision.ruling import (
    GithubRulingVerifier,
    RulingError,
    RulingExpectation,
    RulingVerifier,
    TrustedHostRulingVerifier,
    extract_ruling_block,
    parse_ruling_record,
)
from tools.aegis_revision.store import SCHEMA_VERSION, StateStore, StoreError


def policy_dict(**overrides):
    base = {
        "schema": "aegis.revision-policy/1",
        "authority_source_patterns": [r"^local:aegis-receipt:[0-9a-f]{16}$"],
        "rulings": {"mode": "deny"},
    }
    base.update(overrides)
    return base


class PolicyTests(unittest.TestCase):
    def test_defaults(self):
        p = Policy.default()
        self.assertEqual(p.kinds["work"].max_revision, 7)
        self.assertEqual(p.kinds["work"].continue_at, 5)
        self.assertEqual(p.kinds["work"].help_at, 5)
        self.assertEqual(p.kinds["plan"].max_revision, 5)
        self.assertEqual(p.kinds["plan"].reopen_at, 4)
        self.assertEqual(p.kinds["plan"].reopen_through, 5)
        self.assertIsNone(p.kinds["plan"].continue_at)
        self.assertTrue(p.kinds["ws7-spec"].frozen)
        self.assertEqual(p.kinds["ws7-strict"].max_revision, 4)
        self.assertEqual(p.kinds["ws7-strict"].help_at, 4)
        # No authority patterns means every activation is denied by default.
        self.assertFalse(p.authority_source_ok("https://github.com/owner/repo/issues/1#issuecomment-2"))

    def test_tightening_is_accepted(self):
        p = Policy.from_dict(
            policy_dict(
                kinds={
                    "work": {"max": 5, "continue_at": 4, "help_at": 4},
                    "plan": {"max": 5, "frozen": True},
                    "ws7-strict": {"max": 3, "help_at": 3},
                },
                frozen=["frozen-deliverable"],
                permit_ttl_seconds=120,
            )
        )
        self.assertEqual(p.kinds["work"].max_revision, 5)
        self.assertEqual(p.kinds["work"].continue_at, 4)
        self.assertEqual(p.kinds["work"].help_at, 4)
        self.assertTrue(p.kinds["plan"].frozen)
        self.assertEqual(p.kinds["ws7-strict"].max_revision, 3)
        self.assertIn("frozen-deliverable", p.frozen)
        self.assertEqual(p.permit_ttl_seconds, 120)

    def test_loosening_is_rejected(self):
        bad = [
            {"kinds": {"work": {"max": 8}}},
            {"kinds": {"work": {"continue_at": 6}}},
            {"kinds": {"work": {"help_at": 6}}},
            {"kinds": {"plan": {"max": 6}}},
            {"kinds": {"plan": {"reopen_through": 6}}},
            {"kinds": {"plan": {"continue_at": 5}}},
            {"kinds": {"ws7-spec": {"frozen": False}}},
            {"kinds": {"ws7-strict": {"max": 5}}},
            {"kinds": {"other": {"max": 1}}},
            {"unknown_field": 1},
            {"schema": "aegis.revision-policy/2"},
            {"authority_source_patterns": ["["]},
            {"authority_source_patterns": ["x" * 513]},
            {"permit_ttl_seconds": 1},
            {"rulings": {"mode": "github", "repository": "bad"}},
            {"rulings": {"mode": "maybe"}},
            {"frozen": ["Bad Key"]},
            {"kinds": {"work": {"max": 0}}},
            {"kinds": {"work": {"help_at": 2, "max": 1}}},
        ]
        for overrides in bad:
            with self.subTest(overrides=overrides):
                with self.assertRaises(PolicyError):
                    Policy.from_dict(policy_dict(**overrides))

    def test_normalize_key(self):
        self.assertEqual(normalize_key("valid-key_1.0"), "valid-key_1.0")
        for value in ["", " leading", "Upper", "a", "bad key", "x" * 129, 5, "trailing "]:
            with self.subTest(value=value):
                with self.assertRaises(PolicyError):
                    normalize_key(value)

    def test_github_ruling_policy_config_validation(self):
        p = Policy.from_dict(
            policy_dict(
                rulings={
                    "mode": "github",
                    "repository": "ModernNomad-98/Project-Aegis",
                    "inbox_issue": 1352,
                    "owner_login": "ModernNomad-98",
                }
            )
        )
        self.assertEqual(p.rulings["mode"], "github")


class StoreTests(unittest.TestCase):
    def test_missing_store_is_never_auto_created(self):
        with tempfile.TemporaryDirectory(prefix="aegis-revision-test-") as tmp:
            missing = Path(tmp) / "absent.sqlite"
            with self.assertRaises(StoreError) as caught:
                StateStore(missing)
            self.assertEqual(str(caught.exception), "NO_STORE")
            self.assertFalse(missing.exists())
            bad = Path(tmp) / "bad.sqlite"
            bad.write_bytes(b"not a sqlite database")
            with self.assertRaises(StoreError) as caught:
                StateStore(bad)
            self.assertEqual(str(caught.exception), "BAD_STORE")
            good = Path(tmp) / "good.sqlite"
            store = StateStore.initialize(good, "test-project")
            store.close()
            with self.assertRaises(StoreError) as caught:
                StateStore.initialize(good, "test-project")
            self.assertEqual(str(caught.exception), "STATE_EXISTS")

    def test_project_identity_is_required_and_immutable(self):
        with tempfile.TemporaryDirectory(prefix="aegis-revision-test-") as tmp:
            path = Path(tmp) / "state.sqlite"
            with self.assertRaises(StoreError) as caught:
                StateStore.initialize(path, "Bad Project")
            self.assertEqual(str(caught.exception), "BAD_PROJECT_ID")
            self.assertFalse(path.exists())
            store = StateStore.initialize(path, "github.com/acme/product")
            self.assertEqual(store.project_id, "github.com/acme/product")
            for sql in [
                "UPDATE meta SET value='other' WHERE key='project_id'",
                "DELETE FROM meta WHERE key='project_id'",
            ]:
                with self.subTest(sql=sql):
                    with self.assertRaises(sqlite3.IntegrityError):
                        with store.transaction() as conn:
                            conn.execute(sql)
            store.close()
            with self.assertRaises(StoreError):
                StateStore.initialize(path, "github.com/acme/product")

    def test_schema_version_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix="aegis-revision-test-") as tmp:
            path = Path(tmp) / "state.sqlite"
            conn = sqlite3.connect(path)
            conn.execute("CREATE TABLE x(y)")
            conn.execute(f"PRAGMA user_version={SCHEMA_VERSION + 1}")
            conn.commit()
            conn.close()
            with self.assertRaises(StoreError) as caught:
                StateStore(path)
            self.assertEqual(str(caught.exception), "BAD_STORE")

    def test_lineage_triggers(self):
        with tempfile.TemporaryDirectory(prefix="aegis-revision-test-") as tmp:
            store = StateStore.initialize(Path(tmp) / "state.sqlite", "test-project")
            with store.transaction() as conn:
                conn.execute(
                    "INSERT INTO items(key,kind,revision,frozen,active_revision,created_at,updated_at) "
                    "VALUES('lineage-item','work',2,0,NULL,1,1)"
                )
                conn.execute(
                    "INSERT INTO log(key,revision,dispatch_id,hash,kind,origin,source,limits_proof,"
                    "ruling_digest,recorded_at) VALUES('lineage-item',2,'dispatch-0001','h','work','direct','src','proof',NULL,1)"
                )
            for sql in [
                "UPDATE items SET revision=1 WHERE key='lineage-item'",
                "DELETE FROM items WHERE key='lineage-item'",
                "UPDATE log SET source='other'",
                "DELETE FROM log",
            ]:
                with self.subTest(sql=sql):
                    with self.assertRaises(sqlite3.IntegrityError):
                        with store.transaction() as conn:
                            conn.execute(sql)
            with store.transaction() as conn:
                conn.execute("UPDATE items SET revision=3 WHERE key='lineage-item'")
            self.assertEqual(store.item("lineage-item")["revision"], 3)
            store.close()


def _comment(comment_id=123, login="ModernNomad-98", issue=1352, repo="ModernNomad-98/Project-Aegis", block=None, body=None):
    if body is None:
        body = "Owner ruling. <aegis-revision-ruling>\n" + json.dumps(
            block or {"key": "deliverable-a", "action": "continue", "at": 5, "through": 6}
        ) + "\n</aegis-revision-ruling>"
    return {
        "id": comment_id,
        "user": {"login": login},
        "author_association": "OWNER",
        "issue_url": f"https://api.github.com/repos/{repo}/issues/{issue}",
        "html_url": f"https://github.com/{repo}/issues/{issue}#issuecomment-{comment_id}",
        "body": body,
        "created_at": "2026-12-15T10:00:00Z",
        "updated_at": "2026-12-15T10:00:00Z",
    }


class RulingTests(unittest.TestCase):
    def setUp(self):
        self.expected = RulingExpectation("deliverable-a", "continue", 5, 6, 7)
        self.raw = {"key": "deliverable-a", "action": "continue", "at": 5, "through": 6, "comment_id": 123}

    def verifier(self, comment, **kwargs):
        return GithubRulingVerifier(
            "ModernNomad-98/Project-Aegis", 1352, "ModernNomad-98",
            fetch=lambda repo, ident: comment, now=lambda: 2_000_000_000, **kwargs
        )

    def test_github_verifier_accepts_owner_scoped_ruling(self):
        verified = self.verifier(_comment()).verify(self.raw, self.expected)
        self.assertEqual(verified.through, 6)
        self.assertEqual(verified.source, "https://github.com/ModernNomad-98/Project-Aegis/issues/1352#issuecomment-123")
        self.assertIn("github:ModernNomad-98", verified.verified_by)

    def test_github_verifier_rejects_unverified_scope_and_identity(self):
        cases = [
            ("wrong login", _comment(login="attacker"), "RULING_UNAUTHORIZED"),
            ("wrong association", {**_comment(), "author_association": "CONTRIBUTOR"}, "RULING_UNAUTHORIZED"),
            ("wrong inbox", _comment(issue=999), "RULING_WRONG_INBOX"),
            ("wrong repo", _comment(repo="Other/Repo"), "RULING_WRONG_INBOX"),
            ("wrong id", {**_comment(), "id": 999}, "RULING_MISMATCH"),
            ("no block", _comment(body="no ruling here"), "RULING_MALFORMED"),
            ("two blocks", _comment(body="<aegis-revision-ruling>{}</aegis-revision-ruling><aegis-revision-ruling>{}</aegis-revision-ruling>"), "RULING_MALFORMED"),
            ("block mismatch", _comment(block={"key": "deliverable-a", "action": "continue", "at": 5, "through": 7}), "RULING_MISMATCH"),
        ]
        for name, comment, code in cases:
            with self.subTest(name=name):
                with self.assertRaises(RulingError) as caught:
                    self.verifier(comment).verify(self.raw, self.expected)
                self.assertEqual(caught.exception.code, code)

    def test_scope_checks(self):
        bad_expected = [
            RulingExpectation("other", "continue", 5, 6, 7),
            RulingExpectation("deliverable-a", "reopen", 5, 6, 7),
            RulingExpectation("deliverable-a", "continue", 4, 6, 7),
            RulingExpectation("deliverable-a", "continue", 5, 7, 7),
            RulingExpectation("deliverable-a", "continue", 5, 6, 5),
        ]
        for expected in bad_expected:
            with self.subTest(expected=expected):
                with self.assertRaises(RulingError):
                    parse_ruling_record(self.raw, expected)

    def test_staleness_and_unavailable_fetch(self):
        with self.assertRaises(RulingError) as caught:
            self.verifier(_comment(), max_age_seconds=1).verify(self.raw, self.expected)
        self.assertEqual(caught.exception.code, "RULING_STALE")

        def unavailable(repo, ident):
            raise RulingError("RULING_UNAVAILABLE")

        v = GithubRulingVerifier("a/b", 1, "owner", fetch=unavailable)
        with self.assertRaises(RulingError) as caught:
            v.verify({**self.raw}, RulingExpectation("deliverable-a", "continue", 5, 5, 7))
        self.assertEqual(caught.exception.code, "RULING_UNAVAILABLE")

    def test_default_verifier_denies(self):
        with self.assertRaises(RulingError) as caught:
            RulingVerifier().verify(self.raw, self.expected)
        self.assertEqual(caught.exception.code, "RULING_UNVERIFIED")

    def test_host_verifier_requires_digest_identity_freshness_and_source(self):
        import hashlib

        identity = "host/route"
        source = "local://private-ruling-1"
        scope = {"key": "deliverable-a", "action": "continue", "at": 5, "through": 6}
        digest = hashlib.sha256(
            json.dumps({"record": scope, "source": source, "verified_by": identity}, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        raw = {**scope, "source": source, "verified_by": identity, "verified_at": 950, "digest": digest}
        v = TrustedHostRulingVerifier(identity, source_re=r"^local://", now=lambda: 1000, max_age_seconds=100)
        verified = v.verify(raw, self.expected)
        self.assertEqual(verified.key, "deliverable-a")
        for mutation in [
            {"digest": "0" * 64},
            {"verified_by": "other/route"},
            {"verified_at": 1},
            {"verified_at": 2000},
            {"source": "https://public.example/x"},
        ]:
            with self.subTest(mutation=mutation):
                with self.assertRaises(RulingError):
                    TrustedHostRulingVerifier(identity, source_re=r"^local://", now=lambda: 1000, max_age_seconds=100).verify(
                        {**raw, **mutation}, self.expected
                    )
        with self.assertRaises(RulingError):
            TrustedHostRulingVerifier(identity, source_re=r"^local://", now=lambda: 99_999).verify(raw, self.expected)

    def test_block_parser(self):
        block = extract_ruling_block("x<aegis-revision-ruling>{\"key\":\"k\",\"action\":\"continue\",\"at\":5,\"through\":6}</aegis-revision-ruling>y")
        self.assertEqual(block["through"], 6)
        for body in ["", "<aegis-revision-ruling>{}</aegis-revision-ruling>", "<aegis-revision-ruling>notjson</aegis-revision-ruling>"]:
            with self.assertRaises(RulingError):
                extract_ruling_block(body)


class HelpTests(unittest.TestCase):
    DETAILS = {
        "blocker": "the blocker",
        "cause": "the cause",
        "batch_correction": "the batched correction",
        "test": "the verification test",
    }

    def test_validation_accepts_only_four_bounded_fields(self):
        clean = validate_help({k: "  " + v + "  " for k, v in self.DETAILS.items()})
        self.assertEqual(clean["blocker"], "the blocker")
        for bad in [
            None,
            {},
            {**self.DETAILS, "extra": "private"},
            {**self.DETAILS, "blocker": ""},
            {**self.DETAILS, "blocker": "x" * 2001},
            {**self.DETAILS, "cause": "bad\x00value"},
            {k: 1 for k in self.DETAILS},
        ]:
            with self.subTest(bad=bad):
                with self.assertRaises(HelpError):
                    validate_help(bad)

    def test_file_transport_is_one_shot_and_deterministic(self):
        with tempfile.TemporaryDirectory(prefix="aegis-revision-test-") as tmp:
            transport = FileHelpTransport(tmp)
            req = make_request("deliverable-a", "work", 5, self.DETAILS, created_at=100)
            req2 = make_request("deliverable-a", "work", 5, self.DETAILS, created_at=999)
            self.assertEqual(req.to_bytes(), req2.to_bytes())
            self.assertNotIn("created_at", req.to_json())
            self.assertEqual(req.request_id, request_id_for("deliverable-a", 5))
            anchor1 = transport.send(req)
            anchor2 = transport.send(req2)
            self.assertEqual(anchor1, anchor2)
            files = list(Path(tmp).iterdir())
            self.assertEqual(len(files), 1)
            self.assertIn(req.request_id, files[0].name)
            conflict = make_request("deliverable-a", "work", 5, {**self.DETAILS, "blocker": "different"}, created_at=100)
            with self.assertRaises(HelpError) as caught:
                transport.send(conflict)
            self.assertEqual(caught.exception.code, "HELP_CONFLICT")
            with self.assertRaises(HelpError):
                FileHelpTransport(Path(tmp) / "missing")


if __name__ == "__main__":
    unittest.main()
