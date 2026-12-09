"""Acceptance tests for AEGIS-DESTRUCTIVE-CLEANUP-001 (cleanup_guard).

Every Docker/Supabase interaction goes through FakeEngine: no test starts a
real container engine or the Supabase CLI.
"""

import contextlib
import dataclasses
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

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


def setUpModule():
    # Belt and braces: every test injects a fake issuer fetcher, and a test
    # that forgets one must not reach the network. The production-fetcher test
    # patches this function locally.
    cg.urllib.request.urlopen = _blocked_urlopen


def tearDownModule():
    cg.urllib.request.urlopen = _REAL_URLOPEN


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
    data = fixture(name)
    data.update(overrides)
    data["checkout"] = str(overrides.get("checkout", CHECKOUT))
    loaded = cg.Permit.from_mapping(data)
    fake_issuer.body = cg.permit_binding_block(loaded)
    return loaded


def permit_with(name="permit_lane.json", **changes):
    loaded = dataclasses.replace(permit(name), **changes)
    fake_issuer.body = cg.permit_binding_block(loaded)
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


def make_guard(active, executor=None, issuer_fetcher=fake_issuer, **kwargs):
    """A Guard with a fake issuer fetcher, so tests never reach the network."""

    return cg.Guard(
        active,
        executor if executor is not None else active.execute,
        now=lambda: NOW,
        issuer_fetcher=issuer_fetcher,
        **kwargs,
    )


class FakeEngine:
    """An in-memory Docker engine. Inventory reads and execution never leave it."""

    def __init__(self, rows, remove=()):
        self.containers = [dict(row) for row in rows if row.get("kind") == "container"]
        self.volumes = [dict(row) for row in rows if row.get("kind") == "volume"]
        self.remove = set(remove)
        self.inventory_calls = []
        self.execute_calls = []

    def __call__(self, argv):
        argv = list(argv)
        self.inventory_calls.append(argv)
        if argv[:2] == ["docker", "ps"]:
            rows = self.containers
        elif argv[:3] == ["docker", "volume", "ls"]:
            rows = self.volumes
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
                        "--out", str(destination),
                    ],
                    now=NOW,
                )
            self.assertEqual(code, 0)
            payload = json.loads(destination.read_text(encoding="utf-8"))
            self.assertIs(payload["volumes"], False)
            self.assertEqual(payload["target"], TARGET)
            self.assertEqual(payload["schema"], cg.PERMIT_SCHEMA)
            self.assertIs(payload["one_use"], True)
            self.assertEqual(payload["checkout"], str(CHECKOUT))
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
            checkout = Path(tmp)
            destination = checkout / "permit.json"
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
            self.read_index += 1
        if argv[:2] == ["docker", "ps"]:
            kind = "container"
        elif argv[:3] == ["docker", "volume", "ls"]:
            kind = "volume"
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
        self.assertIn("v1 permit", str(raised.exception))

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
            reused = dataclasses.replace(
                original,
                permit_id="CP-REUSED-NONCE",
                nonce=original.nonce,
            )
            fake_issuer.body = cg.permit_binding_block(reused)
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

    def test_default_ledger_is_under_the_checkout(self):
        active = engine("inventory_lane.json", remove={"aaaaaaaaaaaa"})
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            permit_obj = permit("permit_container.json", checkout=checkout)
            result = make_guard(active, checkout=checkout).run(
                "docker rm aaaaaaaaaaaa", permit_obj, POLICY
            )
            default = cg.default_ledger_path(checkout)
            self.assertTrue(default.is_file(), default)
            self.assertEqual(default, checkout / ".aegis" / "cleanup-ledger.json")
        self.assertTrue(result.allowed)

    def test_cli_run_resolves_relative_permit_against_checkout_from_another_cwd(self):
        active = engine("inventory_lane.json")
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp) / "checkout"
            (checkout / ".aegis").mkdir(parents=True)
            data = fixture("permit_lane_volumes.json")
            data["checkout"] = str(checkout)
            fake_issuer.body = cg.permit_binding_block(
                cg.Permit.from_mapping(data)
            )
            (checkout / ".aegis" / "cleanup-permit.json").write_text(
                json.dumps(data), encoding="utf-8"
            )
            elsewhere = Path(tmp) / "elsewhere"
            elsewhere.mkdir()
            output = io.StringIO()
            with contextlib.chdir(elsewhere), contextlib.redirect_stdout(output):
                code = cg.main(
                    [
                        "run",
                        "--permit", ".aegis/cleanup-permit.json",
                        "--checkout", str(checkout),
                        "--command", "supabase stop --project-id " + TARGET + " --no-backup",
                        "--ledger", ".aegis/cleanup-ledger.json",
                        "--dry-run",
                    ],
                    runner=active,
                    executor=active.execute,
                    now=NOW,
                    issuer_fetcher=fake_issuer,
                )
            payload = json.loads(output.getvalue())
        self.assertEqual(code, 0)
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
        self.assertNotIn('"<checkout>', command)

    def test_cli_wrong_checkout_is_denied(self):
        active = engine("inventory_lane.json")
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp) / "checkout"
            checkout.mkdir()
            data = fixture("permit_lane_volumes.json")
            data["checkout"] = str(CHECKOUT)
            fake_issuer.body = cg.permit_binding_block(
                cg.Permit.from_mapping(data)
            )
            permit_path = checkout / "permit.json"
            permit_path.write_text(json.dumps(data), encoding="utf-8")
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

