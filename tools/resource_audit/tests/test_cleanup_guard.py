"""Acceptance tests for AEGIS-DESTRUCTIVE-CLEANUP-001 (cleanup_guard).

Every Docker/Supabase interaction goes through FakeEngine: no test starts a
real container engine or the Supabase CLI.
"""

import contextlib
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


def fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def permit(name="permit_lane.json", **overrides):
    data = fixture(name)
    data.update(overrides)
    return cg.Permit.from_mapping(data)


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
        verdict = cg.Guard(active, active.execute, now=lambda: NOW).check(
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
            ledger = Path(tmp) / "ledger.jsonl"
            result = cg.Guard(active, active.execute, now=lambda: NOW).run(
                "docker rm aaaaaaaaaaaa",
                permit("permit_container.json"),
                POLICY,
                ledger_path=ledger,
            )
            self.assertTrue(result.allowed)
            self.assertTrue(result.executed)
            self.assertEqual(result.exit_code, 0)
            self.assertEqual(result.diff.disappeared, ("aaaaaaaaaaaa",))
            self.assertEqual(result.diff.errors, ())
            records = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["status"], "proved")
            self.assertEqual(records[0]["disappeared"], ["aaaaaaaaaaaa"])
            self.assertEqual(records[0]["declared_resources"], ["aaaaaaaaaaaa"])

    def test_case_7_config_default_is_not_used_when_explicit_lane_id_is_permitted(self):
        active = engine(
            "inventory_lane.json",
            remove={"aaaaaaaaaaaa", "bbbbbbbbbbbb", "vol-lane-1"},
        )
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.jsonl"
            result = cg.Guard(active, active.execute, now=lambda: NOW).run(
                "supabase stop --project-id " + TARGET + " --no-backup",
                permit("permit_lane_volumes.json"),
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
        verdict = cg.Guard(active, active.execute, now=lambda: NOW).check(
            "docker rm aaaaaaaaaaaa", permit("permit_container.json"), POLICY
        )
        self.assertFalse(verdict.allowed)
        self.assertIn("foreign", " | ".join(verdict.reasons).lower())

    def test_unknown_object_denies_cleanup(self):
        active = engine("inventory_unknown.json")
        verdict = cg.Guard(active, active.execute, now=lambda: NOW).check(
            "docker rm aaaaaaaaaaaa", permit("permit_container.json"), POLICY
        )
        self.assertFalse(verdict.allowed)
        self.assertIn("unknown", " | ".join(verdict.reasons).lower())

    def test_shared_object_denies_cleanup(self):
        active = engine("inventory_shared.json")
        verdict = cg.Guard(active, active.execute, now=lambda: NOW).check(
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
        guard = cg.Guard(active, active.execute, now=lambda: NOW)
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
        verdict = cg.Guard(active, active.execute, now=lambda: NOW).check(
            "docker rm aaaaaaaaaaaa", expired, POLICY
        )
        self.assertFalse(verdict.allowed)
        self.assertIn("permit expired", " | ".join(verdict.reasons))

    def test_lane_approver_is_not_the_coordinator(self):
        bad = permit("permit_container.json", approver="lane")
        active = engine("inventory_lane.json")
        verdict = cg.Guard(active, active.execute, now=lambda: NOW).check(
            "docker rm aaaaaaaaaaaa", bad, POLICY
        )
        self.assertFalse(verdict.allowed)
        self.assertIn("approver must name the coordinator", " | ".join(verdict.reasons))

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
        verdict = cg.Guard(active, active.execute, now=lambda: NOW).check(
            "docker rm waypoint-pm-563-p16qa-db",
            permit(resources=["waypoint-pm-563-p16qa-db"]),
            POLICY,
        )
        self.assertFalse(verdict.allowed)
        self.assertIn("not an exact container ID", " | ".join(verdict.reasons))

    def test_volume_removal_needs_a_volumes_permit_and_exact_id(self):
        active = engine("inventory_lane.json", remove={"vol-lane-1"})
        result = cg.Guard(active, active.execute, now=lambda: NOW).run(
            "docker volume rm vol-lane-1",
            permit(resources=["vol-lane-1"], volumes=True),
            POLICY,
        )
        self.assertTrue(result.allowed)
        self.assertEqual(result.diff.disappeared, ("vol-lane-1",))

        denied = cg.Guard(active, active.execute, now=lambda: NOW).check(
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
                guard = cg.Guard(active, active.execute, now=lambda: NOW)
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
        guard = cg.Guard(active, active.execute, now=lambda: NOW)
        result = guard.run(
            "docker rm e22222222222",
            permit(resources=["e22222222222"]),
            POLICY,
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
        guard = cg.Guard(active, active.execute, now=lambda: NOW)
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
        guard = cg.Guard(active, active.execute, now=lambda: NOW)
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
                guard = cg.Guard(active, active.execute, now=lambda: NOW)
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
        guard = cg.Guard(active, active.execute, now=lambda: NOW)
        verdict = guard.check(
            "docker compose -p " + TARGET + " down",
            permit("permit_lane_volumes.json"),
            POLICY,
        )
        self.assertTrue(verdict.allowed, verdict.reasons)


class LedgerAndCliCases(unittest.TestCase):
    def test_ledger_appends_denied_then_proved(self):
        active = engine("inventory_lane.json", remove={"aaaaaaaaaaaa"})
        guard = cg.Guard(active, active.execute, now=lambda: NOW)
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.jsonl"
            guard.run(
                "supabase stop --workdir . --no-backup",
                permit(),
                POLICY,
                ledger_path=ledger,
            )
            guard.run(
                "docker rm aaaaaaaaaaaa",
                permit("permit_container.json"),
                POLICY,
                ledger_path=ledger,
            )
            records = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([record["status"] for record in records], ["denied", "proved"])
        self.assertEqual(records[0]["rule_id"], cg.RULE_ID)
        self.assertEqual(records[1]["disappeared"], ["aaaaaaaaaaaa"])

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
            with contextlib.redirect_stdout(io.StringIO()):
                code = cg.main(
                    [
                        "permit",
                        "--target", TARGET,
                        "--resources", "aaaaaaaaaaaa",
                        "--no-volumes",
                        "--approver", "coordinator",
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
                    ],
                    now=NOW,
                )
        self.assertEqual(code, 0)
        payload = json.loads(output.getvalue())
        self.assertTrue(payload["allowed"])
        self.assertEqual(payload["diff"]["disappeared"], ["aaaaaaaaaaaa"])

    def test_cli_permit_accepts_the_minimal_shape_and_run_still_needs_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / "permit.json"
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = cg.main(
                    [
                        "permit",
                        "--target", TARGET,
                        "--resources", "aaaaaaaaaaaa",
                        "--no-volumes",
                        "--approver", "coordinator",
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
                        "--dry-run",
                        "--ledger", str(Path(tmp) / "ledger.jsonl"),
                    ],
                    runner=active,
                    executor=active.execute,
                    now=NOW,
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
                        "--approver", "coordinator",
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
            result = cg.Guard(active, active.execute, now=lambda: NOW).run(
                "docker rm aaaaaaaaaaaa",
                permit("permit_container.json"),
                POLICY,
            )
        self.assertTrue(result.allowed)
        self.assertEqual(len(active.execute_calls), 1)


if __name__ == "__main__":
    unittest.main()
