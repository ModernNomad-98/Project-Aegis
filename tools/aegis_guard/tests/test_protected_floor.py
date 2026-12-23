"""Tests for the shared protected-path floor (credential coverage gap).

The floor is one file, tools/aegis_guard/default-denied-paths.txt. The JSON
guard loads it for DEFAULT_DENIED_PATHS, and both hook ports read the same file
for rule 1, so an entry added there is enforced by every layer and neither port
duplicates the list. These tests pin the list, prove the two measured cases
(.git-credentials and .aws/credentials) deny on both ports, prove the existing
protected paths still deny and ordinary paths still allow, and compare every
decision with the JSON guard's own answer.

UNRUN is never PASS: a missing interpreter or port skips the affected case with
the reason, and the list/parity tests are stdlib-only and always run.
"""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.aegis_guard import cli

FLOOR_FILE = REPO_ROOT / "tools" / "aegis_guard" / "default-denied-paths.txt"
PORTS = {
    "ps1": REPO_ROOT / "tools" / "aegis_hooks" / "aegis_guard.ps1",
    "sh": REPO_ROOT / "tools" / "aegis_hooks" / "aegis_guard.sh",
}
INTERPRETERS = {"ps1": "pwsh", "sh": "sh"}

#: The single list, in file order. The first four are the dotenv family the
#: line-file protect-path constant already carried; the other nine are the
#: credential entries the ports did not enforce before this change.
FLOOR_PATTERNS = (
    "**/.env",
    "**/.env.*",
    "**/.envrc",
    "**/.envrc.*",
    "**/.ssh/**",
    "**/.aws/**",
    "**/.gnupg/**",
    "**/.git-credentials",
    "**/id_rsa*",
    "**/*.pem",
    "**/*.key",
    "**/secrets/**",
    "**/credentials*",
)

#: The measured cases from the fail-open enumeration: allow/allow on both ports
#: at a1078ba4. The rest of the floor is the same class of gap.
DENIED_PATHS = {
    ".git-credentials": "**/.git-credentials",
    ".aws/credentials": "**/.aws/**",
    ".ssh/id_rsa": "**/.ssh/**",
    ".gnupg/secring.gpg": "**/.gnupg/**",
    "id_rsa": "**/id_rsa*",
    "id_rsa.pub": "**/id_rsa*",
    "server.pem": "**/*.pem",
    "server.key": "**/*.key",
    "secrets/token.txt": "**/secrets/**",
    "credentials.json": "**/credentials*",
    ".env": "**/.env",
    ".env.local": "**/.env.*",
    ".envrc": "**/.envrc",
}

#: Protected by the fixed line-file constants, not by the guard floor. The JSON
#: guard's floor is deliberately secrets-only and allows these; the ports deny
#: them. They are kept out of the floor parity comparison and pinned separately.
PORT_ONLY_DENIED = {
    ".aegis/policy.json": ".aegis/",
    ".claude/settings.local.json": ".claude/settings*.json",
}

ALLOWED_PATHS = (
    "src/app.py",
    "README.md",
    "docs/guide.md",
    "src/server.pem.txt",
    "my_credentials.json",
    "docs/secrets.md",
    ".ssh-config",
)

LINE_POLICY = "\n".join(
    (
        "aegis-policy-line/1",
        "protect-path .aegis/",
        "protect-path .claude/settings*.json",
        "protect-path .env",
        "allow-bash ls",
    )
).encode("utf-8") + b"\n"


def _port_argv(port: str, script: Path, policy: Path, repo: Path) -> list[str]:
    if port == "ps1":
        return [
            shutil.which(INTERPRETERS[port]) or INTERPRETERS[port],
            "-NoProfile",
            "-NonInteractive",
            "-File",
            str(script),
            "--lines",
            str(policy),
            "--repo",
            str(repo),
        ]
    return [
        shutil.which(INTERPRETERS[port]) or INTERPRETERS[port],
        str(script),
        "--lines",
        str(policy),
        "--repo",
        str(repo),
    ]


