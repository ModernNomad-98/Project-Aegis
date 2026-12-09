"""Acceptance tests for the phase-2 cleanup PreToolUse hook.

Every Docker inventory read is injected from JSON fixtures, so no test starts
Docker, Supabase, the cleanup guard executor or the proposed command.
"""

import contextlib
import importlib.util
import io
import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


cg = _load("cleanup_guard", ROOT / "cleanup_guard.py")
ch = _load("cleanup_hook", ROOT / "cleanup_hook.py")

NOW = datetime(2026, 12, 9, 18, 0, tzinfo=timezone.utc)
TARGET = "waypoint-pm-563-p16qa"
POLICY = cg.Policy("waypoint-pm", "563-p16qa")
_UNSET = object()


def fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def inventory(name, policy=POLICY):
    return cg.build_inventory(fixture(name), TARGET, policy)


def bash_payload(command):
    return {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": command},
    }


def denial_text(payload):
    return " | ".join(payload["reasons"])


class HookCase(unittest.TestCase):
    """Shared helpers: run the real hook CLI with a fake inventory."""

    def run_hook(
        self,
        *,
        command=None,
        raw_stdin=None,
        permit_name="permit_lane_volumes.json",
        inventory_name="inventory_lane.json",
        inventory_override=_UNSET,
        prefix="waypoint-pm",
        lane="563-p16qa",
        extra_args=(),
        permit_loader=None,
        runner=None,
    ):
        argv = []
        if prefix is not None:
            argv.extend(["--prefix", prefix])
        if lane is not None:
            argv.extend(["--lane", lane])
        if permit_name is not None:
            argv.extend(["--permit", str(FIXTURES / permit_name)])
        argv.extend(extra_args)
        if raw_stdin is None:
            raw_stdin = json.dumps(bash_payload(command))
        resources = (
            inventory(inventory_name)
            if inventory_override is _UNSET
            else inventory_override
        )
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = ch.main(
                argv,
                stdin=io.StringIO(raw_stdin),
                inventory=resources,
                permit_loader=permit_loader,
                runner=runner,
                now=NOW,
            )
        return code, stdout.getvalue(), stderr.getvalue()

    def assert_denied(self, code, stdout, stderr, needle=None):
        self.assertEqual(code, ch.EXIT_DENY)
        self.assertEqual(stdout, "")
        lines = stderr.strip().splitlines()
        self.assertEqual(len(lines), 1, stderr)
        payload = json.loads(lines[0])
        self.assertEqual(payload["schema"], ch.DENY_SCHEMA)
        self.assertEqual(payload["rule_id"], cg.RULE_ID)
        self.assertEqual(payload["decision"], "deny")
        self.assertFalse(payload["allowed"])
        if needle:
            self.assertIn(needle.lower(), denial_text(payload).lower())
        return payload

    def assert_allowed(self, code, stdout, stderr):
        self.assertEqual(code, ch.EXIT_ALLOW)
        self.assertEqual(stdout, "")
        self.assertEqual(stderr, "")


class HookAcceptanceCases(HookCase):
    """The eight owner cases for the phase-2 hook, in order."""

    # (1) supabase stop --no-backup with no --project-id -> deny
    def test_case_1_missing_project_id_is_denied(self):
        code, out, err = self.run_hook(
            command="supabase stop --workdir . --no-backup"
        )
        self.assert_denied(code, out, err, "no explicit --project-id")

    # (2) repo-default --project-id -> deny
    def test_case_2_repo_default_project_id_is_denied(self):
        code, out, err = self.run_hook(
            command="supabase stop --project-id repo-default --no-backup"
        )
        self.assert_denied(code, out, err, "does not match the approved prefix")

    # (3) --all -> deny
    def test_case_3_all_flag_is_denied(self):
        code, out, err = self.run_hook(
            command="supabase stop --project-id " + TARGET + " --all"
        )
        self.assert_denied(code, out, err, "--all is prohibited")

    # (4) explicit lane + --no-backup without a volumes permit -> deny
    def test_case_4_no_backup_without_volumes_permit_is_denied(self):
        code, out, err = self.run_hook(
            command="supabase stop --project-id " + TARGET + " --no-backup",
            permit_name="permit_lane.json",
        )
        self.assert_denied(
            code, out, err, "volume deletion requires permit.volumes=true"
        )

    # (5) valid permit + explicit lane + matching inventory -> allow
    def test_case_5_valid_permit_and_matching_inventory_are_allowed(self):
        with mock.patch(
            "subprocess.run", side_effect=AssertionError("a real process ran")
        ):
            code, out, err = self.run_hook(
                command="supabase stop --project-id " + TARGET + " --no-backup"
            )
        self.assert_allowed(code, out, err)

    # (6) non-destructive Bash -> allow
    def test_case_6_non_destructive_bash_is_allowed(self):
        for command in (
            "git status --short",
            "ls -la",
            "docker ps -a",
            "docker --context lane ps -a",
            "docker compose up -d",
            "supabase status",
        ):
            code, out, err = self.run_hook(command=command, permit_name=None)
            self.assert_allowed(code, out, err)

    # (7) malformed stdin -> deny
    def test_case_7_malformed_stdin_is_denied(self):
        for raw in ("{not json", "", "[]", '{"tool_name":"Bash"}'):
            code, out, err = self.run_hook(raw_stdin=raw, permit_name=None)
            self.assert_denied(code, out, err)
        payload = self.assert_denied(
            *self.run_hook(raw_stdin="{not json", permit_name=None)
        )
        self.assertIn("not valid JSON", payload["error"])

    # (8) foreign/UNKNOWN inventory -> deny
    def test_case_8_foreign_and_unknown_inventory_rows_are_denied(self):
        for inventory_name, needle in (
            ("inventory_foreign.json", "foreign"),
            ("inventory_unknown.json", "unknown"),
        ):
            code, out, err = self.run_hook(
                command="supabase stop --project-id " + TARGET + " --no-backup",
                inventory_name=inventory_name,
            )
            self.assert_denied(code, out, err, needle)


