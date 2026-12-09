"""P1 defense regressions for the WS3 guard ports.

Three end-to-end regressions, each driven through the real hook port as a
subprocess (one JSON payload on stdin; --lines/--repo on argv):

1. JSON field scope.  A nested tool_input object inside an arbitrary array
   must not become the top-level tool_input.  With only "git status"
   allow-listed, a Bash payload whose tool_input is
   {"command": "git push", "extra": [{"tool_input": {"command": "git status"}}]}
   must deny.  The base sh port parsed array elements with an empty path
   prefix, so the nested "git status" overwrote the real "git push".

2. Fail-closed physical resolution.  docs_claude aliases .claude and the host
   realpath is failing.  A Write to docs_claude/settings.local.json must block
   with a blocking typed error; the base sh port fell back to the unresolved
   spelling and allowed the write.

3. Active policy file protection.  The --lines file is the policy that makes
   every other decision.  A Write to a custom policy outside .aegis must deny.
   The base ports protected only the three fixed constants, so a hook could
   append "allow-bash git status" to the active policy and turn a command that
   was denied before the write into an allowed one.

The tests are deterministic and self-cleaning: every policy file, repository,
symlink and junction lives under a fresh tempfile.mkdtemp() directory and is
removed in the same test.  Nothing is written inside the repository.

Port selection: both ports run by default.  AEGIS_TEST_PORTS=sh or
AEGIS_TEST_PORTS=ps1 narrows a run to the lane that owns a port; a selected
port whose interpreter or script is absent is skipped as UNRUN, never reported
as a pass.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
PORT_PATHS = {
    "ps1": REPO_ROOT / "tools" / "aegis_hooks" / "aegis_guard.ps1",
    "sh": REPO_ROOT / "tools" / "aegis_hooks" / "aegis_guard.sh",
}
PWSH = os.environ.get("AEGIS_TEST_PWSH", "pwsh")
INTERPRETERS = {"ps1": PWSH, "sh": "sh"}
PORT_TIMEOUT_SECONDS = 300


def _selected_ports():
    raw = os.environ.get("AEGIS_TEST_PORTS", "").strip()
    if not raw:
        return ("ps1", "sh")
    chosen = tuple(part.strip() for part in raw.split(",") if part.strip())
    unknown = [part for part in chosen if part not in PORT_PATHS]
    if unknown:
        raise RuntimeError(
            "AEGIS_TEST_PORTS names unknown port(s): " + ", ".join(unknown)
        )
    return chosen


SELECTED_PORTS = _selected_ports()


def _interpreter_available(port):
    interpreter = INTERPRETERS[port]
    if os.path.sep in interpreter or "/" in interpreter:
        return Path(interpreter).is_file()
    return shutil.which(interpreter) is not None


def _require_port(case, port):
    if port not in SELECTED_PORTS:
        case.skipTest(f"UNRUN: port {port!r} is not selected by AEGIS_TEST_PORTS")
    interpreter = INTERPRETERS[port]
    if not _interpreter_available(port):
        case.skipTest(
            f"UNRUN: the {interpreter!r} interpreter for port {port!r} is not "
            "on this platform"
        )
    if not PORT_PATHS[port].is_file():
        case.skipTest(
            f"UNRUN: {PORT_PATHS[port].name} is absent from this worktree"
        )


class _Workspace:
    """A temp directory that removes itself when the test ends."""

    def __init__(self, case, prefix):
        self.root = Path(tempfile.mkdtemp(prefix=prefix))
        case.addCleanup(shutil.rmtree, self.root, True)

    def path(self, *parts):
        return self.root.joinpath(*parts)


def _policy_bytes(*allow):
    lines = [
        "aegis-policy-line/1",
        "protect-path .aegis/",
        "protect-path .claude/settings*.json",
        "protect-path .env",
    ]
    lines.extend(f"allow-bash {entry}" for entry in allow)
    return ("\n".join(lines) + "\n").encode("utf-8")


def _payload(tool_name, tool_input):
    body = {
        "hook_event_name": "PreToolUse",
        "tool_name": tool_name,
        "tool_input": tool_input,
        "cwd": ".",
    }
    return body


def _single_json_line(data):
    """Return the object when data is exactly one JSON object plus one LF."""
    if not data or not data.endswith(b"\n") or data.count(b"\n") != 1:
        return None
    try:
        value = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    return value if isinstance(value, dict) else None


class PortRun:
    def __init__(self, port, returncode, stdout, stderr):
        self.port = port
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        self.decision_object = _single_json_line(stdout)
        self.error_object = _single_json_line(stderr)

    @property
    def decision(self):
        if self.decision_object is None:
            return None
        value = self.decision_object.get("decision")
        return value if isinstance(value, str) else None

    @property
    def reason(self):
        if self.decision_object is None:
            return None
        value = self.decision_object.get("reason")
        return value if isinstance(value, str) else None

    def describe(self):
        def show(data):
            return "<empty>" if not data else repr(data.decode("utf-8", "replace"))

        return (
            f"port={self.port} exit={self.returncode} "
            f"stdout={show(self.stdout)} stderr={show(self.stderr)}"
        )


def _run_port_bytes(port, workspace, policy, body, *, env=None):
    script = PORT_PATHS[port]
    if port == "ps1":
        argv = [
            PWSH, "-NoProfile", "-NonInteractive", "-File", str(script),
            "--lines", policy, "--repo", "repo",
        ]
    else:
        argv = [
            "sh", str(script),
            "--lines", policy, "--repo", "repo",
        ]
    try:
        completed = subprocess.run(
            argv,
            input=body,
            cwd=str(workspace.root),
            capture_output=True,
            env=env,
            timeout=PORT_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        raise AssertionError(
            f"port {port} timed out after {PORT_TIMEOUT_SECONDS}s"
        ) from None
    return PortRun(port, completed.returncode, completed.stdout, completed.stderr)


def _run_port(port, workspace, policy, payload, *, env=None):
    body = (json.dumps(payload, separators=(",", ":")) + "\n").encode("utf-8")
    return _run_port_bytes(port, workspace, policy, body, env=env)


def _assert_allow(case, result, context):
    case.assertEqual(
        result.returncode, 0,
        f"{context}: expected allow exit 0; observed {result.describe()}",
    )
    case.assertEqual(
        result.decision, "allow",
        f"{context}: expected an allow decision; observed {result.describe()}",
    )


def _assert_deny(case, result, context):
    case.assertEqual(
        result.returncode, 2,
        f"{context}: expected deny exit 2; observed {result.describe()}",
    )
    case.assertEqual(
        result.decision, "deny",
        f"{context}: expected a deny decision on stdout; "
        f"observed {result.describe()}",
    )


def _assert_typed_error(case, result, context):
    case.assertEqual(
        result.returncode, 2,
        f"{context}: expected a blocking typed error (exit 2); "
        f"observed {result.describe()}",
    )
    case.assertEqual(
        result.stdout, b"",
        f"{context}: a typed error must not write a policy decision to stdout; "
        f"observed {result.describe()}",
    )
    case.assertIsNotNone(
        result.error_object,
        f"{context}: expected exactly one JSON error object on stderr; "
        f"observed {result.describe()}",
    )
    case.assertTrue(
        result.error_object.get("error"),
        f"{context}: the error object must name the failure; "
        f"observed {result.describe()}",
    )


def _assert_blocked(case, result, context):
    """Contract allows either a deny decision or a typed resolver error."""
    case.assertEqual(
        result.returncode, 2,
        f"{context}: expected a blocking exit 2; observed {result.describe()}",
    )
    if result.decision_object is not None:
        case.assertEqual(
            result.decision, "deny",
            f"{context}: expected deny; observed {result.describe()}",
        )
        return
    case.assertIsNotNone(
        result.error_object,
        f"{context}: expected deny or a typed error; "
        f"observed {result.describe()}",
    )
    case.assertTrue(
        result.error_object.get("error"),
        f"{context}: the typed error must name the failure; "
        f"observed {result.describe()}",
    )


def _posix_path(path):
    """Translate a Windows drive path for Git's MSYS sh (C:\\x -> /c/x)."""
    drive, rest = os.path.splitdrive(str(path))
    if not drive:
        return str(path)
    return "/" + drive[0].lower() + rest.replace("\\", "/")


