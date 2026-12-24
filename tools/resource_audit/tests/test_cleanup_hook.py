"""Acceptance tests for the phase-2 cleanup PreToolUse hook.

Every Docker inventory read is injected from JSON fixtures, so no test starts
Docker, Supabase, the cleanup guard executor or the proposed command.
"""

import contextlib
import dataclasses
import importlib.util
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import permit_support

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
HOOK = ROOT / "cleanup_hook.py"
TARGET = "waypoint-pm-563-p16qa"
CONTAINER_ID = "aaaaaaaaaaaa"
POLICY = cg.Policy("waypoint-pm", "563-p16qa")
_UNSET = object()

_REAL_URLOPEN = cg.urllib.request.urlopen
ISSUER_CALLS = []


def _blocked_urlopen(*args, **kwargs):
    raise AssertionError("a test attempted a real network fetch")


_ORIGINAL_TEST_HOOKS = {}


def setUpModule():
    cg.urllib.request.urlopen = _blocked_urlopen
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
        }
    )
    cg.default_coordinator_keys_path = lambda: permit_support.TRUST_STORE
    cg.load_trusted_store = lambda checkout=None: permit_support.TRUSTED_KEYS
    cg.default_anchor_key_path = lambda: permit_support.ANCHOR_KEY
    cg.anchor_key_errors = lambda path: []
    cg.default_anchor_dir = lambda: permit_support.ANCHOR_DIR
    cg.anchor_path_errors = lambda path: []
    cg.coordinator_dir_errors = lambda path: []
    cg.state_root_errors = lambda path: []
    cg.default_state_root = lambda checkout=None: (
        Path(checkout).parent / (Path(checkout).name + "-aegis-state")
        if checkout is not None
        else Path(tempfile.mkdtemp(prefix="aegis-cleanup-v55-hook-state-"))
    )
    cg._ALLOW_TEST_STATE_ROOT = True


def tearDownModule():
    cg.urllib.request.urlopen = _REAL_URLOPEN
    for name, value in _ORIGINAL_TEST_HOOKS.items():
        setattr(cg, name, value)
    cg._ALLOW_TEST_STATE_ROOT = False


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


def issuer_comment(
    comment_id=7564937071,
    login="ModernNomad-98",
    repo="ModernNomad-98/Project-Aegis",
    number=910,
    body=None,
):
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


def run_hook_process(command):
    """Run the real hook process, exercising the production sys.stdin.buffer path."""

    raw = json.dumps(bash_payload(command)).encode("utf-8")
    return subprocess.run(
        [sys.executable, "-P", "-B", str(HOOK)],
        input=raw,
        capture_output=True,
        timeout=60,
        check=False,
    )