class HookShapeAndBypassCases(HookCase):
    """Conservative shape handling and obvious command-composition attempts."""

    def test_known_non_bash_tool_is_allowed(self):
        raw = json.dumps(
            {"tool_name": "Read", "tool_input": {"file_path": "README.md"}}
        )
        code, out, err = self.run_hook(
            raw_stdin=raw, permit_name=None, prefix=None, lane=None
        )
        self.assert_allowed(code, out, err)

    def test_unknown_tool_name_is_denied(self):
        raw = json.dumps(
            {"tool_name": "Shell", "tool_input": {"command": "docker rm aaaaaaaaaaaa"}}
        )
        code, out, err = self.run_hook(raw_stdin=raw, permit_name=None)
        self.assert_denied(code, out, err, "unrecognized tool_name")

    def test_non_string_bash_command_is_denied(self):
        raw = json.dumps({"tool_name": "Bash", "tool_input": {"command": 42}})
        code, out, err = self.run_hook(raw_stdin=raw, permit_name=None)
        self.assert_denied(code, out, err, "must be a non-empty string")

    def test_destructive_command_without_a_permit_is_denied(self):
        code, out, err = self.run_hook(
            command="docker rm aaaaaaaaaaaa", permit_name=None
        )
        self.assert_denied(code, out, err, "no cleanup permit")

    def test_expired_permit_is_denied(self):
        def expired_loader(_path):
            data = fixture("permit_lane_volumes.json")
            data["expiry"] = "2026-12-09T17:00:00Z"
            return cg.Permit.from_mapping(data)

        code, out, err = self.run_hook(
            command="supabase stop --project-id " + TARGET + " --no-backup",
            permit_loader=expired_loader,
        )
        self.assert_denied(code, out, err, "permit expired")

    def test_command_composition_and_wrappers_are_denied(self):
        for command in (
            "sudo docker rm aaaaaaaaaaaa",
            "docker rm aaaaaaaaaaaa && echo done",
            "bash -c 'docker rm aaaaaaaaaaaa'",
            "supabase stop --project-id $TARGET --no-backup",
            "supabase --workdir . stop --no-backup",
            "docker --context lane rm aaaaaaaaaaaa",
            "docker system prune -a --volumes",
        ):
            code, out, err = self.run_hook(command=command)
            self.assert_denied(code, out, err)

    def test_docker_rm_volume_flag_needs_a_volumes_permit(self):
        code, out, err = self.run_hook(
            command="docker rm -v aaaaaaaaaaaa",
            permit_name="permit_container.json",
        )
        self.assert_denied(
            code, out, err, "volume deletion requires permit.volumes=true"
        )

        code, out, err = self.run_hook(
            command="docker rm -v aaaaaaaaaaaa",
            permit_name="permit_container_volumes.json",
        )
        self.assert_allowed(code, out, err)

    def test_injected_runner_uses_only_read_only_inventory_commands(self):
        rows = fixture("inventory_lane.json")
        calls = []

        def runner(argv):
            calls.append(list(argv))
            if argv[:2] == ["docker", "ps"]:
                selected = [row for row in rows if row.get("kind") == "container"]
            elif argv[:3] == ["docker", "volume", "ls"]:
                selected = [row for row in rows if row.get("kind") == "volume"]
            else:
                raise AssertionError("unexpected command: " + " ".join(argv))
            return "\n".join(json.dumps(row) for row in selected)

        with mock.patch(
            "subprocess.run", side_effect=AssertionError("a real process ran")
        ):
            code, out, err = self.run_hook(
                command="supabase stop --project-id " + TARGET + " --no-backup",
                inventory_override=None,
                runner=runner,
            )
        self.assert_allowed(code, out, err)
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0][:2], ["docker", "ps"])
        self.assertEqual(calls[1][:3], ["docker", "volume", "ls"])

    def test_unknown_hook_argument_is_denied(self):
        code, out, err = self.run_hook(
            command="git status --short",
            permit_name=None,
            extra_args=("--bogus",),
        )
        self.assert_denied(code, out, err, "unknown hook argument")


if __name__ == "__main__":
    unittest.main()
