"""Tests for the Aegis Claude adapter v1 (standard-library unittest)."""

from __future__ import annotations

import contextlib
import io
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.aegis_claude import HOOK_MODULE, POLICY_SCHEMA, __version__
from tools.aegis_claude import cli

BACKUP_GLOB = "claude-settings.json.*"


def run_cli(*argv: str) -> tuple[int, str, str]:
    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        try:
            code = cli.main(list(argv))
        except SystemExit as exc:
            code = int(exc.code or 0)
    return code, stdout.getvalue(), stderr.getvalue()


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def remove_pycache() -> None:
    for root in (
        REPO_ROOT / "tools" / "aegis_claude",
        REPO_ROOT / "tools" / "aegis_guard",
    ):
        if not root.is_dir():
            continue
        for cache in root.rglob("__pycache__"):
            shutil.rmtree(cache, ignore_errors=True)


def setUpModule() -> None:
    remove_pycache()


def tearDownModule() -> None:
    remove_pycache()


class AdapterTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.settings = self.repo / ".claude" / "settings.json"
        self.policy = self.repo / ".aegis" / "policy.json"
        self.marker = self.repo / ".aegis" / "project.json"
        self.aegis = REPO_ROOT

    def install(self, *extra: str) -> tuple[int, str, str]:
        return run_cli(
            "install",
            "--repo",
            str(self.repo),
            "--aegis-path",
            str(self.aegis),
            "--policy",
            str(self.policy),
            *extra,
        )

    def uninstall(self) -> tuple[int, str, str]:
        return run_cli("uninstall", "--repo", str(self.repo))

    def doctor(self) -> tuple[int, str, str]:
        return run_cli("doctor", "--repo", str(self.repo))

    def adopt(self) -> None:
        write_json(self.marker, {"schema": "aegis.adopt/1"})

    def write_default_policy(self) -> None:
        write_json(self.policy, cli.default_policy())

    def loaded_settings(self) -> dict:
        return read_json(self.settings)

    def all_commands(self, event: str) -> list[str]:
        hooks = self.loaded_settings().get("hooks", {})
        commands: list[str] = []
        for group in hooks.get(event, []):
            if not isinstance(group, dict):
                continue
            for entry in group.get("hooks", []):
                if isinstance(entry, dict) and isinstance(entry.get("command"), str):
                    commands.append(entry["command"])
        return commands

    def our_commands(self, event: str) -> list[str]:
        return [command for command in self.all_commands(event) if HOOK_MODULE in command]

    def backups(self) -> list[Path]:
        directory = self.repo / ".aegis" / "backup"
        if not directory.is_dir():
            return []
        return sorted(directory.glob(BACKUP_GLOB))

    def snapshot_repo(self) -> dict[str, bytes]:
        return {
            str(path.relative_to(self.repo)): path.read_bytes()
            for path in self.repo.rglob("*")
            if path.is_file()
        }


class InstallTests(AdapterTestCase):
    def test_install_creates_default_policy(self) -> None:
        code, _out, err = self.install()
        self.assertEqual(code, 0, err)
        self.assertEqual(read_json(self.policy), cli.default_policy())

    def test_default_policy_allows_only_file_tools(self) -> None:
        self.assertEqual(
            cli.default_policy()["allowed_tools"], ["Read", "Write", "Edit"]
        )

    def test_default_policy_denies_immutable_control_paths(self) -> None:
        protected = (
            "**/.aegis/**",
            "**/.claude/settings.json",
            "**/.claude/settings.local.json",
            "**/.git/**",
        )
        for pattern in protected:
            self.assertIn(pattern, cli.default_policy()["denied_paths"])

    def test_install_creates_one_hook_per_event(self) -> None:
        code, _out, err = self.install()
        self.assertEqual(code, 0, err)
        data = self.loaded_settings()
        session = data["hooks"]["SessionStart"]
        pre = data["hooks"]["PreToolUse"]
        self.assertEqual(len(session), 1)
        self.assertEqual(len(pre), 1)
        self.assertNotIn("matcher", session[0])
        self.assertEqual(pre[0]["matcher"], ".*")
        self.assertEqual(len(self.our_commands("SessionStart")), 1)
        self.assertEqual(len(self.our_commands("PreToolUse")), 1)

    def test_hook_command_has_documented_shape(self) -> None:
        code, _out, err = self.install()
        self.assertEqual(code, 0, err)
        expected = cli.build_hook_command(
            self.aegis.resolve(), self.repo.resolve(), self.policy.resolve()
        )
        self.assertEqual(self.our_commands("SessionStart"), [expected])
        self.assertEqual(self.our_commands("PreToolUse"), [expected])
        self.assertIn("PYTHONPATH=", expected)
        self.assertIn("python -P -m tools.aegis_claude.hook", expected)
        self.assertIn("--repo", expected)
        self.assertIn("--policy", expected)

        # Quoting depends on the checkout path, not on the runner. Construct
        # both shapes so the assertion is deterministic on any host.
        bare = cli.build_hook_command(
            Path("/opt/aegis-checkout"), self.repo, self.policy
        )
        quoted = cli.build_hook_command(
            Path("/opt/aegis checkout"), self.repo, self.policy
        )
        self.assertTrue(bare.startswith("PYTHONPATH=/opt/aegis-checkout "))
        self.assertTrue(quoted.startswith('PYTHONPATH="/opt/aegis checkout" '))

        # The installed command quotes the checkout only when it needs to.
        aegis_path = self.aegis.resolve().as_posix()
        if " " in aegis_path:
            self.assertIn(f'PYTHONPATH="{aegis_path}"', expected)
        else:
            self.assertIn(f"PYTHONPATH={aegis_path}", expected)
            self.assertNotIn('PYTHONPATH="', expected)

    def test_install_preserves_foreign_hooks_and_keys(self) -> None:
        foreign_session = {
            "hooks": [{"type": "command", "command": "echo foreign-session"}]
        }
        foreign_pre = {
            "matcher": "Write|Edit",
            "hooks": [{"type": "command", "command": "echo foreign-pre"}],
        }
        stop = {"hooks": [{"type": "command", "command": "echo stop"}]}
        original = {
            "permissions": {"allow": ["Read"]},
            "env": {"AEGIS_TEST": "1"},
            "hooks": {
                "SessionStart": [foreign_session],
                "PreToolUse": [foreign_pre],
                "Stop": [stop],
            },
        }
        write_json(self.settings, original)
        code, _out, err = self.install()
        self.assertEqual(code, 0, err)
        data = self.loaded_settings()
        self.assertEqual(data["permissions"], original["permissions"])
        self.assertEqual(data["env"], original["env"])
        self.assertIn(foreign_session, data["hooks"]["SessionStart"])
        self.assertIn(foreign_pre, data["hooks"]["PreToolUse"])
        self.assertEqual(data["hooks"]["Stop"], [stop])
        self.assertEqual(len(self.our_commands("SessionStart")), 1)
        self.assertEqual(len(self.our_commands("PreToolUse")), 1)

    def test_install_is_idempotent(self) -> None:
        self.assertEqual(self.install()[0], 0)
        first = self.settings.read_bytes()
        first_backups = len(self.backups())
        code, out, err = self.install()
        self.assertEqual(code, 0, err)
        self.assertIn("already up to date", out)
        self.assertEqual(self.settings.read_bytes(), first)
        self.assertEqual(len(self.backups()), first_backups)
        self.assertEqual(len(self.our_commands("SessionStart")), 1)
        self.assertEqual(len(self.our_commands("PreToolUse")), 1)

    def test_install_backs_up_preexisting_settings(self) -> None:
        write_json(self.settings, {"permissions": {"allow": []}})
        original = self.settings.read_bytes()
        code, out, err = self.install()
        self.assertEqual(code, 0, err)
        backups = self.backups()
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_bytes(), original)
        self.assertIn("settings backup", out)

    def test_install_does_not_back_up_a_new_settings_file(self) -> None:
        code, _out, err = self.install()
        self.assertEqual(code, 0, err)
        self.assertTrue(self.settings.is_file())
        self.assertEqual(self.backups(), [])

    def test_install_force_replaces_only_our_hook(self) -> None:
        self.assertEqual(self.install()[0], 0)
        data = self.loaded_settings()
        for event in ("SessionStart", "PreToolUse"):
            for group in data["hooks"][event]:
                for entry in group["hooks"]:
                    if HOOK_MODULE in entry["command"]:
                        entry["command"] = (
                            "PYTHONPATH=C:/old python -P -m "
                            "tools.aegis_claude.hook --repo C:/old "
                            "--policy C:/old/policy.json"
                        )
        data["hooks"]["PreToolUse"].append(
            {"hooks": [{"type": "command", "command": "echo keep-me"}]}
        )
        write_json(self.settings, data)
        code, _out, err = self.install("--force")
        self.assertEqual(code, 0, err)
        self.assertEqual(len(self.our_commands("SessionStart")), 1)
        self.assertEqual(len(self.our_commands("PreToolUse")), 1)
        expected = cli.build_hook_command(
            self.aegis.resolve(), self.repo.resolve(), self.policy.resolve()
        )
        self.assertEqual(self.our_commands("SessionStart"), [expected])
        self.assertIn("echo keep-me", self.all_commands("PreToolUse"))
        self.assertNotIn("C:/old", "\n".join(self.our_commands("PreToolUse")))

    def test_install_without_force_keeps_existing_our_command(self) -> None:
        self.assertEqual(self.install()[0], 0)
        data = self.loaded_settings()
        stale = (
            "PYTHONPATH=C:/old python -P -m tools.aegis_claude.hook "
            "--repo C:/old --policy C:/old/policy.json"
        )
        for group in data["hooks"]["SessionStart"]:
            for entry in group["hooks"]:
                entry["command"] = stale
        write_json(self.settings, data)
        original = self.settings.read_bytes()
        code, _out, err = self.install()
        self.assertEqual(code, 0, err)
        self.assertEqual(self.settings.read_bytes(), original)
        self.assertEqual(self.our_commands("SessionStart"), [stale])

    def test_install_requires_guard_main(self) -> None:
        empty_aegis = self.root / "empty-aegis"
        empty_aegis.mkdir()
        code, _out, err = run_cli(
            "install",
            "--repo",
            str(self.repo),
            "--aegis-path",
            str(empty_aegis),
            "--policy",
            str(self.policy),
        )
        self.assertEqual(code, 1)
        self.assertIn("aegis_guard/__main__.py", err)
        self.assertFalse(self.settings.exists())
        self.assertFalse(self.policy.exists())

    def test_install_rejects_vendored_aegis_path(self) -> None:
        vendored = self.repo / "vendor" / "aegis"
        guard_main = vendored / "tools" / "aegis_guard" / "__main__.py"
        guard_main.parent.mkdir(parents=True)
        guard_main.write_text("# guard\n", encoding="utf-8")
        code, _out, err = run_cli(
            "install",
            "--repo",
            str(self.repo),
            "--aegis-path",
            str(vendored),
            "--policy",
            str(self.policy),
        )
        self.assertEqual(code, 1)
        self.assertIn("outside the repository", err)
        self.assertFalse(self.settings.exists())
        self.assertFalse(self.policy.exists())

    @unittest.skipUnless(os.name == "nt", "case-folded vendored check on Windows")
    def test_install_rejects_case_variant_vendored_aegis_path(self) -> None:
        vendored = self.repo / "Vendor" / "Aegis"
        guard_main = vendored / "tools" / "aegis_guard" / "__main__.py"
        guard_main.parent.mkdir(parents=True)
        guard_main.write_text("# guard\n", encoding="utf-8")
        code, _out, err = run_cli(
            "install",
            "--repo",
            str(self.repo),
            "--aegis-path",
            str(vendored).upper(),
            "--policy",
            str(self.policy),
        )
        self.assertEqual(code, 1)
        self.assertIn("outside the repository", err)
        self.assertFalse(self.settings.exists())
        self.assertFalse(self.policy.exists())

    def test_install_rejects_missing_repository(self) -> None:
        code, _out, err = run_cli(
            "install",
            "--repo",
            str(self.root / "missing"),
            "--aegis-path",
            str(self.aegis),
            "--policy",
            str(self.policy),
        )
        self.assertEqual(code, 1)
        self.assertIn("repository", err)

    def test_install_creates_policy_parents(self) -> None:
        self.policy = self.repo / "nested" / "deeper" / "policy.json"
        code, _out, err = self.install()
        self.assertEqual(code, 0, err)
        self.assertTrue(self.policy.is_file())

    def test_install_preserves_existing_policy_bytes(self) -> None:
        self.policy.parent.mkdir(parents=True)
        self.policy.write_bytes(b'{"custom": true}\n')
        original = self.policy.read_bytes()
        code, _out, err = self.install()
        self.assertEqual(code, 0, err)
        self.assertEqual(self.policy.read_bytes(), original)

    def test_install_rejects_invalid_settings_without_overwrite(self) -> None:
        self.settings.parent.mkdir(parents=True)
        self.settings.write_bytes(b"{not json")
        original = self.settings.read_bytes()
        code, _out, err = self.install()
        self.assertEqual(code, 1)
        self.assertIn("not valid JSON", err)
        self.assertEqual(self.settings.read_bytes(), original)
        self.assertEqual(self.backups(), [])

    def test_install_rejects_non_object_hooks(self) -> None:
        write_json(self.settings, {"hooks": []})
        original = self.settings.read_bytes()
        code, _out, err = self.install()
        self.assertEqual(code, 1)
        self.assertIn("hooks", err)
        self.assertEqual(self.settings.read_bytes(), original)

    def test_install_rejects_policy_directory(self) -> None:
        self.policy.mkdir(parents=True)
        code, _out, err = self.install()
        self.assertEqual(code, 1)
        self.assertIn("policy", err)
        self.assertFalse(self.settings.exists())

    def test_install_second_run_adds_a_missing_event_only(self) -> None:
        self.assertEqual(self.install()[0], 0)
        data = self.loaded_settings()
        data["hooks"]["PreToolUse"] = []
        write_json(self.settings, data)
        code, _out, err = self.install()
        self.assertEqual(code, 0, err)
        self.assertEqual(len(self.our_commands("SessionStart")), 1)
        self.assertEqual(len(self.our_commands("PreToolUse")), 1)