class HookCase(unittest.TestCase):
    """Shared helpers: run the real hook CLI with a fake inventory."""

    def run_hook(
        self,
        *,
        command=None,
        raw_stdin=None,
        permit_name="permit_lane_volumes.json",
        permit_data=None,
        permit_overrides=None,
        bind_checkout=True,
        inventory_name="inventory_lane.json",
        inventory_override=_UNSET,
        prefix="waypoint-pm",
        lane="563-p16qa",
        extra_args=(),
        permit_loader=None,
        runner=None,
        reread=None,
        checkout=None,
        ledger=None,
        issuer_fetcher=fake_issuer,
        sign=True,
    ):
        if checkout is None:
            with tempfile.TemporaryDirectory() as tmp:
                default_checkout = Path(tmp) / "checkout"
                default_checkout.mkdir()
                return self._run_hook_at(
                    default_checkout,
                    command=command,
                    raw_stdin=raw_stdin,
                    permit_name=permit_name,
                    permit_data=permit_data,
                    permit_overrides=permit_overrides,
                    bind_checkout=bind_checkout,
                    inventory_name=inventory_name,
                    inventory_override=inventory_override,
                    prefix=prefix,
                    lane=lane,
                    extra_args=extra_args,
                    permit_loader=permit_loader,
                    runner=runner,
                    reread=reread,
                    ledger=ledger,
                    issuer_fetcher=issuer_fetcher,
                    sign=sign,
                )
        return self._run_hook_at(
            checkout,
            command=command,
            raw_stdin=raw_stdin,
            permit_name=permit_name,
            permit_data=permit_data,
            permit_overrides=permit_overrides,
            bind_checkout=bind_checkout,
            inventory_name=inventory_name,
            inventory_override=inventory_override,
            prefix=prefix,
            lane=lane,
            extra_args=extra_args,
            permit_loader=permit_loader,
            runner=runner,
            reread=reread,
            ledger=ledger,
            issuer_fetcher=issuer_fetcher,
            sign=sign,
        )

    def _run_hook_at(
        self,
        checkout,
        *,
        command,
        raw_stdin,
        permit_name,
        permit_data,
        permit_overrides,
        bind_checkout,
        inventory_name,
        inventory_override,
        prefix,
        lane,
        extra_args,
        permit_loader,
        runner,
        reread,
        ledger,
        issuer_fetcher,
        sign,
    ):
        checkout = Path(checkout)
        state = checkout.parent / (checkout.name + "-aegis-state")
        state.mkdir(parents=True, exist_ok=True)
        state_ledger = cg.default_ledger_path(checkout)
        if not cg.anchor_path(state_ledger).exists():
            cg.initialize_ledger_anchor(
                state_ledger,
                origin="hook-test",
                expect_rows=0,
                allow_empty_genesis=True,
                now=cg.utc_now(),
            )
        argv = ["--checkout", str(checkout)]
        if prefix is not None:
            argv.extend(["--prefix", prefix])
        if lane is not None:
            argv.extend(["--lane", lane])
        if permit_name is not None or permit_data is not None:
            if permit_data is not None:
                data = dict(permit_data)
            else:
                data = permit_support.make_data(
                    permit_name, **(permit_overrides or {})
                )
            scope = data.setdefault("scope", {})
            for field in permit_support.SCOPE_FIELDS:
                if field in data:
                    scope[field] = data.pop(field)
            if bind_checkout:
                scope["checkout"] = str(checkout)
            try:
                loaded = cg.Permit.from_mapping(data)
                signed = (
                    loaded.sign(permit_support.TEST_SEED) if sign else loaded
                )
                fake_issuer.body = cg.permit_binding_block(signed)
                written = signed.to_dict()
            except (cg.PermitError, TypeError, ValueError):
                # A deliberately invalid permit denies before any fetch; an
                # empty body keeps the fake fetcher state deterministic.
                fake_issuer.body = ""
                written = data
            destination = checkout / ".aegis" / "cleanup-permit.json"
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(json.dumps(written), encoding="utf-8")
            argv.extend(["--permit", ".aegis/cleanup-permit.json"])
        if ledger is not None:
            argv.extend(["--ledger", str(ledger)])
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
                reread=reread,
                issuer_fetcher=issuer_fetcher,
            )
        return code, stdout.getvalue(), stderr.getvalue()

    def assert_denied(self, code, stdout, stderr, needle=None):
        self.assertEqual(code, 2)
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
        self.assertEqual(code, 0)
        self.assertEqual(code, ch.EXIT_ALLOW)
        self.assertEqual(stdout, "")
        self.assertEqual(stderr, "")

    def assert_process_denied(self, completed, needle=None):
        self.assertEqual(completed.returncode, 2, completed.stderr)
        self.assertEqual(completed.returncode, ch.EXIT_DENY)
        self.assertEqual(completed.stdout, b"")
        text = completed.stderr.decode("utf-8")
        lines = text.splitlines()
        self.assertEqual(len(lines), 1, text)
        payload = json.loads(lines[0])
        self.assertEqual(payload["schema"], ch.DENY_SCHEMA)
        self.assertEqual(payload["rule_id"], cg.RULE_ID)
        self.assertEqual(payload["decision"], "deny")
        self.assertFalse(payload["allowed"])
        if needle:
            self.assertIn(needle.lower(), denial_text(payload).lower())
        return payload

    def assert_process_allowed(self, completed):
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(completed.returncode, ch.EXIT_ALLOW)
        self.assertEqual(completed.stdout, b"")
        self.assertEqual(completed.stderr, b"")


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
        def expired_loader(path):
            loaded = cg.load_permit(path)
            return dataclasses.replace(loaded, expiry="2026-12-09T17:00:00Z")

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

    def test_docker_container_rm_with_a_valid_permit_is_allowed(self):
        code, out, err = self.run_hook(
            command="docker container rm aaaaaaaaaaaa",
            permit_name="permit_container.json",
        )
        self.assert_allowed(code, out, err)

        code, out, err = self.run_hook(
            command="docker container rm -v aaaaaaaaaaaa",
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
                return "\n".join(json.dumps(row) for row in selected)
            if argv[:3] == ["docker", "volume", "ls"]:
                selected = [row for row in rows if row.get("kind") == "volume"]
                return "\n".join(json.dumps(row) for row in selected)
            if argv[:3] == ["docker", "volume", "inspect"]:
                name = argv[3]
                for row in rows:
                    if row.get("kind") == "volume" and name in (
                        row.get("Name"),
                        row.get("name"),
                        row.get("id"),
                    ):
                        return json.dumps(
                            [
                                {
                                    "CreatedAt": row.get("CreatedAt")
                                    or "2026-12-09T00:00:00Z",
                                    "Driver": "local",
                                    "Labels": row.get("Labels")
                                    or row.get("labels")
                                    or {},
                                    "Mountpoint": "/var/lib/docker/volumes/"
                                    + name
                                    + "/_data",
                                    "Name": name,
                                    "Options": None,
                                    "Scope": "local",
                                }
                            ]
                        )
            raise AssertionError("unexpected command: " + " ".join(argv))

        with mock.patch(
            "subprocess.run", side_effect=AssertionError("a real process ran")
        ):
            code, out, err = self.run_hook(
                command="supabase stop --project-id " + TARGET + " --no-backup",
                inventory_override=None,
                runner=runner,
            )
        self.assert_allowed(code, out, err)
        # Two read-only inventories: the check inventory and the immediate
        # pre-execution re-read. Each inventory is docker ps, docker volume ls
        # and one docker volume inspect per volume.
        self.assertEqual(len(calls), 6, calls)
        for index in (0, 3):
            self.assertEqual(calls[index][:2], ["docker", "ps"])
        for index in (1, 4):
            self.assertEqual(calls[index][:3], ["docker", "volume", "ls"])
        for index in (2, 5):
            self.assertEqual(calls[index][:3], ["docker", "volume", "inspect"])

    def test_unknown_hook_argument_is_denied(self):
        code, out, err = self.run_hook(
            command="git status --short",
            permit_name=None,
            extra_args=("--bogus",),
        )
        self.assert_denied(code, out, err, "unknown hook argument")


class HookShellSpellingCases(HookCase):
    """G1: shell spellings that used to fail open must deny at the real hook.

    Each case runs the actual script as an operating-system subprocess with the
    PreToolUse JSON on standard input, so the production sys.stdin.buffer path
    is exercised. No permit is supplied: a detected cleanup must deny before
    the hook could read Docker or Supabase.
    """

    def test_environment_assignment_prefix_is_denied(self):
        completed = run_hook_process("FOO=1 docker rm aaaaaaaaaaaa")
        self.assert_process_denied(completed, "no cleanup permit")

    def test_multiple_environment_assignment_prefixes_are_denied(self):
        completed = run_hook_process("FOO=1 BAR=2 docker rm aaaaaaaaaaaa")
        self.assert_process_denied(completed, "no cleanup permit")

    def test_environment_assignment_before_supabase_stop_is_denied(self):
        completed = run_hook_process(
            "VAR=x supabase stop --project-id waypoint-pm-563-p16qa --no-backup"
        )
        self.assert_process_denied(completed, "no cleanup permit")

    def test_leading_shell_negation_is_denied(self):
        completed = run_hook_process("! docker rm aaaaaaaaaaaa")
        self.assert_process_denied(completed, "no cleanup permit")

    def test_parenthesized_subshell_is_denied(self):
        completed = run_hook_process("(docker rm aaaaaaaaaaaa)")
        self.assert_process_denied(completed, "no cleanup permit")

    def test_eval_wrapped_command_is_denied(self):
        completed = run_hook_process('eval "docker rm aaaaaaaaaaaa"')
        self.assert_process_denied(completed, "no cleanup permit")

    def test_here_string_shell_script_is_denied(self):
        completed = run_hook_process("bash <<< 'docker rm aaaaaaaaaaaa'")
        self.assert_process_denied(completed, "no cleanup permit")

    def test_command_substitution_as_the_program_is_denied(self):
        completed = run_hook_process("$(git status --short)")
        self.assert_process_denied(completed, "cannot be parsed safely")

    def test_unresolvable_eval_shape_is_denied(self):
        completed = run_hook_process('eval "$CMD"')
        self.assert_process_denied(completed, "cannot be parsed safely")

    def test_common_wrapper_prefixes_are_denied(self):
        for wrapper in ("command", "builtin", "exec", "time", "nohup", "setsid"):
            with self.subTest(wrapper=wrapper):
                completed = run_hook_process(f"{wrapper} docker rm aaaaaaaaaaaa")
                self.assert_process_denied(completed, "no cleanup permit")

    def test_hardened_shapes_without_a_cleanup_are_allowed(self):
        for command in (
            "FOO=1 docker ps -a",
            "FOO=1 BAR=2 git status --short",
            "! true",
            "(git status --short)",
            'eval "git status --short"',
            'echo "$(git status --short)"',
            "bash <<< 'git status --short'",
            "command docker ps -a",
            "time docker ps -a",
            "nohup docker ps -a",
            "setsid docker ps -a",
            "builtin echo ok",
        ):
            with self.subTest(command=command):
                self.assert_process_allowed(run_hook_process(command))


class HookCommandSeparatorCases(HookCase):
    """G1 residual: a line break is a top-level command separator.

    Each case runs the real hook as an operating-system subprocess, so the
    production stdin path and the literal exit codes are exercised too. A
    destructive segment after a benign one must deny the whole call. A line
    break inside quotes is data, not a separator, and stays allowed.
    """

    def test_line_break_separated_cleanup_is_denied(self):
        for command in (
            "git status\ndocker rm " + CONTAINER_ID,
            "true\ndocker rm " + CONTAINER_ID,
            "git status\r\ndocker rm " + CONTAINER_ID,
            "git status\rdocker rm " + CONTAINER_ID,
        ):
            with self.subTest(command=command):
                self.assert_process_denied(
                    run_hook_process(command), "no cleanup permit"
                )

    def test_benign_multiline_commands_are_allowed(self):
        for command in (
            "git status --short\ngit log --oneline -1",
            "git status --short\r\ngit log --oneline -1",
            "git status --short\rgit log --oneline -1",
            'echo "git status\ndocker rm ' + CONTAINER_ID + '"',
        ):
            with self.subTest(command=command):
                self.assert_process_allowed(run_hook_process(command))

    def test_line_break_inside_unwrapped_shapes_is_denied(self):
        for command in (
            "bash -c 'git status\ndocker rm " + CONTAINER_ID + "'",
            'eval "git status\ndocker rm ' + CONTAINER_ID + '"',
            "bash <<< 'git status\ndocker rm " + CONTAINER_ID + "'",
            "(git status\ndocker rm " + CONTAINER_ID + ")",
        ):
            with self.subTest(command=command):
                self.assert_process_denied(
                    run_hook_process(command), "no cleanup permit"
                )

    def test_heredoc_shape_is_denied_as_unparseable(self):
        command = "bash <<EOF\ndocker rm " + CONTAINER_ID + "\nEOF"
        self.assert_process_denied(
            run_hook_process(command), "cannot be parsed safely"
        )


class HookComposeScopeCases(HookCase):
    """Compose cleanup spellings are in scope; a benign compose up is not."""

    def test_compose_rm_without_a_permit_is_denied(self):
        for command in (
            "docker compose rm " + CONTAINER_ID,
            "docker compose rm -f",
            "docker-compose rm " + CONTAINER_ID,
        ):
            with self.subTest(command=command):
                self.assert_process_denied(
                    run_hook_process(command), "no cleanup permit"
                )

    def test_compose_up_remove_orphans_without_a_permit_is_denied(self):
        for command in (
            "docker compose up --remove-orphans",
            "docker compose up -d --remove-orphans",
            "docker-compose up --remove-orphans",
        ):
            with self.subTest(command=command):
                self.assert_process_denied(
                    run_hook_process(command), "no cleanup permit"
                )

    def test_compose_down_stays_in_scope(self):
        for command in ("docker compose down", "docker compose down -v"):
            with self.subTest(command=command):
                self.assert_process_denied(
                    run_hook_process(command), "no cleanup permit"
                )

    def test_benign_compose_up_is_allowed(self):
        for command in (
            "docker compose up",
            "docker compose up -d",
            "docker compose ps",
        ):
            with self.subTest(command=command):
                self.assert_process_allowed(run_hook_process(command))


class HookWindowsShellCases(HookCase):
    """cmd /c and PowerShell -Command take the rest of the line as the script."""

    def test_windows_shell_command_is_denied(self):
        for command in (
            "cmd /c docker rm " + CONTAINER_ID,
            'cmd /c "docker rm ' + CONTAINER_ID + '"',
            "cmd.exe /c docker rm " + CONTAINER_ID,
            'powershell -Command "docker rm ' + CONTAINER_ID + '"',
            "powershell -Command docker rm " + CONTAINER_ID,
            'pwsh -Command "docker rm ' + CONTAINER_ID + '"',
            "pwsh -Command docker rm " + CONTAINER_ID,
        ):
            with self.subTest(command=command):
                self.assert_process_denied(
                    run_hook_process(command), "no cleanup permit"
                )

    def test_windows_shell_benign_command_is_allowed(self):
        for command in (
            "cmd /c echo ok",
            'powershell -Command "git status"',
            "pwsh -Command git status",
            "pwsh -Command git status --short",
        ):
            with self.subTest(command=command):
                self.assert_process_allowed(run_hook_process(command))


class HookAssignmentPrefixCases(HookCase):
    """Assignment prefixes that are not the simple 'VAR=' spelling."""

    def test_assignment_prefix_cleanup_is_denied(self):
        for command in (
            "VAR+=1 docker rm " + CONTAINER_ID,
            "VAR[0]=1 docker rm " + CONTAINER_ID,
            "VAR[0]+=1 docker rm " + CONTAINER_ID,
            "FOO=1 VAR[0]=1 docker rm " + CONTAINER_ID,
        ):
            with self.subTest(command=command):
                self.assert_process_denied(
                    run_hook_process(command), "no cleanup permit"
                )

    def test_assignment_prefix_benign_command_is_allowed(self):
        for command in (
            "VAR+=1 git status",
            "VAR[0]=1 git status",
            "VAR[0]+=1 docker ps -a",
        ):
            with self.subTest(command=command):
                self.assert_process_allowed(run_hook_process(command))


class HookNetworkScopeCases(HookCase):
    """docker network rm deletes a network and is in the destructive scope."""

    def test_docker_network_rm_without_a_permit_is_denied(self):
        for command in (
            "docker network rm " + CONTAINER_ID,
            "docker network rm mynet",
            "docker --context lane network rm mynet",
        ):
            with self.subTest(command=command):
                self.assert_process_denied(
                    run_hook_process(command), "no cleanup permit"
                )

    def test_benign_network_listing_is_allowed(self):
        for command in ("docker network ls", "docker network inspect bridge"):
            with self.subTest(command=command):
                self.assert_process_allowed(run_hook_process(command))


class HookAuditBlockerCases(HookCase):
    """B2b/B3/B4: the hook denies unlabelled rows, --prune and --remove-orphans."""

    def test_unlabelled_rows_are_denied_even_with_a_valid_permit(self):
        code, out, err = self.run_hook(
            command="supabase stop --project-id " + TARGET + " --no-backup",
            permit_name="permit_lane_volumes.json",
            inventory_name="inventory_unlabelled.json",
        )
        self.assert_denied(code, out, err, "unknown")

    def test_supabase_stop_prune_is_denied_even_with_a_valid_permit(self):
        code, out, err = self.run_hook(
            command="supabase stop --project-id " + TARGET + " --prune",
            permit_name="permit_lane_volumes.json",
        )
        self.assert_denied(code, out, err, "prune")

    def test_compose_down_remove_orphans_is_denied_even_with_a_valid_permit(self):
        code, out, err = self.run_hook(
            command=(
                "docker compose --project-name " + TARGET
                + " down --remove-orphans"
            ),
            permit_name="permit_lane_volumes.json",
        )
        self.assert_denied(code, out, err, "remove-orphans")


class HookExitContractCases(HookCase):
    """G2: the allow/deny contract is pinned to literal exit codes."""

    def test_exit_code_constants_are_literal_values(self):
        self.assertEqual(ch.EXIT_DENY, 2)
        self.assertEqual(ch.EXIT_ALLOW, 0)

    def test_real_subprocess_deny_contract(self):
        completed = run_hook_process("FOO=1 docker rm aaaaaaaaaaaa")
        self.assertEqual(completed.returncode, 2)
        self.assertEqual(completed.stdout, b"")
        text = completed.stderr.decode("utf-8")
        lines = text.splitlines()
        self.assertEqual(len(lines), 1, text)
        payload = json.loads(lines[0])
        self.assertEqual(payload["decision"], "deny")
        self.assertFalse(payload["allowed"])
        self.assertIn("reasons", payload)

    def test_real_subprocess_allow_contract(self):
        completed = run_hook_process("git status --short")
        self.assertEqual(completed.returncode, 0)
        self.assertEqual(completed.stdout, b"")
        self.assertEqual(completed.stderr, b"")


class HookPermitIdentityCases(HookCase):
    """Issuer identity, one-use, checkout binding and object replacement."""

    def issue_command(self):
        return "supabase stop --project-id " + TARGET + " --no-backup"

    def test_missing_issuer_is_denied(self):
        data = fixture("permit_lane_volumes.json")
        data.pop("issuer")
        code, out, err = self.run_hook(command=self.issue_command(), permit_data=data)
        self.assert_denied(code, out, err, "issuer")

    def test_placeholder_issuer_login_is_denied(self):
        data = fixture("permit_lane_volumes.json")
        data["issuer"] = dict(data["issuer"], login="<login>")
        code, out, err = self.run_hook(command=self.issue_command(), permit_data=data)
        self.assert_denied(code, out, err, "not a verifiable github login")

    def test_placeholder_issuer_record_url_is_denied(self):
        data = fixture("permit_lane_volumes.json")
        data["issuer"] = dict(data["issuer"], record_url="<record-url>")
        code, out, err = self.run_hook(command=self.issue_command(), permit_data=data)
        self.assert_denied(code, out, err, "immutable")

    def test_zero_issuer_record_id_is_denied(self):
        data = fixture("permit_lane_volumes.json")
        data["issuer"] = dict(data["issuer"], record_id=0)
        code, out, err = self.run_hook(command=self.issue_command(), permit_data=data)
        self.assert_denied(code, out, err, "positive numeric comment id")

    def test_one_use_false_is_denied(self):
        data = fixture("permit_lane_volumes.json")
        data["one_use"] = False
        code, out, err = self.run_hook(command=self.issue_command(), permit_data=data)
        self.assert_denied(code, out, err, "one_use must be the json boolean true")

    def test_placeholder_nonce_is_denied(self):
        data = fixture("permit_lane_volumes.json")
        data["nonce"] = "<nonce>"
        code, out, err = self.run_hook(command=self.issue_command(), permit_data=data)
        self.assert_denied(code, out, err, "not a unique")

    def test_missing_created_at_is_denied(self):
        data = fixture("permit_lane_volumes.json")
        data.pop("created_at")
        code, out, err = self.run_hook(command=self.issue_command(), permit_data=data)
        self.assert_denied(code, out, err, "created_at is required")

    def test_v1_permit_is_denied(self):
        data = fixture("permit_lane_volumes.json")
        data["schema"] = "aegis.cleanup-permit/1"
        code, out, err = self.run_hook(command=self.issue_command(), permit_data=data)
        self.assert_denied(code, out, err, "v1 or v2 permit")

    def test_expired_permit_is_denied_before_inventory(self):
        data = fixture("permit_lane_volumes.json")
        data["expiry"] = "2026-12-09T17:00:00Z"
        calls = []

        def runner(argv):
            calls.append(list(argv))
            raise AssertionError("a bad permit must deny before inventory")

        code, out, err = self.run_hook(
            command=self.issue_command(),
            permit_data=data,
            inventory_override=None,
            runner=runner,
        )
        self.assert_denied(code, out, err, "permit expired")
        self.assertEqual(calls, [])

    def test_wrong_checkout_is_denied(self):
        with tempfile.TemporaryDirectory() as tmp:
            named = Path(tmp) / "named-checkout"
            intended = Path(tmp) / "intended-checkout"
            named.mkdir()
            intended.mkdir()
            data = fixture("permit_lane_volumes.json")
            data["checkout"] = str(named)
            code, out, err = self.run_hook(
                command=self.issue_command(),
                permit_data=data,
                bind_checkout=False,
                checkout=intended,
            )
        self.assert_denied(code, out, err, "does not match the intended checkout")

    def test_replayed_permit_is_denied(self):
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            first = self.run_hook(
                command="docker rm aaaaaaaaaaaa",
                permit_name="permit_container.json",
                checkout=checkout,
            )
            self.assert_allowed(*first)
            second = self.run_hook(
                command="docker rm aaaaaaaaaaaa",
                permit_name="permit_container.json",
                checkout=checkout,
            )
        self.assert_denied(*second, "already used")

    def test_compliant_control_reserves_the_permit_and_allows(self):
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            code, out, err = self.run_hook(
                command="docker rm aaaaaaaaaaaa",
                permit_name="permit_container.json",
                checkout=checkout,
                reread=lambda: inventory("inventory_lane.json"),
            )
            self.assert_allowed(code, out, err)
            ledger = checkout.parent / (checkout.name + "-aegis-state") / "cleanup-ledger.json"
            self.assertTrue(ledger.is_file())
            self.assertFalse(
                Path(cg.checkout_key(ledger)).is_relative_to(
                    Path(cg.checkout_key(checkout))
                )
            )
            records = [
                json.loads(line)
                for line in ledger.read_text(encoding="utf-8").splitlines()
            ]
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["action"], "permit-use")
        self.assertEqual(records[0]["permit_id"], "CP-TEST-CONTAINER")
        self.assertEqual(records[0]["source"], "pretooluse-hook")

    def test_unsigned_permit_is_denied_before_inventory(self):
        data = permit_support.make_data("permit_container.json")
        data.pop("signature")
        calls = []

        def runner(argv):
            calls.append(list(argv))
            raise AssertionError("an unsigned permit must deny before inventory")

        code, out, err = self.run_hook(
            command="docker rm aaaaaaaaaaaa",
            permit_data=data,
            runner=runner,
            inventory_override=None,
            sign=False,
        )
        self.assert_denied(code, out, err, "signature")
        self.assertEqual(calls, [])

    def test_unregistered_signing_key_is_denied_before_inventory(self):
        data = permit_support.make_data("permit_container.json")
        signed = cg.Permit.from_mapping(data).sign(bytes(range(32)))
        calls = []

        def runner(argv):
            calls.append(list(argv))
            raise AssertionError("an unregistered key must deny before inventory")

        code, out, err = self.run_hook(
            command="docker rm aaaaaaaaaaaa",
            permit_data=signed.to_dict(),
            runner=runner,
            inventory_override=None,
            sign=False,
        )
        self.assert_denied(code, out, err, "active coordinator key")
        self.assertEqual(calls, [])

    def test_tampered_signature_is_denied_before_fetch(self):
        data = permit_support.make_data("permit_container.json")
        signed = cg.Permit.from_mapping(data).sign(permit_support.TEST_SEED)
        tampered = signed.to_dict()
        tampered["signature"]["value"] = permit_support.signing.encode_signature(
            bytes(64)
        )
        fetched = []

        def fetcher(url):
            fetched.append(url)
            raise AssertionError("a bad signature must deny before the fetch")

        code, out, err = self.run_hook(
            command="docker rm aaaaaaaaaaaa",
            permit_data=tampered,
            runner=lambda argv: (_ for _ in ()).throw(
                AssertionError("a bad signature must deny before inventory")
            ),
            issuer_fetcher=fetcher,
            inventory_override=None,
            sign=False,
        )
        self.assert_denied(code, out, err, "exact operation")
        self.assertEqual(fetched, [])

    def test_same_name_different_id_replacement_is_denied(self):
        code, out, err = self.run_hook(
            command="docker rm aaaaaaaaaaaa",
            permit_name="permit_container.json",
            reread=lambda: inventory("inventory_replaced_same_name.json"),
        )
        self.assert_denied(code, out, err, "replaced")

    def test_replaced_volume_identity_is_denied(self):
        code, out, err = self.run_hook(
            command=self.issue_command(),
            permit_name="permit_lane_volumes.json",
            reread=lambda: inventory("inventory_volume_replaced.json"),
        )
        self.assert_denied(code, out, err, "changed identity")

    def test_missing_checkout_is_denied(self):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = ch.main(
                [
                    "--permit", str(FIXTURES / "permit_container.json"),
                    "--prefix", "waypoint-pm",
                    "--lane", "563-p16qa",
                ],
                stdin=io.StringIO(json.dumps(bash_payload("docker rm aaaaaaaaaaaa"))),
                inventory=inventory("inventory_lane.json"),
                now=NOW,
                issuer_fetcher=fake_issuer,
            )
        payload = self.assert_denied(code, stdout.getvalue(), stderr.getvalue())
        self.assertIn("--checkout is required", payload["error"])

    def test_relative_checkout_is_denied(self):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = ch.main(
                [
                    "--checkout", "relative/checkout",
                    "--permit", str(FIXTURES / "permit_container.json"),
                    "--prefix", "waypoint-pm",
                    "--lane", "563-p16qa",
                ],
                stdin=io.StringIO(json.dumps(bash_payload("docker rm aaaaaaaaaaaa"))),
                inventory=inventory("inventory_lane.json"),
                now=NOW,
                issuer_fetcher=fake_issuer,
            )
        payload = self.assert_denied(code, stdout.getvalue(), stderr.getvalue())
        self.assertIn("must be an absolute path", payload["error"])

    def test_permit_outside_checkout_is_denied(self):
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp) / "checkout"
            checkout.mkdir()
            outside = Path(tmp) / "outside"
            outside.mkdir()
            data = fixture("permit_container.json")
            data["checkout"] = str(checkout)
            permit_path = outside / "permit.json"
            permit_path.write_text(json.dumps(data), encoding="utf-8")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                code = ch.main(
                    [
                        "--checkout", str(checkout),
                        "--permit", str(permit_path),
                        "--prefix", "waypoint-pm",
                        "--lane", "563-p16qa",
                    ],
                    stdin=io.StringIO(json.dumps(bash_payload("docker rm aaaaaaaaaaaa"))),
                    inventory=inventory("inventory_lane.json"),
                    now=NOW,
                    issuer_fetcher=fake_issuer,
                )
            payload = self.assert_denied(code, stdout.getvalue(), stderr.getvalue())
        self.assertIn("outside --checkout", payload["error"])