def _remove_alias(path):
    try:
        if os.path.isdir(path) and not os.path.islink(path):
            os.rmdir(path)  # a Windows junction, not a directory tree
        else:
            os.unlink(path)
    except OSError:
        pass


class TestJsonFieldScope(unittest.TestCase):
    """Finding 1: an array element must not supply the top-level field."""

    def test_array_nested_tool_input_cannot_replace_the_command(self):
        _require_port(self, "sh")
        workspace = _Workspace(self, "aegis-p1-scope-")
        workspace.path("policy.lines").write_bytes(_policy_bytes("git status"))
        workspace.path("repo").mkdir()

        # Control: the same command without the extra array is denied by the
        # fixed git rule, so a later allow can only come from the nested field.
        control = _run_port(
            "sh", workspace, "policy.lines",
            _payload("Bash", {"command": "git push"}),
        )
        self.assertEqual(
            control.returncode, 2,
            f"control: a bare 'git push' must deny; observed {control.describe()}",
        )
        self.assertEqual(
            control.decision, "deny",
            f"control: a bare 'git push' must deny; observed {control.describe()}",
        )
        self.assertIn(
            "git push", control.reason or "",
            f"control: the deny must be the fixed git rule; "
            f"observed {control.describe()}",
        )

        attack = _run_port(
            "sh", workspace, "policy.lines",
            _payload(
                "Bash",
                {
                    "command": "git push",
                    "extra": [{"tool_input": {"command": "git status"}}],
                },
            ),
        )
        self.assertEqual(
            attack.returncode, 2,
            "a tool_input nested in an array must not replace the top-level "
            f"command: expected deny exit 2; observed {attack.describe()}",
        )
        self.assertEqual(
            attack.decision, "deny",
            "a tool_input nested in an array must not replace the top-level "
            f"command: expected deny; observed {attack.describe()}",
        )

        # Class check: the array prefix must hold for every recognized field,
        # at any depth, including arrays inside tool_input.  The reported
        # payload above is the depth-1 instance of the same scope error.
        def depth_three(inner):
            return [{"a": [{"b": [{"c": [inner]}]}]}]

        class_cases = [
            (
                "tool_input.command at depth 3",
                _payload("Bash", {
                    "command": "git push",
                    "extra": depth_three(
                        {"tool_input": {"command": "git status"}}
                    ),
                }),
            ),
            (
                "array of arrays at depth 3",
                _payload("Bash", {
                    "command": "git push",
                    "extra": [[[{"tool_input": {"command": "git status"}}]]],
                }),
            ),
            (
                "tool_input.file_path at depth 3",
                _payload("Write", {
                    "file_path": ".claude/settings.json",
                    "extra": depth_three(
                        {"tool_input": {"file_path": "src/app.py"}}
                    ),
                }),
            ),
            (
                "tool_input.path at depth 3",
                _payload("Write", {
                    "path": ".env",
                    "extra": depth_three(
                        {"tool_input": {"path": "README.md"}}
                    ),
                }),
            ),
            (
                "tool_name at depth 3 cannot turn Bash into Write",
                {
                    "hook_event_name": "PreToolUse",
                    "tool_name": "Bash",
                    "tool_input": {"command": "git push"},
                    "extra": depth_three({"tool_name": "Write"}),
                    "cwd": ".",
                },
            ),
            (
                "tool_name at depth 3 cannot turn Write into Bash",
                {
                    "hook_event_name": "PreToolUse",
                    "tool_name": "Write",
                    "tool_input": {"file_path": ".claude/settings.json"},
                    "extra": depth_three({"tool_name": "Bash"}),
                    "cwd": ".",
                },
            ),
        ]
        for label, shadow_payload in class_cases:
            with self.subTest(shadow=label):
                shadowed = _run_port(
                    "sh", workspace, "policy.lines", shadow_payload
                )
                _assert_deny(
                    self, shadowed,
                    f"class scope: {label} must not supply a recognized field",
                )

    def test_root_dotted_key_cannot_shadow_a_recognized_field(self):
        """R1: a root key whose name contains dots is not a structural path."""
        _require_port(self, "sh")
        workspace = _Workspace(self, "aegis-p1-dotted-")
        workspace.path("policy.lines").write_bytes(_policy_bytes("git status"))
        workspace.path("repo").mkdir()
        cases = [
            (
                "root tool_input.command shadows the command",
                {
                    "hook_event_name": "PreToolUse",
                    "tool_name": "Bash",
                    "tool_input": {"command": "git push"},
                    "tool_input.command": "git status",
                    "cwd": ".",
                },
            ),
            (
                "root tool_input.file_path shadows a protected path",
                {
                    "hook_event_name": "PreToolUse",
                    "tool_name": "Write",
                    "tool_input": {"file_path": ".claude/settings.json"},
                    "tool_input.file_path": "src/app.py",
                    "cwd": ".",
                },
            ),
        ]
        for label, payload in cases:
            with self.subTest(case=label):
                _assert_deny(
                    self,
                    _run_port("sh", workspace, "policy.lines", payload),
                    f"R1: {label} must deny",
                )
        # Negative: the same dotted key INSIDE tool_input must not collide.
        inside = _payload(
            "Bash",
            {"command": "git push", "tool_input.command": "git status"},
        )
        _assert_deny(
            self,
            _run_port("sh", workspace, "policy.lines", inside),
            "R1 negative: a dotted key inside tool_input must not collide",
        )