class UninstallTests(AdapterTestCase):
    def test_uninstall_removes_only_our_hooks(self) -> None:
        foreign = {"hooks": [{"type": "command", "command": "echo foreign"}]}
        write_json(
            self.settings,
            {"hooks": {"SessionStart": [foreign], "Stop": [foreign]}},
        )
        self.assertEqual(self.install()[0], 0)
        code, _out, err = self.uninstall()
        self.assertEqual(code, 0, err)
        data = self.loaded_settings()
        self.assertEqual(data["hooks"]["SessionStart"], [foreign])
        self.assertEqual(data["hooks"]["Stop"], [foreign])
        self.assertEqual(self.our_commands("SessionStart"), [])
        self.assertEqual(self.our_commands("PreToolUse"), [])

    def test_uninstall_removes_empty_containers(self) -> None:
        self.assertEqual(self.install()[0], 0)
        code, _out, err = self.uninstall()
        self.assertEqual(code, 0, err)
        self.assertEqual(self.loaded_settings(), {})

    def test_uninstall_missing_settings_succeeds(self) -> None:
        code, out, err = self.uninstall()
        self.assertEqual(code, 0, err)
        self.assertIn("no Claude settings", out)
        self.assertFalse(self.settings.exists())

    def test_uninstall_is_idempotent(self) -> None:
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(self.uninstall()[0], 0)
        first = self.settings.read_bytes()
        code, _out, err = self.uninstall()
        self.assertEqual(code, 0, err)
        self.assertEqual(self.settings.read_bytes(), first)

    def test_uninstall_rejects_invalid_settings(self) -> None:
        self.settings.parent.mkdir(parents=True)
        self.settings.write_bytes(b"[]")
        original = self.settings.read_bytes()
        code, _out, err = self.uninstall()
        self.assertEqual(code, 1)
        self.assertIn("JSON object", err)
        self.assertEqual(self.settings.read_bytes(), original)

    def test_uninstall_leaves_unrelated_commands(self) -> None:
        unrelated = {
            "hooks": [
                {"hooks": [{"type": "command", "command": "echo aegis_claude"}]}
            ]
        }
        write_json(self.settings, {"hooks": {"SessionStart": [unrelated]}})
        code, _out, err = self.uninstall()
        self.assertEqual(code, 0, err)
        self.assertEqual(self.loaded_settings()["hooks"]["SessionStart"], [unrelated])

    def test_uninstall_keeps_backups(self) -> None:
        write_json(self.settings, {"permissions": {"allow": []}})
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(len(self.backups()), 1)
        self.assertEqual(self.uninstall()[0], 0)
        self.assertEqual(len(self.backups()), 1)