class IssuerVerificationCases(unittest.TestCase):
    """B1: the issuer record is fetched and verified, not structural only."""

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
                permit_obj = dataclasses.replace(permit_obj, checkout=str(checkout))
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
    """B2: one checkout ledger, and an atomic O_CREAT|O_EXCL reservation."""

    def active_engine(self):
        return engine("inventory_lane.json", remove={"aaaaaaaaaaaa"})

    def test_out_of_checkout_ledger_is_denied(self):
        active = self.active_engine()
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp) / "checkout"
            checkout.mkdir()
            outside = Path(tmp) / "outside-ledger.json"
            result = make_guard(active, checkout=checkout).run(
                "docker rm aaaaaaaaaaaa",
                permit("permit_container.json", checkout=checkout),
                POLICY,
                ledger_path=outside,
            )
        self.assertFalse(result.allowed)
        self.assertIn("checkout ledger", " | ".join(result.verdict.reasons))
        self.assertEqual(active.execute_calls, [])
        self.assertFalse(outside.exists())

    def test_alternate_in_checkout_ledger_is_denied(self):
        active = self.active_engine()
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            alternate = checkout / ".aegis" / "other-ledger.json"
            result = make_guard(active, checkout=checkout).run(
                "docker rm aaaaaaaaaaaa",
                permit("permit_container.json", checkout=checkout),
                POLICY,
                ledger_path=alternate,
            )
        self.assertFalse(result.allowed)
        self.assertIn("checkout ledger", " | ".join(result.verdict.reasons))
        self.assertEqual(active.execute_calls, [])
        self.assertFalse(alternate.exists())

    def test_same_permit_with_two_ledger_paths_denies_the_second_use(self):
        active = self.active_engine()
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            ledger = cg.default_ledger_path(checkout)
            guard = make_guard(active, checkout=checkout)
            permit_obj = permit("permit_container.json", checkout=checkout)
            first = guard.run(
                "docker rm aaaaaaaaaaaa", permit_obj, POLICY, ledger_path=ledger
            )
            self.assertTrue(first.allowed)
            other_path = Path(tmp) / "elsewhere.json"
            second = guard.run(
                "docker rm aaaaaaaaaaaa", permit_obj, POLICY, ledger_path=other_path
            )
            self.assertFalse(second.allowed)
            self.assertIn("checkout ledger", " | ".join(second.verdict.reasons))
            third = guard.run(
                "docker rm aaaaaaaaaaaa", permit_obj, POLICY, ledger_path=ledger
            )
            self.assertFalse(third.allowed)
            self.assertIn("already used", " | ".join(third.verdict.reasons))
        self.assertEqual(len(active.execute_calls), 1)
        self.assertFalse(other_path.exists())

    def test_reused_nonce_denies_regardless_of_ledger_path(self):
        active = self.active_engine()
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            ledger = cg.default_ledger_path(checkout)
            guard = make_guard(active, checkout=checkout)
            original = permit("permit_container.json", checkout=checkout)
            first = guard.run(
                "docker rm aaaaaaaaaaaa", original, POLICY, ledger_path=ledger
            )
            self.assertTrue(first.allowed)
            reused = dataclasses.replace(
                original, permit_id="CP-REUSED-NONCE", nonce=original.nonce
            )
            fake_issuer.body = cg.permit_binding_block(reused)
            wrong_path = guard.run(
                "docker rm aaaaaaaaaaaa",
                reused,
                POLICY,
                ledger_path=Path(tmp) / "other.json",
            )
            self.assertFalse(wrong_path.allowed)
            canonical = guard.run(
                "docker rm aaaaaaaaaaaa", reused, POLICY, ledger_path=ledger
            )
            self.assertFalse(canonical.allowed)
            self.assertIn("nonce", " | ".join(canonical.verdict.reasons).lower())
        self.assertEqual(len(active.execute_calls), 1)

    def test_a_held_lock_denies_a_second_reservation(self):
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            ledger = cg.default_ledger_path(checkout)
            permit_obj = permit("permit_container.json", checkout=checkout)
            lock = cg.ledger_lock_path(ledger)
            lock.parent.mkdir(parents=True)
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
            checkout = Path(tmp)
            ledger = cg.default_ledger_path(checkout)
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
            checkout = Path(tmp)
            ledger = cg.default_ledger_path(checkout)
            permit_obj = permit("permit_container.json", checkout=checkout)
            barrier = threading.Barrier(2)
            outcomes = []

            def worker():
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

            threads = [threading.Thread(target=worker) for _ in range(2)]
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



if __name__ == "__main__":
    unittest.main()