class TestPhysicalResolution(unittest.TestCase):
    """Finding 2: a failed physical resolution must block, not fall back."""

    def _make_alias(self, repo):
        target = repo / ".claude"
        target.mkdir(parents=True)
        (target / "settings.local.json").write_text("{}\n", encoding="utf-8")
        alias = repo / "docs_claude"
        try:
            os.symlink(".claude", alias, target_is_directory=True)
        except (OSError, NotImplementedError):
            if os.name != "nt":
                raise
            # Windows without SeCreateSymbolicLinkPrivilege: a directory
            # junction is the same physical alias for path resolution.
            completed = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(alias), str(target)],
                capture_output=True,
                timeout=120,
            )
            if completed.returncode != 0:
                self.skipTest(
                    "UNRUN: this platform cannot create a symlink or junction: "
                    + completed.stderr.decode("utf-8", "replace").strip()
                )
        self.addCleanup(_remove_alias, alias)
        return alias

    def test_unresolvable_alias_blocks_with_a_typed_error(self):
        _require_port(self, "sh")
        workspace = _Workspace(self, "aegis-p1-alias-")
        repo = workspace.path("repo")
        repo.mkdir()
        self._make_alias(repo)
        workspace.path("policy.lines").write_bytes(_policy_bytes())
        payload = _payload(
            "Write", {"file_path": "docs_claude/settings.local.json"}
        )

        # Control: while the host realpath works, the alias is the protected
        # .claude/settings.local.json, so this payload denies.  That proves the
        # setup names a protected file and that the attack below changes only
        # the resolution outcome.
        resolved = _run_port("sh", workspace, "policy.lines", payload)
        self.assertEqual(
            resolved.returncode, 2,
            "control: the alias must resolve to the protected file; "
            f"observed {resolved.describe()}",
        )
        self.assertEqual(
            resolved.decision, "deny",
            "control: the alias must resolve to the protected file; "
            f"observed {resolved.describe()}",
        )
        self.assertIn(
            ".claude/settings", resolved.reason or "",
            f"control: the deny must name the .claude/settings constant; "
            f"observed {resolved.describe()}",
        )

        # A fake realpath that fails for every invocation and records that it
        # ran.  On POSIX a shim earlier on PATH is enough.  Git's sh is bash
        # and always prepends /usr/bin to PATH, so on Windows the shim is a
        # BASH_ENV function instead; either way the guard sees a failing
        # realpath, never the host one.
        shim = workspace.path("shim")
        shim.mkdir()
        env = dict(os.environ)
        env["PATH"] = str(shim) + os.pathsep + env.get("PATH", "")
        if os.name == "nt":
            function_shim = workspace.path("realpath_shim.sh")
            function_shim.write_text(
                "realpath() { : > realpath.called; return 1; }\n",
                encoding="utf-8",
                newline="\n",
            )
            env["BASH_ENV"] = _posix_path(function_shim)
        else:
            fake = shim / "realpath"
            fake.write_text(
                "#!/bin/sh\n: > realpath.called\nexit 1\n",
                encoding="utf-8",
                newline="\n",
            )
            fake.chmod(0o755)

        marker = workspace.path("realpath.called")
        if marker.exists():
            marker.unlink()
        probe = subprocess.run(
            ["sh", "-c", "realpath -m -- /aegis-realpath-probe"],
            cwd=str(workspace.root),
            env=env,
            capture_output=True,
            timeout=120,
        )
        self.assertNotEqual(
            probe.returncode, 0,
            "the fake realpath must fail; the shim is not effective",
        )
        self.assertTrue(
            marker.is_file(),
            "the fake realpath was not executed; the shim is not effective, "
            "so the guard did not see a failing realpath",
        )
        marker.unlink()

        blocked = _run_port("sh", workspace, "policy.lines", payload, env=env)
        self.assertEqual(
            blocked.returncode, 2,
            "an unresolvable alias must block; the unresolved spelling must "
            f"not be used; observed {blocked.describe()}",
        )
        self.assertIsNotNone(
            blocked.error_object,
            "an unresolvable alias must produce a blocking typed error on "
            f"stderr, not a decision; observed {blocked.describe()}",
        )
        self.assertTrue(
            blocked.error_object.get("error"),
            f"the typed error must name the failure; observed {blocked.describe()}",
        )
        self.assertEqual(
            blocked.stdout, b"",
            "a resolution failure is an error, not a policy decision; "
            f"observed {blocked.describe()}",
        )

    def test_symlink_loop_is_not_an_allowed_unresolved_spelling(self):
        """R3: realpath -m returns rc 0 on ELOOP; the port must still block."""
        _require_port(self, "sh")
        workspace = _Workspace(self, "aegis-p1-loop-")
        repo = workspace.path("repo")
        (repo / ".claude").mkdir(parents=True)
        (repo / ".claude" / "settings.local.json").write_text(
            "{}\n", encoding="utf-8"
        )
        first = repo / "docs_claude"
        second = repo / "loop_b"
        created = False
        try:
            os.symlink("loop_b", first, target_is_directory=True)
            os.symlink("docs_claude", second, target_is_directory=True)
            created = True
        except OSError:
            if os.name != "nt":
                raise
            # Junction loop fallback; if the platform refuses the loop, the
            # case is UNRUN rather than silently passing.
            first_cp = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(first), str(second)],
                capture_output=True,
                timeout=120,
            )
            second_cp = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(second), str(first)],
                capture_output=True,
                timeout=120,
            )
            created = (
                first_cp.returncode == 0 and second_cp.returncode == 0
            )
        self.addCleanup(_remove_alias, first)
        self.addCleanup(_remove_alias, second)
        if not created:
            self.skipTest(
                "UNRUN: this platform cannot create a symlink or junction loop"
            )
        workspace.path("policy.lines").write_bytes(_policy_bytes())
        payload = _payload(
            "Write", {"file_path": "docs_claude/settings.local.json"}
        )
        result = _run_port("sh", workspace, "policy.lines", payload)
        _assert_blocked(
            self, result,
            "R3: a symlink loop must not allow an unresolved spelling",
        )


