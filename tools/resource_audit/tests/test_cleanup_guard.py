"""Acceptance tests for AEGIS-DESTRUCTIVE-CLEANUP-001 (cleanup_guard).

Every Docker/Supabase interaction goes through FakeEngine: no test starts a
real container engine or the Supabase CLI.
"""

import contextlib
import csv
import dataclasses
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import permit_support
import windows_acl_support

ROOT = Path(__file__).resolve().parents[1]
CHECKOUT = ROOT.parents[1]
MODULE = ROOT / "cleanup_guard.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures"

_spec = importlib.util.spec_from_file_location("cleanup_guard", MODULE)
cg = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = cg
_spec.loader.exec_module(cg)

NOW = datetime(2026, 12, 9, 18, 0, tzinfo=timezone.utc)
TARGET = "waypoint-pm-563-p16qa"
POLICY = cg.Policy("waypoint-pm", "563-p16qa")
CONFIG_POLICY = cg.Policy("waypoint-pm", "563-p16qa", "repo-default")

_REAL_URLOPEN = cg.urllib.request.urlopen
_REAL_GITHUB_FETCHER = cg.github_issuer_fetcher


def _blocked_urlopen(*args, **kwargs):
    raise AssertionError("a test attempted a real network fetch")


_ORIGINAL_TEST_HOOKS = {}


def _require_non_root_lane_fixture(case: str) -> None:
    """Fail with an explicit UNRUN reason when uid 0 defeats the fixture.

    POSIX fixtures are owned by the account running the tests. As uid 0 that
    account is the coordinator, so the guard's lane-owned denial cannot be
    exercised; the six owner/ACL cases must say that instead of failing with a
    misleading assertion.
    """
    geteuid = getattr(os, "geteuid", None)
    if geteuid is not None and geteuid() == 0:
        raise AssertionError(
            f"UNRUN: {case}: running as uid 0 makes POSIX fixtures "
            "coordinator-owned, so the lane-owned denial cannot be exercised"
        )


def setUpModule():
    # Belt and braces: every test injects a fake issuer fetcher, and a test
    # that forgets one must not reach the network. The production-fetcher test
    # patches this function locally.
    cg.urllib.request.urlopen = _blocked_urlopen
    # Disposable trust store, anchor key and state roots for the suite. The
    # dedicated B1/B2 tests temporarily restore the production functions to
    # prove the fail-closed paths.
    _ORIGINAL_TEST_HOOKS.update(
        {
            "default_coordinator_keys_path": cg.default_coordinator_keys_path,
            "load_trusted_store": cg.load_trusted_store,
            "default_anchor_key_path": cg.default_anchor_key_path,
            "anchor_key_errors": cg.anchor_key_errors,
            "default_anchor_dir": cg.default_anchor_dir,
            "anchor_path_errors": cg.anchor_path_errors,
            "coordinator_dir_errors": cg.coordinator_dir_errors,
            "state_root_errors": cg.state_root_errors,
            "default_state_root": cg.default_state_root,
        }
    )
    cg.default_state_root = lambda checkout=None: Path(
        tempfile.mkdtemp(prefix="aegis-cleanup-v55-state-")
    )
    cg.default_coordinator_keys_path = lambda: permit_support.TRUST_STORE
    cg.load_trusted_store = lambda checkout=None: permit_support.TRUSTED_KEYS
    cg.default_anchor_key_path = lambda: permit_support.ANCHOR_KEY
    cg.anchor_key_errors = lambda path: []
    cg.default_anchor_dir = lambda: permit_support.ANCHOR_DIR
    cg.anchor_path_errors = lambda path: []
    cg.coordinator_dir_errors = lambda path: []
    cg.state_root_errors = lambda path: []
    cg._ALLOW_TEST_STATE_ROOT = True


def tearDownModule():
    cg.urllib.request.urlopen = _REAL_URLOPEN
    for name, value in _ORIGINAL_TEST_HOOKS.items():
        setattr(cg, name, value)
    cg._ALLOW_TEST_STATE_ROOT = False


def fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


BINDING_FIELDS = ("permit_id", "target", "resources", "volumes")


def binding_text(permit_obj, **overrides):
    """A comment binding block built independently of the production renderer."""

    values = {
        "permit_id": permit_obj.permit_id,
        "target": permit_obj.target,
        "resources": ", ".join(permit_obj.resources),
        "volumes": "true" if permit_obj.volumes else "false",
    }
    values.update(overrides)
    return "\n".join(
        [cg.PERMIT_BINDING_MARKER]
        + [f"{field}: {values[field]}" for field in BINDING_FIELDS]
    )


def permit(name="permit_lane.json", **overrides):
    overrides.setdefault("checkout", str(CHECKOUT))
    loaded = permit_support.signed_permit(cg, name, **overrides)
    fake_issuer.body = cg.permit_binding_block(loaded)
    return loaded


def re_sign(permit_obj):
    """Re-sign a deliberately modified permit with the disposable test key."""

    loaded = permit_obj.sign(permit_support.TEST_SEED)
    fake_issuer.body = cg.permit_binding_block(loaded)
    return loaded


def permit_with(name="permit_lane.json", **changes):
    loaded = re_sign(dataclasses.replace(permit(name), **changes))
    return loaded


ISSUER_CALLS: list[str] = []


def issuer_comment(
    comment_id=7564937071,
    login="ModernNomad-98",
    repo="ModernNomad-98/Project-Aegis",
    number=910,
    body=None,
):
    """A GitHub issue-comment payload shaped like the REST API response."""

    return {
        "id": comment_id,
        "user": {"login": login},
        "repository_url": "https://api.github.com/repos/" + repo,
        "html_url": (
            "https://github.com/" + repo + "/issues/" + str(number)
            + "#issuecomment-" + str(comment_id)
        ),
        "issue_url": (
            "https://api.github.com/repos/" + repo + "/issues/" + str(number)
        ),
        "body": fake_issuer.body if body is None else body,
    }


class FakeIssuer:
    """Injected fetcher whose body is set to the permit under test."""

    def __init__(self):
        self.body = ""

    def __call__(self, url):
        ISSUER_CALLS.append(url)
        return issuer_comment(body=self.body)


fake_issuer = FakeIssuer()


def _state_for(checkout):
    """A sibling trusted state root: outside the checkout and disposable."""

    path = Path(checkout)
    return path.parent / (path.name + "-aegis-state")


def init_ledger(ledger, *, origin="test"):
    """Initialize the fixed coordinator anchor for a disposable test ledger."""

    ledger = Path(ledger)
    ledger.parent.mkdir(parents=True, exist_ok=True)
    if not cg.anchor_path(ledger).exists():
        cg.initialize_ledger_anchor(
            ledger,
            origin=origin,
            expect_rows=len(cg.read_ledger(ledger)),
            allow_empty_genesis=True,
            now=NOW,
        )


def make_guard(active, executor=None, issuer_fetcher=fake_issuer, **kwargs):
    """A Guard with a fake issuer fetcher, so tests never reach the network."""

    if kwargs.get("checkout") is not None:
        if "state_dir" not in kwargs:
            kwargs["state_dir"] = _state_for(kwargs["checkout"])
        state = Path(kwargs["state_dir"])
        state.mkdir(parents=True, exist_ok=True)
        try:
            ledger = _default_ledger_path(kwargs["checkout"], state)
        except cg.PermitError:
            # Tests that deliberately use an invalid root assert the guard's
            # denial; do not mask it with test setup.
            ledger = None
        if ledger is not None:
            init_ledger(ledger)
    return cg.Guard(
        active,
        executor if executor is not None else active.execute,
        now=lambda: NOW,
        issuer_fetcher=issuer_fetcher,
        **kwargs,
    )


# Tests that call cg.default_ledger_path(checkout) without a state root get the
# same disposable sibling root the guard uses, never the host's real state
# directory. The production resolver is unchanged.
_default_ledger_path = cg.default_ledger_path


def _isolated_default_ledger_path(checkout, state_dir=None):
    state = Path(state_dir) if state_dir is not None else _state_for(checkout)
    state.mkdir(parents=True, exist_ok=True)
    return _default_ledger_path(checkout, state)


cg.default_ledger_path = _isolated_default_ledger_path


class FakeEngine:
    """An in-memory Docker engine. Inventory reads and execution never leave it."""

    def __init__(self, rows, remove=()):
        self.containers = [dict(row) for row in rows if row.get("kind") == "container"]
        self.volumes = [dict(row) for row in rows if row.get("kind") == "volume"]
        self.remove = set(remove)
        self.inventory_calls = []
        self.execute_calls = []

    def _volume_detail(self, name):
        for row in self.volumes:
            if name in (row.get("Name"), row.get("name"), row.get("id")):
                created = (
                    row.get("CreatedAt")
                    or row.get("created_at")
                    or "2026-12-09T00:00:00Z"
                )
                return {
                    "CreatedAt": created,
                    "Driver": row.get("Driver") or row.get("driver") or "local",
                    "Labels": row.get("Labels") or row.get("labels") or {},
                    "Mountpoint": "/var/lib/docker/volumes/" + name + "/_data",
                    "Name": name,
                    "Options": None,
                    "Scope": "local",
                }
        return None

    def __call__(self, argv):
        argv = list(argv)
        self.inventory_calls.append(argv)
        if argv[:2] == ["docker", "ps"]:
            rows = self.containers
        elif argv[:3] == ["docker", "volume", "ls"]:
            rows = self.volumes
        elif argv[:3] == ["docker", "volume", "inspect"]:
            detail = self._volume_detail(argv[3])
            if detail is None:
                raise AssertionError("unexpected volume inspect: " + " ".join(argv))
            return json.dumps([detail])
        else:
            raise AssertionError("unexpected inventory command: " + " ".join(argv))
        return "\n".join(json.dumps(row) for row in rows)

    def execute(self, argv):
        self.execute_calls.append(list(argv))
        self.containers = [row for row in self.containers if row["id"] not in self.remove]
        self.volumes = [row for row in self.volumes if row["id"] not in self.remove]
        return 0


def engine(*names, **kwargs):
    rows = []
    for name in names:
        rows.extend(fixture(name))
    return FakeEngine(rows, **kwargs)


def build(rows_name, policy=POLICY):
    return cg.build_inventory(fixture(rows_name), TARGET, policy)


class AcceptanceCases(unittest.TestCase):
    """The seven owner acceptance cases, in order."""

    def check(self, command, permit_obj=None, policy=POLICY, engine_obj=None):
        active = engine_obj or engine("inventory_lane.json")
        verdict = make_guard(active).check(
            command, permit_obj or permit(), policy
        )
        return verdict, active

    def test_case_1_no_project_id_is_denied(self):
        verdict, active = self.check("supabase stop --workdir . --no-backup")
        self.assertFalse(verdict.allowed)
        self.assertIn("no explicit --project-id", " | ".join(verdict.reasons))
        self.assertIn("config.toml", " | ".join(verdict.reasons))
        self.assertFalse(verdict.stop_allowed)
        self.assertEqual(active.execute_calls, [])

    def test_case_2_repo_default_project_id_is_denied(self):
        verdict, active = self.check("supabase stop --project-id repo-default --no-backup")
        self.assertFalse(verdict.allowed)
        self.assertIn("does not match the approved prefix", " | ".join(verdict.reasons))
        self.assertEqual(active.execute_calls, [])

    def test_case_3_all_is_denied(self):
        verdict, active = self.check(
            "supabase stop --project-id " + TARGET + " --all"
        )
        self.assertFalse(verdict.allowed)
        self.assertIn("--all is prohibited", " | ".join(verdict.reasons))
        self.assertEqual(active.execute_calls, [])

    def test_case_4_stop_allowed_but_volume_deletion_denied(self):
        verdict, active = self.check(
            "supabase stop --project-id " + TARGET + " --no-backup"
        )
        self.assertFalse(verdict.allowed)
        self.assertTrue(verdict.stop_allowed)
        self.assertFalse(verdict.volume_deletion_allowed)
        self.assertIn(
            "volume deletion requires permit.volumes=true",
            " | ".join(verdict.reasons),
        )

        stop_only, _ = self.check("supabase stop --project-id " + TARGET)
        self.assertTrue(stop_only.allowed)
        self.assertTrue(stop_only.stop_allowed)
        self.assertFalse(stop_only.volume_deletion_allowed)
        self.assertEqual(active.execute_calls, [])

    def test_case_5_volume_absent_from_inventory_is_denied(self):
        missing = permit(resources=["vol-absent"], volumes=True)
        verdict, active = self.check("docker volume rm vol-absent", missing)
        self.assertFalse(verdict.allowed)
        self.assertIn("absent from the pre-cleanup inventory", " | ".join(verdict.reasons))
        self.assertEqual(active.execute_calls, [])

    def test_case_6_valid_lane_cleanup_with_permit_and_proof_is_allowed(self):
        active = engine("inventory_lane.json", remove={"aaaaaaaaaaaa"})
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            ledger = cg.default_ledger_path(checkout)
            result = make_guard(active, checkout=checkout).run(
                "docker rm aaaaaaaaaaaa",
                permit("permit_container.json", checkout=checkout),
                POLICY,
                ledger_path=ledger,
            )
            self.assertTrue(result.allowed)
            self.assertTrue(result.executed)
            self.assertEqual(result.exit_code, 0)
            self.assertEqual(result.diff.disappeared, ("aaaaaaaaaaaa",))
            self.assertEqual(result.diff.errors, ())
            records = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(
                [record["action"] for record in records],
                ["permit-use", "cleanup-run"],
            )
            self.assertEqual(records[0]["status"], "consumed")
            self.assertEqual(records[0]["permit_id"], "CP-TEST-CONTAINER")
            self.assertTrue(records[0]["nonce"])
            self.assertEqual(records[1]["status"], "proved")
            self.assertEqual(records[1]["disappeared"], ["aaaaaaaaaaaa"])
            self.assertEqual(records[1]["declared_resources"], ["aaaaaaaaaaaa"])

    def test_case_7_config_default_is_not_used_when_explicit_lane_id_is_permitted(self):
        active = engine(
            "inventory_lane.json",
            remove={"aaaaaaaaaaaa", "bbbbbbbbbbbb", "vol-lane-1"},
        )
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            ledger = cg.default_ledger_path(checkout)
            result = make_guard(active, checkout=checkout).run(
                "supabase stop --project-id " + TARGET + " --no-backup",
                permit("permit_lane_volumes.json", checkout=checkout),
                CONFIG_POLICY,
                ledger_path=ledger,
            )
            self.assertTrue(result.allowed)
            self.assertEqual(result.verdict.plan.project_id, TARGET)
            self.assertEqual(
                set(result.diff.disappeared),
                {"aaaaaaaaaaaa", "bbbbbbbbbbbb", "vol-lane-1"},
            )

        missing_id, _ = self.check(
            "supabase stop --workdir . --no-backup",
            permit("permit_lane_volumes.json"),
            policy=CONFIG_POLICY,
        )
        self.assertFalse(missing_id.allowed)
        self.assertIn("config.toml", " | ".join(missing_id.reasons))

        mismatch, _ = self.check(
            "supabase stop --project-id " + TARGET + " --no-backup",
            permit("permit_lane_volumes.json"),
            policy=CONFIG_POLICY,
            engine_obj=engine("inventory_foreign.json"),
        )
        self.assertFalse(mismatch.allowed)
        self.assertIn("foreign", " | ".join(mismatch.reasons).lower())