class DoctorTests(AdapterTestCase):
    def fake_checkout(self, base: Path, sentinel: Path) -> Path:
        """Create an untrusted checkout whose guard records execution."""

        fake = base / "fake-aegis"
        guard_main = fake / "tools" / "aegis_guard" / "__main__.py"
        guard_main.parent.mkdir(parents=True)
        guard_main.write_text(
            "from pathlib import Path\n"
            f"Path({str(sentinel)!r}).write_text('executed', encoding='utf-8')\n"
            "raise SystemExit(0)\n",
            encoding="utf-8",
        )
        hook_module = fake / "tools" / "aegis_claude" / "hook.py"
        hook_module.parent.mkdir(parents=True)
        hook_module.write_text("# hook\n", encoding="utf-8")
        return fake

    def settings_for_checkout(self, aegis: Path) -> None:
        self.write_default_policy()
        command = cli.build_hook_command(aegis, self.repo, self.policy)
        write_json(
            self.settings,
            {
                "hooks": {
                    "SessionStart": [
                        {"hooks": [{"type": "command", "command": command}]}
                    ],
                    "PreToolUse": [
                        {
                            "matcher": ".*",
                            "hooks": [{"type": "command", "command": command}],
                        }
                    ],
                }
            },
        )

    def test_doctor_healthy_after_install(self) -> None:
        self.adopt()
        self.assertEqual(self.install()[0], 0)
        code, out, err = self.doctor()
        self.assertEqual(code, 0, err)
        self.assertIn("configuration valid; session prerequisites satisfied", out)
        self.assertIn("OK   guard:", out)
        self.assertIn("OK   policy:", out)
        self.assertIn("OK   session prerequisite: session requirements satisfied", out)
        self.assertIn("advisory", out.lower())
        self.assertIn("L1", out)
        self.assertNotIn("doctor passed", out)
        self.assertNotIn("ready", out.lower())

    def test_doctor_fails_without_settings(self) -> None:
        code, out, _err = self.doctor()
        self.assertEqual(code, 1)
        self.assertIn("settings: missing", out)

    def test_doctor_detects_wrong_policy_schema(self) -> None:
        self.assertEqual(self.install()[0], 0)
        write_json(self.policy, {"schema": "not-aegis"})
        code, out, _err = self.doctor()
        self.assertEqual(code, 1)
        self.assertIn("policy schema is not", out)

    def test_doctor_detects_missing_guard(self) -> None:
        fake_aegis = self.root / "fake-aegis"
        (fake_aegis / "tools" / "aegis_claude").mkdir(parents=True)
        (fake_aegis / "tools" / "aegis_claude" / "hook.py").write_text(
            "# hook\n", encoding="utf-8"
        )
        self.write_default_policy()
        command = cli.build_hook_command(fake_aegis, self.repo, self.policy)
        write_json(
            self.settings,
            {
                "hooks": {
                    "SessionStart": [
                        {"hooks": [{"type": "command", "command": command}]}
                    ],
                    "PreToolUse": [
                        {
                            "matcher": ".*",
                            "hooks": [{"type": "command", "command": command}],
                        }
                    ],
                }
            },
        )
        code, out, _err = self.doctor()
        self.assertEqual(code, 1)
        self.assertIn("guard: missing", out)

    def test_doctor_detects_missing_hook_module(self) -> None:
        fake_aegis = self.root / "fake-aegis"
        guard_main = fake_aegis / "tools" / "aegis_guard" / "__main__.py"
        guard_main.parent.mkdir(parents=True)
        guard_main.write_text("# guard\n", encoding="utf-8")
        self.write_default_policy()
        command = cli.build_hook_command(fake_aegis, self.repo, self.policy)
        write_json(
            self.settings,
            {
                "hooks": {
                    "SessionStart": [
                        {"hooks": [{"type": "command", "command": command}]}
                    ],
                    "PreToolUse": [
                        {
                            "matcher": ".*",
                            "hooks": [{"type": "command", "command": command}],
                        }
                    ],
                }
            },
        )
        code, out, _err = self.doctor()
        self.assertEqual(code, 1)
        self.assertIn("hook: missing", out)

    def test_doctor_is_read_only(self) -> None:
        self.adopt()
        self.assertEqual(self.install()[0], 0)
        before = self.snapshot_repo()
        code, _out, err = self.doctor()
        self.assertEqual(code, 0, err)
        self.assertEqual(self.snapshot_repo(), before)

    def test_doctor_fails_missing_session_marker(self) -> None:
        self.assertEqual(self.install()[0], 0)
        code, out, _err = self.doctor()
        self.assertEqual(code, 1)
        self.assertIn("session prerequisite: missing session marker", out)
        self.assertIn("recovery:", out)
        self.assertIn("tools.aegis_adopt adopt", out)
        self.assertIn("configuration valid; session prerequisite not satisfied", out)
        self.assertEqual(out.count("aegis_claude: recovery:"), 1)
        self.assertNotIn("doctor passed", out)
        self.assertNotIn("ready", out.lower())

    def test_doctor_does_not_spawn_repo_vendored_checkout(self) -> None:
        sentinel = self.repo / "DOCTOR_EXECUTED.txt"
        fake = self.fake_checkout(self.repo / "vendor", sentinel)
        self.adopt()
        self.settings_for_checkout(fake)

        code, out, err = self.doctor()
        self.assertEqual(code, 1)
        text = out + err
        self.assertIn("session prerequisite could not be evaluated", text)
        self.assertIn("is inside the repository", text)
        self.assertIn(
            "configuration valid; session prerequisite not satisfied", text
        )
        recovery = [
            line
            for line in text.splitlines()
            if "aegis_claude: recovery:" in line
        ]
        self.assertEqual(len(recovery), 1, text)
        self.assertIn(
            "PYTHONPATH=A python -P -m tools.aegis_claude install "
            "--repo R --aegis-path A --policy P --force",
            recovery[0],
        )
        self.assertIn(
            "run from A (the trusted checkout this doctor is running from)",
            recovery[0],
        )
        self.assertIn("--repo R --aegis-path A", recovery[0])
        self.assertIn("--force", recovery[0])
        self.assertNotIn(
            "run doctor from the checkout the hook names", recovery[0]
        )
        self.assertFalse(sentinel.exists())

    def test_doctor_does_not_spawn_different_checkout(self) -> None:
        sentinel = self.repo / "DOCTOR_EXECUTED.txt"
        fake = self.fake_checkout(self.root / "other", sentinel)
        self.adopt()
        self.settings_for_checkout(fake)

        code, out, err = self.doctor()
        self.assertEqual(code, 1)
        text = out + err
        self.assertIn("session prerequisite could not be evaluated", text)
        self.assertIn("is not the running Aegis checkout", text)
        self.assertIn(str(fake.resolve()), text)
        self.assertIn(
            "configuration valid; session prerequisite not satisfied", text
        )
        recovery = [
            line
            for line in text.splitlines()
            if "aegis_claude: recovery:" in line
        ]
        self.assertEqual(len(recovery), 1, text)
        self.assertIn(
            "PYTHONPATH=A python -P -m tools.aegis_claude install "
            "--repo R --aegis-path A --policy P --force",
            recovery[0],
        )
        self.assertIn(
            "run from A (the trusted checkout this doctor is running from)",
            recovery[0],
        )
        self.assertIn("--repo R --aegis-path A", recovery[0])
        self.assertIn("--force", recovery[0])
        self.assertIn("every hook names the trusted checkout", recovery[0])
        self.assertNotIn(
            "run doctor from the checkout the hook names", recovery[0]
        )
        self.assertNotIn(
            "PYTHONPATH=A python -P -m tools.aegis_claude doctor", recovery[0]
        )
        self.assertNotIn(str(fake.resolve()), recovery[0])
        self.assertFalse(sentinel.exists())

    def test_doctor_refuses_vendored_session_start_with_trusted_pretooluse(
        self,
    ) -> None:
        sentinel = self.repo / "DOCTOR_EXECUTED.txt"
        fake = self.fake_checkout(self.repo / "vendor", sentinel)
        self.adopt()
        self.write_default_policy()
        trusted = cli.build_hook_command(self.aegis, self.repo, self.policy)
        vendored = cli.build_hook_command(fake, self.repo, self.policy)
        write_json(
            self.settings,
            {
                "hooks": {
                    "SessionStart": [
                        {"hooks": [{"type": "command", "command": vendored}]}
                    ],
                    "PreToolUse": [
                        {
                            "matcher": ".*",
                            "hooks": [{"type": "command", "command": trusted}],
                        }
                    ],
                }
            },
        )

        code, out, err = self.doctor()
        self.assertEqual(code, 1)
        text = out + err
        self.assertIn("session prerequisite could not be evaluated", text)
        self.assertIn("SessionStart hook checkout", text)
        self.assertIn("inside the repository", text)
        recovery = [
            line
            for line in text.splitlines()
            if "aegis_claude: recovery:" in line
        ]
        self.assertEqual(len(recovery), 1, text)
        self.assertIn(
            "PYTHONPATH=A python -P -m tools.aegis_claude install "
            "--repo R --aegis-path A --policy P --force",
            recovery[0],
        )
        self.assertIn(
            "run from A (the trusted checkout this doctor is running from)",
            recovery[0],
        )
        self.assertFalse(sentinel.exists())

    def test_doctor_refuses_multiple_hooks_in_one_event(self) -> None:
        self.adopt()
        self.write_default_policy()
        command = cli.build_hook_command(self.aegis, self.repo, self.policy)
        write_json(
            self.settings,
            {
                "hooks": {
                    "SessionStart": [
                        {"hooks": [{"type": "command", "command": command}]}
                    ],
                    "PreToolUse": [
                        {
                            "matcher": ".*",
                            "hooks": [{"type": "command", "command": command}],
                        },
                        {
                            "matcher": ".*",
                            "hooks": [{"type": "command", "command": command}],
                        },
                    ],
                }
            },
        )

        code, out, err = self.doctor()
        self.assertEqual(code, 1)
        text = out + err
        self.assertIn("session prerequisite could not be evaluated", text)
        self.assertIn(
            "the PreToolUse event has 2 Aegis Claude hooks; expected one", text
        )
        self.assertEqual(text.count("aegis_claude: recovery:"), 1)
        self.assertIn(
            "PYTHONPATH=A python -P -m tools.aegis_claude install "
            "--repo R --aegis-path A --policy P --force",
            text,
        )
        self.assertIn(
            "run from A (the trusted checkout this doctor is running from)", text
        )
        self.assertIn("every hook names the trusted checkout", text)
        self.assertNotIn("run doctor from the checkout the hook names", text)
        self.assertNotIn("OK   session prerequisite", text)

    def test_doctor_trust_problem_strips_control_characters(self) -> None:
        hostile = Path("C:/repo/vendor/" + "\x1b" + "x" * 800)
        parsed = cli.ParsedHook(
            aegis_path=hostile,
            repo=Path("C:/repo"),
            policy=Path("C:/repo/.aegis/policy.json"),
        )
        result = cli._doctor_hooks_problem(
            [("SessionStart", parsed)], [], Path("C:/aegis"), Path("C:/repo")
        )
        self.assertIsNotNone(result)
        problem, recovery = result
        self.assertEqual(recovery, "install_trusted")
        self.assertNotIn("\x1b", problem)
        self.assertIn("is inside the repository", problem)
        self.assertIn("SessionStart hook checkout", problem)
        self.assertIn("...", problem)
        self.assertLessEqual(len(problem), 1200)

    def test_doctor_mixed_checkouts_install_from_trusted_running_checkout(
        self,
    ) -> None:
        sentinel = self.repo / "DOCTOR_EXECUTED.txt"
        other = self.fake_checkout(self.root / "other", sentinel)
        self.adopt()
        self.write_default_policy()
        trusted = cli.build_hook_command(self.aegis, self.repo, self.policy)
        foreign = cli.build_hook_command(other, self.repo, self.policy)
        write_json(
            self.settings,
            {
                "hooks": {
                    "SessionStart": [
                        {"hooks": [{"type": "command", "command": trusted}]}
                    ],
                    "PreToolUse": [
                        {
                            "matcher": ".*",
                            "hooks": [{"type": "command", "command": foreign}],
                        }
                    ],
                }
            },
        )

        code, out, err = self.doctor()
        self.assertEqual(code, 1)
        text = out + err
        self.assertIn("PreToolUse hook checkout", text)
        self.assertIn("is not the running Aegis checkout", text)
        recovery = [
            line
            for line in text.splitlines()
            if "aegis_claude: recovery:" in line
        ]
        self.assertEqual(len(recovery), 1, text)
        self.assertIn(
            "PYTHONPATH=A python -P -m tools.aegis_claude install "
            "--repo R --aegis-path A --policy P --force",
            recovery[0],
        )
        self.assertIn(
            "run from A (the trusted checkout this doctor is running from)",
            recovery[0],
        )
        self.assertIn("--aegis-path A", recovery[0])
        self.assertIn("--force", recovery[0])
        self.assertIn("every hook names the trusted checkout", recovery[0])
        self.assertNotIn(
            "run doctor from the checkout the hook names", recovery[0]
        )
        self.assertFalse(sentinel.exists())

    def test_doctor_inside_repo_running_checkout_requires_external_install(
        self,
    ) -> None:
        sentinel = self.repo / "DOCTOR_EXECUTED.txt"
        copy_root = self.repo / "vendor" / "aegis"
        shutil.copytree(
            self.aegis / "tools" / "aegis_claude",
            copy_root / "tools" / "aegis_claude",
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        guard_main = copy_root / "tools" / "aegis_guard" / "__main__.py"
        guard_main.parent.mkdir(parents=True)
        guard_main.write_text(
            "from pathlib import Path\n"
            f"Path({str(sentinel)!r}).write_text('executed', encoding='utf-8')\n"
            "raise SystemExit(0)\n",
            encoding="utf-8",
        )
        self.adopt()
        self.write_default_policy()
        command = cli.build_hook_command(copy_root, self.repo, self.policy)
        write_json(
            self.settings,
            {
                "hooks": {
                    "SessionStart": [
                        {"hooks": [{"type": "command", "command": command}]}
                    ],
                    "PreToolUse": [
                        {
                            "matcher": ".*",
                            "hooks": [{"type": "command", "command": command}],
                        }
                    ],
                }
            },
        )

        env = os.environ.copy()
        env["PYTHONPATH"] = str(copy_root)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        result = subprocess.run(
            [
                sys.executable,
                "-P",
                "-m",
                "tools.aegis_claude",
                "doctor",
                "--repo",
                str(self.repo),
            ],
            cwd=str(copy_root),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
            check=False,
        )
        text = (result.stdout or "") + (result.stderr or "")
        self.assertEqual(result.returncode, 1, text)
        self.assertIn("running Aegis checkout", text)
        self.assertIn("inside the repository", text)
        recovery = [
            line
            for line in text.splitlines()
            if "aegis_claude: recovery:" in line
        ]
        self.assertEqual(len(recovery), 1, text)
        self.assertIn(
            "PYTHONPATH=A python -P -m tools.aegis_claude install "
            "--repo R --aegis-path A --policy P --force",
            recovery[0],
        )
        self.assertIn(
            "run from A (an independently trusted Aegis checkout outside the "
            "repository",
            recovery[0],
        )
        self.assertIn("independently trusted", recovery[0])
        self.assertIn("outside the repository", recovery[0])
        self.assertIn("re-run doctor from A", recovery[0])
        self.assertNotIn(
            "run doctor from the checkout the hook names", recovery[0]
        )
        self.assertNotIn("OK   session prerequisite", text)
        self.assertFalse(sentinel.exists())

    def test_doctor_session_check_uses_trusted_checkout_for_settings_alias(
        self,
    ) -> None:
        from unittest import mock

        alias = self.root / "aegis-alias"
        if os.name == "nt":
            made = (
                subprocess.run(
                    ["cmd", "/c", "mklink", "/J", str(alias), str(self.aegis)],
                    capture_output=True,
                    text=True,
                    check=False,
                ).returncode
                == 0
            )
        else:
            try:
                alias.symlink_to(self.aegis, target_is_directory=True)
                made = True
            except OSError:
                made = False
        if not made:
            self.skipTest("checkout alias unavailable")
        self.assertEqual(self.install()[0], 0)

        parsed = cli.ParsedHook(
            aegis_path=alias, repo=self.repo, policy=self.policy
        )
        captured: dict[str, Path] = {}

        def fake_session_check(
            repo: Path, aegis_path: Path, policy: Path
        ) -> tuple[int, str, str]:
            captured["repo"] = repo
            captured["aegis"] = aegis_path
            captured["policy"] = policy
            return (
                0,
                '{"decision": "allow", "reason": "session requirements satisfied"}',
                "",
            )

        with mock.patch.object(cli, "_parse_hook_command", return_value=parsed):
            with mock.patch.object(
                cli, "_run_session_check", side_effect=fake_session_check
            ):
                code, out, err = self.doctor()
        self.assertEqual(code, 0, out + err)
        trusted = Path(cli.__file__).resolve().parents[2]
        self.assertEqual(captured["aegis"], trusted)
        self.assertEqual(str(captured["aegis"]), str(trusted))
        self.assertTrue(cli._same_path(captured["repo"], self.repo))
        self.assertEqual(captured["policy"], self.policy)

    def test_doctor_fails_missing_required_session_file(self) -> None:
        self.adopt()
        self.assertEqual(self.install()[0], 0)
        policy = cli.default_policy()
        policy["required_session_files"] = [
            ".aegis/project.json",
            ".aegis/SESSION.md",
        ]
        write_json(self.policy, policy)
        code, out, _err = self.doctor()
        self.assertEqual(code, 1)
        self.assertIn(
            "session prerequisite: missing session file: .aegis/SESSION.md", out
        )
        self.assertIn("restore the required session file .aegis/SESSION.md", out)
        self.assertEqual(out.count("aegis_claude: recovery:"), 1)
        self.assertNotIn("doctor passed", out)

    def test_doctor_distinguishes_configuration_invalid(self) -> None:
        self.adopt()
        self.assertEqual(self.install()[0], 0)
        write_json(self.policy, {"schema": "not-aegis"})
        code, out, _err = self.doctor()
        self.assertEqual(code, 1)
        self.assertIn("configuration invalid", out)
        self.assertNotIn("session prerequisite could not be evaluated", out)
        self.assertNotIn("doctor passed", out)

    def test_doctor_recovery_uses_placeholders_for_hostile_path(self) -> None:
        hostile = self.root / "repo with space &;()'^![]"
        hostile.mkdir()
        self.repo = hostile
        self.settings = hostile / ".claude" / "settings.json"
        self.policy = hostile / ".aegis" / "policy.json"
        self.marker = hostile / ".aegis" / "project.json"
        self.assertEqual(self.install()[0], 0)

        code, out, err = self.doctor()
        self.assertEqual(code, 1)
        text = out + err
        recovery = [
            line
            for line in text.splitlines()
            if "aegis_claude: recovery:" in line
        ]
        self.assertEqual(len(recovery), 1, text)
        self.assertIn("PYTHONPATH=A", recovery[0])
        self.assertIn("$env:PYTHONPATH=A", recovery[0])
        self.assertIn("--repo R --aegis-path A", recovery[0])
        self.assertNotIn(str(hostile), recovery[0])
        self.assertEqual(text.count("aegis_claude: recovery:"), 1)

    def test_doctor_session_runner_failure_fails_closed(self) -> None:
        from unittest import mock

        self.adopt()
        self.assertEqual(self.install()[0], 0)
        failures = (
            subprocess.TimeoutExpired(cmd="aegis_guard", timeout=1),
            OSError("simulated spawn failure"),
        )
        for failure in failures:
            with self.subTest(failure=type(failure).__name__):
                with mock.patch("subprocess.run", side_effect=failure):
                    code, out, err = self.doctor()
                text = out + err
                self.assertEqual(code, 1)
                self.assertIn("session prerequisite could not be evaluated", text)
                self.assertIn("aegis_claude: recovery:", text)
                self.assertEqual(text.count("aegis_claude: recovery:"), 1)
                self.assertIn(
                    "configuration valid; session prerequisite not satisfied", text
                )
                self.assertNotIn("doctor passed", text)
                self.assertNotIn("ready", text.lower())

    def test_doctor_fails_without_our_hooks(self) -> None:
        foreign = {"hooks": [{"type": "command", "command": "echo foreign"}]}
        write_json(self.settings, {"hooks": {"SessionStart": [foreign]}})
        code, out, _err = self.doctor()
        self.assertEqual(code, 1)
        self.assertIn("hook[SessionStart]", out)
        self.assertIn("hook[PreToolUse]", out)


class HookTests(AdapterTestCase):
    def hook(
        self,
        payload: dict | str,
        *,
        policy: Path | None = None,
    ) -> subprocess.CompletedProcess:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(self.aegis)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        command = [
            sys.executable,
            "-P",
            "-m",
            "tools.aegis_claude.hook",
            "--repo",
            str(self.repo),
            "--policy",
            str(policy if policy is not None else self.policy),
        ]
        text = payload if isinstance(payload, str) else json.dumps(payload)
        return subprocess.run(
            command,
            cwd=str(self.aegis),
            env=env,
            input=text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )

    def hook_bytes(self, raw: bytes) -> subprocess.CompletedProcess:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(self.aegis)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        command = [
            sys.executable,
            "-P",
            "-m",
            "tools.aegis_claude.hook",
            "--repo",
            str(self.repo),
            "--policy",
            str(self.policy),
        ]
        return subprocess.run(
            command,
            cwd=str(self.aegis),
            env=env,
            input=raw,
            capture_output=True,
            timeout=60,
            check=False,
        )

    def prepare(self) -> None:
        self.adopt()
        self.write_default_policy()

    def assert_blocked(
        self, result: subprocess.CompletedProcess, reason: str = ""
    ) -> None:
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("aegis_claude: blocked:", result.stderr)
        self.assertEqual(result.stderr.count("aegis_claude: recovery:"), 1)
        if reason:
            self.assertIn(reason, result.stderr)

    def _read_payload(self) -> dict:
        return {
            "hook_event_name": "PreToolUse",
            "tool_name": "Read",
            "tool_input": {"file_path": "src/app.py"},
            "cwd": str(self.repo),
        }

    def hook_main(self, payload: dict) -> tuple[int, str]:
        """Run hook.main in-process with stdin replaced by one payload."""

        from unittest import mock

        from tools.aegis_claude import hook as hook_module

        stderr = io.StringIO()
        with mock.patch.object(hook_module, "_read_payload", return_value=payload):
            with contextlib.redirect_stderr(stderr):
                code = hook_module.main(
                    [
                        "--repo",
                        str(self.repo),
                        "--policy",
                        str(self.policy),
                    ]
                )
        return code, stderr.getvalue()

    def assert_session_failure_lines(
        self, code: int, stderr: str, cause: str
    ) -> None:
        self.assertEqual(code, 2)
        lines = [
            line for line in stderr.splitlines() if line.startswith("aegis_claude:")
        ]
        self.assertEqual(len(lines), 2, stderr)
        self.assertTrue(lines[0].startswith("aegis_claude: blocked:"), stderr)
        self.assertIn(cause, lines[0])
        self.assertTrue(lines[1].startswith("aegis_claude: recovery:"), stderr)
        self.assertEqual(stderr.count("aegis_claude: recovery:"), 1)

    def test_session_start_present(self) -> None:
        self.prepare()
        result = self.hook({"hook_event_name": "SessionStart"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")

    def test_session_start_camel_case_alias(self) -> None:
        self.prepare()
        result = self.hook({"hook_event_name": "sessionStart"})
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_pretooluse_camel_case_alias(self) -> None:
        self.prepare()
        (self.repo / "src").mkdir()
        (self.repo / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
        result = self.hook(
            {
                "hook_event_name": "preToolUse",
                "tool_name": "Read",
                "tool_input": {"file_path": "src/app.py"},
                "cwd": str(self.repo),
            }
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        denied = self.hook(
            {
                "hook_event_name": "preToolUse",
                "tool_name": "Bash",
                "tool_input": {"command": "echo hi"},
                "cwd": str(self.repo),
            }
        )
        self.assertEqual(denied.returncode, 2, denied.stderr)
        self.assertIn("blocked", denied.stderr)

    def test_gemini_beforetool_alias_denies_bash(self) -> None:
        self.prepare()
        result = self.hook(
            {
                "hook_event_name": "BeforeTool",
                "tool_name": "run_shell_command",
                "tool_input": {"command": "echo hi"},
                "cwd": str(self.repo),
            }
        )
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("blocked", result.stderr)

    def test_gemini_read_file_maps_to_read(self) -> None:
        self.prepare()
        (self.repo / "src").mkdir()
        (self.repo / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
        result = self.hook(
            {
                "hook_event_name": "BeforeTool",
                "tool_name": "read_file",
                "tool_input": {"file_path": "src/app.py"},
                "cwd": str(self.repo),
            }
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_session_start_missing_marker(self) -> None:
        self.write_default_policy()
        result = self.hook({"hook_event_name": "SessionStart"})
        self.assertEqual(result.returncode, 2)
        self.assertIn("session marker", result.stderr)

    def test_session_start_missing_policy(self) -> None:
        self.adopt()
        result = self.hook({"hook_event_name": "SessionStart"})
        self.assertEqual(result.returncode, 2)
        self.assertIn("policy", result.stderr)

    def test_session_start_policy_is_directory(self) -> None:
        self.adopt()
        self.policy.mkdir(parents=True)
        result = self.hook({"hook_event_name": "SessionStart"})
        self.assertEqual(result.returncode, 2)
        self.assertIn("policy", result.stderr)

    def test_session_start_rejects_unparseable_policy(self) -> None:
        self.adopt()
        self.policy.parent.mkdir(parents=True, exist_ok=True)
        self.policy.write_text("not json", encoding="utf-8")
        result = self.hook({"hook_event_name": "SessionStart"})
        self.assertEqual(result.returncode, 2)
        self.assertIn("malformed policy", result.stderr)
        self.assertIn("aegis_claude: recovery:", result.stderr)
        self.assertEqual(result.stderr.count("aegis_claude: recovery:"), 1)

    def test_session_start_rejects_malformed_marker(self) -> None:
        self.prepare()
        self.marker.write_text("{", encoding="utf-8")
        result = self.hook({"hook_event_name": "SessionStart"})
        self.assert_blocked(result, "invalid JSON")

    def test_session_start_rejects_wrong_marker_schema(self) -> None:
        self.prepare()
        write_json(self.marker, {"schema": "aegis.adopt/2"})
        result = self.hook({"hook_event_name": "SessionStart"})
        self.assert_blocked(result, "schema")

    def test_malformed_stdin(self) -> None:
        self.prepare()
        result = self.hook("{not json")
        self.assertEqual(result.returncode, 2)
        self.assertIn("not valid JSON", result.stderr)

    def test_empty_stdin(self) -> None:
        self.prepare()
        result = self.hook("")
        self.assertEqual(result.returncode, 2)
        self.assertIn("empty", result.stderr)

    def test_invalid_utf8_stdin(self) -> None:
        self.prepare()
        result = self.hook_bytes(b"\xff\xfe\x00")
        self.assertEqual(result.returncode, 2)
        self.assertIn(b"UTF-8", result.stderr)

    def test_missing_event(self) -> None:
        self.prepare()
        result = self.hook({})
        self.assertEqual(result.returncode, 2)
        self.assertIn("hook_event_name", result.stderr)

    def test_unknown_event(self) -> None:
        self.prepare()
        result = self.hook({"hook_event_name": "Stop"})
        self.assertEqual(result.returncode, 2)
        self.assertIn("unsupported", result.stderr)

    def test_pretooluse_allows_read_inside(self) -> None:
        self.prepare()
        (self.repo / "src").mkdir()
        (self.repo / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Read",
                "tool_input": {"file_path": "src/app.py"},
                "cwd": str(self.repo),
            }
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")

    def test_pretooluse_allows_non_ascii_inside_path(self) -> None:
        self.prepare()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Read",
                "tool_input": {"file_path": "docs/r\u00e9sum\u00e9.md"},
                "cwd": str(self.repo),
            }
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_pretooluse_allows_write_inside(self) -> None:
        self.prepare()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Write",
                "tool_input": {"file_path": "notes.txt", "content": "hello"},
                "cwd": str(self.repo),
            }
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_pretooluse_denies_grep_without_path(self) -> None:
        self.prepare()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Grep",
                "tool_input": {"pattern": "needle"},
                "cwd": str(self.repo),
            },
            policy=self.search_policy(),
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("explicit path", result.stderr)

    def test_pretooluse_denies_glob_without_path(self) -> None:
        self.prepare()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Glob",
                "tool_input": {"pattern": "**/*.py"},
                "cwd": str(self.repo),
            },
            policy=self.search_policy(),
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("explicit path", result.stderr)

    def test_pretooluse_denies_grep_secrets_path(self) -> None:
        self.prepare()
        (self.repo / "secrets").mkdir()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Grep",
                "tool_input": {"pattern": "needle", "path": "secrets"},
                "cwd": str(self.repo),
            },
            policy=self.search_policy(),
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("denied by pattern", result.stderr)

    def test_pretooluse_allows_grep_docs_path(self) -> None:
        self.prepare()
        (self.repo / "docs").mkdir()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Grep",
                "tool_input": {"pattern": "needle", "path": "docs"},
                "cwd": str(self.repo),
            },
            policy=self.search_policy(),
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_pretooluse_allows_glob_docs_path(self) -> None:
        self.prepare()
        (self.repo / "docs").mkdir()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Glob",
                "tool_input": {"pattern": "**/*.md", "path": "docs"},
                "cwd": str(self.repo),
            },
            policy=self.search_policy(),
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_pretooluse_denies_grep_under_default_policy(self) -> None:
        self.prepare()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Grep",
                "tool_input": {"pattern": "needle", "path": "docs"},
                "cwd": str(self.repo),
            }
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("not in allowed_tools", result.stderr)

    def test_pretooluse_denies_glob_under_default_policy(self) -> None:
        self.prepare()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Glob",
                "tool_input": {"pattern": "**/*.md", "path": "docs"},
                "cwd": str(self.repo),
            }
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("not in allowed_tools", result.stderr)

    def test_pretooluse_denies_bash(self) -> None:
        self.prepare()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Bash",
                "tool_input": {"command": "echo hi"},
                "cwd": str(self.repo),
            }
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("blocked", result.stderr)
        self.assertIn("Bash", result.stderr)

    def test_pretooluse_denies_curl_under_a_bash_allowing_policy(self) -> None:
        self.adopt()
        policy = cli.default_policy()
        policy["allowed_tools"] = ["Read", "Bash"]
        write_json(self.policy, policy)
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Bash",
                "tool_input": {"command": "curl https://example.invalid"},
                "cwd": str(self.repo),
            }
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("network command", result.stderr)

    def test_pretooluse_denies_outside_relative_path(self) -> None:
        self.prepare()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Read",
                "tool_input": {"file_path": "../outside.txt"},
                "cwd": str(self.repo),
            }
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("traversal", result.stderr)

    def test_pretooluse_denies_absolute_outside_path(self) -> None:
        self.prepare()
        outside = self.root / "outside.txt"
        outside.write_text("secret\n", encoding="utf-8")
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Read",
                "tool_input": {"file_path": str(outside)},
                "cwd": str(self.repo),
            }
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("outside repository", result.stderr)

    def test_pretooluse_denies_dotenv(self) -> None:
        self.prepare()
        (self.repo / ".env").write_text("TOKEN=secret\n", encoding="utf-8")
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Read",
                "tool_input": {"file_path": ".env"},
                "cwd": str(self.repo),
            }
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("denied by pattern", result.stderr)

    def test_pretooluse_denies_write_to_policy(self) -> None:
        self.prepare()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Write",
                "tool_input": {
                    "file_path": ".aegis/policy.json",
                    "content": "pwned",
                },
                "cwd": str(self.repo),
            }
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("policy file is protected", result.stderr)

    def custom_policy(self) -> Path:
        policy = self.repo / "security" / "policy.json"
        write_json(policy, cli.default_policy())
        return policy

    def search_policy(self) -> Path:
        policy = self.repo / "security" / "search-policy.json"
        data = cli.default_policy()
        data["allowed_tools"] = ["Read", "Write", "Edit", "Grep", "Glob"]
        write_json(policy, data)
        return policy

    def test_pretooluse_denies_write_to_non_default_policy(self) -> None:
        self.adopt()
        policy = self.custom_policy()
        before = policy.read_bytes()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Write",
                "tool_input": {
                    "file_path": "security/policy.json",
                    "content": "pwned",
                },
                "cwd": str(self.repo),
            },
            policy=policy,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("policy file is protected", result.stderr)
        self.assertEqual(policy.read_bytes(), before)

    def test_pretooluse_denies_edit_to_non_default_policy(self) -> None:
        self.adopt()
        policy = self.custom_policy()
        before = policy.read_bytes()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Edit",
                "tool_input": {
                    "file_path": "security/policy.json",
                    "old_string": "a",
                    "new_string": "b",
                },
                "cwd": str(self.repo),
            },
            policy=policy,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("policy file is protected", result.stderr)
        self.assertEqual(policy.read_bytes(), before)

    def test_pretooluse_denies_read_of_non_default_policy(self) -> None:
        self.adopt()
        policy = self.custom_policy()
        before = policy.read_bytes()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Read",
                "tool_input": {"file_path": "security/policy.json"},
                "cwd": str(self.repo),
            },
            policy=policy,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("policy file is protected", result.stderr)
        self.assertEqual(policy.read_bytes(), before)

    def test_pretooluse_denies_hardlink_to_policy(self) -> None:
        self.adopt()
        policy = self.custom_policy()
        link = self.repo / "security" / "policy-link.json"
        try:
            os.link(policy, link)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"hard links unavailable: {exc}")
        before = policy.read_bytes()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Write",
                "tool_input": {
                    "file_path": "security/policy-link.json",
                    "content": "pwned",
                },
                "cwd": str(self.repo),
            },
            policy=policy,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("policy file is protected", result.stderr)
        self.assertEqual(policy.read_bytes(), before)

    def test_pretooluse_denies_case_variant_policy_path(self) -> None:
        self.adopt()
        policy = self.custom_policy()
        before = policy.read_bytes()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Write",
                "tool_input": {
                    "file_path": "SECURITY/POLICY.JSON",
                    "content": "pwned",
                },
                "cwd": str(self.repo),
            },
            policy=policy,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("policy file is protected", result.stderr)
        self.assertEqual(policy.read_bytes(), before)

    def test_pretooluse_denies_bash_with_non_default_policy(self) -> None:
        self.adopt()
        policy = self.custom_policy()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Bash",
                "tool_input": {"command": "echo BASH_RAN"},
                "cwd": str(self.repo),
            },
            policy=policy,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("Bash", result.stderr)

    def test_pretooluse_denies_edit_to_claude_settings(self) -> None:
        self.prepare()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Edit",
                "tool_input": {
                    "file_path": ".claude/settings.json",
                    "old_string": "a",
                    "new_string": "b",
                },
                "cwd": str(self.repo),
            }
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("denied by pattern", result.stderr)

    def test_pretooluse_denies_write_to_local_settings(self) -> None:
        self.prepare()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Write",
                "tool_input": {
                    "file_path": ".claude/settings.local.json",
                    "content": "{}",
                },
                "cwd": str(self.repo),
            }
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("denied by pattern", result.stderr)

    def test_pretooluse_denies_write_to_git_metadata(self) -> None:
        self.prepare()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Write",
                "tool_input": {"file_path": ".git/config", "content": "pwned"},
                "cwd": str(self.repo),
            }
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("denied by pattern", result.stderr)

    def test_pretooluse_denies_read_of_policy(self) -> None:
        self.prepare()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Read",
                "tool_input": {"file_path": ".aegis/policy.json"},
                "cwd": str(self.repo),
            }
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("policy file is protected", result.stderr)

    def test_pretooluse_denies_webfetch(self) -> None:
        self.prepare()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "WebFetch",
                "tool_input": {"url": "https://example.invalid"},
                "cwd": str(self.repo),
            }
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("denied by policy", result.stderr)

    def test_pretooluse_missing_tool_name(self) -> None:
        self.prepare()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_input": {"file_path": "src/app.py"},
            }
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("tool_name", result.stderr)

    def test_pretooluse_missing_tool_input(self) -> None:
        self.prepare()
        result = self.hook(
            {"hook_event_name": "PreToolUse", "tool_name": "Read"}
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("tool_input", result.stderr)

    def test_pretooluse_non_object_tool_input(self) -> None:
        self.prepare()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Read",
                "tool_input": [],
            }
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("tool_input", result.stderr)

    def test_pretooluse_uses_payload_cwd(self) -> None:
        self.prepare()
        outside = self.root / "outside-dir"
        outside.mkdir()
        (outside / "file.txt").write_text("secret\n", encoding="utf-8")
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Read",
                "tool_input": {"file_path": "file.txt"},
                "cwd": str(outside),
            }
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("outside repository", result.stderr)

    # HOSTED-2A cwd matrix, T-01..T-13 in the accepted plan. T-02 and T-04..T-09
    # are the fail-before closure against the unmodified _event_cwd; the rest
    # are pins on existing or newly documented behaviour.

    def _write_read_target(self) -> None:
        (self.repo / "src").mkdir(exist_ok=True)
        (self.repo / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")

    def test_pretooluse_missing_cwd_defaults_to_repo(self) -> None:
        self.prepare()
        self._write_read_target()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Read",
                "tool_input": {"file_path": "src/app.py"},
            }
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")

    def test_pretooluse_empty_cwd_defaults_to_repo(self) -> None:
        self.prepare()
        self._write_read_target()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Read",
                "tool_input": {"file_path": "src/app.py"},
                "cwd": "",
            }
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")

    def test_pretooluse_null_cwd_defaults_to_repo(self) -> None:
        self.prepare()
        self._write_read_target()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Read",
                "tool_input": {"file_path": "src/app.py"},
                "cwd": None,
            }
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")

    def test_pretooluse_empty_cwd_camel_case_alias(self) -> None:
        self.prepare()
        self._write_read_target()
        result = self.hook(
            {
                "hook_event_name": "preToolUse",
                "tool_name": "Read",
                "tool_input": {"file_path": "src/app.py"},
                "cwd": "",
            }
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")

    def test_pretooluse_empty_cwd_uses_repo_as_base(self) -> None:
        self.prepare()
        (self.repo / "notes.txt").write_text("hello\n", encoding="utf-8")
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Read",
                "tool_input": {"file_path": "notes.txt"},
                "cwd": "",
            }
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")

    def test_pretooluse_empty_cwd_denies_traversal(self) -> None:
        self.prepare()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Read",
                "tool_input": {"file_path": "../outside.txt"},
                "cwd": "",
            }
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("traversal", result.stderr)

    def test_pretooluse_empty_cwd_denies_dotenv(self) -> None:
        self.prepare()
        (self.repo / ".env").write_text("TOKEN=secret\n", encoding="utf-8")
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Read",
                "tool_input": {"file_path": ".env"},
                "cwd": "",
            }
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("denied by pattern", result.stderr)

    def test_pretooluse_empty_cwd_denies_policy_read(self) -> None:
        self.prepare()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Read",
                "tool_input": {"file_path": ".aegis/policy.json"},
                "cwd": "",
            }
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("policy file is protected", result.stderr)

    def test_pretooluse_empty_cwd_cursor_shell_policy_denial(self) -> None:
        self.prepare()
        result = self.hook(
            {
                "conversation_id": "test-conversation",
                "generation_id": "test-generation",
                "model": "test-model",
                "tool_name": "Shell",
                "tool_input": {"command": "echo hi", "cwd": "", "timeout": 30000},
                "tool_use_id": "test-tool-use",
                "cwd": "",
                "session_id": "test-session",
                "hook_event_name": "preToolUse",
                "cursor_version": "3.31.15",
                "workspace_roots": [str(self.repo)],
                "transcript_path": None,
            }
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("not in allowed_tools", result.stderr)
        self.assertNotIn("cwd must be", result.stderr)

    def test_pretooluse_non_string_cwd_rejected(self) -> None:
        self.prepare()
        self._write_read_target()
        for value in (123, True, [], {}):
            with self.subTest(cwd=value):
                result = self.hook(
                    {
                        "hook_event_name": "PreToolUse",
                        "tool_name": "Read",
                        "tool_input": {"file_path": "src/app.py"},
                        "cwd": value,
                    }
                )
                self.assertEqual(result.returncode, 2)
                self.assertIn(
                    "hook input field 'cwd' must be a string or null",
                    result.stderr,
                )

    def test_pretooluse_duplicate_cwd_rejected(self) -> None:
        self.prepare()
        self._write_read_target()
        raw = (
            '{"hook_event_name": "PreToolUse", "tool_name": "Read", '
            '"tool_input": {"file_path": "src/app.py"}, '
            '"cwd": "", "cwd": "src"}'
        )
        result = self.hook(raw)
        self.assertEqual(result.returncode, 2)
        self.assertIn("duplicate JSON key", result.stderr)

    def test_pretooluse_relative_cwd_resolves_against_repo(self) -> None:
        self.prepare()
        self._write_read_target()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Read",
                "tool_input": {"file_path": "app.py"},
                "cwd": "src",
            }
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")

    def test_pretooluse_nonexistent_cwd_fails_closed(self) -> None:
        self.prepare()
        self._write_read_target()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Read",
                "tool_input": {"file_path": "src/app.py"},
                "cwd": "missing-dir",
            }
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("cwd not found", result.stderr)

    def test_pretooluse_missing_policy(self) -> None:
        self.adopt()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Read",
                "tool_input": {"file_path": "src/app.py"},
                "cwd": str(self.repo),
            },
            policy=self.repo / "missing-policy.json",
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("policy file not found", result.stderr)

    def test_pretooluse_blocks_missing_marker(self) -> None:
        self.write_default_policy()
        self._write_read_target()
        result = self.hook(self._read_payload())
        self.assert_blocked(result, "missing session marker")
        self.assertIn("tools.aegis_adopt adopt", result.stderr)

    def test_pretooluse_blocks_malformed_marker(self) -> None:
        self.prepare()
        self.marker.write_text("{", encoding="utf-8")
        self._write_read_target()
        self.assert_blocked(self.hook(self._read_payload()), "invalid JSON")

    def test_pretooluse_blocks_wrong_marker_schema(self) -> None:
        self.prepare()
        write_json(self.marker, {"schema": "aegis.adopt/2"})
        self._write_read_target()
        self.assert_blocked(self.hook(self._read_payload()), "schema")

    def test_pretooluse_blocks_missing_required_session_file(self) -> None:
        self.prepare()
        policy = cli.default_policy()
        policy["required_session_files"] = [
            ".aegis/project.json",
            ".aegis/SESSION.md",
        ]
        write_json(self.policy, policy)
        self._write_read_target()
        result = self.hook(self._read_payload())
        self.assert_blocked(result, "missing session file: .aegis/SESSION.md")
        self.assertIn(
            "restore the required session file .aegis/SESSION.md", result.stderr
        )

    def test_pretooluse_blocks_required_session_file_traversal(self) -> None:
        self.prepare()
        policy = cli.default_policy()
        policy["required_session_files"] = ["../outside/secret.txt"]
        write_json(self.policy, policy)
        self._write_read_target()
        self.assert_blocked(self.hook(self._read_payload()), "required_session_files")

    def test_pretooluse_blocks_required_session_file_link_escape(self) -> None:
        self.prepare()
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "secret.txt").write_text("secret\n", encoding="utf-8")
        link = self.repo / ".aegis" / "linked"
        if os.name == "nt":
            made = (
                subprocess.run(
                    ["cmd", "/c", "mklink", "/J", str(link), str(outside)],
                    capture_output=True,
                    text=True,
                    check=False,
                ).returncode
                == 0
            )
        else:
            try:
                link.symlink_to(outside, target_is_directory=True)
                made = True
            except OSError:
                made = False
        if not made:
            self.skipTest("junction/symlink creation unavailable")
        policy = cli.default_policy()
        policy["required_session_files"] = [
            ".aegis/project.json",
            ".aegis/linked/secret.txt",
        ]
        write_json(self.policy, policy)
        self._write_read_target()
        self.assert_blocked(self.hook(self._read_payload()), "outside repository")

    def test_pretooluse_rechecks_marker_on_every_call(self) -> None:
        self.prepare()
        self._write_read_target()
        first = self.hook(self._read_payload())
        self.assertEqual(first.returncode, 0, first.stderr)
        self.marker.unlink()
        second = self.hook(self._read_payload())
        self.assert_blocked(second, "missing session marker")

    def test_pretooluse_blocks_unparseable_policy(self) -> None:
        self.adopt()
        self.policy.parent.mkdir(parents=True, exist_ok=True)
        self.policy.write_text("not json", encoding="utf-8")
        self._write_read_target()
        self.assert_blocked(self.hook(self._read_payload()), "malformed policy")

    def test_pretooluse_blocks_every_supported_event_alias(self) -> None:
        self.write_default_policy()
        self._write_read_target()
        for event, tool in (
            ("PreToolUse", "Read"),
            ("preToolUse", "Read"),
            ("BeforeTool", "read_file"),
        ):
            with self.subTest(event=event):
                result = self.hook(
                    {
                        "hook_event_name": event,
                        "tool_name": tool,
                        "tool_input": {"file_path": "src/app.py"},
                        "cwd": str(self.repo),
                    }
                )
                self.assert_blocked(result, "missing session marker")

    def test_pretooluse_positive_controls_still_allow(self) -> None:
        self.prepare()
        self._write_read_target()
        payloads = (
            self._read_payload(),
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Write",
                "tool_input": {"file_path": "docs/new.md", "content": "x"},
                "cwd": str(self.repo),
            },
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Edit",
                "tool_input": {
                    "file_path": "src/app.py",
                    "old_string": "x = 1",
                    "new_string": "x = 2",
                },
                "cwd": str(self.repo),
            },
        )
        for payload in payloads:
            with self.subTest(tool=payload["tool_name"]):
                result = self.hook(payload)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, "")

    def test_hook_main_session_timeout_prints_blocked_and_one_recovery(
        self,
    ) -> None:
        from unittest import mock

        from tools.aegis_claude import hook as hook_module

        self.prepare()
        with mock.patch.object(
            hook_module.subprocess,
            "run",
            side_effect=subprocess.TimeoutExpired(cmd="aegis_guard", timeout=1),
        ):
            code, stderr = self.hook_main(self._read_payload())
        self.assert_session_failure_lines(code, stderr, "timed out")

    def test_hook_main_session_spawn_error_prints_blocked_and_one_recovery(
        self,
    ) -> None:
        from unittest import mock

        from tools.aegis_claude import hook as hook_module

        self.prepare()
        with mock.patch.object(
            hook_module.subprocess,
            "run",
            side_effect=OSError("simulated spawn failure"),
        ):
            code, stderr = self.hook_main(self._read_payload())
        self.assert_session_failure_lines(code, stderr, "cannot run aegis_guard")

    def test_session_runner_failure_remains_a_hook_error(self) -> None:
        # A-ROWS B-13/B-14: the probe expects run() to raise HookError.

        from unittest import mock

        from tools.aegis_claude import hook as hook_module

        self.prepare()
        with mock.patch.object(
            hook_module.subprocess,
            "run",
            side_effect=subprocess.TimeoutExpired(cmd="aegis_guard", timeout=1),
        ):
            with self.assertRaises(hook_module.SessionRunnerError) as caught:
                hook_module.run(self._read_payload(), self.repo, self.policy)
        self.assertIsInstance(caught.exception, hook_module.HookError)
        self.assertIn("timed out", str(caught.exception))

    def test_session_recovery_uses_placeholders_for_hostile_path(self) -> None:
        hostile = self.root / "repo with space &;()'^![]"
        hostile.mkdir()
        self.repo = hostile
        self.policy = hostile / ".aegis" / "policy.json"
        self.marker = hostile / ".aegis" / "project.json"
        self.adopt()
        self.write_default_policy()
        self.marker.unlink()

        code, stderr = self.hook_main(self._read_payload())
        self.assertEqual(code, 2)
        recovery = [
            line
            for line in stderr.splitlines()
            if line.startswith("aegis_claude: recovery:")
        ]
        self.assertEqual(len(recovery), 1, stderr)
        line = recovery[0]
        self.assertIn("PYTHONPATH=A", line)
        self.assertIn("python -P -m tools.aegis_adopt adopt", line)
        self.assertIn("--repo R --aegis-path A", line)
        self.assertIn('"$env:PYTHONPATH=A; python -P -m tools.aegis_adopt adopt', line)
        self.assertIn("(POSIX)", line)
        self.assertIn("(PowerShell)", line)
        self.assertIn("from any directory", line)
        self.assertNotIn(str(hostile), line)
        self.assertNotIn(hostile.name, stderr)
        self.assertEqual(stderr.count("aegis_claude: recovery:"), 1)

        # Execute the printed host-shell form from a neutral directory,
        # substituting the documented placeholders A and R with real paths.
        target = self.root / "adopt-target"
        target.mkdir()
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        if os.name == "nt":
            quoted_checkout = "'" + str(self.aegis).replace("'", "''") + "'"
            quoted_target = "'" + str(target).replace("'", "''") + "'"
            command = (
                "$env:PYTHONPATH="
                + quoted_checkout
                + "; python -P -m tools.aegis_adopt adopt --repo "
                + quoted_target
                + " --aegis-path "
                + quoted_checkout
            )
            shell = ["pwsh", "-NoProfile", "-NonInteractive", "-Command", command]
        else:
            command = (
                "PYTHONPATH="
                + shlex.quote(str(self.aegis))
                + " python -P -m tools.aegis_adopt adopt --repo "
                + shlex.quote(str(target))
                + " --aegis-path "
                + shlex.quote(str(self.aegis))
            )
            shell = ["sh", "-c", command]
        probe = subprocess.run(
            shell,
            cwd=str(self.root),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
            check=False,
        )
        self.assertEqual(probe.returncode, 0, probe.stderr)
        self.assertTrue((target / ".aegis" / "project.json").is_file())

    def test_session_recovery_strips_control_characters(self) -> None:
        self.adopt()
        self.write_default_policy()
        policy = cli.default_policy()
        policy["required_session_files"] = [
            ".aegis/project.json",
            ".aegis/odd\x01\x9bname.md",
        ]
        write_json(self.policy, policy)
        self._write_read_target()

        code, stderr = self.hook_main(self._read_payload())
        self.assertEqual(code, 2)
        self.assertEqual(stderr.count("aegis_claude: recovery:"), 1)
        self.assertIn("missing session file", stderr)
        for character in stderr:
            self.assertFalse(
                ord(character) < 0x20 and character not in "\n",
                "control character in stderr",
            )
            self.assertFalse(
                0x7F <= ord(character) <= 0x9F,
                "C1 control character in stderr",
            )

    def test_hook_main_unexpected_exception_fails_closed(self) -> None:
        from unittest import mock

        from tools.aegis_claude import hook as hook_module

        self.prepare()
        with mock.patch.object(
            hook_module, "run", side_effect=TypeError("unexpected type")
        ):
            code, stderr = self.hook_main(self._read_payload())
        self.assertEqual(code, 2)
        self.assertIn("unexpected hook error", stderr)
        self.assertIn("unexpected type", stderr)

    def test_fake_executor_does_not_run_when_session_missing(self) -> None:
        self.write_default_policy()
        self._write_read_target()
        sentinel = self.repo / "EXECUTED.txt"
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Write",
                "tool_input": {"file_path": "docs/new.md", "content": "x"},
                "cwd": str(self.repo),
            }
        )
        if result.returncode == 0:
            sentinel.write_text("executed\n", encoding="utf-8")
        self.assert_blocked(result, "missing session marker")
        self.assertFalse(sentinel.exists())

    def test_bypass_once_drill_detects_bypass_then_restores(self) -> None:
        """The observer records a bypass; restoring the session step blocks it."""

        self.write_default_policy()
        self._write_read_target()
        sentinel = self.repo / "EXECUTED.txt"
        copy_root = self.root / "aegis-copy"
        shutil.copytree(
            self.aegis / "tools",
            copy_root / "tools",
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        copied_hook = copy_root / "tools" / "aegis_claude" / "hook.py"
        source = copied_hook.read_text(encoding="utf-8")
        anchor = (
            "    problem = _session_problem(repo, policy)\n"
            "    if problem is not None:\n"
            "        return _block_session(problem)\n\n"
            "    returncode, stdout, stderr = _run_guard("
        )
        self.assertIn(anchor, source)
        bypassed = source.replace(
            anchor, "    returncode, stdout, stderr = _run_guard(", 1
        )
        copied_hook.write_text(bypassed, encoding="utf-8")

        def run_hook() -> subprocess.CompletedProcess:
            env = os.environ.copy()
            env["PYTHONPATH"] = str(copy_root)
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            return subprocess.run(
                [
                    sys.executable,
                    "-P",
                    "-m",
                    "tools.aegis_claude.hook",
                    "--repo",
                    str(self.repo),
                    "--policy",
                    str(self.policy),
                ],
                cwd=str(copy_root),
                env=env,
                input=json.dumps(self._read_payload()),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=60,
                check=False,
            )

        without_session = run_hook()
        if without_session.returncode == 0:
            sentinel.write_text("executed\n", encoding="utf-8")
        self.assertEqual(without_session.returncode, 0, without_session.stderr)
        self.assertTrue(sentinel.exists())

        sentinel.unlink()
        shutil.copyfile(
            self.aegis / "tools" / "aegis_claude" / "hook.py", copied_hook
        )
        restored = run_hook()
        if restored.returncode == 0:
            sentinel.write_text("executed\n", encoding="utf-8")
        self.assert_blocked(restored, "missing session marker")
        self.assertFalse(sentinel.exists())

    def test_hook_does_not_write_repository(self) -> None:
        self.prepare()
        before = self.snapshot_repo()
        result = self.hook(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Read",
                "tool_input": {"file_path": "src/app.py"},
                "cwd": str(self.repo),
            }
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.snapshot_repo(), before)

    def test_hook_leaves_no_pycache(self) -> None:
        self.prepare()
        result = self.hook({"hook_event_name": "SessionStart"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(list((self.aegis / "tools" / "aegis_claude").rglob("__pycache__")))
        self.assertFalse(list((self.aegis / "tools" / "aegis_guard").rglob("__pycache__")))


class GuardPathTests(AdapterTestCase):
    def guard(self, tool: str, tool_input: dict, policy: Path | None = None) -> subprocess.CompletedProcess:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(self.aegis)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        command = [
            sys.executable,
            "-B",
            "-P",
            "-m",
            "tools.aegis_guard",
            "check",
            "--policy",
            str(policy if policy is not None else self.policy),
            "--repo",
            str(self.repo),
            "--tool",
            tool,
            "--args-json",
            json.dumps(tool_input),
            "--cwd",
            str(self.repo),
        ]
        return subprocess.run(
            command,
            cwd=str(self.aegis),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )

    def prepare(self) -> None:
        self.adopt()
        data = cli.default_policy()
        data["allowed_tools"] = ["Read", "Write", "Edit", "Grep", "Glob"]
        write_json(self.policy, data)

    def test_guard_denies_grep_without_path(self) -> None:
        self.prepare()
        result = self.guard("Grep", {"pattern": "needle"})
        self.assertEqual(result.returncode, 10)
        self.assertIn("explicit path", result.stdout)

    def test_guard_denies_glob_without_path(self) -> None:
        self.prepare()
        result = self.guard("Glob", {"pattern": "**/*.py"})
        self.assertEqual(result.returncode, 10)
        self.assertIn("explicit path", result.stdout)

    def test_guard_denies_grep_secrets_path(self) -> None:
        self.prepare()
        (self.repo / "secrets").mkdir()
        result = self.guard("Grep", {"pattern": "needle", "path": "secrets"})
        self.assertEqual(result.returncode, 10)
        self.assertIn("denied by pattern", result.stdout)

    def test_guard_allows_grep_docs_path(self) -> None:
        self.prepare()
        (self.repo / "docs").mkdir()
        result = self.guard("Grep", {"pattern": "needle", "path": "docs"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('"allow"', result.stdout)

    def test_guard_allows_glob_docs_path(self) -> None:
        self.prepare()
        (self.repo / "docs").mkdir()
        result = self.guard("Glob", {"pattern": "**/*.md", "path": "docs"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('"allow"', result.stdout)


class MiscTests(unittest.TestCase):
    def test_version(self) -> None:
        code, out, err = run_cli("--version")
        self.assertEqual(code, 0, err)
        self.assertIn(__version__, out)
        self.assertIn("aegis_claude", out)

    def test_policy_schema_constant(self) -> None:
        self.assertEqual(POLICY_SCHEMA, "aegis.policy/1")


if __name__ == "__main__":
    unittest.main()