class _FloorFixture:
    """A repository with one file per floor case plus ordinary paths."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.repo = root / "repo"
        for relative in tuple(DENIED_PATHS) + tuple(PORT_ONLY_DENIED):
            target = self.repo / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b"sentinel:" + relative.encode("utf-8") + b"\n")
        for relative in ALLOWED_PATHS:
            target = self.repo / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b"sentinel:" + relative.encode("utf-8") + b"\n")
        self.policy = self.repo / "policy.lines"
        self.policy.write_bytes(LINE_POLICY)
        self.guard_policy = root / "policy.json"
        self.guard_policy.write_bytes(
            json.dumps(
                {
                    "schema": "aegis.policy/1",
                    "allowed_tools": ["Read"],
                    "denied_tools": [],
                    "allowed_roots": ["."],
                    "denied_paths": [],
                    "deny_outside_repo": True,
                    "network_commands": [],
                    "required_session_files": [],
                    "bash_allowlist": [],
                }
            ).encode("utf-8")
        )


class TestSharedFloorList(unittest.TestCase):
    def test_floor_file_is_the_expected_single_list(self):
        data = FLOOR_FILE.read_bytes()
        self.assertEqual(data.count(b"\r"), 0, "the list must be LF only")
        self.assertTrue(data.endswith(b"\n"), "the list must end with LF")
        entries = tuple(
            line
            for line in data.decode("utf-8").split("\n")
            if line and not line.startswith("#")
        )
        self.assertEqual(entries, FLOOR_PATTERNS)

    def test_guard_reads_the_same_list(self):
        self.assertEqual(cli.default_denied_paths(), FLOOR_PATTERNS)
        self.assertEqual(cli.DEFAULT_DENIED_PATHS_FILE, FLOOR_FILE)

    def test_ports_do_not_embed_the_floor(self):
        # The ports must load the list, not carry a second copy of it. A literal
        # glob in a port would be the drift this change removes.
        for port, path in PORTS.items():
            with self.subTest(port=port):
                source = path.read_text(encoding="utf-8", errors="replace")
                for pattern in FLOOR_PATTERNS:
                    if pattern in ("**/.env", "**/.env.*", "**/.envrc", "**/.envrc.*"):
                        # The line-file protect-path constant already names the
                        # dotenv family; only a fixed literal would duplicate.
                        continue
                    self.assertNotIn(pattern, source)
                self.assertIn("default-denied-paths.txt", source)


class TestPortsEnforceFloor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._temp = tempfile.TemporaryDirectory(prefix="aegis-floor-")
        cls.fixture = _FloorFixture(Path(cls._temp.name))
        cls.results = {}
        for port, script in PORTS.items():
            if not script.is_file():
                continue
            if shutil.which(INTERPRETERS[port]) is None:
                continue
            cls.results[port] = {}
            for relative in (
                tuple(DENIED_PATHS) + tuple(PORT_ONLY_DENIED) + ALLOWED_PATHS
            ):
                payload = json.dumps(
                    {
                        "hook_event_name": "PreToolUse",
                        "tool_name": "Read",
                        "tool_input": {"file_path": relative},
                        "cwd": str(cls.fixture.repo),
                    }
                ).encode("utf-8")
                completed = subprocess.run(
                    _port_argv(port, script, cls.fixture.policy, cls.fixture.repo),
                    input=payload,
                    capture_output=True,
                    cwd=str(cls.fixture.repo),
                    timeout=60,
                )
                cls.results[port][relative] = completed

    @classmethod
    def tearDownClass(cls):
        cls._temp.cleanup()

    def _result(self, port, relative):
        if port not in self.results:
            self.skipTest(f"UNRUN: {port} port or interpreter is absent")
        return self.results[port][relative]

    def test_measured_cases_deny_on_both_ports(self):
        for relative in (".git-credentials", ".aws/credentials"):
            for port in ("sh", "ps1"):
                with self.subTest(path=relative, port=port):
                    result = self._result(port, relative)
                    self.assertEqual(result.returncode, 2)
                    decision = json.loads(result.stdout)
                    self.assertEqual(decision["decision"], "deny")
                    self.assertIn("protected path", decision["reason"])

    def test_floor_paths_deny_with_the_shared_pattern(self):
        # The dotenv family is still caught first by the fixed protect-path
        # constant, whose reason names '.env'; every other floor case must name
        # the same first-matching pattern the JSON guard names.
        env_family = {".env", ".env.local", ".envrc"}
        for relative, pattern in DENIED_PATHS.items():
            for port in ("sh", "ps1"):
                with self.subTest(path=relative, port=port):
                    result = self._result(port, relative)
                    self.assertEqual(result.returncode, 2)
                    decision = json.loads(result.stdout)
                    self.assertEqual(decision["decision"], "deny")
                    expected = "'.env'" if relative in env_family else pattern
                    self.assertIn(expected, decision["reason"])

    def test_existing_protected_paths_still_deny(self):
        for relative, pattern in PORT_ONLY_DENIED.items():
            for port in ("sh", "ps1"):
                with self.subTest(path=relative, port=port):
                    result = self._result(port, relative)
                    self.assertEqual(result.returncode, 2)
                    decision = json.loads(result.stdout)
                    self.assertEqual(decision["decision"], "deny")
                    self.assertIn(pattern, decision["reason"])

    def test_ordinary_paths_still_allow(self):
        for relative in ALLOWED_PATHS:
            for port in ("sh", "ps1"):
                with self.subTest(path=relative, port=port):
                    result = self._result(port, relative)
                    self.assertEqual(result.returncode, 0)
                    self.assertEqual(json.loads(result.stdout)["decision"], "allow")

    def test_ports_match_the_guard_on_every_case(self):
        # The guard is the floor's other reader: the same relative path must get
        # the same allow/deny answer from the JSON guard and from each port.
        for relative in tuple(DENIED_PATHS) + ALLOWED_PATHS:
            out = io.StringIO()
            err = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = cli.main(
                    [
                        "check",
                        "--policy",
                        str(self.fixture.guard_policy),
                        "--repo",
                        str(self.fixture.repo),
                        "--tool",
                        "Read",
                        "--args-json",
                        json.dumps({"file_path": relative}),
                    ]
                )
            guard_allows = code == 0
            self.assertIn(code, (0, 10), err.getvalue())
            for port in ("sh", "ps1"):
                with self.subTest(path=relative, port=port):
                    result = self._result(port, relative)
                    self.assertEqual(result.returncode == 0, guard_allows)


class TestFloorFailClosed(unittest.TestCase):
    def _run_copied(self, port, floor_text):
        temp = tempfile.TemporaryDirectory(prefix="aegis-floor-missing-")
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        hooks = root / "hooks"
        hooks.mkdir()
        target = hooks / PORTS[port].name
        shutil.copyfile(PORTS[port], target)
        guard = root / "aegis_guard"
        guard.mkdir()
        if floor_text is not None:
            (guard / "default-denied-paths.txt").write_bytes(floor_text)
        repo = root / "repo"
        repo.mkdir()
        policy = repo / "policy.lines"
        policy.write_bytes(LINE_POLICY)
        payload = json.dumps(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Read",
                "tool_input": {"file_path": ".git-credentials"},
                "cwd": str(repo),
            }
        ).encode("utf-8")
        return subprocess.run(
            _port_argv(port, target, policy, repo),
            input=payload,
            capture_output=True,
            cwd=str(repo),
            timeout=60,
        )

    def test_missing_floor_file_blocks(self):
        for port in ("sh", "ps1"):
            with self.subTest(port=port):
                if shutil.which(INTERPRETERS[port]) is None:
                    self.skipTest(
                        f"UNRUN: the {INTERPRETERS[port]} interpreter is absent"
                    )
                result = self._run_copied(port, None)
                self.assertEqual(result.returncode, 2)
                error = json.loads(result.stderr)
                self.assertIn("protected-path floor not found", error["error"])

    def test_unsupported_floor_entry_blocks(self):
        for port in ("sh", "ps1"):
            with self.subTest(port=port):
                if shutil.which(INTERPRETERS[port]) is None:
                    self.skipTest(
                        f"UNRUN: the {INTERPRETERS[port]} interpreter is absent"
                    )
                result = self._run_copied(port, b"**/.ok\n**/a/b/c\n")
                self.assertEqual(result.returncode, 2)
                error = json.loads(result.stderr)
                self.assertIn("unsupported protected-path floor entry", error["error"])


if __name__ == "__main__":
    unittest.main()