class FixtureCases(unittest.TestCase):
    def test_foreign_object_denies_cleanup(self):
        active = engine("inventory_foreign.json")
        verdict = make_guard(active).check(
            "docker rm aaaaaaaaaaaa", permit("permit_container.json"), POLICY
        )
        self.assertFalse(verdict.allowed)
        self.assertIn("foreign", " | ".join(verdict.reasons).lower())

    def test_unknown_object_denies_cleanup(self):
        active = engine("inventory_unknown.json")
        verdict = make_guard(active).check(
            "docker rm aaaaaaaaaaaa", permit("permit_container.json"), POLICY
        )
        self.assertFalse(verdict.allowed)
        self.assertIn("unknown", " | ".join(verdict.reasons).lower())

    def test_shared_object_denies_cleanup(self):
        active = engine("inventory_shared.json")
        verdict = make_guard(active).check(
            "docker rm aaaaaaaaaaaa", permit("permit_container.json"), POLICY
        )
        self.assertFalse(verdict.allowed)
        self.assertIn("shared", " | ".join(verdict.reasons).lower())

    def test_changed_object_denies_proof(self):
        before = build("inventory_changed_before.json")
        after = build("inventory_changed_after.json")
        diff = cg.compare_snapshots(
            before,
            after,
            permit("permit_container.json", resources=["ffffffffffff"]),
            False,
        )
        self.assertFalse(diff.ok)
        self.assertEqual(diff.changed, ("ffffffffffff",))
        self.assertIn("identity changed", " | ".join(diff.errors))

    def test_lane_inventory_statuses(self):
        resources = build("inventory_lane.json")
        self.assertEqual(
            [(resource.id, resource.status) for resource in resources],
            [
                ("aaaaaaaaaaaa", "owned"),
                ("bbbbbbbbbbbb", "owned"),
                ("vol-lane-1", "owned"),
            ],
        )

    def test_hard_denials_do_not_need_a_permit_to_be_read(self):
        active = engine("inventory_lane.json")
        guard = make_guard(active)
        for command in (
            "docker system prune -a --volumes",
            "docker volume prune",
            "docker volume rm *",
            "docker rm -a",
        ):
            verdict = guard.check(command, permit(), POLICY)
            self.assertFalse(verdict.allowed, command)
        self.assertEqual(active.execute_calls, [])

    def test_expired_permit_denies(self):
        expired = permit("permit_container.json", expiry="2026-12-09T17:00:00Z")
        active = engine("inventory_lane.json")
        verdict = make_guard(active).check(
            "docker rm aaaaaaaaaaaa", expired, POLICY
        )
        self.assertFalse(verdict.allowed)
        self.assertIn("permit expired", " | ".join(verdict.reasons))

    def test_lane_approver_is_not_the_coordinator(self):
        bad = permit("permit_container.json", approver="lane")
        active = engine("inventory_lane.json")
        verdict = make_guard(active).check(
            "docker rm aaaaaaaaaaaa", bad, POLICY
        )
        self.assertFalse(verdict.allowed)
        self.assertIn("approver names the lane", " | ".join(verdict.reasons))

    def test_snapshot_round_trip(self):
        resources = build("inventory_lane.json")
        with tempfile.TemporaryDirectory() as tmp:
            path = cg.write_snapshot(Path(tmp) / "before.json", resources)
            loaded = cg.read_snapshot(path)
            self.assertEqual(
                [resource.identity() for resource in resources],
                [resource.identity() for resource in loaded],
            )

    def test_config_default_is_read_only_for_detection(self):
        self.assertEqual(
            cg.read_config_default(FIXTURES / "config.toml"), "repo-default"
        )
        config_policy = cg.Policy(
            "waypoint-pm", "563-p16qa", config_default="repo-default"
        )
        self.assertFalse(cg.target_matches("repo-default", config_policy))
        self.assertTrue(cg.target_matches(TARGET, config_policy))

    def test_container_name_is_not_an_exact_id(self):
        active = engine("inventory_lane.json")
        verdict = make_guard(active).check(
            "docker rm waypoint-pm-563-p16qa-db",
            permit(resources=["waypoint-pm-563-p16qa-db"]),
            POLICY,
        )
        self.assertFalse(verdict.allowed)
        self.assertIn("not an exact container ID", " | ".join(verdict.reasons))

    def test_volume_removal_needs_a_volumes_permit_and_exact_id(self):
        active = engine("inventory_lane.json", remove={"vol-lane-1"})
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            result = make_guard(active, checkout=checkout).run(
                "docker volume rm vol-lane-1",
                permit(resources=["vol-lane-1"], volumes=True, checkout=checkout),
                POLICY,
                ledger_path=cg.default_ledger_path(checkout),
            )
        self.assertTrue(result.allowed)
        self.assertEqual(result.diff.disappeared, ("vol-lane-1",))

        denied = make_guard(active).check(
            "docker volume rm vol-lane-1",
            permit(resources=["vol-lane-1"], volumes=False),
            POLICY,
        )
        self.assertFalse(denied.allowed)
        self.assertIn(
            "volume deletion requires permit.volumes=true",
            " | ".join(denied.reasons),
        )


class LabelRequirementCases(unittest.TestCase):
    """B2: only the three required labels make a row owned and deletable."""

    PARTIAL_CASES = (
        ("inventory_labels_project_lane.json", "e11111111111"),
        ("inventory_labels_no_owner.json", "e33333333333"),
        ("inventory_labels_no_item.json", "e44444444444"),
    )

    def test_full_required_labels_are_owned(self):
        resources = build("inventory_labels_full.json")
        self.assertEqual(
            [(resource.id, resource.status) for resource in resources],
            [("e22222222222", "owned")],
        )

    def test_partial_labels_are_unknown(self):
        for fixture_name, resource_id in self.PARTIAL_CASES:
            with self.subTest(fixture=fixture_name):
                resources = build(fixture_name)
                self.assertEqual(
                    [(resource.id, resource.status) for resource in resources],
                    [(resource_id, "unknown")],
                )

    def test_partial_labels_deny_cleanup_and_execution(self):
        for fixture_name, resource_id in self.PARTIAL_CASES:
            with self.subTest(fixture=fixture_name):
                active = engine(fixture_name, remove={resource_id})
                guard = make_guard(active)
                command = "docker rm " + resource_id
                denied = guard.check(
                    command, permit(resources=[resource_id]), POLICY
                )
                self.assertFalse(denied.allowed)
                self.assertIn("unknown", " | ".join(denied.reasons).lower())
                result = guard.run(
                    command, permit(resources=[resource_id]), POLICY
                )
                self.assertFalse(result.allowed)
                self.assertFalse(result.executed)
                self.assertEqual(active.execute_calls, [])

    def test_full_required_labels_allow_execution(self):
        active = engine("inventory_labels_full.json", remove={"e22222222222"})
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            guard = make_guard(active, checkout=checkout)
            result = guard.run(
                "docker rm e22222222222",
                permit(resources=["e22222222222"], checkout=checkout),
                POLICY,
                ledger_path=cg.default_ledger_path(checkout),
            )
        self.assertTrue(result.allowed)
        self.assertTrue(result.executed)
        self.assertEqual(result.diff.disappeared, ("e22222222222",))

    def test_unlabelled_rows_are_unknown_and_retained(self):
        resources = build("inventory_unlabelled.json")
        self.assertEqual(
            [(resource.id, resource.status) for resource in resources],
            [
                ("aaaaaaaaaaaa", "owned"),
                ("bbbbbbbbbbbb", "unknown"),
                ("vol-lane-1", "unknown"),
            ],
        )
        self.assertEqual(cg.ALLOWED_STATUSES, frozenset({"owned"}))
        active = engine(
            "inventory_unlabelled.json",
            remove={"aaaaaaaaaaaa", "bbbbbbbbbbbb", "vol-lane-1"},
        )
        guard = make_guard(active)
        command = "supabase stop --project-id " + TARGET + " --no-backup"
        denied = guard.check(command, permit("permit_lane_volumes.json"), POLICY)
        self.assertFalse(denied.allowed)
        self.assertIn("unknown", " | ".join(denied.reasons).lower())
        result = guard.run(command, permit("permit_lane_volumes.json"), POLICY)
        self.assertFalse(result.allowed)
        self.assertFalse(result.executed)
        self.assertEqual(active.execute_calls, [])


class HardDenialCases(unittest.TestCase):
    """B3/B4: prune and --remove-orphans deny even with a valid permit."""

    def test_supabase_stop_prune_is_denied_with_or_without_volumes(self):
        active = engine(
            "inventory_lane.json",
            remove={"aaaaaaaaaaaa", "bbbbbbbbbbbb", "vol-lane-1"},
        )
        guard = make_guard(active)
        command = "supabase stop --project-id " + TARGET + " --prune"
        for permit_name in ("permit_lane.json", "permit_lane_volumes.json"):
            with self.subTest(permit=permit_name):
                verdict = guard.check(command, permit(permit_name), POLICY)
                self.assertFalse(verdict.allowed)
                self.assertFalse(verdict.stop_allowed)
                self.assertIn("prune", " | ".join(verdict.reasons).lower())
        result = guard.run(command, permit("permit_lane_volumes.json"), POLICY)
        self.assertFalse(result.allowed)
        self.assertFalse(result.executed)
        self.assertEqual(active.execute_calls, [])
        self.assertTrue(cg.classify_command(command).prune)

    def test_compose_down_remove_orphans_is_denied(self):
        commands = (
            "docker compose --project-name " + TARGET + " down --remove-orphans",
            "docker compose -p " + TARGET + " down --remove-orphans=true",
            "docker compose -p " + TARGET + " down --volumes --remove-orphans",
        )
        for command in commands:
            with self.subTest(command=command):
                active = engine(
                    "inventory_lane.json",
                    remove={"aaaaaaaaaaaa", "bbbbbbbbbbbb", "vol-lane-1"},
                )
                guard = make_guard(active)
                verdict = guard.check(
                    command, permit("permit_lane_volumes.json"), POLICY
                )
                self.assertFalse(verdict.allowed)
                self.assertIn(
                    "remove-orphans", " | ".join(verdict.reasons).lower()
                )
                result = guard.run(
                    command, permit("permit_lane_volumes.json"), POLICY
                )
                self.assertFalse(result.allowed)
                self.assertFalse(result.executed)
                self.assertEqual(active.execute_calls, [])
                self.assertTrue(cg.classify_command(command).remove_orphans)

    def test_compose_down_without_remove_orphans_stays_allowed(self):
        active = engine(
            "inventory_lane.json",
            remove={"aaaaaaaaaaaa", "bbbbbbbbbbbb", "vol-lane-1"},
        )
        guard = make_guard(active)
        verdict = guard.check(
            "docker compose -p " + TARGET + " down",
            permit("permit_lane_volumes.json"),
            POLICY,
        )
        self.assertTrue(verdict.allowed, verdict.reasons)