class HookDifferentCwdCases(HookCase):
    """The hook and permit are bound to --checkout, not the working directory."""

    def test_hook_and_permit_resolve_against_checkout_from_another_cwd(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            (checkout / "tools" / "resource_audit").mkdir(parents=True)
            for name in ("cleanup_guard.py", "cleanup_hook.py", "cleanup_signing.py"):
                shutil.copy2(ROOT / name, checkout / "tools" / "resource_audit" / name)
            (checkout / ".aegis").mkdir()
            state = root / "state"
            state.mkdir()
            cg.initialize_ledger_anchor(
                state / cg.TRUSTED_LEDGER_NAME,
                origin="hook-test",
                expect_rows=0,
                allow_empty_genesis=True,
                now=cg.utc_now(),
            )
            data = permit_support.make_data(
                "permit_container.json", checkout=checkout
            )
            signed = cg.Permit.from_mapping(data).sign(permit_support.TEST_SEED)
            fake_issuer.body = cg.permit_binding_block(signed)
            (checkout / ".aegis" / "cleanup-permit.json").write_text(
                json.dumps(signed.to_dict()), encoding="utf-8"
            )
            elsewhere = Path(tmp) / "elsewhere"
            elsewhere.mkdir()
            saved_path = list(sys.path)
            copied_hook = _load(
                "cleanup_hook_checkout",
                checkout / "tools" / "resource_audit" / "cleanup_hook.py",
            )
            sys.path[:] = saved_path
            stdout = io.StringIO()
            stderr = io.StringIO()
            with mock.patch.object(
                cg, "default_state_root", return_value=state
            ), contextlib.chdir(elsewhere), contextlib.redirect_stdout(
                stdout
            ), contextlib.redirect_stderr(stderr):
                code = copied_hook.main(
                    [
                        "--checkout", str(checkout),
                        "--permit", ".aegis/cleanup-permit.json",
                        "--prefix", "waypoint-pm",
                        "--lane", "563-p16qa",
                    ],
                    stdin=io.StringIO(
                        json.dumps(bash_payload("docker rm aaaaaaaaaaaa"))
                    ),
                    inventory=inventory("inventory_lane.json"),
                    now=NOW,
                    issuer_fetcher=fake_issuer,
                )
            self.assertEqual(code, 0)
            self.assertEqual(stdout.getvalue(), "")
            self.assertEqual(stderr.getvalue(), "")
            self.assertFalse((elsewhere / ".aegis").exists())
            ledger = state / "cleanup-ledger.json"
            self.assertTrue(ledger.is_file())
            record = json.loads(ledger.read_text(encoding="utf-8").splitlines()[0])
            self.assertEqual(record["permit_id"], "CP-TEST-CONTAINER")
            self.assertEqual(cg.checkout_key(record["checkout"]), cg.checkout_key(checkout))

class HookIssuerAndLedgerCases(HookCase):
    """B1/B2: the hook verifies provenance and the shared trusted ledger."""

    def setUp(self):
        ISSUER_CALLS.clear()

    def issue_command(self):
        return "supabase stop --project-id " + TARGET + " --no-backup"

    def test_valid_comment_allows_and_calls_the_verifier(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, err = self.run_hook(
                command="docker rm aaaaaaaaaaaa",
                permit_name="permit_container.json",
                checkout=Path(tmp),
            )
        self.assert_allowed(code, out, err)
        expected_url = (
            "https://api.github.com/repos/ModernNomad-98/Project-Aegis/"
            "issues/comments/7564937071"
        )
        self.assertTrue(ISSUER_CALLS)
        self.assertEqual(set(ISSUER_CALLS), {expected_url})

    def test_forged_login_is_denied_before_inventory(self):
        data = fixture("permit_lane_volumes.json")
        data["issuer"] = dict(data["issuer"], login="forged-login")
        calls = []

        def runner(argv):
            calls.append(list(argv))
            raise AssertionError("a forged issuer must deny before inventory")

        code, out, err = self.run_hook(
            command=self.issue_command(),
            permit_data=data,
            inventory_override=None,
            runner=runner,
        )
        self.assert_denied(code, out, err, "does not match issuer.login")
        self.assertEqual(calls, [])

    def test_other_repository_is_denied_before_fetching(self):
        data = fixture("permit_lane_volumes.json")
        data["issuer"] = dict(
            data["issuer"],
            record_url=(
                "https://github.com/someone/Project-Aegis/issues/910"
                "#issuecomment-7564937071"
            ),
        )
        code, out, err = self.run_hook(
            command=self.issue_command(),
            permit_data=data,
            inventory_override=None,
        )
        self.assert_denied(code, out, err, "is not this project's repository")
        self.assertEqual(ISSUER_CALLS, [])

    def test_nonexistent_comment_is_denied(self):
        def missing(url):
            ISSUER_CALLS.append(url)
            raise cg.IssuerFetchError("GitHub returned HTTP 404")

        code, out, err = self.run_hook(
            command=self.issue_command(),
            issuer_fetcher=missing,
            inventory_override=None,
        )
        self.assert_denied(code, out, err, "could not be verified")

    def test_unavailable_fetch_is_denied(self):
        def offline(url):
            ISSUER_CALLS.append(url)
            raise OSError("network unreachable")

        code, out, err = self.run_hook(
            command=self.issue_command(),
            issuer_fetcher=offline,
            inventory_override=None,
        )
        self.assert_denied(code, out, err, "fetch is unavailable")

    def test_checkout_local_ledger_is_denied(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            checkout.mkdir()
            local = checkout / ".aegis" / "cleanup-ledger.json"
            code, out, err = self.run_hook(
                command="docker rm aaaaaaaaaaaa",
                permit_name="permit_container.json",
                checkout=checkout,
                extra_args=("--ledger", str(local)),
            )
        self.assert_denied(code, out, err, "shared trusted ledger")
        self.assertFalse(local.exists())

    def test_redirected_ledger_is_denied(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            checkout.mkdir()
            outside = root / "outside-ledger.json"
            code, out, err = self.run_hook(
                command="docker rm aaaaaaaaaaaa",
                permit_name="permit_container.json",
                checkout=checkout,
                extra_args=("--ledger", str(outside)),
            )
        self.assert_denied(code, out, err, "shared trusted ledger")
        self.assertFalse(outside.exists())

    def test_second_ledger_path_cannot_evade_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "checkout"
            checkout.mkdir()
            first = self.run_hook(
                command="docker rm aaaaaaaaaaaa",
                permit_name="permit_container.json",
                checkout=checkout,
            )
            self.assert_allowed(*first)
            alternate = checkout / ".aegis" / "alternate.json"
            second = self.run_hook(
                command="docker rm aaaaaaaaaaaa",
                permit_name="permit_container.json",
                checkout=checkout,
                extra_args=("--ledger", str(alternate)),
            )
            self.assert_denied(*second, "shared trusted ledger")
            third = self.run_hook(
                command="docker rm aaaaaaaaaaaa",
                permit_name="permit_container.json",
                checkout=checkout,
            )
            self.assert_denied(*third, "already used")
        self.assertFalse(alternate.exists())

class HookIssuerBindingCases(HookCase):
    """R1 option C half: the hook enforces the comment-body binding too."""

    def setUp(self):
        ISSUER_CALLS.clear()

    def fail_runner(self, argv):
        raise AssertionError(
            "a binding denial must precede the inventory read: " + " ".join(argv)
        )

    def test_valid_block_allows(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, err = self.run_hook(
                command="docker rm aaaaaaaaaaaa",
                permit_name="permit_container.json",
                checkout=Path(tmp),
            )
        self.assert_allowed(code, out, err)

    def test_missing_block_denies_before_inventory(self):
        def prose(url):
            ISSUER_CALLS.append(url)
            return issuer_comment(body="Approved without the canonical block.")

        code, out, err = self.run_hook(
            command="docker rm aaaaaaaaaaaa",
            permit_name="permit_container.json",
            issuer_fetcher=prose,
            runner=self.fail_runner,
            inventory_override=None,
        )
        self.assert_denied(code, out, err, "does not contain")

    def test_duplicate_block_denies_before_inventory(self):
        permit_obj = cg.Permit.from_mapping(fixture("permit_container.json"))
        block = binding_text(permit_obj)

        def duplicate(url):
            ISSUER_CALLS.append(url)
            return issuer_comment(body=block + "\n\n" + block)

        code, out, err = self.run_hook(
            command="docker rm aaaaaaaaaaaa",
            permit_name="permit_container.json",
            issuer_fetcher=duplicate,
            runner=self.fail_runner,
            inventory_override=None,
        )
        self.assert_denied(code, out, err, "exactly one is required")

    def test_wrong_binding_values_deny_before_inventory(self):
        permit_obj = cg.Permit.from_mapping(fixture("permit_container.json"))
        cases = (
            ("permit_id", "CP-OTHER", "binds permit_id"),
            ("target", "waypoint-pm-563-other", "binds target"),
            ("resources", "bbbbbbbbbbbb", "binds resources"),
            ("volumes", "true", "binds volumes"),
        )
        for field, value, needle in cases:
            with self.subTest(field=field):
                def wrong(url, body=binding_text(permit_obj, **{field: value})):
                    ISSUER_CALLS.append(url)
                    return issuer_comment(body=body)

                code, out, err = self.run_hook(
                    command="docker rm aaaaaaaaaaaa",
                    permit_name="permit_container.json",
                    issuer_fetcher=wrong,
                    runner=self.fail_runner,
                    inventory_override=None,
                )
                self.assert_denied(code, out, err, needle)

    def test_placeholder_values_deny_before_inventory(self):
        permit_obj = cg.Permit.from_mapping(fixture("permit_container.json"))
        cases = (
            ("permit_id", "<permit-id>", "placeholder for permit_id"),
            ("target", "<target>", "placeholder for target"),
            ("resources", "<resource-id>", "placeholder for resources"),
            ("volumes", "TODO", "placeholder for volumes"),
        )
        for field, value, needle in cases:
            with self.subTest(field=field):
                def placeholder(url, body=binding_text(permit_obj, **{field: value})):
                    ISSUER_CALLS.append(url)
                    return issuer_comment(body=body)

                code, out, err = self.run_hook(
                    command="docker rm aaaaaaaaaaaa",
                    permit_name="permit_container.json",
                    issuer_fetcher=placeholder,
                    runner=self.fail_runner,
                    inventory_override=None,
                )
                self.assert_denied(code, out, err, needle)

    def test_hook_delegates_to_the_shared_verifier(self):
        with mock.patch.object(
            cg, "verify_issuer", wraps=cg.verify_issuer
        ) as verifier:
            with tempfile.TemporaryDirectory() as tmp:
                code, out, err = self.run_hook(
                    command="docker rm aaaaaaaaaaaa",
                    permit_name="permit_container.json",
                    checkout=Path(tmp),
                )
        self.assert_allowed(code, out, err)
        # The hook calls the shared verifier once for the static check and
        # again through Guard.check; any call proves it is not a second parser.
        self.assertGreaterEqual(verifier.call_count, 1)



if __name__ == "__main__":
    unittest.main()