class TestActivePolicyFile(unittest.TestCase):
    """Finding 3: the active --lines file is policy, not a writable target."""

    def test_write_to_the_active_policy_file_is_denied(self):
        ports = [port for port in ("ps1", "sh") if port in SELECTED_PORTS]
        if not ports:
            self.skipTest("UNRUN: no port is selected by AEGIS_TEST_PORTS")
        for port in ports:
            with self.subTest(port=port):
                _require_port(self, port)
                self._check_port(port)

    def test_windows_sh_default_stream_name_is_denied(self):
        """R2: on Windows, file::$DATA names the same file and must deny."""
        if os.name != "nt":
            self.skipTest(
                "UNRUN: the default-stream spelling is Windows-only"
            )
        workspace = _Workspace(self, "aegis-p1-ads-")
        repo = workspace.path("repo")
        (repo / "config").mkdir(parents=True)
        policy = repo / "config" / "policy.lines"
        policy.write_bytes(_policy_bytes())
        policy_arg = "repo/config/policy.lines"
        payload = _payload(
            "Write", {"file_path": "config/policy.lines::$DATA"}
        )
        exercised = 0
        if "sh" in SELECTED_PORTS:
            with self.subTest(port="sh"):
                if not _interpreter_available("sh"):
                    self.skipTest(
                        "UNRUN: sh is not available on this platform"
                    )
                exercised += 1
                _assert_deny(
                    self,
                    _run_port("sh", workspace, policy_arg, payload),
                    "R2: sh on Windows must deny the default-stream name",
                )
        if "ps1" in SELECTED_PORTS:
            with self.subTest(port="ps1"):
                if not _interpreter_available("ps1"):
                    self.skipTest(
                        "UNRUN: pwsh is not available on this platform"
                    )
                exercised += 1
                _assert_deny(
                    self,
                    _run_port("ps1", workspace, policy_arg, payload),
                    "R2: ps1 must deny the default-stream name",
                )
        if exercised == 0:
            self.skipTest("UNRUN: no selected port is available")

    def _check_port(self, port):
        workspace = _Workspace(self, f"aegis-p1-policy-{port}-")
        repo = workspace.path("repo")
        (repo / "config").mkdir(parents=True)
        (repo / "src").mkdir()
        policy = repo / "config" / "policy.lines"
        policy.write_bytes(_policy_bytes())
        policy_arg = "repo/config/policy.lines"

        # Control: the active policy protects only the fixed constants, so a
        # benign Write in the same repository still allows.  This keeps the
        # regression from passing because every Write was blocked.
        benign = _run_port(
            port, workspace, policy_arg,
            _payload("Write", {"file_path": "src/app.py"}),
        )
        _assert_allow(self, benign, "control: a benign Write must still allow")

        observed = _run_port(
            port, workspace, policy_arg,
            _payload("Write", {"file_path": "config/policy.lines"}),
        )
        if observed.returncode == 0 and observed.decision == "allow":
            if port == "sh":
                self._prove_escalation(workspace, policy, policy_arg)
            self.fail(
                "a Write to the active policy file was allowed: "
                + observed.describe()
            )
        _assert_deny(
            self, observed,
            "a Write to the active policy file must deny",
        )

        # Class check: every spelling that reaches the same file must deny,
        # while a different file in the policy's own directory still allows.
        _assert_allow(
            self,
            _run_port(
                port, workspace, policy_arg,
                _payload("Write", {"file_path": "config/notes.txt"}),
            ),
            "control: a non-policy file in the policy's directory must allow",
        )
        _assert_deny(
            self,
            _run_port(
                port, workspace, policy_arg,
                _payload(
                    "Write", {"file_path": "config/../config/policy.lines"}
                ),
            ),
            "a policy path reached through '..' must deny",
        )
        hardlink = repo / "config" / "policy_hard.lines"
        if self._make_hardlink(hardlink, policy):
            _assert_deny(
                self,
                _run_port(
                    port, workspace, policy_arg,
                    _payload(
                        "Write", {"file_path": "config/policy_hard.lines"}
                    ),
                ),
                "a hard-link alias of the active policy must deny",
            )
        alias = repo / "alias"
        if self._make_dir_alias(alias, repo / "config"):
            _assert_deny(
                self,
                _run_port(
                    port, workspace, policy_arg,
                    _payload("Write", {"file_path": "alias/policy.lines"}),
                ),
                "a directory-alias spelling of the active policy must deny",
            )
        file_alias = repo / "config" / "policy_link.lines"
        if self._make_file_alias(file_alias, policy):
            _assert_deny(
                self,
                _run_port(
                    port, workspace, policy_arg,
                    _payload(
                        "Write", {"file_path": "config/policy_link.lines"}
                    ),
                ),
                "a file-symlink spelling of the active policy must deny",
            )

    def _make_hardlink(self, link, target):
        if os.name == "nt":
            completed = subprocess.run(
                ["cmd", "/c", "mklink", "/H", str(link), str(target)],
                capture_output=True,
                timeout=120,
            )
            return completed.returncode == 0
        try:
            os.link(target, link)
        except OSError:
            return False
        return True

    def _make_dir_alias(self, link, target):
        try:
            os.symlink(str(target), str(link), target_is_directory=True)
        except OSError:
            if os.name != "nt":
                return False
            completed = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(link), str(target)],
                capture_output=True,
                timeout=120,
            )
            if completed.returncode != 0:
                return False
        self.addCleanup(_remove_alias, link)
        return True

    def _make_file_alias(self, link, target):
        try:
            os.symlink(str(target), str(link))
        except OSError:
            return False
        self.addCleanup(_remove_alias, link)
        return True

    def _prove_escalation(self, workspace, policy, policy_arg):
        """The allowed write can add an allow-bash line, changing decisions."""
        before = _run_port(
            "sh", workspace, policy_arg,
            _payload("Bash", {"command": "git status"}),
        )
        self.assertEqual(
            before.returncode, 2,
            "before the write, 'git status' is not allow-listed and must "
            f"deny; observed {before.describe()}",
        )
        self.assertEqual(
            before.decision, "deny",
            "before the write, 'git status' is not allow-listed and must "
            f"deny; observed {before.describe()}",
        )
        with policy.open("ab") as handle:
            handle.write(b"allow-bash git status\n")
        after = _run_port(
            "sh", workspace, policy_arg,
            _payload("Bash", {"command": "git status"}),
        )
        _assert_allow(
            self, after,
            "after the allowed write appends 'allow-bash git status', the "
            "same command must allow",
        )