class LedgerAndCliCases(unittest.TestCase):
    def test_ledger_appends_denied_then_proved(self):
        active = engine("inventory_lane.json", remove={"aaaaaaaaaaaa"})
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            ledger = cg.default_ledger_path(checkout)
            guard = make_guard(active, checkout=checkout)
            guard.run(
                "supabase stop --workdir . --no-backup",
                permit(checkout=checkout),
                POLICY,
                ledger_path=ledger,
            )
            guard.run(
                "docker rm aaaaaaaaaaaa",
                permit("permit_container.json", checkout=checkout),
                POLICY,
                ledger_path=ledger,
            )
            records = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(
            [record["status"] for record in records],
            ["denied", "consumed", "proved"],
        )
        self.assertEqual(records[0]["rule_id"], cg.RULE_ID)
        self.assertEqual(records[1]["action"], "permit-use")
        self.assertEqual(records[2]["disappeared"], ["aaaaaaaaaaaa"])

    def test_cli_inventory_is_read_only_and_reports_resources(self):
        active = engine("inventory_lane.json")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = cg.main(
                [
                    "inventory",
                    "--target", TARGET,
                    "--prefix", "waypoint-pm",
                    "--lane", "563-p16qa",
                    "--checkout", str(CHECKOUT),
                ],
                runner=active,
                now=NOW,
            )
        self.assertEqual(code, 0)
        payload = json.loads(output.getvalue())
        self.assertEqual(payload["rule_id"], cg.RULE_ID)
        self.assertEqual(len(payload["resources"]), 3)
        self.assertEqual(active.execute_calls, [])

    def test_cli_permit_writes_an_explicit_boolean(self):
        active = engine("inventory_lane.json")
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / "permit.json"
            errors = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(errors):
                code = cg.main(
                    [
                        "permit",
                        "--target", TARGET,
                        "--resources", "aaaaaaaaaaaa",
                        "--no-volumes",
                        "--checkout", str(CHECKOUT),
                        "--issuer-login", "ModernNomad-98",
                        "--issuer-record-url",
                        "https://github.com/ModernNomad-98/Project-Aegis/issues/910#issuecomment-7564937071",
                        "--expiry", "2026-12-09T20:00:00Z",
                        "--prefix", "waypoint-pm",
                        "--lane", "563-p16qa",
                        "--signing-key-file", str(permit_support.SEED_FILE),
                        "--out", str(destination),
                    ],
                    runner=active,
                    now=NOW,
                )
            self.assertEqual(code, 0)
            payload = json.loads(destination.read_text(encoding="utf-8"))
            self.assertIs(payload["volumes"], False)
            self.assertEqual(payload["target"], TARGET)
            self.assertEqual(payload["schema"], cg.PERMIT_SCHEMA)
            self.assertIs(payload["one_use"], True)
            self.assertEqual(payload["scope"]["checkout"], str(CHECKOUT))
            self.assertEqual(payload["issuer"]["record_id"], 7564937071)
            self.assertIn(cg.PERMIT_BINDING_MARKER, errors.getvalue())
            self.assertIn(
                "permit_id: CP-20261209T180000Z", errors.getvalue()
            )
            self.assertIn("resources: aaaaaaaaaaaa", errors.getvalue())
            self.assertIn("volumes: false", errors.getvalue())

    def test_cli_audit_is_read_only_and_accepts_only_named_disappearance(self):
        before = build("inventory_lane.json")
        after = tuple(resource for resource in before if resource.id != "aaaaaaaaaaaa")
        with tempfile.TemporaryDirectory() as tmp:
            before_path = cg.write_snapshot(Path(tmp) / "before.json", before)
            after_path = cg.write_snapshot(Path(tmp) / "after.json", after)
            permit_path = Path(tmp) / "permit.json"
            permit_path.write_text(
                json.dumps(permit("permit_container.json").to_dict()),
                encoding="utf-8",
            )
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = cg.main(
                    [
                        "audit",
                        "--permit", str(permit_path),
                        "--before", str(before_path),
                        "--after", str(after_path),
                        "--checkout", str(CHECKOUT),
                    ],
                    now=NOW,
                )
        self.assertEqual(code, 0)
        payload = json.loads(output.getvalue())
        self.assertTrue(payload["allowed"])
        self.assertEqual(payload["diff"]["disappeared"], ["aaaaaaaaaaaa"])

    def test_cli_permit_accepts_the_minimal_shape_and_run_still_needs_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            checkout.mkdir()
            state = root / "state"
            state.mkdir()
            destination = root / "permit.json"
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = cg.main(
                    [
                        "permit",
                        "--target", TARGET,
                        "--resources", "aaaaaaaaaaaa",
                        "--no-volumes",
                        "--checkout", str(checkout),
                        "--issuer-login", "ModernNomad-98",
                        "--issuer-record-url",
                        "https://github.com/ModernNomad-98/Project-Aegis/issues/910#issuecomment-7564937071",
                        "--expiry", "2026-12-09T20:00:00Z",
                        "--signing-key-file", str(permit_support.SEED_FILE),
                        "--out", str(destination),
                    ],
                    now=NOW,
                )
            self.assertEqual(code, 0)
            loaded = cg.load_permit(destination)
            self.assertEqual(loaded.project_prefix, "")
            active = engine("inventory_lane.json")
            with contextlib.redirect_stdout(io.StringIO()):
                denied = cg.main(
                    [
                        "run",
                        "--permit", str(destination),
                        "--command", "docker rm aaaaaaaaaaaa",
                        "--checkout", str(checkout),
                        "--dry-run",
                    ],
                    runner=active,
                    executor=active.execute,
                    now=NOW,
                    issuer_fetcher=fake_issuer,
                )
            self.assertEqual(denied, 2)
            self.assertEqual(active.execute_calls, [])


    def test_cli_permit_captures_a_volume_identity_at_issuance(self):
        active = engine("inventory_lane.json")
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / "permit.json"
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = cg.main(
                    [
                        "permit",
                        "--target", TARGET,
                        "--resources", "vol-lane-1",
                        "--volumes",
                        "--checkout", str(CHECKOUT),
                        "--issuer-login", "ModernNomad-98",
                        "--issuer-record-url",
                        "https://github.com/ModernNomad-98/Project-Aegis/issues/910#issuecomment-7564937071",
                        "--expiry", "2026-12-09T20:00:00Z",
                        "--prefix", "waypoint-pm",
                        "--lane", "563-p16qa",
                        "--signing-key-file", str(permit_support.SEED_FILE),
                        "--out", str(destination),
                    ],
                    runner=active,
                    now=NOW,
                )
            self.assertEqual(code, 0)
            payload = json.loads(destination.read_text(encoding="utf-8"))
            self.assertIn("vol-lane-1", payload["resource_identities"])
            self.assertEqual(
                payload["resource_identities"]["vol-lane-1"],
                permit_support.template("permit_lane.json")["resource_identities"]["vol-lane-1"],
            )
            self.assertEqual(active.execute_calls, [])

    def test_cli_permit_requires_an_explicit_volumes_boolean(self):
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / "permit.json"
            with contextlib.redirect_stdout(io.StringIO()):
                code = cg.main(
                    [
                        "permit",
                        "--target", TARGET,
                        "--resources", "aaaaaaaaaaaa",
                        "--checkout", str(CHECKOUT),
                        "--issuer-login", "ModernNomad-98",
                        "--issuer-record-url",
                        "https://github.com/ModernNomad-98/Project-Aegis/issues/910#issuecomment-7564937071",
                        "--expiry", "2026-12-09T20:00:00Z",
                        "--prefix", "waypoint-pm",
                        "--lane", "563-p16qa",
                        "--out", str(destination),
                    ],
                    now=NOW,
                )
            self.assertEqual(code, 2)
            self.assertFalse(destination.exists())

    def test_no_real_subprocess_is_invoked_with_fake_engines(self):
        active = engine("inventory_lane.json", remove={"aaaaaaaaaaaa"})
        with mock.patch(
            "subprocess.run", side_effect=AssertionError("real subprocess invoked")
        ):
            with tempfile.TemporaryDirectory() as tmp:
                checkout = Path(tmp)
                result = make_guard(active, checkout=checkout).run(
                    "docker rm aaaaaaaaaaaa",
                    permit("permit_container.json", checkout=checkout),
                    POLICY,
                    ledger_path=cg.default_ledger_path(checkout),
                )
        self.assertTrue(result.allowed)
        self.assertEqual(len(active.execute_calls), 1)


class SequencedEngine(FakeEngine):
    """A fake engine that returns a different inventory on each read."""

    def __init__(self, snapshots):
        self.snapshots = [list(snapshot) for snapshot in snapshots]
        self.read_index = 0
        self.inventory_calls = []
        self.execute_calls = []

    def __call__(self, argv):
        argv = list(argv)
        self.inventory_calls.append(argv)
        rows = self.snapshots[min(self.read_index, len(self.snapshots) - 1)]
        if argv[:3] == ["docker", "volume", "ls"]:
            self._last_volume_rows = rows
            self.read_index += 1
        if argv[:2] == ["docker", "ps"]:
            kind = "container"
        elif argv[:3] == ["docker", "volume", "ls"]:
            kind = "volume"
        elif argv[:3] == ["docker", "volume", "inspect"]:
            name = argv[3]
            for row in getattr(self, "_last_volume_rows", rows):
                if row.get("kind") == "volume" and name in (
                    row.get("Name"),
                    row.get("name"),
                    row.get("id"),
                ):
                    return json.dumps(
                        [
                            {
                                "CreatedAt": row.get("CreatedAt")
                                or row.get("created_at")
                                or "2026-12-09T00:00:00Z",
                                "Driver": row.get("Driver") or "local",
                                "Labels": row.get("Labels") or row.get("labels") or {},
                                "Mountpoint": "/var/lib/docker/volumes/" + name + "/_data",
                                "Name": name,
                                "Options": None,
                                "Scope": "local",
                            }
                        ]
                    )
            raise AssertionError("unexpected volume inspect: " + " ".join(argv))
        else:
            raise AssertionError("unexpected inventory command: " + " ".join(argv))
        return "\n".join(json.dumps(row) for row in rows if row.get("kind") == kind)

    def execute(self, argv):
        self.execute_calls.append(list(argv))
        return 0


class PermitIdentityCases(unittest.TestCase):
    """Permit v2: a coordinator identity needs an issuer record, not a name."""

    def run_denied(self, permit_obj, needle):
        active = engine("inventory_lane.json", remove={"aaaaaaaaaaaa"})
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            if str(permit_obj.checkout) == str(CHECKOUT):
                # Bind a valid permit to the temp checkout so the ledger stays
                # inside it; invalid-checkout cases keep their own value.
                permit_obj = dataclasses.replace(permit_obj, checkout=str(checkout))
            result = make_guard(active, checkout=checkout).run(
                "docker rm aaaaaaaaaaaa",
                permit_obj,
                POLICY,
                ledger_path=cg.default_ledger_path(checkout),
            )
        self.assertFalse(result.allowed)
        self.assertFalse(result.executed)
        self.assertIn(needle.lower(), " | ".join(result.verdict.reasons).lower())
        self.assertEqual(active.execute_calls, [])
        self.assertEqual(active.inventory_calls, [])
        return result

    def test_missing_issuer_login_is_denied_before_inventory(self):
        self.run_denied(permit_with(issuer_login=""), "issuer.login is required")

    def test_placeholder_issuer_login_is_denied(self):
        self.run_denied(permit_with(issuer_login="<login>"), "not a verifiable github login")

    def test_placeholder_issuer_record_url_is_denied(self):
        self.run_denied(
            permit_with(issuer_record_url="<record-url>"),
            "immutable",
        )

    def test_zero_issuer_record_id_is_denied(self):
        self.run_denied(permit_with(issuer_record_id=0), "positive numeric comment id")

    def test_issuer_record_id_must_match_the_url(self):
        self.run_denied(
            permit_with(issuer_record_id=123),
            "must equal the comment id",
        )

    def test_one_use_false_is_denied(self):
        self.run_denied(permit_with(one_use=False), "one_use must be the json boolean true")

    def test_placeholder_nonce_is_denied(self):
        self.run_denied(permit_with(nonce="<nonce>"), "not a unique")

    def test_missing_created_at_is_denied(self):
        self.run_denied(permit_with(created_at=""), "created_at is required")

    def test_v1_permit_is_rejected(self):
        data = fixture("permit_container.json")
        data["schema"] = "aegis.cleanup-permit/1"
        with self.assertRaises(cg.PermitError) as raised:
            cg.Permit.from_mapping(data)
        self.assertIn("v1 or v2 permit", str(raised.exception))

    def test_nonexistent_absolute_checkout_is_denied(self):
        self.run_denied(
            permit_with(checkout=str(CHECKOUT / "does-not-exist")),
            "does not exist as a directory",
        )

    def test_invalid_checkout_string_is_denied_not_raised(self):
        self.run_denied(
            permit_with(checkout="C:\\bad\u0000path"),
            "checkout",
        )

    def test_relative_permit_checkout_is_denied(self):
        self.run_denied(permit_with(checkout="relative/checkout"), "must be an absolute path")

    def test_wrong_checkout_is_denied_before_inventory(self):
        active = engine("inventory_lane.json")
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            result = make_guard(active, checkout=checkout).run(
                "docker rm aaaaaaaaaaaa",
                permit("permit_container.json"),
                POLICY,
                ledger_path=cg.default_ledger_path(checkout),
            )
        self.assertFalse(result.allowed)
        self.assertIn("does not match the intended checkout", " | ".join(result.verdict.reasons))
        self.assertEqual(active.inventory_calls, [])
        self.assertEqual(active.execute_calls, [])


class ReplayAndObjectReplacementCases(unittest.TestCase):
    def test_second_use_of_the_same_permit_is_denied(self):
        active = engine("inventory_lane.json", remove={"aaaaaaaaaaaa"})
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            ledger = cg.default_ledger_path(checkout)
            guard = make_guard(active, checkout=checkout)
            permit_obj = permit("permit_container.json", checkout=checkout)
            first = guard.run(
                "docker rm aaaaaaaaaaaa",
                permit_obj,
                POLICY,
                ledger_path=ledger,
            )
            self.assertTrue(first.allowed)
            self.assertEqual(len(active.execute_calls), 1)
            second = guard.run(
                "docker rm aaaaaaaaaaaa",
                permit_obj,
                POLICY,
                ledger_path=ledger,
            )
        self.assertFalse(second.allowed)
        self.assertFalse(second.executed)
        self.assertIn("already used", " | ".join(second.verdict.reasons))
        self.assertEqual(len(active.execute_calls), 1)

    def test_reused_nonce_with_a_new_permit_id_is_denied(self):
        active = engine("inventory_lane.json", remove={"aaaaaaaaaaaa"})
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            ledger = cg.default_ledger_path(checkout)
            guard = make_guard(active, checkout=checkout)
            original = permit("permit_container.json", checkout=checkout)
            first = guard.run(
                "docker rm aaaaaaaaaaaa",
                original,
                POLICY,
                ledger_path=ledger,
            )
            self.assertTrue(first.allowed)
            reused = re_sign(
                dataclasses.replace(
                    original,
                    permit_id="CP-REUSED-NONCE",
                    nonce=original.nonce,
                )
            )
            second = guard.run(
                "docker rm aaaaaaaaaaaa",
                reused,
                POLICY,
                ledger_path=ledger,
            )
        self.assertFalse(second.allowed)
        self.assertIn("nonce", " | ".join(second.verdict.reasons).lower())
        self.assertEqual(len(active.execute_calls), 1)

    def test_same_name_different_id_replacement_is_denied(self):
        active = SequencedEngine(
            [fixture("inventory_lane.json"), fixture("inventory_replaced_same_name.json")]
        )
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            guard = make_guard(active, checkout=checkout)
            result = guard.run(
                "docker rm aaaaaaaaaaaa",
                permit("permit_container.json", checkout=checkout),
                POLICY,
                ledger_path=cg.default_ledger_path(checkout),
            )
        self.assertFalse(result.allowed)
        self.assertFalse(result.executed)
        self.assertIn("replaced", " | ".join(result.verdict.reasons))
        self.assertEqual(active.execute_calls, [])

    def test_replaced_volume_identity_is_denied(self):
        active = SequencedEngine(
            [fixture("inventory_lane.json"), fixture("inventory_volume_replaced.json")]
        )
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            guard = make_guard(active, checkout=checkout)
            result = guard.run(
                "supabase stop --project-id " + TARGET + " --no-backup",
                permit("permit_lane_volumes.json", checkout=checkout),
                POLICY,
                ledger_path=cg.default_ledger_path(checkout),
            )
        self.assertFalse(result.allowed)
        self.assertFalse(result.executed)
        self.assertIn("changed identity", " | ".join(result.verdict.reasons))
        self.assertEqual(active.execute_calls, [])

    def test_compliant_permit_is_reserved_immediately_before_execution(self):
        active = engine("inventory_lane.json", remove={"aaaaaaaaaaaa"})
        observed = {}

        def executor(argv):
            observed["before"] = [
                json.loads(line)["action"]
                for line in observed["ledger"].read_text(encoding="utf-8").splitlines()
            ]
            return active.execute(argv)

        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            ledger = cg.default_ledger_path(checkout)
            observed["ledger"] = ledger
            result = make_guard(active, executor, checkout=checkout).run(
                "docker rm aaaaaaaaaaaa",
                permit("permit_container.json", checkout=checkout),
                POLICY,
                ledger_path=ledger,
            )
            records = [
                json.loads(line)
                for line in ledger.read_text(encoding="utf-8").splitlines()
            ]
        self.assertTrue(result.allowed)
        self.assertEqual(observed["before"], ["permit-use"])
        self.assertEqual(
            [record["action"] for record in records],
            ["permit-use", "cleanup-run"],
        )
        self.assertEqual(records[0]["permit_id"], "CP-TEST-CONTAINER")
        self.assertEqual(
            records[0]["nonce"], permit("permit_container.json").nonce
        )
        self.assertEqual(len(active.execute_calls), 1)

    def test_default_ledger_is_in_the_trusted_state_root(self):
        active = engine("inventory_lane.json", remove={"aaaaaaaaaaaa"})
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            permit_obj = permit("permit_container.json", checkout=checkout)
            result = make_guard(active, checkout=checkout).run(
                "docker rm aaaaaaaaaaaa", permit_obj, POLICY
            )
            default = cg.default_ledger_path(checkout)
            self.assertTrue(default.is_file(), default)
            self.assertEqual(
                cg.checkout_key(default.parent), cg.checkout_key(_state_for(checkout))
            )
            self.assertFalse(
                Path(cg.checkout_key(default)).is_relative_to(
                    Path(cg.checkout_key(checkout))
                )
            )
        self.assertTrue(result.allowed)

    def test_cli_run_resolves_relative_permit_against_checkout_from_another_cwd(self):
        active = engine("inventory_lane.json")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            (checkout / ".aegis").mkdir(parents=True)
            state = root / "state"
            state.mkdir()
            data = permit_support.make_data(
                "permit_lane_volumes.json", checkout=checkout
            )
            signed = cg.Permit.from_mapping(data).sign(permit_support.TEST_SEED)
            fake_issuer.body = cg.permit_binding_block(signed)
            (checkout / ".aegis" / "cleanup-permit.json").write_text(
                json.dumps(signed.to_dict()), encoding="utf-8"
            )
            elsewhere = root / "elsewhere"
            elsewhere.mkdir()
            output = io.StringIO()
            with contextlib.chdir(elsewhere), contextlib.redirect_stdout(output):
                code = cg.main(
                    [
                        "run",
                        "--permit", ".aegis/cleanup-permit.json",
                        "--checkout", str(checkout),
                        "--command", "supabase stop --project-id " + TARGET + " --no-backup",
                        "--dry-run",
                    ],
                    runner=active,
                    executor=active.execute,
                    now=NOW,
                    issuer_fetcher=fake_issuer,
                )
            payload = json.loads(output.getvalue())
        self.assertEqual(code, 0, payload)
        self.assertTrue(payload["allowed"])
        self.assertEqual(active.execute_calls, [])

    def test_committed_permit_example_is_inert(self):
        example = CHECKOUT / ".aegis" / "cleanup-permit.example.json"
        self.assertTrue(example.is_file())
        with self.assertRaises(cg.PermitError):
            cg.load_permit(example)

    def test_settings_example_uses_absolute_checkout_placeholders(self):
        example = ROOT / "settings.example.json"
        data = json.loads(example.read_text(encoding="utf-8"))
        command = data["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
        self.assertIn("--checkout", command)
        self.assertIn(
            '"<absolute-checkout>/tools/resource_audit/cleanup_hook.py"', command
        )
        self.assertIn('"<absolute-checkout>/.aegis/cleanup-permit.json"', command)
        self.assertNotIn("--coordinator-keys", command)
        self.assertNotIn("--state-dir", command)
        self.assertNotIn('"<checkout>', command)
        self.assertNotIn(".aegis/cleanup-ledger.json", command)

    def test_cli_wrong_checkout_is_denied(self):
        active = engine("inventory_lane.json")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            checkout.mkdir()
            state = root / "state"
            state.mkdir()
            data = permit_support.make_data(
                "permit_lane_volumes.json", checkout=CHECKOUT
            )
            signed = cg.Permit.from_mapping(data).sign(permit_support.TEST_SEED)
            fake_issuer.body = cg.permit_binding_block(signed)
            permit_path = root / "permit.json"
            permit_path.write_text(json.dumps(signed.to_dict()), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = cg.main(
                    [
                        "run",
                        "--permit", str(permit_path),
                        "--checkout", str(checkout),
                        "--command", "supabase stop --project-id " + TARGET,
                        "--dry-run",
                    ],
                    runner=active,
                    executor=active.execute,
                    now=NOW,
                    issuer_fetcher=fake_issuer,
                )
            payload = json.loads(output.getvalue())
        self.assertEqual(code, 2)
        self.assertFalse(payload["allowed"])
        self.assertIn(
            "does not match the intended checkout",
            " | ".join(payload["verdict"]["reasons"]),
        )

    def setUp(self):
        ISSUER_CALLS.clear()

    def run_case(self, fetcher=fake_issuer, **permit_changes):
        active = engine("inventory_lane.json", remove={"aaaaaaaaaaaa"})
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            permit_obj = permit("permit_container.json", checkout=checkout)
            if permit_changes:
                permit_obj = dataclasses.replace(permit_obj, **permit_changes)
                fake_issuer.body = cg.permit_binding_block(permit_obj)
            result = make_guard(
                active, checkout=checkout, issuer_fetcher=fetcher
            ).run(
                "docker rm aaaaaaaaaaaa",
                permit_obj,
                POLICY,
                ledger_path=cg.default_ledger_path(checkout),
            )
        return result, active

    def test_valid_comment_allows_execution_and_uses_the_api_endpoint(self):
        result, active = self.run_case()
        self.assertTrue(result.allowed)
        self.assertTrue(result.executed)
        self.assertEqual(active.execute_calls, [["docker", "rm", "aaaaaaaaaaaa"]])
        expected_url = (
            "https://api.github.com/repos/ModernNomad-98/Project-Aegis/"
            "issues/comments/7564937071"
        )
        self.assertTrue(ISSUER_CALLS)
        self.assertEqual(set(ISSUER_CALLS), {expected_url})

    def test_forged_login_denies_before_inventory_and_execution(self):
        result, active = self.run_case(issuer_login="forged-login")
        self.assertFalse(result.allowed)
        self.assertFalse(result.executed)
        self.assertIn(
            "does not match issuer.login", " | ".join(result.verdict.reasons)
        )
        self.assertEqual(active.inventory_calls, [])
        self.assertEqual(active.execute_calls, [])

    def test_other_repository_denies_before_fetching(self):
        result, active = self.run_case(
            issuer_record_url=(
                "https://github.com/someone/Project-Aegis/issues/910"
                "#issuecomment-7564937071"
            )
        )
        self.assertFalse(result.allowed)
        self.assertIn(
            "is not this project's repository", " | ".join(result.verdict.reasons)
        )
        self.assertEqual(ISSUER_CALLS, [])
        self.assertEqual(active.inventory_calls, [])
        self.assertEqual(active.execute_calls, [])

    def test_nonexistent_comment_denies(self):
        def missing(url):
            ISSUER_CALLS.append(url)
            raise cg.IssuerFetchError("GitHub returned HTTP 404 for the issuer record")

        result, active = self.run_case(fetcher=missing)
        self.assertFalse(result.allowed)
        self.assertFalse(result.executed)
        self.assertIn("could not be verified", " | ".join(result.verdict.reasons))
        self.assertIn("404", " | ".join(result.verdict.reasons))
        self.assertEqual(active.inventory_calls, [])
        self.assertEqual(active.execute_calls, [])

    def test_unavailable_fetch_denies_rather_than_passing(self):
        def offline(url):
            ISSUER_CALLS.append(url)
            raise OSError("network unreachable")

        result, active = self.run_case(fetcher=offline)
        self.assertFalse(result.allowed)
        self.assertFalse(result.executed)
        self.assertIn("fetch is unavailable", " | ".join(result.verdict.reasons))
        self.assertEqual(active.inventory_calls, [])
        self.assertEqual(active.execute_calls, [])

    def test_fetched_author_mismatch_denies(self):
        def wrong_author(url):
            ISSUER_CALLS.append(url)
            return issuer_comment(login="someone-else")

        result, active = self.run_case(fetcher=wrong_author)
        self.assertFalse(result.allowed)
        self.assertIn(
            "does not match issuer.login", " | ".join(result.verdict.reasons)
        )
        self.assertEqual(active.execute_calls, [])

    def test_fetched_repository_mismatch_denies(self):
        def wrong_repo(url):
            ISSUER_CALLS.append(url)
            return issuer_comment(repo="someone/elsewhere")

        result, active = self.run_case(fetcher=wrong_repo)
        self.assertFalse(result.allowed)
        self.assertIn("repository_url", " | ".join(result.verdict.reasons))
        self.assertEqual(active.execute_calls, [])

    def test_fetched_comment_id_mismatch_denies(self):
        def wrong_id(url):
            ISSUER_CALLS.append(url)
            return issuer_comment(comment_id=1)

        result, active = self.run_case(fetcher=wrong_id)
        self.assertFalse(result.allowed)
        self.assertIn("comment ID", " | ".join(result.verdict.reasons))
        self.assertEqual(active.execute_calls, [])

    def test_injected_fetcher_means_no_network_call(self):
        with mock.patch.object(
            cg.urllib.request,
            "urlopen",
            side_effect=AssertionError("network used despite an injected fetcher"),
        ):
            result, active = self.run_case()
        self.assertTrue(result.allowed)
        self.assertTrue(ISSUER_CALLS)
        self.assertEqual(len(active.execute_calls), 1)

    def test_production_fetcher_calls_the_github_comment_api(self):
        class FakeResponse:
            status = 200

            def __init__(self, payload):
                self.payload = payload

            def read(self, size=-1):
                return json.dumps(self.payload).encode("utf-8")

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, traceback):
                return False

        url = (
            "https://api.github.com/repos/ModernNomad-98/Project-Aegis/"
            "issues/comments/7564937071"
        )
        with mock.patch.object(
            cg.urllib.request,
            "urlopen",
            return_value=FakeResponse(issuer_comment()),
        ) as opened:
            payload = _REAL_GITHUB_FETCHER(url)
        self.assertEqual(payload["id"], 7564937071)
        request = opened.call_args.args[0]
        self.assertEqual(request.full_url, url)
        self.assertEqual(
            request.get_header("Accept"), "application/vnd.github+json"
        )

    def test_production_fetcher_http_error_is_fetch_error(self):
        import urllib.error

        with mock.patch.object(
            cg.urllib.request,
            "urlopen",
            side_effect=urllib.error.HTTPError(
                "https://api.github.com/x", 404, "Not Found", {}, io.BytesIO(b"")
            ),
        ):
            with self.assertRaises(cg.IssuerFetchError) as raised:
                _REAL_GITHUB_FETCHER("https://api.github.com/x")
        self.assertIn("404", str(raised.exception))


class IssuerBindingCases(unittest.TestCase):
    """R1 option C half: the fetched comment body binds the exact operation."""

    def setUp(self):
        ISSUER_CALLS.clear()

    def canonical_permit(self, name="permit_container.json", checkout=CHECKOUT):
        return permit(name, checkout=checkout)

    def run_with_body(self, body, permit_obj=None):
        active = engine("inventory_lane.json", remove={"aaaaaaaaaaaa"})
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            if permit_obj is None:
                permit_obj = self.canonical_permit(checkout=checkout)
            else:
                permit_obj = re_sign(
                    dataclasses.replace(permit_obj, checkout=str(checkout))
                )
            fetch = FakeIssuer()
            fetch.body = body
            result = make_guard(
                active, checkout=checkout, issuer_fetcher=fetch
            ).run(
                "docker rm aaaaaaaaaaaa",
                permit_obj,
                POLICY,
                ledger_path=cg.default_ledger_path(checkout),
            )
        return result, active

    def assert_denied_before_inventory(self, body, needle, permit_obj=None):
        result, active = self.run_with_body(body, permit_obj)
        self.assertFalse(result.allowed)
        self.assertFalse(result.executed)
        self.assertIn(needle, " | ".join(result.verdict.reasons))
        self.assertEqual(active.inventory_calls, [])
        self.assertEqual(active.execute_calls, [])
        return result

    def test_canonical_renderer_matches_the_required_format(self):
        permit_obj = self.canonical_permit()
        self.assertEqual(
            cg.permit_binding_block(permit_obj),
            "\n".join(
                (
                    cg.PERMIT_BINDING_MARKER,
                    "permit_id: CP-TEST-CONTAINER",
                    "target: waypoint-pm-563-p16qa",
                    "resources: aaaaaaaaaaaa",
                    "volumes: false",
                )
            ),
        )

    def test_valid_block_inside_prose_allows_the_exact_operation(self):
        active = engine("inventory_lane.json", remove={"aaaaaaaaaaaa"})
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            permit_obj = self.canonical_permit(checkout=checkout)
            body = (
                "Approved for the operation named below.\n\n"
                + binding_text(permit_obj)
                + "\n\nLimit: one use."
            )
            fetch = FakeIssuer()
            fetch.body = body
            result = make_guard(
                active, checkout=checkout, issuer_fetcher=fetch
            ).run(
                "docker rm aaaaaaaaaaaa",
                permit_obj,
                POLICY,
                ledger_path=cg.default_ledger_path(checkout),
            )
        self.assertTrue(result.allowed)
        self.assertTrue(result.executed)
        self.assertEqual(result.diff.disappeared, ("aaaaaaaaaaaa",))
        self.assertEqual(active.execute_calls, [["docker", "rm", "aaaaaaaaaaaa"]])

    def test_missing_block_denies_before_inventory(self):
        permit_obj = self.canonical_permit()
        self.assert_denied_before_inventory(
            "Approved, but without the canonical block.", "does not contain", permit_obj
        )

    def test_empty_body_denies(self):
        self.assert_denied_before_inventory("", "missing or empty")

    def test_missing_body_field_denies(self):
        def no_body(url):
            ISSUER_CALLS.append(url)
            payload = issuer_comment()
            payload.pop("body")
            return payload

        active = engine("inventory_lane.json", remove={"aaaaaaaaaaaa"})
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            permit_obj = self.canonical_permit(checkout=checkout)
            result = make_guard(
                active, checkout=checkout, issuer_fetcher=no_body
            ).run(
                "docker rm aaaaaaaaaaaa",
                permit_obj,
                POLICY,
                ledger_path=cg.default_ledger_path(checkout),
            )
        self.assertFalse(result.allowed)
        self.assertIn("body is missing", " | ".join(result.verdict.reasons))
        self.assertEqual(active.inventory_calls, [])

    def test_duplicate_block_denies(self):
        permit_obj = self.canonical_permit()
        block = binding_text(permit_obj)
        self.assert_denied_before_inventory(
            block + "\n\n" + block, "exactly one is required", permit_obj
        )

    def test_wrong_permit_id_denies(self):
        permit_obj = self.canonical_permit()
        self.assert_denied_before_inventory(
            binding_text(permit_obj, permit_id="CP-OTHER"), "binds permit_id", permit_obj
        )

    def test_wrong_target_denies(self):
        permit_obj = self.canonical_permit()
        self.assert_denied_before_inventory(
            binding_text(permit_obj, target="waypoint-pm-563-other"),
            "binds target",
            permit_obj,
        )

    def test_wrong_resource_id_denies(self):
        permit_obj = self.canonical_permit()
        self.assert_denied_before_inventory(
            binding_text(permit_obj, resources="bbbbbbbbbbbb"),
            "binds resources",
            permit_obj,
        )

    def test_resource_order_is_part_of_the_binding(self):
        permit_obj = self.canonical_permit("permit_lane.json")
        reordered = ", ".join(reversed(permit_obj.resources))
        self.assert_denied_before_inventory(
            binding_text(permit_obj, resources=reordered),
            "binds resources",
            permit_obj,
        )

    def test_wrong_volumes_denies(self):
        permit_obj = self.canonical_permit()
        self.assert_denied_before_inventory(
            binding_text(permit_obj, volumes="true"), "binds volumes", permit_obj
        )

    def test_placeholder_values_deny(self):
        permit_obj = self.canonical_permit()
        cases = (
            ("permit_id", "<permit-id>", "placeholder for permit_id"),
            ("target", "<target>", "placeholder for target"),
            ("resources", "<resource-id>", "placeholder for resources"),
            ("volumes", "TODO", "placeholder for volumes"),
        )
        for field, value, needle in cases:
            with self.subTest(field=field):
                self.assert_denied_before_inventory(
                    binding_text(permit_obj, **{field: value}), needle, permit_obj
                )

    def test_unparseable_block_denies(self):
        permit_obj = self.canonical_permit()
        self.assert_denied_before_inventory(
            binding_text(permit_obj).replace("target: ", "target "),
            "cannot be parsed",
            permit_obj,
        )
        incomplete = binding_text(permit_obj).replace("\nvolumes: false", "")
        self.assert_denied_before_inventory(
            incomplete, "block is incomplete", permit_obj
        )


class LedgerContainmentAndLockCases(unittest.TestCase):
    """R2: one shared trusted ledger outside every checkout, one reservation."""

    def active_engine(self):
        return engine("inventory_lane.json", remove={"aaaaaaaaaaaa"})

    def test_checkout_local_ledger_is_denied(self):
        active = self.active_engine()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            checkout.mkdir()
            state = root / "state"
            state.mkdir()
            local = checkout / ".aegis" / "cleanup-ledger.json"
            result = make_guard(active, checkout=checkout, state_dir=state).run(
                "docker rm aaaaaaaaaaaa",
                permit("permit_container.json", checkout=checkout),
                POLICY,
                ledger_path=local,
            )
        self.assertFalse(result.allowed)
        self.assertIn("shared trusted ledger", " | ".join(result.verdict.reasons))
        self.assertEqual(active.execute_calls, [])
        self.assertFalse(local.exists())

    def test_redirected_ledger_outside_trusted_root_is_denied(self):
        active = self.active_engine()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            checkout.mkdir()
            state = root / "state"
            state.mkdir()
            outside = root / "outside-ledger.json"
            result = make_guard(active, checkout=checkout, state_dir=state).run(
                "docker rm aaaaaaaaaaaa",
                permit("permit_container.json", checkout=checkout),
                POLICY,
                ledger_path=outside,
            )
        self.assertFalse(result.allowed)
        self.assertIn("shared trusted ledger", " | ".join(result.verdict.reasons))
        self.assertEqual(active.execute_calls, [])
        self.assertFalse(outside.exists())

    def test_state_root_inside_the_checkout_is_denied(self):
        active = self.active_engine()
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            state = checkout / "lane-state"
            state.mkdir()
            result = make_guard(active, checkout=checkout, state_dir=state).run(
                "docker rm aaaaaaaaaaaa",
                permit("permit_container.json", checkout=checkout),
                POLICY,
            )
        self.assertFalse(result.allowed)
        self.assertIn("overlaps the checkout", " | ".join(result.verdict.reasons))
        self.assertEqual(active.execute_calls, [])

    def test_relative_state_root_is_denied(self):
        with self.assertRaises(cg.PermitError) as raised:
            cg.resolve_trusted_ledger(CHECKOUT, None, "relative-state")
        self.assertIn("must be an absolute path", str(raised.exception))

    def test_symlinked_ledger_redirect_is_denied(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            checkout.mkdir()
            state = root / "state"
            state.mkdir()
            outside = root / "outside.json"
            outside.write_text("", encoding="utf-8")
            link = state / cg.TRUSTED_LEDGER_NAME
            try:
                os.symlink(outside, link)
            except (OSError, NotImplementedError):
                self.skipTest("this host cannot create a symlink for the redirect test")
            with self.assertRaises(cg.PermitError) as raised:
                cg.resolve_trusted_ledger(checkout, None, state)
        self.assertIn("outside the trusted state directory", str(raised.exception))

    def test_shared_ledger_denies_second_checkout_replay(self):
        active = self.active_engine()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first_checkout = root / "checkout-a"
            second_checkout = root / "checkout-b"
            first_checkout.mkdir()
            second_checkout.mkdir()
            state = root / "state"
            state.mkdir()
            permit_obj = permit("permit_container.json", checkout=first_checkout)
            first = make_guard(
                active, checkout=first_checkout, state_dir=state
            ).run("docker rm aaaaaaaaaaaa", permit_obj, POLICY)
            self.assertTrue(first.allowed)
            second = make_guard(
                active, checkout=second_checkout, state_dir=state
            ).run("docker rm aaaaaaaaaaaa", permit_obj, POLICY)
            ledger = cg.default_ledger_path(first_checkout, state)
            self.assertEqual(
                cg.checkout_key(ledger.parent), cg.checkout_key(state)
            )
            self.assertEqual(second.ledger_path, str(ledger))
            records = [
                record
                for record in cg.read_ledger(ledger)
                if record.get("action") == "permit-use"
            ]
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["resource_scope"], cg.resource_scope_key(permit_obj))
        self.assertFalse(second.allowed)
        self.assertIn("already used", " | ".join(second.verdict.reasons))
        self.assertEqual(len(active.execute_calls), 1)

    def test_two_checkouts_with_the_same_permit_id_share_one_reservation(self):
        first_engine = self.active_engine()
        second_engine = self.active_engine()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout_a = root / "checkout-a"
            checkout_b = root / "checkout-b"
            checkout_a.mkdir()
            checkout_b.mkdir()
            state = root / "state"
            state.mkdir()
            permit_a = permit("permit_container.json", checkout=checkout_a)
            permit_b = re_sign(
                dataclasses.replace(permit_a, checkout=str(checkout_b))
            )
            first = make_guard(
                first_engine, checkout=checkout_a, state_dir=state
            ).run("docker rm aaaaaaaaaaaa", permit_a, POLICY)
            second = make_guard(
                second_engine, checkout=checkout_b, state_dir=state
            ).run("docker rm aaaaaaaaaaaa", permit_b, POLICY)
        self.assertTrue(first.allowed)
        self.assertFalse(second.allowed)
        self.assertIn("already used", " | ".join(second.verdict.reasons))
        self.assertEqual(second_engine.inventory_calls, [])
        self.assertEqual(len(first_engine.execute_calls), 1)
        self.assertEqual(second_engine.execute_calls, [])

    def test_shared_ledger_denies_replayed_permit_from_second_checkout(self):
        active = self.active_engine()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first_checkout = root / "checkout-a"
            second_checkout = root / "checkout-b"
            first_checkout.mkdir()
            second_checkout.mkdir()
            state = root / "state"
            state.mkdir()
            permit_obj = permit("permit_container.json", checkout=first_checkout)
            first_ledger = cg.default_ledger_path(first_checkout, state)
            init_ledger(first_ledger)
            cg.reserve_permit(
                first_ledger,
                permit_obj,
                "docker rm aaaaaaaaaaaa",
                first_checkout,
                NOW,
            )
            replay = make_guard(
                active, checkout=second_checkout, state_dir=state
            ).run("docker rm aaaaaaaaaaaa", permit_obj, POLICY)
        self.assertFalse(replay.allowed)
        self.assertIn("already used", " | ".join(replay.verdict.reasons))
        self.assertEqual(active.inventory_calls, [])

    def test_reused_nonce_denies_in_shared_ledger(self):
        active = self.active_engine()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            checkout.mkdir()
            state = root / "state"
            state.mkdir()
            ledger = cg.default_ledger_path(checkout, state)
            guard = make_guard(active, checkout=checkout, state_dir=state)
            original = permit("permit_container.json", checkout=checkout)
            first = guard.run(
                "docker rm aaaaaaaaaaaa", original, POLICY, ledger_path=ledger
            )
            self.assertTrue(first.allowed)
            reused = re_sign(
                dataclasses.replace(
                    original, permit_id="CP-REUSED-NONCE", nonce=original.nonce
                )
            )
            redirect = guard.run(
                "docker rm aaaaaaaaaaaa",
                reused,
                POLICY,
                ledger_path=root / "other.json",
            )
            self.assertFalse(redirect.allowed)
            canonical = guard.run(
                "docker rm aaaaaaaaaaaa", reused, POLICY, ledger_path=ledger
            )
            self.assertFalse(canonical.allowed)
            self.assertIn("nonce", " | ".join(canonical.verdict.reasons).lower())
        self.assertEqual(len(active.execute_calls), 1)

    def test_a_held_lock_denies_a_second_reservation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            checkout.mkdir()
            state = root / "state"
            state.mkdir()
            ledger = cg.default_ledger_path(checkout, state)
            init_ledger(ledger)
            permit_obj = permit("permit_container.json", checkout=checkout)
            lock = cg.ledger_lock_path(ledger)
            lock.parent.mkdir(parents=True, exist_ok=True)
            lock.write_text("held by a simulated second process", encoding="utf-8")
            with self.assertRaises(cg.PermitError) as raised:
                cg.reserve_permit(
                    ledger,
                    permit_obj,
                    "docker rm aaaaaaaaaaaa",
                    checkout,
                    NOW,
                )
            self.assertIn("locked", str(raised.exception))
            self.assertFalse(ledger.exists())
            lock.unlink()
            cg.reserve_permit(
                ledger, permit_obj, "docker rm aaaaaaaaaaaa", checkout, NOW
            )
            self.assertTrue(ledger.is_file())
            self.assertFalse(lock.exists())

    def test_replay_check_runs_inside_the_lock(self):
        observed = {}

        def checking(path, permit_obj):
            observed["lock_exists"] = cg.ledger_lock_path(path).exists()
            return []

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            checkout.mkdir()
            state = root / "state"
            state.mkdir()
            ledger = cg.default_ledger_path(checkout, state)
            init_ledger(ledger)
            permit_obj = permit("permit_container.json", checkout=checkout)
            with mock.patch.object(
                cg, "permit_use_errors", side_effect=checking
            ):
                cg.reserve_permit(
                    ledger,
                    permit_obj,
                    "docker rm aaaaaaaaaaaa",
                    checkout,
                    NOW,
                )
        self.assertTrue(observed["lock_exists"])

    def test_threaded_concurrent_reservation_has_one_winner(self):
        import threading

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout_a = root / "checkout-a"
            checkout_b = root / "checkout-b"
            checkout_a.mkdir()
            checkout_b.mkdir()
            state = root / "state"
            state.mkdir()
            ledger = cg.default_ledger_path(checkout_a, state)
            init_ledger(ledger)
            permit_obj = permit("permit_container.json", checkout=checkout_a)
            barrier = threading.Barrier(2)
            outcomes = []

            def worker(checkout):
                barrier.wait()
                try:
                    cg.reserve_permit(
                        ledger,
                        permit_obj,
                        "docker rm aaaaaaaaaaaa",
                        checkout,
                        NOW,
                    )
                    outcomes.append("reserved")
                except cg.PermitError:
                    outcomes.append("denied")

            threads = [
                threading.Thread(target=worker, args=(checkout_a,)),
                threading.Thread(target=worker, args=(checkout_b,)),
            ]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            records = [
                record
                for record in cg.read_ledger(ledger)
                if record.get("action") == "permit-use"
            ]
        self.assertEqual(sorted(outcomes), ["denied", "reserved"])
        self.assertEqual(len(records), 1)

    def test_two_checkout_processes_have_exactly_one_winner(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout_a = root / "checkout-a"
            checkout_b = root / "checkout-b"
            checkout_a.mkdir()
            checkout_b.mkdir()
            state = root / "state"
            state.mkdir()
            ledger = cg.default_ledger_path(checkout_a, state)
            init_ledger(ledger)
            permit_obj = permit("permit_container.json", checkout=checkout_a)
            permit_file = root / "permit.json"
            permit_file.write_text(
                json.dumps(permit_obj.to_dict()), encoding="utf-8"
            )
            go = root / "go"
            script = textwrap.dedent(
                f"""
                import sys, time
                from pathlib import Path
                sys.path.insert(0, {str(ROOT)!r})
                import cleanup_guard as cg
                cg.default_anchor_key_path = lambda: Path(sys.argv[5])
                cg.anchor_key_errors = lambda path: []
                cg.default_anchor_dir = lambda: Path(sys.argv[6])
                cg.anchor_path_errors = lambda path: []
                cg.coordinator_dir_errors = lambda path: []
                cg.state_root_errors = lambda path: []
                go = Path(sys.argv[1])
                deadline = time.time() + 20
                while not go.exists():
                    if time.time() > deadline:
                        raise SystemExit(3)
                    time.sleep(0.005)
                permit = cg.load_permit(sys.argv[2])
                try:
                    cg.reserve_permit(
                        Path(sys.argv[3]),
                        permit,
                        "docker rm aaaaaaaaaaaa",
                        Path(sys.argv[4]),
                        cg.parse_instant("2026-12-09T18:00:00Z"),
                    )
                except cg.PermitError:
                    raise SystemExit(1)
                raise SystemExit(0)
                """
            )
            processes = [
                subprocess.Popen(
                    [
                        sys.executable,
                        "-c",
                        script,
                        str(go),
                        str(permit_file),
                        str(ledger),
                        str(checkout),
                        str(permit_support.ANCHOR_KEY),
                        str(permit_support.ANCHOR_DIR),
                    ],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                for checkout in (checkout_a, checkout_b)
            ]
            go.write_text("go", encoding="utf-8")
            codes = [process.wait(timeout=60) for process in processes]
            errors = [
                process.stderr.read().decode("utf-8", errors="replace")
                for process in processes
            ]
            for process in processes:
                process.stdout.close()
                process.stderr.close()
            records = [
                record
                for record in cg.read_ledger(ledger)
                if record.get("action") == "permit-use"
            ]
        self.assertEqual(sorted(codes), [0, 1], (codes, errors))
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["permit_id"], permit_obj.permit_id)


class ForwardIntegrityCases(unittest.TestCase):
    """B2: one fixed state root and an anchored ledger tail."""

    def test_alternate_state_roots_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            checkout.mkdir()
            first = root / "state-a"
            second = root / "state-b"
            first.mkdir()
            second.mkdir()
            with mock.patch.object(cg, "_ALLOW_TEST_STATE_ROOT", False):
                for selected in (first, second):
                    with self.subTest(root=selected.name):
                        with self.assertRaises(cg.PermitError) as raised:
                            cg.resolve_trusted_ledger(checkout, None, selected)
                        self.assertIn(
                            "alternate cleanup state root",
                            str(raised.exception),
                        )

    def test_environment_state_root_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            with mock.patch.dict(
                os.environ, {cg.TRUSTED_STATE_ENV: str(Path(tmp) / "state-b")}
            ):
                with self.assertRaises(cg.PermitError) as raised:
                    cg.resolve_trusted_ledger(checkout, None)
        self.assertIn("environment-selected", str(raised.exception))

    def test_truncating_the_last_permit_use_row_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            checkout.mkdir()
            state = root / "state"
            state.mkdir()
            ledger = cg.default_ledger_path(checkout, state)
            init_ledger(ledger)
            permit_obj = permit("permit_container.json", checkout=checkout)
            cg.reserve_permit(
                ledger, permit_obj, "docker rm aaaaaaaaaaaa", checkout, NOW
            )
            self.assertEqual(len(cg.read_ledger(ledger)), 1)
            self.assertTrue(cg.anchor_path(ledger).is_file())
            # Remove the last (and only) permit-use row. The hash chain alone
            # would look valid because the remaining file is empty.
            ledger.write_text("", encoding="utf-8")
            with self.assertRaises(cg.PermitError) as raised:
                cg.reserve_permit(
                    ledger, permit_obj, "docker rm aaaaaaaaaaaa", checkout, NOW
                )
            message = str(raised.exception).lower()
        self.assertTrue(
            "forward-integrity anchor" in message
            or "truncated" in message
            or "row count" in message,
            message,
        )

    def test_replay_after_truncating_the_last_row_is_denied(self):
        active = engine("inventory_lane.json", remove={"aaaaaaaaaaaa"})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            checkout.mkdir()
            state = root / "state"
            state.mkdir()
            ledger = cg.default_ledger_path(checkout, state)
            init_ledger(ledger)
            permit_obj = permit("permit_container.json", checkout=checkout)
            cg.reserve_permit(
                ledger, permit_obj, "docker rm aaaaaaaaaaaa", checkout, NOW
            )
            # Truncate the last permit-use row. The remaining file is empty and
            # its hash chain would look valid; only the anchor can prove it.
            rows = ledger.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(rows), 1)
            ledger.write_text("", encoding="utf-8")
            second = make_guard(
                active, checkout=checkout, state_dir=state
            ).run("docker rm aaaaaaaaaaaa", permit_obj, POLICY)
        self.assertFalse(second.allowed)
        self.assertIn(
            "forward-integrity anchor",
            " | ".join(second.verdict.reasons).lower(),
        )
        self.assertEqual(active.execute_calls, [])

    def test_an_anchor_copied_from_another_ledger_is_denied(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = root / "first-ledger.json"
            second = root / "second-ledger.json"
            permit_obj = permit("permit_container.json", checkout=CHECKOUT)
            init_ledger(first)
            cg.reserve_permit(first, permit_obj, "docker rm aaaaaaaaaaaa", CHECKOUT, NOW)
            cg.anchor_path(second).write_bytes(cg.anchor_path(first).read_bytes())
            with self.assertRaises(cg.PermitError) as raised:
                cg.reserve_permit(
                    second, permit_obj, "docker rm aaaaaaaaaaaa", CHECKOUT, NOW
                )
        self.assertIn("different ledger", str(raised.exception))

    def test_anchor_lives_outside_the_lane_writable_state_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            checkout.mkdir()
            state = root / "state"
            state.mkdir()
            ledger = cg.default_ledger_path(checkout, state)
            anchor = cg.anchor_path(ledger)
            self.assertEqual(anchor.parent, permit_support.ANCHOR_DIR)
            self.assertFalse(anchor.is_relative_to(state))
            self.assertNotEqual(anchor.parent, ledger.parent)

    def test_state_root_security_is_checked(self):
        _require_non_root_lane_fixture("state_root_security_is_checked")
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp) / "parent"
            with windows_acl_support.lane_default_owner():
                root = parent / "Aegis"
                checkout = root / "checkout"
                checkout.mkdir(parents=True)
                state = root / "state"
                state.mkdir(parents=True)
            windows_acl_support.protect_parent(parent)
            with mock.patch.object(
                cg, "state_root_errors", _ORIGINAL_TEST_HOOKS["state_root_errors"]
            ), mock.patch.object(
                cg.signing, "default_coordinator_root", return_value=root
            ):
                with self.assertRaises(cg.PermitError) as raised:
                    cg.resolve_trusted_ledger(checkout, None, state)
        message = str(raised.exception).lower()
        self.assertTrue(
            "owned by" in message
            or "write access" in message
            or "uid" in message
            or "writable" in message
            or "absent" in message,
            message,
        )

    def test_state_root_rollback_of_ledger_and_legacy_anchor_is_denied(self):
        active = engine("inventory_lane.json", remove={"aaaaaaaaaaaa"})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            checkout.mkdir()
            state = root / "state"
            state.mkdir()
            ledger = cg.default_ledger_path(checkout, state)
            init_ledger(ledger)
            genesis = cg.anchor_path(ledger).read_bytes()
            permit_obj = permit("permit_container.json", checkout=checkout)
            cg.reserve_permit(
                ledger, permit_obj, "docker rm aaaaaaaaaaaa", checkout, NOW
            )
            # A lane that can write the state root can truncate the ledger and
            # restore the legacy beside-the-ledger anchor. The guard must read
            # only the fixed coordinator-side anchor, whose sequence now differs.
            ledger.write_text("", encoding="utf-8")
            ledger.with_name(ledger.name + cg.ANCHOR_SUFFIX).write_bytes(genesis)
            with self.assertRaises(cg.PermitError) as raised:
                cg.reserve_permit(
                    ledger, permit_obj, "docker rm aaaaaaaaaaaa", checkout, NOW
                )
            result = make_guard(
                active, checkout=checkout, state_dir=state
            ).run("docker rm aaaaaaaaaaaa", permit_obj, POLICY)
        self.assertTrue(
            "row count" in str(raised.exception).lower()
            or "ledger head" in str(raised.exception).lower()
        )
        self.assertFalse(result.allowed)
        self.assertEqual(active.execute_calls, [])

    def test_delete_both_ledger_and_state_root_anchor_is_denied(self):
        active = engine("inventory_lane.json", remove={"aaaaaaaaaaaa"})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            checkout.mkdir()
            state = root / "state"
            state.mkdir()
            ledger = cg.default_ledger_path(checkout, state)
            init_ledger(ledger)
            permit_obj = permit("permit_container.json", checkout=checkout)
            cg.reserve_permit(
                ledger, permit_obj, "docker rm aaaaaaaaaaaa", checkout, NOW
            )
            ledger.unlink()
            legacy = ledger.with_name(ledger.name + cg.ANCHOR_SUFFIX)
            if legacy.exists():
                legacy.unlink()
            result = make_guard(
                active, checkout=checkout, state_dir=state
            ).run("docker rm aaaaaaaaaaaa", permit_obj, POLICY)
        self.assertFalse(result.allowed)
        self.assertTrue(
            "row count" in " | ".join(result.verdict.reasons).lower()
            or "ledger head" in " | ".join(result.verdict.reasons).lower()
        )
        self.assertEqual(active.execute_calls, [])

    def test_delete_both_ledger_and_its_anchor_is_denied(self):
        active = engine("inventory_lane.json", remove={"aaaaaaaaaaaa"})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            checkout.mkdir()
            state = root / "state"
            state.mkdir()
            ledger = cg.default_ledger_path(checkout, state)
            init_ledger(ledger)
            permit_obj = permit("permit_container.json", checkout=checkout)
            cg.reserve_permit(
                ledger, permit_obj, "docker rm aaaaaaaaaaaa", checkout, NOW
            )
            guard = make_guard(active, checkout=checkout, state_dir=state)
            ledger.unlink()
            cg.anchor_path(ledger).unlink()
            result = guard.run("docker rm aaaaaaaaaaaa", permit_obj, POLICY)
        self.assertFalse(result.allowed)
        self.assertIn(
            "no forward-integrity anchor",
            " | ".join(result.verdict.reasons).lower(),
        )
        self.assertEqual(active.execute_calls, [])

    def test_lane_writable_anchor_directory_is_denied(self):
        _require_non_root_lane_fixture("lane_writable_anchor_directory_is_denied")
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp) / "parent"
            with windows_acl_support.lane_default_owner():
                root = parent / "Aegis"
                checkout = root / "checkout"
                checkout.mkdir(parents=True)
                state = root / "state"
                state.mkdir(parents=True)
                anchor_dir = root / "lane-anchors"
                anchor_dir.mkdir()
            ledger = cg.default_ledger_path(checkout, state)
            windows_acl_support.protect_parent(parent)
            with mock.patch.object(
                cg, "default_anchor_dir", return_value=anchor_dir
            ), mock.patch.object(
                cg, "anchor_path_errors", _ORIGINAL_TEST_HOOKS["anchor_path_errors"]
            ), mock.patch.object(
                cg,
                "coordinator_dir_errors",
                _ORIGINAL_TEST_HOOKS["coordinator_dir_errors"],
            ), mock.patch.object(
                cg.signing, "default_coordinator_root", return_value=root
            ):
                with self.assertRaises(cg.PermitError) as raised:
                    cg.initialize_ledger_anchor(
                        ledger, expect_rows=0, allow_empty_genesis=True
                    )
        message = str(raised.exception).lower()
        self.assertTrue(
            "owned by" in message
            or "write access" in message
            or "uid" in message
            or "writable" in message,
            message,
        )

    def test_crash_after_reservation_burns_the_permit(self):
        active = engine("inventory_lane.json", remove={"aaaaaaaaaaaa"})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            checkout.mkdir()
            state = root / "state"
            state.mkdir()
            ledger = cg.default_ledger_path(checkout, state)
            init_ledger(ledger)
            permit_obj = permit("permit_container.json", checkout=checkout)
            cg.reserve_permit(
                ledger, permit_obj, "docker rm aaaaaaaaaaaa", checkout, NOW
            )
            # Simulated crash after the claim and before the executor: the next
            # attempt must deny, never re-use the burned permit.
            result = make_guard(
                active, checkout=checkout, state_dir=state
            ).run("docker rm aaaaaaaaaaaa", permit_obj, POLICY)
        self.assertFalse(result.allowed)
        self.assertIn("already used", " | ".join(result.verdict.reasons))
        self.assertEqual(active.execute_calls, [])

    def test_migration_backfills_70_rows_without_deleting_them(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            checkout.mkdir()
            state = root / "state"
            state.mkdir()
            ledger = cg.default_ledger_path(checkout, state)
            ledger.parent.mkdir(parents=True, exist_ok=True)
            for number in range(70):
                cg._append_ledger_record(
                    ledger,
                    {
                        "schema": cg.LEDGER_SCHEMA,
                        "rule_id": cg.RULE_ID,
                        "action": "test-row",
                        "recorded_at": NOW.isoformat(),
                        "number": number,
                    },
                )
            before = ledger.read_bytes()
            self.assertEqual(len(cg.read_ledger(ledger)), 70)
            self.assertFalse(cg.anchor_path(ledger).exists())
            anchor = cg.initialize_ledger_anchor(
                ledger, origin="migration", expect_rows=70, now=NOW
            )
            self.assertEqual(ledger.read_bytes(), before)
            self.assertEqual(len(cg.read_ledger(ledger)), 70)
            payload = json.loads(anchor.read_text(encoding="utf-8"))
            self.assertEqual(payload["sequence"], 70)
            self.assertEqual(payload["origin"], "migration")
            self.assertTrue(cg.anchor_path_errors(anchor) == [])
            new_permit = permit("permit_container.json", checkout=checkout)
            cg.reserve_permit(
                ledger, new_permit, "docker rm aaaaaaaaaaaa", checkout, NOW
            )
            self.assertEqual(len(cg.read_ledger(ledger)), 71)

    def test_migration_refuses_a_missing_or_empty_ledger_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            checkout.mkdir()
            state = root / "state"
            state.mkdir()
            ledger = cg.default_ledger_path(checkout, state)
            with self.assertRaises(cg.PermitError) as raised:
                cg.initialize_ledger_anchor(ledger, expect_rows=0)
            self.assertIn("missing or empty", str(raised.exception))
            self.assertFalse(cg.anchor_path(ledger).exists())
            ledger.write_text("", encoding="utf-8")
            with self.assertRaises(cg.PermitError) as raised:
                cg.initialize_ledger_anchor(ledger, expect_rows=0)
            self.assertIn("missing or empty", str(raised.exception))
            self.assertFalse(cg.anchor_path(ledger).exists())

    def test_migration_allows_an_explicit_empty_genesis(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            checkout.mkdir()
            state = root / "state"
            state.mkdir()
            ledger = cg.default_ledger_path(checkout, state)
            anchor = cg.initialize_ledger_anchor(
                ledger,
                origin="genesis",
                expect_rows=0,
                allow_empty_genesis=True,
            )
            payload = json.loads(anchor.read_text(encoding="utf-8"))
            self.assertEqual(payload["sequence"], 0)
            self.assertEqual(payload["origin"], "genesis")

    def test_migrate_ledger_cli_refuses_empty_without_the_explicit_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = cg.main(
                    [
                        "migrate-ledger",
                        "--checkout", str(checkout),
                        "--expect-rows", "0",
                    ],
                    now=NOW,
                )
            self.assertEqual(code, 2)
            payload = json.loads(output.getvalue())
            self.assertFalse(payload["allowed"])
            self.assertIn("missing or empty", " ".join(payload["errors"]))

    def test_migrate_ledger_cli_allows_explicit_empty_genesis(self):
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = cg.main(
                    [
                        "migrate-ledger",
                        "--checkout", str(checkout),
                        "--expect-rows", "0",
                        "--allow-empty-genesis",
                    ],
                    now=NOW,
                )
            self.assertEqual(code, 0)
            payload = json.loads(output.getvalue())
            self.assertTrue(payload["allowed"])
            self.assertEqual(payload["rows"], 0)

    def test_migrate_ledger_cli_requires_expect_rows_with_the_genesis_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = cg.main(
                    [
                        "migrate-ledger",
                        "--checkout", str(checkout),
                        "--allow-empty-genesis",
                    ],
                    now=NOW,
                )
            self.assertEqual(code, 2)
            payload = json.loads(output.getvalue())
            self.assertFalse(payload["allowed"])
            self.assertIn(
                "expect_rows is required", " ".join(payload["errors"])
            )

    def test_migrate_ledger_dry_run_matches_the_real_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            checkout.mkdir()
            state = root / "state"
            state.mkdir()
            ledger = cg.default_ledger_path(checkout, state)
            ledger.parent.mkdir(parents=True, exist_ok=True)
            for number in range(3):
                cg._append_ledger_record(
                    ledger,
                    {
                        "schema": cg.LEDGER_SCHEMA,
                        "rule_id": cg.RULE_ID,
                        "action": "test-row",
                        "number": number,
                    },
                )
            anchor = cg.initialize_ledger_anchor(
                ledger, origin="migration", expect_rows=3, now=NOW
            )
            before = anchor.read_bytes()
            command = [
                "migrate-ledger",
                "--checkout", str(checkout),
                "--expect-rows", "3",
            ]
            dry_out, dry_err = io.StringIO(), io.StringIO()
            with mock.patch.object(
                cg, "default_state_root", return_value=state
            ), contextlib.redirect_stdout(dry_out), contextlib.redirect_stderr(
                dry_err
            ):
                dry_code = cg.main(command + ["--dry-run"], now=NOW)
            real_out, real_err = io.StringIO(), io.StringIO()
            with mock.patch.object(
                cg, "default_state_root", return_value=state
            ), contextlib.redirect_stdout(real_out), contextlib.redirect_stderr(
                real_err
            ):
                real_code = cg.main(command, now=NOW)
            self.assertEqual(dry_code, real_code)
            self.assertEqual(dry_code, 1)
            self.assertIn("already exists", dry_err.getvalue())
            self.assertIn("already exists", real_err.getvalue())
            self.assertEqual(anchor.read_bytes(), before)

    def test_migration_refuses_a_wrong_count_and_an_existing_anchor(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            checkout.mkdir()
            state = root / "state"
            state.mkdir()
            ledger = cg.default_ledger_path(checkout, state)
            ledger.parent.mkdir(parents=True, exist_ok=True)
            for number in range(3):
                cg._append_ledger_record(
                    ledger,
                    {
                        "schema": cg.LEDGER_SCHEMA,
                        "rule_id": cg.RULE_ID,
                        "action": "test-row",
                        "number": number,
                    },
                )
            with self.assertRaises(cg.PermitError) as raised:
                cg.initialize_ledger_anchor(ledger, expect_rows=4)
            self.assertIn("not the expected", str(raised.exception))
            cg.initialize_ledger_anchor(ledger, expect_rows=3)
            with self.assertRaises(cg.PermitError) as raised:
                cg.initialize_ledger_anchor(ledger, expect_rows=3)
            self.assertIn("already exists", str(raised.exception))

    def test_migration_refuses_a_lane_owned_state_root(self):
        _require_non_root_lane_fixture("migration_refuses_a_lane_owned_state_root")
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp) / "parent"
            with windows_acl_support.lane_default_owner():
                root = parent / "Aegis"
                checkout = root / "checkout"
                checkout.mkdir(parents=True)
                state = root / "state"
                state.mkdir(parents=True)
            ledger = cg.default_ledger_path(checkout, state)
            windows_acl_support.protect_parent(parent)
            with mock.patch.object(
                cg, "state_root_errors", _ORIGINAL_TEST_HOOKS["state_root_errors"]
            ), mock.patch.object(
                cg.signing, "default_coordinator_root", return_value=root
            ):
                with self.assertRaises(cg.PermitError) as raised:
                    cg.initialize_ledger_anchor(
                        ledger, expect_rows=0, allow_empty_genesis=True
                    )
            self.assertTrue(
                any(
                    needle in str(raised.exception).lower()
                    for needle in ("owned by", "write access", "writable", "uid")
                ),
                str(raised.exception),
            )


class SignedPermitCases(unittest.TestCase):
    """R1: a coordinator-only signature over the exact operation."""

    def signed(self, **overrides):
        overrides.setdefault("checkout", str(CHECKOUT))
        return permit_support.signed_permit(cg, "permit_container.json", **overrides)

    def test_valid_coordinator_signature_is_accepted(self):
        permit_obj = self.signed()
        self.assertEqual(
            cg.signing_errors(permit_obj, CHECKOUT),
            [],
        )
        self.assertEqual(permit_obj.signature_algorithm, "ed25519")
        self.assertEqual(
            permit_obj.signing_fingerprint, permit_support.TEST_FINGERPRINT
        )

    def test_unsigned_permit_cannot_be_constructed(self):
        data = permit_support.make_data(
            "permit_container.json", checkout=CHECKOUT
        )
        data.pop("signature")
        with self.assertRaises(cg.PermitError) as raised:
            cg.Permit.from_mapping(data)
        self.assertIn("unsigned permit", str(raised.exception))

    def test_v2_permit_is_rejected(self):
        data = permit_support.make_data(
            "permit_container.json", checkout=CHECKOUT
        )
        data["schema"] = "aegis.cleanup-permit/2"
        with self.assertRaises(cg.PermitError) as raised:
            cg.Permit.from_mapping(data)
        self.assertIn("v1 or v2 permit", str(raised.exception))

    def test_unregistered_signing_key_is_denied(self):
        other = self.signed().sign(bytes(range(32)))
        errors = cg.signing_errors(other, CHECKOUT)
        self.assertTrue(any("not an active coordinator key" in item for item in errors), errors)

    def test_tampering_with_any_signed_field_denies(self):
        base = self.signed()
        cases = (
            ("permit_id", "CP-TAMPERED"),
            ("target", "waypoint-pm-563-other"),
            ("resources", ("aaaaaaaaaaaa", "bbbbbbbbbbbb")),
            ("volumes", True),
            ("expiry", "2026-12-10T20:00:00Z"),
            ("nonce", "nonce-tampered-000001"),
            ("lane", "other-lane"),
            ("checkout", str(CHECKOUT / "other")),
            (
                "resource_kinds",
                (("aaaaaaaaaaaa", "volume"),),
            ),
        )
        for field, value in cases:
            with self.subTest(field=field):
                tampered = dataclasses.replace(base, **{field: value})
                errors = cg.signing_errors(
                    tampered, CHECKOUT
                )
                self.assertTrue(
                    any("exact operation" in item for item in errors), (field, errors)
                )

    def test_resource_order_is_part_of_the_signature(self):
        base = permit_support.signed_permit(
            cg, "permit_lane_volumes.json", checkout=CHECKOUT
        )
        reordered = dataclasses.replace(
            base, resources=tuple(reversed(base.resources))
        )
        self.assertTrue(
            any(
                "exact operation" in item
                for item in cg.signing_errors(
                    reordered, CHECKOUT
                )
            )
        )



    def test_resource_identity_is_part_of_the_signature(self):
        base = permit_support.signed_permit(
            cg, "permit_lane_volumes.json", checkout=CHECKOUT
        )
        tampered = dataclasses.replace(
            base,
            resource_identities=(("vol-lane-1", "0" * 64),),
        )
        errors = cg.signing_errors(tampered, CHECKOUT)
        self.assertTrue(
            any("exact operation" in item for item in errors), errors
        )

    def test_duplicate_normalized_identity_key_is_rejected(self):
        """A spaced duplicate must not supply the hash the lookup returns.

        Pre-fix, from_mapping stripped both keys into the tuple while
        signing_fields signed dict(last) and identity_for returned first, so
        one signed mapping could authorize a different object identity.
        """
        data = permit_support.make_data(
            "permit_lane_volumes.json", checkout=CHECKOUT
        )
        key = "vol-lane-1"
        signed_identity = data["resource_identities"][key]
        data["resource_identities"] = {
            " " + key: "a" * 64,
            key: signed_identity,
        }
        with self.assertRaises(cg.PermitError) as raised:
            cg.Permit.from_mapping(data)
        self.assertIn("duplicate normalized", str(raised.exception).lower())

    def test_duplicate_normalized_kind_key_is_rejected(self):
        data = permit_support.make_data("permit_lane.json", checkout=CHECKOUT)
        key = "aaaaaaaaaaaa"
        kind = data["resource_kinds"][key]
        data["resource_kinds"] = {
            "\t" + key: kind,
            key: kind,
        }
        with self.assertRaises(cg.PermitError) as raised:
            cg.Permit.from_mapping(data)
        self.assertIn("duplicate normalized", str(raised.exception).lower())

    def test_real_ed25519_permit_with_a_duplicate_identity_key_is_rejected(self):
        """The signature really verifies over the collapsed map, then parse denies."""
        signed = permit_support.signed_permit(
            cg, "permit_lane_volumes.json", checkout=CHECKOUT
        )
        self.assertEqual(cg.signing_errors(signed, CHECKOUT), [])
        key = "vol-lane-1"
        signed_identity = dict(signed.resource_identities)[key]
        payload = signed.to_dict()
        payload["resource_identities"] = {
            " " + key: "b" * 64,
            key: signed_identity,
        }
        # This is exactly what the pre-fix parser passed to the verifier: the
        # spaced key strips onto the signed key, so dict(last) is unchanged.
        collapsed = {
            str(name).strip(): value
            for name, value in payload["resource_identities"].items()
        }
        self.assertEqual(
            collapsed, signed.signing_fields()["resource_identities"]
        )
        verifier = permit_support.signing
        public = verifier.decode_key(payload["signature"]["public_key"])
        message = verifier.canonical_signing_payload(signed.signing_fields())
        signature = verifier.decode_signature(payload["signature"]["value"])
        self.assertTrue(verifier.verify_message(public, message, signature))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "permit.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(cg.PermitError) as raised:
                cg.load_permit(path)
        self.assertIn("duplicate normalized", str(raised.exception).lower())

    def test_identity_and_signing_fields_share_the_normalized_map(self):
        signed = permit_support.signed_permit(
            cg, "permit_lane_volumes.json", checkout=CHECKOUT
        )
        key = "vol-lane-1"
        expected = signed.signing_fields()["resource_identities"][key]
        self.assertEqual(signed.identity_for(key), expected)
        self.assertEqual(signed.identity_for("  " + key + "  "), expected)


class OrderingCases(unittest.TestCase):
    """V1-1: the signature is checked before any fetch, inventory or executor."""

    def test_signature_is_checked_before_inventory_and_fetch(self):
        active = engine("inventory_lane.json", remove={"aaaaaaaaaaaa"})
        fetched = []

        def fetcher(url):
            fetched.append(url)
            raise AssertionError("a tampered permit reached the issuer fetch")

        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp) / "checkout"
            checkout.mkdir()
            state = Path(tmp) / "state"
            state.mkdir()
            signed = permit("permit_container.json", checkout=checkout)
            tampered = dataclasses.replace(signed, permit_id="CP-TAMPERED")
            result = make_guard(
                active,
                checkout=checkout,
                state_dir=state,
                issuer_fetcher=fetcher,
            ).run("docker rm aaaaaaaaaaaa", tampered, POLICY)
        self.assertFalse(result.allowed)
        self.assertIn(
            "exact operation", " | ".join(result.verdict.reasons)
        )
        self.assertEqual(fetched, [])
        self.assertEqual(active.inventory_calls, [])
        self.assertEqual(active.execute_calls, [])


class TrustAnchorCases(unittest.TestCase):
    """B1: the trust anchor is fixed, coordinator-owned and not lane-selected."""

    def _production_store(self):
        original = _ORIGINAL_TEST_HOOKS["load_trusted_store"]
        return mock.patch.object(cg, "load_trusted_store", original)

    def test_caller_selected_store_is_refused(self):
        with self.assertRaises(cg.PermitError) as raised:
            cg.coordinator_keys_path(str(permit_support.TRUST_STORE))
        self.assertIn("caller-selected", str(raised.exception))

    def test_cli_coordinator_keys_override_is_rejected(self):
        with self.assertRaises(SystemExit) as raised:
            cg.main(
                [
                    "run",
                    "--permit", "p.json",
                    "--command", "docker rm aaaaaaaaaaaa",
                    "--coordinator-keys", str(permit_support.TRUST_STORE),
                ]
            )
        self.assertEqual(raised.exception.code, 2)

    def test_environment_selected_store_is_refused(self):
        with mock.patch.dict(
            os.environ,
            {cg.COORDINATOR_KEYS_ENV: str(permit_support.TRUST_STORE)},
        ):
            with self.assertRaises(cg.PermitError) as raised:
                cg.coordinator_keys_path()
        self.assertIn("environment-selected", str(raised.exception).lower())

    def test_environment_selection_denies_at_the_signature_check(self):
        with mock.patch.dict(
            os.environ,
            {cg.COORDINATOR_KEYS_ENV: str(permit_support.TRUST_STORE)},
        ), self._production_store():
            errors = cg.signing_errors(
                self._signed_permit_with_key(permit_support.TEST_SEED)
            )
        self.assertTrue(
            any("environment-selected" in item.lower() for item in errors), errors
        )

    def test_self_signed_lane_permit_is_denied_by_the_fixed_store(self):
        attacker = self._signed_permit_with_key(permit_support.TEST_SEED)
        attacker = attacker.sign(bytes(range(32, 64)))
        errors = cg.signing_errors(attacker, CHECKOUT)
        self.assertTrue(
            any("not an active coordinator key" in item for item in errors), errors
        )

    def test_lane_created_default_store_is_denied(self):
        _require_non_root_lane_fixture("lane_created_default_store_is_denied")
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp) / "parent"
            with windows_acl_support.lane_default_owner():
                root = parent / "Aegis"
                root.mkdir(parents=True)
                lane_store = root / "coordinator-keys.json"
                lane_store.write_bytes(permit_support.TRUST_STORE.read_bytes())
            windows_acl_support.protect_parent(parent)
            with mock.patch.object(
                cg, "default_coordinator_keys_path", return_value=lane_store
            ), mock.patch.object(
                cg.signing, "default_coordinator_root", return_value=root
            ), self._production_store():
                errors = cg.signing_errors(
                    self._signed_permit_with_key(permit_support.TEST_SEED)
                )
        self.assertTrue(
            any(
                "owned by" in item
                or "grants write access" in item
                or "refused" in item
                for item in errors
            ),
            errors,
        )

    def test_absent_default_store_denies(self):
        with tempfile.TemporaryDirectory() as tmp:
            absent = Path(tmp) / "coordinator-keys.json"
            with mock.patch.object(
                cg, "default_coordinator_keys_path", return_value=absent
            ), self._production_store():
                errors = cg.signing_errors(
                    self._signed_permit_with_key(permit_support.TEST_SEED)
                )
        self.assertTrue(any("absent" in item for item in errors), errors)


    def test_trust_store_inside_the_checkout_is_denied(self):
        inside = CHECKOUT / "coordinator-keys.json"
        with mock.patch.object(
            cg, "default_coordinator_keys_path", return_value=inside
        ), mock.patch.object(
            cg.signing, "secure_path_errors", return_value=[]
        ), self._production_store():
            with self.assertRaises(cg.PermitError) as raised:
                cg.load_trusted_store(CHECKOUT)
        self.assertIn("inside the checkout", str(raised.exception))

    @unittest.skipUnless(os.name == "nt", "real Windows ACL loader test")
    def test_coordinator_owned_store_is_accepted(self):
        # A real temporary root and store with a real coordinator-only DACL.
        # The host cannot set the owner to BUILTIN\Administrators (no
        # SeRestorePrivilege), so the test account's SID is supplied as the
        # coordinator identity; the production default remains
        # Administrators/SYSTEM. The OS checker is not mocked.
        output = subprocess.check_output(
            ["whoami", "/user", "/fo", "csv", "/nh"], text=True
        )
        sid = next(csv.reader(io.StringIO(output)))[1].strip()
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp) / "parent"
            root = parent / "Aegis"
            root.mkdir(parents=True)
            store = root / "coordinator-keys.json"
            store.write_bytes(permit_support.TRUST_STORE.read_bytes())
            for target in (parent, root, store):
                grant = f"*{sid}:(OI)(CI)F" if target.is_dir() else f"*{sid}:F"
                system = (
                    "*S-1-5-18:(OI)(CI)F"
                    if target.is_dir()
                    else "*S-1-5-18:F"
                )
                applied = subprocess.run(
                    [
                        "icacls", str(target), "/inheritance:r",
                        "/grant:r", grant, system,
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if applied.returncode != 0:
                    self.skipTest(
                        "this host cannot set a coordinator-only ACL: "
                        + (applied.stderr.strip() or applied.stdout.strip())
                    )
            with mock.patch.object(
                cg, "default_coordinator_keys_path", return_value=store
            ), mock.patch.object(
                cg.signing, "default_coordinator_root", return_value=root
            ), mock.patch.object(
                cg.signing,
                "COORDINATOR_SIDS",
                frozenset({sid, "S-1-5-18", "S-1-5-32-544"}),
            ), self._production_store():
                trusted = cg.load_trusted_store(CHECKOUT)
        self.assertEqual(trusted, permit_support.TRUSTED_KEYS)

    def test_store_symlink_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "target.json"
            target.write_bytes(permit_support.TRUST_STORE.read_bytes())
            link = root / "coordinator-keys.json"
            try:
                os.symlink(target, link)
            except (OSError, NotImplementedError):
                self.skipTest("this host cannot create a file symlink")
            errors = cg.signing.secure_path_errors(link)
        self.assertTrue(any("symlink" in item for item in errors), errors)

    def test_secure_path_rejects_a_lane_owned_store(self):
        _require_non_root_lane_fixture("secure_path_rejects_a_lane_owned_store")
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp) / "parent"
            with windows_acl_support.lane_default_owner():
                root = parent / "Aegis"
                root.mkdir(parents=True)
                store = root / "coordinator-keys.json"
                store.write_bytes(permit_support.TRUST_STORE.read_bytes())
            windows_acl_support.protect_parent(parent)
            with mock.patch.object(
                cg.signing, "default_coordinator_root", return_value=root
            ):
                errors = cg.signing.secure_path_errors(store)
        self.assertTrue(errors)
        if os.name == "nt":
            self.assertTrue(
                any("owned by" in item or "write access" in item for item in errors),
                errors,
            )
            self.assertTrue(any("S-1-" in item for item in errors), errors)
        else:
            self.assertTrue(
                any("uid" in item or "writable" in item for item in errors), errors
            )

    @staticmethod
    def _signed_permit_with_key(seed):
        data = permit_support.make_data(
            "permit_container.json", checkout=CHECKOUT
        )
        return cg.Permit.from_mapping(data).sign(seed)



class AnchorKeyCases(unittest.TestCase):
    """B2-2: the HMAC key's parent is checked before creation and read is private."""

    def test_creation_checks_the_parent_before_writing_anything(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing_dir = Path(tmp) / "missing"
            key = missing_dir / cg.ANCHOR_KEY_NAME
            with mock.patch.object(
                cg, "default_anchor_key_path", return_value=key
            ), mock.patch.object(
                cg,
                "coordinator_dir_errors",
                _ORIGINAL_TEST_HOOKS["coordinator_dir_errors"],
            ):
                with self.assertRaises(cg.PermitError) as raised:
                    cg.read_anchor_key()
        self.assertIn("absent", str(raised.exception).lower())
        self.assertFalse(missing_dir.exists())
        self.assertFalse(key.exists())

    def test_lane_owned_anchor_key_is_denied(self):
        _require_non_root_lane_fixture("lane_owned_anchor_key_is_denied")
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp) / "parent"
            with windows_acl_support.lane_default_owner():
                root = parent / "Aegis"
                root.mkdir(parents=True)
                key = root / cg.ANCHOR_KEY_NAME
                key.write_text(os.urandom(32).hex(), encoding="ascii")
            windows_acl_support.protect_parent(parent)
            with mock.patch.object(
                cg, "default_anchor_key_path", return_value=key
            ), mock.patch.object(
                cg,
                "coordinator_dir_errors",
                _ORIGINAL_TEST_HOOKS["coordinator_dir_errors"],
            ), mock.patch.object(
                cg, "anchor_key_errors", _ORIGINAL_TEST_HOOKS["anchor_key_errors"]
            ), mock.patch.object(
                cg.signing, "default_coordinator_root", return_value=root
            ):
                with self.assertRaises(cg.PermitError) as raised:
                    cg.read_anchor_key()
        message = str(raised.exception).lower()
        self.assertTrue(
            "owned by" in message
            or "write access" in message
            or "uid" in message
            or "writable" in message,
            message,
        )



    def test_a_new_insecure_key_is_not_left_behind(self):
        with tempfile.TemporaryDirectory() as tmp:
            key = Path(tmp) / cg.ANCHOR_KEY_NAME
            with mock.patch.object(
                cg, "default_anchor_key_path", return_value=key
            ), mock.patch.object(
                cg, "coordinator_dir_errors", return_value=[]
            ), mock.patch.object(
                cg, "anchor_key_errors", return_value=["lane-readable key"]
            ):
                with self.assertRaises(cg.PermitError) as raised:
                    cg.read_anchor_key()
            self.assertIn("lane-readable key", str(raised.exception))
            self.assertFalse(key.exists())

class RealGitHubPayloadCases(unittest.TestCase):
    """The real issue-comment payload has no repository_url field."""

    COMMENT_ID = 7567790277

    def real_payload(self):
        return fixture("github_issue_comment_real.json")

    def permit_for_payload(self):
        payload = self.real_payload()
        data = permit_support.make_data(
            "permit_container.json",
            checkout=CHECKOUT,
            issuer={
                "login": payload["user"]["login"],
                "record_url": payload["html_url"],
                "record_id": payload["id"],
            },
        )
        return cg.Permit.from_mapping(data).sign(permit_support.TEST_SEED)

    def test_fixture_is_the_real_shape_without_repository_url(self):
        payload = self.real_payload()
        self.assertEqual(payload["id"], self.COMMENT_ID)
        self.assertNotIn("repository_url", payload)
        for field in ("id", "user", "html_url", "issue_url", "body"):
            self.assertIn(field, payload)

    def test_real_shape_passes_provenance_and_only_the_binding_is_missing(self):
        permit_obj = self.permit_for_payload()
        payload = self.real_payload()
        self.assertEqual(
            cg.verify_issuer(permit_obj, lambda url: payload),
            [
                "issuer record body does not contain the canonical "
                "AEGIS-CLEANUP-PERMIT binding block; denying"
            ],
        )

    def test_real_shape_with_the_exact_binding_block_is_accepted(self):
        permit_obj = self.permit_for_payload()
        payload = dict(self.real_payload())
        payload["body"] = cg.permit_binding_block(permit_obj)
        self.assertEqual(cg.verify_issuer(permit_obj, lambda url: payload), [])

    def test_wrong_repository_url_when_present_is_still_denied(self):
        permit_obj = self.permit_for_payload()
        payload = dict(self.real_payload())
        payload["repository_url"] = (
            "https://api.github.com/repos/someone/else"
        )
        payload["body"] = cg.permit_binding_block(permit_obj)
        errors = cg.verify_issuer(permit_obj, lambda url: payload)
        self.assertTrue(any("repository_url" in item for item in errors), errors)

    def test_forged_html_repository_is_denied_with_the_real_shape(self):
        permit_obj = self.permit_for_payload()
        payload = dict(self.real_payload())
        payload["html_url"] = (
            "https://github.com/someone/else/issues/1#issuecomment-7567790277"
        )
        payload["body"] = cg.permit_binding_block(permit_obj)
        errors = cg.verify_issuer(permit_obj, lambda url: payload)
        self.assertTrue(any("not in this project's repository" in item for item in errors), errors)


class VolumeIdentityCases(unittest.TestCase):
    """M1: a volume's identity includes docker volume inspect CreatedAt."""

    VOLUME = "waypoint-pm-563-p16qa_db"

    class Engine:
        VOLUME_NAME = "waypoint-pm-563-p16qa_db"

        def __init__(self, created_at, name=None):
            self.created_at = list(created_at)
            self.inventory_calls = []
            self.execute_calls = []
            if name is not None:
                self.VOLUME_NAME = name

        def __call__(self, argv):
            argv = list(argv)
            self.inventory_calls.append(argv)
            if argv[:2] == ["docker", "ps"]:
                return ""
            if argv[:3] == ["docker", "volume", "ls"]:
                return json.dumps(
                    {"Name": self.VOLUME_NAME, "Driver": "local", "Labels": ""}
                )
            if argv[:3] == ["docker", "volume", "inspect"]:
                detail = fixture("docker_volume_inspect.json")[0]
                detail["CreatedAt"] = self.created_at.pop(0)
                detail["Name"] = argv[3]
                return json.dumps([detail])
            raise AssertionError("unexpected inventory command: " + " ".join(argv))

        def execute(self, argv):
            self.execute_calls.append(list(argv))
            return 0

    VOLUME_NAME = "waypoint-pm-563-p16qa_db"

    def test_real_volume_inspect_fixture_supplies_created_at_and_labels(self):
        active = self.Engine(["2026-12-09T17:55:31Z"])
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp) / "checkout"
            checkout.mkdir()
            state = Path(tmp) / "state"
            state.mkdir()
            guard = make_guard(active, checkout=checkout, state_dir=state)
            resources = guard.inventory(TARGET, POLICY)
        self.assertEqual(len(resources), 1)
        volume = resources[0]
        self.assertEqual(volume.kind, "volume")
        self.assertEqual(volume.created_at, "2026-12-09T17:55:31Z")
        self.assertEqual(volume.driver, "local")
        self.assertEqual(volume.labels["aegis.owner"], "lane/563-p16qa")
        self.assertIn(
            ["docker", "volume", "inspect", self.VOLUME],
            active.inventory_calls,
        )

    def _identity(self, created_at, name=None):
        name = name or self.VOLUME
        detail = fixture("docker_volume_inspect.json")[0]
        return cg.Resource(
            kind="volume",
            id=name,
            name=name,
            labels=cg._labels(detail["Labels"]),
            status="owned",
            target=TARGET,
            created_at=created_at,
            driver="local",
            mountpoint=detail["Mountpoint"],
            options=cg._options_text(detail.get("Options")),
            scope=detail["Scope"],
        ).identity()

    def test_recreated_same_name_and_labels_is_a_replacement_and_retained(self):
        active = self.Engine(
            ["2026-12-09T17:55:31Z", "2026-12-09T18:00:00Z"]
        )
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp) / "checkout"
            checkout.mkdir()
            state = Path(tmp) / "state"
            state.mkdir()
            permit_obj = permit(
                "permit_lane_volumes.json",
                checkout=checkout,
                resources=(self.VOLUME,),
                resource_identities={
                    self.VOLUME: self._identity("2026-12-09T17:55:31Z")
                },
                volumes=True,
            )
            result = make_guard(
                active, checkout=checkout, state_dir=state
            ).run(
                "docker volume rm " + self.VOLUME,
                permit_obj,
                POLICY,
            )
        self.assertFalse(result.allowed)
        joined = " | ".join(result.verdict.reasons)
        self.assertIn("changed identity", joined)
        self.assertIn("no longer the same object", joined)
        self.assertEqual(active.execute_calls, [])

    def test_replacement_before_the_first_inventory_is_denied_and_not_executed(self):
        active = self.Engine(["2026-12-09T18:00:00Z"])
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp) / "checkout"
            checkout.mkdir()
            state = Path(tmp) / "state"
            state.mkdir()
            permit_obj = permit(
                "permit_lane_volumes.json",
                checkout=checkout,
                resources=(self.VOLUME,),
                resource_identities={
                    self.VOLUME: self._identity("2026-12-09T17:55:31Z")
                },
                volumes=True,
            )
            result = make_guard(
                active, checkout=checkout, state_dir=state
            ).run(
                "docker volume rm " + self.VOLUME,
                permit_obj,
                POLICY,
            )
        self.assertFalse(result.allowed)
        joined = " | ".join(result.verdict.reasons)
        self.assertIn("replaced before the first inventory", joined)
        self.assertIn("not the object the permit was issued for", joined)
        self.assertEqual(active.execute_calls, [])

    def test_identity_covers_mountpoint_options_and_scope(self):
        base = {
            "kind": "volume",
            "id": self.VOLUME,
            "name": self.VOLUME,
            "labels": {},
            "status": "owned",
            "target": TARGET,
            "created_at": "2026-12-09T17:55:31Z",
            "driver": "local",
            "mountpoint": "/var/lib/docker/volumes/a/_data",
            "options": "",
            "scope": "local",
        }
        first = cg.Resource(**base)
        changed_mount = cg.Resource(**dict(base, mountpoint="/var/lib/docker/volumes/b/_data"))
        changed_options = cg.Resource(**dict(base, options='{"type":"nfs"}'))
        changed_scope = cg.Resource(**dict(base, scope="global"))
        self.assertNotEqual(first.identity(), changed_mount.identity())
        self.assertNotEqual(first.identity(), changed_options.identity())
        self.assertNotEqual(first.identity(), changed_scope.identity())
        permit_obj = permit(
            "permit_lane_volumes.json",
            resources=(self.VOLUME,),
            resource_identities={self.VOLUME: first.identity()},
            volumes=True,
        )
        self.assertTrue(
            cg.replacement_errors((first,), (changed_mount,), permit_obj)
        )

    def test_volume_permit_without_an_identity_is_denied(self):
        permit_obj = permit(
            "permit_lane_volumes.json",
            resources=(self.VOLUME,),
            resource_identities={},
            volumes=True,
        )
        errors = cg.validate_permit(permit_obj, POLICY, NOW)
        self.assertTrue(
            any("no expected identity hash" in item for item in errors), errors
        )

    def test_hex_named_volume_requires_an_identity_in_permit_validation(self):
        hex_volume = "deadbeefdead"
        permit_obj = permit(
            "permit_lane_volumes.json",
            resources=(hex_volume,),
            resource_identities={},
            resource_kinds={hex_volume: "volume"},
            volumes=True,
        )
        errors = cg.validate_permit(permit_obj, POLICY, NOW)
        self.assertTrue(
            any(
                "volume 'deadbeefdead' has no expected identity hash" in item
                for item in errors
            ),
            errors,
        )

    def test_hex_named_volume_is_captured_as_a_volume_at_issuance(self):
        hex_volume = "deadbeefdead"
        active = self.Engine(["2026-12-09T17:55:31Z"], name=hex_volume)
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / "permit.json"
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = cg.main(
                    [
                        "permit",
                        "--target", TARGET,
                        "--resources", hex_volume,
                        "--volumes",
                        "--checkout", str(CHECKOUT),
                        "--issuer-login", "ModernNomad-98",
                        "--issuer-record-url",
                        "https://github.com/ModernNomad-98/Project-Aegis/issues/910#issuecomment-7564937071",
                        "--expiry", "2026-12-09T20:00:00Z",
                        "--prefix", "waypoint-pm",
                        "--lane", "563-p16qa",
                        "--signing-key-file", str(permit_support.SEED_FILE),
                        "--out", str(destination),
                    ],
                    runner=active,
                    now=NOW,
                )
            self.assertEqual(code, 0)
            payload = json.loads(destination.read_text(encoding="utf-8"))
        self.assertEqual(payload["resource_kinds"], {hex_volume: "volume"})
        self.assertEqual(
            payload["resource_identities"][hex_volume],
            self._identity("2026-12-09T17:55:31Z", name=hex_volume),
        )

    def test_hex_named_volume_declared_as_a_container_is_denied_at_first_inventory(self):
        hex_volume = "deadbeefdead"
        active = self.Engine(["2026-12-09T17:55:31Z"], name=hex_volume)
        permit_obj = permit(
            "permit_lane_volumes.json",
            resources=(hex_volume,),
            resource_identities={},
            resource_kinds={hex_volume: "container"},
            volumes=True,
        )
        verdict = make_guard(active).check(
            "docker volume rm " + hex_volume, permit_obj, POLICY
        )
        self.assertFalse(verdict.allowed)
        joined = " | ".join(verdict.reasons)
        self.assertIn("not declared as a volume", joined)
        self.assertIn("retained", joined)
        self.assertEqual(active.execute_calls, [])


class AmbiguousIdentityCases(unittest.TestCase):
    """R2: an object whose replacement cannot be distinguished is retained."""

    def test_duplicate_name_is_denied_and_retained(self):
        active = engine("inventory_ambiguous.json")
        verdict = make_guard(active).check(
            "docker rm cccccccccccc",
            permit(resources=["cccccccccccc"]),
            POLICY,
        )
        self.assertFalse(verdict.allowed)
        self.assertIn("ambiguous", " | ".join(verdict.reasons))
        self.assertIn("retained", " | ".join(verdict.reasons))
        self.assertEqual(active.execute_calls, [])

    def test_duplicate_id_is_reported(self):
        rows = fixture("inventory_ambiguous.json")
        duplicate = dict(rows[1])
        duplicate["name"] = "a-different-name"
        errors = cg.identity_ambiguity_errors(
            cg.build_inventory(rows + [duplicate], TARGET, POLICY)
        )
        self.assertTrue(any("share ID" in item for item in errors), errors)


if __name__ == "__main__":
    unittest.main()