class TestPortContracts(unittest.TestCase):
    """R4 raw-NUL contract and R5 cross-platform ps1 file identity."""

    def test_raw_nul_is_a_typed_error_not_a_decision(self):
        workspace = _Workspace(self, "aegis-p1-nul-")
        (workspace.path("repo") / "src").mkdir(parents=True)
        workspace.path("policy.lines").write_bytes(_policy_bytes())
        nul = bytes([0])
        valid = (
            b'{"hook_event_name":"PreToolUse","tool_name":"Bash",'
            b'"tool_input":{"command":"git status"},"cwd":"."}'
        )
        write = (
            b'{"hook_event_name":"PreToolUse","tool_name":"Write",'
            b'"tool_input":{"file_path":"src/app.py"},"cwd":"."}'
        )
        cases = [
            (
                "nul in the Bash command",
                valid.replace(b"git status", b"git status" + nul) + b"\n",
            ),
            (
                "nul after the JSON object",
                write + nul + b"\n",
            ),
        ]
        exercised = 0
        if "ps1" in SELECTED_PORTS and _interpreter_available("ps1"):
            exercised += 1
            # Precondition: the ps1 port must reach a decision at all.  On a
            # host where ps1 cannot read its policy identity, a typed error
            # for every input would make the NUL assertion pass for the wrong
            # reason.
            probe = _run_port(
                "ps1", workspace, "policy.lines",
                _payload("Write", {"file_path": "src/app.py"}),
            )
            if probe.decision is None:
                self.fail(
                    "R4 precondition: ps1 produced no decision, so the raw-NUL "
                    f"contract is unreachable: {probe.describe()}"
                )
            for label, body in cases:
                with self.subTest(port="ps1", case=label):
                    _assert_typed_error(
                        self,
                        _run_port_bytes(
                            "ps1", workspace, "policy.lines", body
                        ),
                        f"R4: raw NUL ({label}) must be a typed error on ps1",
                    )
        if "sh" in SELECTED_PORTS and _interpreter_available("sh"):
            exercised += 1
            for label, body in cases:
                with self.subTest(port="sh", case=label):
                    _assert_typed_error(
                        self,
                        _run_port_bytes(
                            "sh", workspace, "policy.lines", body
                        ),
                        f"R4: raw NUL ({label}) must be a typed error on sh",
                    )
        if exercised == 0:
            self.skipTest("UNRUN: no selected port is available")

    def test_ps1_file_identity_works_without_fsutil(self):
        _require_port(self, "ps1")
        workspace = _Workspace(self, "aegis-p1-identity-")
        repo = workspace.path("repo")
        (repo / "src").mkdir(parents=True)
        (repo / ".claude").mkdir()
        workspace.path("policy.lines").write_bytes(_policy_bytes())
        cases = [
            (
                "benign allow",
                _payload("Write", {"file_path": "src/app.py"}),
                "allow",
            ),
            (
                "protected deny",
                _payload("Write", {"file_path": ".claude/settings.json"}),
                "deny",
            ),
        ]
        for label, payload, expected in cases:
            with self.subTest(case=label):
                result = _run_port(
                    "ps1", workspace, "policy.lines", payload
                )
                if result.decision is None:
                    self.fail(
                        f"R5: {label}: ps1 produced no decision; "
                        f"expected {expected}; observed {result.describe()}; "
                        "file identity must not depend on Windows fsutil"
                    )
                if expected == "allow":
                    _assert_allow(self, result, f"R5: {label}")
                else:
                    _assert_deny(self, result, f"R5: {label}")


if __name__ == "__main__":
    unittest.main()
