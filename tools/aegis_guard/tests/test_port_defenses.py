"""P1 defense regressions for the WS3 guard ports.

Five end-to-end regressions, each driven through the real hook port as a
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

4. JSON structural last-wins.  A recognized field carrying an array used to be
   treated as absent, and a re-assigned parent key left the earlier
   descendants in place.  An array-valued file_path therefore skipped the path
   check, and a later array-valued command left an earlier allowed command in
   place.  Every recognized value must be recorded, and a duplicate key must
   replace the whole earlier value, not only its top-level entry.

5. Decoded NUL and the PowerShell floor.  A JSON U+0000 escape survives the
   raw-byte NUL check, and a tool_name such as "Bash<U+0000>" then skips every
   Bash rule.  Any NUL in a decoded key or string value must be a typed error.
   PowerShell 7.0-7.2 parse JSON object keys case-insensitively, so the ps1
   port refuses those hosts at startup with the same JSON error contract,
   before argv or stdin is read.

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
import shlex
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


def _symlink_or_skip(case, link, target, *, target_is_directory=False):
    try:
        link.symlink_to(target, target_is_directory=target_is_directory)
    except OSError as exc:
        case.skipTest(f"UNRUN: symlink creation failed for {link.name!r}: {exc}")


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


def _ps_quote(value):
    """Return *value* as a single-quoted PowerShell string literal."""
    return "'" + str(value).replace("'", "''") + "'"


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


def _fsutil_shim_env(workspace):
    """Windows-only: a failing fsutil.cmd earlier on PATH.

    The guard's ps1 identity path shells out to fsutil.  A shim that exits 1
    is the audit's identity-degradation setup; the marker proves it ran.
    """
    shim = workspace.path("fsutil-shim")
    shim.mkdir()
    (shim / "fsutil.cmd").write_bytes(
        b"@echo off\r\necho fake>>fsutil-called.txt\r\nexit /b 1\r\n"
    )
    env = dict(os.environ)
    env["PATH"] = str(shim) + os.pathsep + env.get("PATH", "")
    return env


def _selective_realpath_env(workspace):
    """Fake realpath that resolves everything except the aliased target.

    An all-failing shim lets a repo-resolution error satisfy a generic typed
    error assertion.  This one fails only for docs_claude/settings.local.json,
    so the test proves the alias path itself was unresolvable.
    """
    shim = workspace.path("realpath-shim")
    shim.mkdir()
    env = dict(os.environ)
    env["PATH"] = str(shim) + os.pathsep + env.get("PATH", "")
    script = (
        "#!/bin/sh\n"
        "for a in \"$@\"; do last=$a; done\n"
        "case \"$last\" in\n"
        "  docs_claude/settings.local.json|*/docs_claude/settings.local.json)\n"
        "    : > realpath.called; exit 1 ;;\n"
        "  *)\n"
        "    case \"$last\" in\n"
        "      /*) echo \"$last\" ;;\n"
        "      *) echo \"$PWD/$last\" ;;\n"
        "    esac\n"
        "    exit 0 ;;\n"
        "esac\n"
    )
    function = (
        "realpath() {\n"
        "  for a in \"$@\"; do last=$a; done\n"
        "  case \"$last\" in\n"
        "    docs_claude/settings.local.json|*/docs_claude/settings.local.json)\n"
        "      : > realpath.called; return 1 ;;\n"
        "    *)\n"
        "      case \"$last\" in\n"
        "        /*) echo \"$last\" ;;\n"
        "        *) echo \"$PWD/$last\" ;;\n"
        "      esac\n"
        "      return 0 ;;\n"
        "  esac\n"
        "}\n"
    )
    if os.name == "nt":
        function_shim = workspace.path("realpath_shim.sh")
        function_shim.write_text(function, encoding="utf-8", newline="\n")
        env["BASH_ENV"] = _posix_path(function_shim)
    else:
        fake = shim / "realpath"
        fake.write_text(script, encoding="utf-8", newline="\n")
        fake.chmod(0o755)
    return env


def _hardlink_or_skip(case, link, target):
    if os.name == "nt":
        completed = subprocess.run(
            ["cmd", "/c", "mklink", "/H", str(link), str(target)],
            capture_output=True,
            timeout=120,
        )
        if completed.returncode != 0:
            case.skipTest(
                "UNRUN: could not create a hard link: "
                + completed.stderr.decode("utf-8", "replace").strip()
            )
        return
    try:
        os.link(target, link)
    except OSError as exc:
        case.skipTest(f"UNRUN: could not create a hard link: {exc}")


def _literal_realpath_env(workspace):
    """A realpath that preserves backslashes, like POSIX coreutils.

    The sh port must normalize Windows separators itself; the finding repro
    used GNU realpath, which keeps a backslash as an ordinary character.  On
    Windows/MSYS the host realpath already folds backslashes, which would mask
    the defect and make the path-spelling tests pass before the fix.  This
    shim resolves lexically and leaves the spelling alone, so the same tests
    discriminate on both hosts.
    """

    home = workspace.path("realpath-shim")
    home.mkdir()
    body = (
        "for a in \"$@\"; do last=$a; done\n"
        "case \"$last\" in\n"
        "  /*) printf '%s\\n' \"$last\" ;;\n"
        "  *) printf '%s/%s\\n' \"$PWD\" \"$last\" ;;\n"
        "esac\n"
    )
    env = dict(os.environ)
    if os.name == "nt":
        shim = workspace.path("realpath_shim.sh")
        shim.write_text(
            "realpath() {\n" + body + "  return 0\n}\n",
            encoding="utf-8",
            newline="\n",
        )
        env["BASH_ENV"] = _posix_path(shim)
        return env
    fake = home / "realpath"
    fake.write_text(
        "#!/bin/sh\n" + body + "exit 0\n",
        encoding="utf-8",
        newline="\n",
    )
    fake.chmod(0o755)
    env["PATH"] = str(home) + os.pathsep + env.get("PATH", "")
    return env


def _iconv_shim_env(workspace, *, accept):
    """Install an iconv that accepts anything or fails every conversion.

    'accept' models a lax conversion (glibc iconv accepts obsolete five-byte
    and overlong forms); a failing iconv models a host where the tool is
    absent or broken.  The strict UTF-8 validator must not depend on iconv,
    so both shims must leave the port's answer unchanged.
    """

    home = workspace.path("iconv-shim")
    home.mkdir()
    env = dict(os.environ)
    if accept:
        script_body = "cat\n"
        function_body = "cat\n"
    else:
        script_body = "exit 1\n"
        function_body = "return 1\n"
    if os.name == "nt":
        shim = workspace.path("iconv_shim.sh")
        shim.write_text(
            "iconv() {\n" + function_body + "}\n",
            encoding="utf-8",
            newline="\n",
        )
        env["BASH_ENV"] = _posix_path(shim)
        return env
    fake = home / "iconv"
    fake.write_text(
        "#!/bin/sh\n" + script_body, encoding="utf-8", newline="\n"
    )
    fake.chmod(0o755)
    env["PATH"] = str(home) + os.pathsep + env.get("PATH", "")
    return env


def _partial_stat_shim_env(case, workspace):
    """Fail stat only for the policy hard-link alias; policy stays statable."""
    shim = workspace.path("stat-shim")
    shim.mkdir()
    env = dict(os.environ)
    env["PATH"] = str(shim) + os.pathsep + env.get("PATH", "")
    if os.name == "nt":
        function_shim = workspace.path("stat_shim.sh")
        function_shim.write_text(
            "stat() {\n"
            "  for a in \"$@\"; do last=$a; done\n"
            "  case \"$last\" in\n"
            "    *policy_hard.lines) : > stat.called; return 1 ;;\n"
            "  esac\n"
            "  command stat \"$@\"\n"
            "}\n",
            encoding="utf-8",
            newline="\n",
        )
        env["BASH_ENV"] = _posix_path(function_shim)
        return env
    real = shutil.which("stat")
    if real is None:
        case.skipTest("UNRUN: stat(1) is not available for the partial shim")
    fake = shim / "stat"
    fake.write_text(
        "#!/bin/sh\n"
        "for a in \"$@\"; do last=$a; done\n"
        "case \"$last\" in\n"
        "  *policy_hard.lines) : > stat.called; exit 1 ;;\n"
        "esac\n"
        f"exec {shlex.quote(real)} \"$@\"\n",
        encoding="utf-8",
        newline="\n",
    )
    fake.chmod(0o755)
    return env


def _identity_unavailable_env(case, workspace):
    """Make the ps1 identity source unavailable (fsutil on Windows, stat on POSIX)."""
    if os.name == "nt":
        return _fsutil_shim_env(workspace)
    shim = workspace.path("stat-shim")
    shim.mkdir()
    fake = shim / "stat"
    fake.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8", newline="\n")
    fake.chmod(0o755)
    env = dict(os.environ)
    env["PATH"] = str(shim) + os.pathsep + env.get("PATH", "")
    return env


def _sh_identity_unavailable_env(case, workspace):
    """Make stat(1) unavailable to the sh port on either test lane."""
    env = dict(os.environ)
    shim = workspace.path("stat-shim")
    shim.mkdir()
    if os.name == "nt":
        # Git for Windows sh is bash in POSIX mode, which does not read
        # BASH_ENV, and os.chmod cannot set the MSYS execute bit on a script.
        # A copy of false.exe named stat.exe is a real executable that sh
        # resolves from PATH, so it shadows stat without that dependency.
        false_exe = shutil.which("false")
        if false_exe is None:
            case.skipTest(
                "UNRUN: false.exe is unavailable to shadow stat on Git sh"
            )
        shutil.copyfile(false_exe, shim / "stat.exe")
        env["PATH"] = str(shim) + os.pathsep + env.get("PATH", "")
        return env
    fake = shim / "stat"
    fake.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8", newline="\n")
    fake.chmod(0o755)
    env["PATH"] = str(shim) + os.pathsep + env.get("PATH", "")
    return env


def _sh_stat(env, workspace, path):
    return subprocess.run(
        ["sh", "-c", "stat -c '%d:%i' \"$1\"", "sh", path],
        cwd=str(workspace.root),
        env=env,
        capture_output=True,
        timeout=120,
    )


def _windows_mount_stat_env(case, workspace):
    """Make the sh port see the workspace on a Windows-backed 9p mount.

    WSL exposes an NTFS drive at a POSIX mount such as /mnt/c with no
    cygpath.  A host test that cannot use WSL can still exercise that branch:
    this shim reports the DrvFs filesystem type for the mount probe while
    delegating every real stat call (notably the policy file identity) to the
    host stat.  It is only usable where the sh port would be classified as a
    non-Windows host and there is no cygpath to take the host-long-name path.
    """
    if os.name == "nt":
        case.skipTest(
            "UNRUN: Windows hosts classify as Windows and take the cygpath path"
        )
    if shutil.which("cygpath") is not None:
        case.skipTest(
            "UNRUN: cygpath is present, so the host long-name path is in use"
        )
    real_stat = shutil.which("stat")
    if real_stat is None:
        case.skipTest("UNRUN: stat(1) is not available for the mount shim")
    shim = workspace.path("stat-shim")
    shim.mkdir()
    fake = shim / "stat"
    fake.write_text(
        "#!/bin/sh\n"
        "is_f=0; is_type=0\n"
        'for a in "$@"; do\n'
        '  [ "$a" = "-f" ] && is_f=1\n'
        '  [ "$a" = "%T" ] && is_type=1\n'
        "done\n"
        "if [ \"$is_f\" -eq 1 ] && [ \"$is_type\" -eq 1 ]; then\n"
        "  printf 'v9fs\\n'\n"
        "  exit 0\n"
        "fi\n"
        f"exec {shlex.quote(real_stat)} \"$@\"\n",
        encoding="utf-8",
        newline="\n",
    )
    fake.chmod(0o755)
    env = dict(os.environ)
    env["PATH"] = str(shim) + os.pathsep + env.get("PATH", "")
    probe = subprocess.run(
        ["sh", "-c", "stat -f -c '%T' -- \"$1\"", "sh", str(workspace.root)],
        cwd=str(workspace.root),
        env=env,
        capture_output=True,
        timeout=120,
    )
    if probe.returncode != 0 or probe.stdout.strip() != b"v9fs":
        case.skipTest(
            "UNRUN: the mount-type shim did not report v9fs; observed "
            f"rc={probe.returncode} out={probe.stdout!r} err={probe.stderr!r}"
        )
    return env


def _selective_mount_stat_env(case, workspace, mount_root, *, follow_symlinks=False):
    """Report a v9fs mount type for *mount_root* only.

    Models a repository on a non-Windows filesystem whose path resolves
    through a symlink onto a Windows-backed mount such as /mnt/c.  Every stat
    call outside *mount_root* delegates to the host stat.  The workspace itself
    must not be Windows-backed, or the original classification would already
    be v9fs and the case would not exercise the cross-mount path.

    By default the shim matches the literal path, so a symlink to the mount is
    reported as the source filesystem.  That simulates a pre-resolution probe
    disagreeing with the resolved mount; it is not GNU statfs, which follows
    the symlink.  With *follow_symlinks* the shim resolves an existing last
    argument with realpath -e first, modelling GNU stat -f for existing paths.
    It does not model GNU stat -f's walk-up to the deepest existing ancestor
    for a nonexistent target; the current new tests use existing targets.
    """
    if os.name == "nt":
        case.skipTest(
            "UNRUN: Windows hosts classify as Windows and take the cygpath path"
        )
    if shutil.which("cygpath") is not None:
        case.skipTest(
            "UNRUN: cygpath is present, so the host long-name path is in use"
        )
    real_stat = shutil.which("stat")
    if real_stat is None:
        case.skipTest("UNRUN: stat(1) is not available for the mount shim")
    resolve_lines = ""
    if follow_symlinks:
        real_realpath = shutil.which("realpath")
        if real_realpath is None:
            case.skipTest(
                "UNRUN: realpath(1) is required for the target-following shim"
            )
        supported = subprocess.run(
            [real_realpath, "-e", "--", "/"],
            capture_output=True,
            timeout=120,
        )
        if supported.returncode != 0:
            case.skipTest(
                "UNRUN: realpath -e is not supported for the target-following shim"
            )
        resolve_lines = (
            f"  resolved=$({shlex.quote(real_realpath)} -e -- \"$last\" "
            "2>/dev/null) || resolved=$last\n"
            "  last=$resolved\n"
        )
    host_type = subprocess.run(
        [real_stat, "-f", "-c", "%T", "--", str(workspace.root)],
        capture_output=True,
        timeout=120,
    )
    if host_type.returncode != 0 or host_type.stdout.strip() in (
        b"v9fs",
        b"9p",
        b"drvfs",
    ):
        case.skipTest(
            "UNRUN: the workspace filesystem is already Windows-backed; the "
            "cross-mount case requires a non-Windows source mount"
        )
    shim = workspace.path("stat-shim")
    shim.mkdir()
    fake = shim / "stat"
    mount = shlex.quote(str(mount_root))
    fake.write_text(
        "#!/bin/sh\n"
        "is_f=0; is_type=0; last=''\n"
        'for a in "$@"; do\n'
        '  [ "$a" = "-f" ] && is_f=1\n'
        '  [ "$a" = "%T" ] && is_type=1\n'
        "  last=$a\n"
        "done\n"
        'if [ "$is_f" -eq 1 ] && [ "$is_type" -eq 1 ]; then\n'
        + resolve_lines
        + '  case "$last" in\n'
        + f"    {mount}|{mount}/*) printf 'v9fs\\n'; exit 0 ;;\n"
        + "  esac\n"
        + "fi\n"
        + f"exec {shlex.quote(real_stat)} \"$@\"\n",
        encoding="utf-8",
        newline="\n",
    )
    fake.chmod(0o755)
    env = dict(os.environ)
    env["PATH"] = str(shim) + os.pathsep + env.get("PATH", "")
    probe = subprocess.run(
        ["sh", "-c", "stat -f -c '%T' -- \"$1\"", "sh", str(mount_root)],
        cwd=str(workspace.root),
        env=env,
        capture_output=True,
        timeout=120,
    )
    if probe.returncode != 0 or probe.stdout.strip() != b"v9fs":
        case.skipTest(
            "UNRUN: the mount-type shim did not report v9fs for the "
            f"cross-mount root; observed rc={probe.returncode} "
            f"out={probe.stdout!r} err={probe.stderr!r}"
        )
    if follow_symlinks:
        follow_link = workspace.path("mount-follow-link")
        _symlink_or_skip(case, follow_link, mount_root, target_is_directory=True)
        follow_probe = subprocess.run(
            ["sh", "-c", "stat -f -c '%T' -- \"$1\"", "sh", str(follow_link)],
            cwd=str(workspace.root),
            env=env,
            capture_output=True,
            timeout=120,
        )
        if follow_probe.returncode != 0 or follow_probe.stdout.strip() != b"v9fs":
            case.skipTest(
                "UNRUN: the target-following mount shim did not resolve a "
                f"symlink to v9fs; observed rc={follow_probe.returncode} "
                f"out={follow_probe.stdout!r} err={follow_probe.stderr!r}"
            )
    return env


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


class TestJsonStructuralLastWins(unittest.TestCase):
    """Review 6261164825: a recognized value is recorded, and last key wins.

    The shell port suppressed every store while parsing array elements and
    never recorded the array itself.  An array-valued file_path therefore left
    the field missing (the path check was skipped), and a later array left an
    earlier string in place (the stale value was checked).  Re-assigning a
    parent object likewise kept its earlier descendants, so a stale command
    survived an empty or unrelated replacement object.

    Each case is discriminating: the pre-fix port allows, or reports the
    missing-field message where the fixed port reports the value type.
    """

    def setUp(self):  # noqa: N802
        _require_port(self, "sh")
        self.workspace = _Workspace(self, "aegis-json-last-wins-")
        self.workspace.path("policy.lines").write_bytes(
            _policy_bytes("git status")
        )
        self.workspace.path("repo").mkdir()

    def _run(self, tool_name, tool_input):
        return _run_port(
            "sh",
            self.workspace,
            "policy.lines",
            _payload(tool_name, tool_input),
        )

    def _run_raw(self, body):
        return _run_port_bytes(
            "sh", self.workspace, "policy.lines", body
        )

    def _assert_typed_deny(self, result, field, context):
        _assert_deny(self, result, context)
        reason = result.reason or ""
        self.assertIn(
            field, reason,
            f"{context}: the deny must name {field!r}; "
            f"observed {result.describe()}",
        )

    def test_array_valued_file_path_is_checked_not_missing(self):
        result = self._run("Write", {"file_path": [".claude/settings.json"]})
        context = (
            "array-valued file_path: the recognized field must be recorded "
            "as an array and deny, not look missing"
        )
        self._assert_typed_deny(result, "file_path", context)
        self.assertIn(
            "must be a non-empty string", result.reason or "",
            f"{context}: the deny must be the type check; "
            f"observed {result.describe()}",
        )

    def test_array_valued_path_is_checked_not_missing(self):
        result = self._run("Write", {"path": [".env"]})
        context = (
            "array-valued path: the recognized field must be recorded as an "
            "array and deny, not look missing"
        )
        self._assert_typed_deny(result, "'path'", context)
        self.assertIn(
            "must be a non-empty string", result.reason or "",
            f"{context}: the deny must be the type check; "
            f"observed {result.describe()}",
        )

    def test_later_array_replaces_earlier_file_path_string(self):
        result = self._run_raw(
            b'{"hook_event_name":"PreToolUse","tool_name":"Write",'
            b'"tool_input":{"file_path":"src/app.py",'
            b'"file_path":[".claude/settings.json"]},"cwd":"."}\n'
        )
        context = (
            "duplicate file_path: the later array replaces the earlier safe "
            "string, so the array type must deny"
        )
        self._assert_typed_deny(result, "file_path", context)
        self.assertIn(
            "must be a non-empty string", result.reason or "",
            f"{context}: the deny must be the type check; "
            f"observed {result.describe()}",
        )

    def test_array_valued_command_is_a_type_error(self):
        result = self._run("Bash", {"command": ["git push"]})
        context = (
            "array-valued command: the recognized field must be recorded as "
            "an array, not look missing"
        )
        self._assert_typed_deny(result, "Bash command", context)
        self.assertIn(
            "must be a string", result.reason or "",
            f"{context}: the deny must be the command type check; "
            f"observed {result.describe()}",
        )

    def test_one_element_array_command_is_a_type_error(self):
        result = self._run("Bash", {"command": ["git status"]})
        context = (
            "one-element array command: the array must not be unwrapped to "
            "the string 'git status' and allowed"
        )
        self._assert_typed_deny(result, "Bash command", context)
        self.assertIn(
            "must be a string", result.reason or "",
            f"{context}: the deny must be the command type check; "
            f"observed {result.describe()}",
        )

    def test_later_array_replaces_earlier_command_string(self):
        result = self._run_raw(
            b'{"hook_event_name":"PreToolUse","tool_name":"Bash",'
            b'"tool_input":{"command":"git status",'
            b'"command":["git push"]},"cwd":"."}\n'
        )
        context = (
            "duplicate command: the later array replaces the earlier allowed "
            "string and must deny, never run the stale command"
        )
        self._assert_typed_deny(result, "Bash command", context)
        self.assertIn(
            "must be a string", result.reason or "",
            f"{context}: the deny must be the command type check; "
            f"observed {result.describe()}",
        )

    def test_later_empty_parent_object_clears_earlier_command(self):
        result = self._run_raw(
            b'{"hook_event_name":"PreToolUse","tool_name":"Bash",'
            b'"tool_input":{"command":"git status"},"tool_input":{},'
            b'"cwd":"."}\n'
        )
        context = (
            "duplicate tool_input: the later empty object replaces the earlier "
            "one, so its command must not survive"
        )
        _assert_deny(self, result, context)
        self.assertIn(
            "Bash requires a command", result.reason or "",
            f"{context}: observed {result.describe()}",
        )

    def test_later_parent_object_with_other_key_clears_earlier_command(self):
        result = self._run_raw(
            b'{"hook_event_name":"PreToolUse","tool_name":"Bash",'
            b'"tool_input":{"command":"git status"},'
            b'"tool_input":{"file_path":"src/app.py"},"cwd":"."}\n'
        )
        context = (
            "duplicate tool_input: a later object with a different key still "
            "replaces the earlier command"
        )
        _assert_deny(self, result, context)
        self.assertIn(
            "Bash requires a command", result.reason or "",
            f"{context}: observed {result.describe()}",
        )

    def test_later_array_parent_clears_earlier_command_and_is_typed(self):
        result = self._run_raw(
            b'{"hook_event_name":"PreToolUse","tool_name":"Bash",'
            b'"tool_input":{"command":"git status"},"tool_input":[],'
            b'"cwd":"."}\n'
        )
        context = (
            "duplicate tool_input: the later array replaces the earlier "
            "object and must be a typed blocking error"
        )
        _assert_typed_error(self, result, context)
        self.assertIn(
            "tool_input", result.error_object.get("error", ""),
            f"{context}: the error must name tool_input; "
            f"observed {result.describe()}",
        )


class TestWindowsPathSpelling(unittest.TestCase):
    """P2: Windows separators are path separators before protected matching.

    The oracle folds "\\" to "/" before it matches components, so
    ".claude\\settings.local.json" is the protected target
    ".claude/settings.local.json".  The sh port passed the backslash spelling
    to the host resolver as one literal component and allowed it.  Drive and
    UNC spellings are normalized the same way.
    """

    def setUp(self):  # noqa: N802
        _require_port(self, "sh")
        self.workspace = _Workspace(self, "aegis-win-path-")
        self.workspace.path("policy.lines").write_bytes(_policy_bytes())
        self.workspace.path("repo").mkdir()
        self.env = _literal_realpath_env(self.workspace)

    def _run(self, payload):
        return _run_port(
            "sh", self.workspace, "policy.lines", payload, env=self.env
        )

    def _assert_protected_deny(self, result, pattern, context):
        _assert_deny(self, result, context)
        self.assertIn(
            f"protected path '{pattern}'", result.reason or "",
            f"{context}: the deny must name {pattern!r}; "
            f"observed {result.describe()}",
        )

    def test_backslash_file_path_settings(self):
        result = self._run(
            _payload("Write", {"file_path": ".claude\\settings.local.json"})
        )
        self._assert_protected_deny(
            result, ".claude/settings*.json",
            "backslash file_path: .claude\\settings.local.json is the "
            "protected .claude/settings.local.json",
        )

    def test_backslash_file_path_aegis(self):
        result = self._run(
            _payload("Write", {"file_path": ".aegis\\policy.json"})
        )
        self._assert_protected_deny(
            result, ".aegis/",
            "backslash file_path: .aegis\\policy.json is under .aegis/",
        )

    def test_backslash_file_path_env(self):
        result = self._run(
            _payload("Write", {"file_path": "config\\.env"})
        )
        self._assert_protected_deny(
            result, ".env",
            "backslash file_path: config\\.env has the protected .env leaf",
        )

    def test_backslash_cwd_components_are_normalized(self):
        payload = {
            "hook_event_name": "PreToolUse",
            "tool_name": "Write",
            "tool_input": {"file_path": "settings.json"},
            "cwd": "sub\\.claude",
        }
        result = self._run(payload)
        self._assert_protected_deny(
            result, ".claude/settings*.json",
            "backslash cwd: sub\\.claude must resolve to sub/.claude, "
            "so settings.json is the protected .claude/settings.json",
        )

    def test_unc_path_is_normalized(self):
        result = self._run(
            _payload("Write", {"file_path": "\\\\server\\share\\.env"})
        )
        self._assert_protected_deny(
            result, ".env",
            "UNC file_path: \\\\server\\share\\.env has the protected "
            ".env leaf",
        )

    def test_drive_absolute_path_is_normalized(self):
        result = self._run(
            _payload("Write", {"file_path": "C:\\repo\\.env"})
        )
        self._assert_protected_deny(
            result, ".env",
            "drive-absolute file_path: C:\\repo\\.env has the protected "
            ".env leaf",
        )


class TestUtf8Validation(unittest.TestCase):
    """F8: strict UTF-8 validation is unconditional and self-contained.

    The port must not gate validation on iconv (which may be absent) and it
    must not trust a lax conversion (glibc iconv accepts obsolete five-byte,
    overlong and surrogate forms).  The validator is a byte state machine over
    od, so a failing or accepting iconv must make no difference.
    """

    def setUp(self):  # noqa: N802
        _require_port(self, "sh")
        self.workspace = _Workspace(self, "aegis-utf8-")
        self.workspace.path("policy.lines").write_bytes(_policy_bytes())
        self.workspace.path("repo").mkdir()

    def _run(self, body, env):
        return _run_port_bytes(
            "sh", self.workspace, "policy.lines", body, env=env
        )

    def test_sh_utf8_validation_does_not_require_iconv(self):
        env = _iconv_shim_env(self.workspace, accept=False)
        body = (
            json.dumps(
                _payload("Write", {"file_path": "src/app.py"}),
                separators=(",", ":"),
            )
            + "\n"
        ).encode("utf-8")
        _assert_allow(
            self, self._run(body, env),
            "a failing iconv must not turn a valid payload into a UTF-8 error",
        )

    def test_h18_invalid_utf8_file_path_is_a_typed_error(self):
        env = _iconv_shim_env(self.workspace, accept=True)
        body = (
            b'{"hook_event_name":"PreToolUse","tool_name":"Write",'
            b'"tool_input":{"file_path":"src/\xf8\x88\x80\x80\x80.py"},'
            b'"cwd":"."}\n'
        )
        result = self._run(body, env)
        context = (
            "h18: an obsolete five-byte sequence in file_path must be a typed "
            "UTF-8 error even when iconv accepts it"
        )
        _assert_typed_error(self, result, context)
        self.assertIn(
            "not valid UTF-8", result.error_object.get("error", ""),
            f"{context}: observed {result.describe()}",
        )

    def test_lax_iconv_cannot_hide_invalid_line_file(self):
        env = _iconv_shim_env(self.workspace, accept=True)
        payload = (
            json.dumps(
                _payload("Write", {"file_path": "src/app.py"}),
                separators=(",", ":"),
            )
            + "\n"
        ).encode("utf-8")
        cases = [
            ("d23-invalid-utf8-obsolete", b"\xf8\x88\x80\x80\x80\n"),
            ("d24-overlong", b"\xe0\x80\x80\n"),
            ("d25-surrogate", b"\xed\xa0\x80\n"),
        ]
        for label, suffix in cases:
            with self.subTest(case=label):
                self.workspace.path("policy.lines").write_bytes(
                    _policy_bytes() + suffix
                )
                result = self._run(payload, env)
                context = (
                    f"{label}: the line file is not valid UTF-8 even though "
                    "iconv accepts it"
                )
                _assert_typed_error(self, result, context)
                self.assertIn(
                    "not valid UTF-8", result.error_object.get("error", ""),
                    f"{context}: observed {result.describe()}",
                )

    def test_valid_4_byte_utf8_is_allowed(self):
        env = dict(os.environ)
        body = (
            json.dumps(
                _payload("Write", {"file_path": "src/\U0001F600.py"}),
                separators=(",", ":"),
            )
            + "\n"
        ).encode("utf-8")
        _assert_allow(
            self, self._run(body, env),
            "a valid four-byte UTF-8 file_path must be accepted",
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

        # Selective shim: resolve the repository and policy normally, fail
        # only for the aliased target.  An all-failing shim would let an
        # unrelated repo-resolution error satisfy a generic typed-error
        # assertion, which is precisely the weak form this replaces.
        env = _selective_realpath_env(workspace)
        marker = workspace.path("realpath.called")
        if marker.exists():
            marker.unlink()
        probe = subprocess.run(
            ["sh", "-c",
             "realpath -m -- docs_claude/settings.local.json"],
            cwd=str(workspace.root),
            env=env,
            capture_output=True,
            timeout=120,
        )
        if os.name == "nt" and probe.returncode == 0 and not marker.is_file():
            # Git's sh/dash does not load the BASH_ENV function shim, so the
            # selective failure cannot be injected on this host.  The control
            # above already proved the alias denies; this test's failure
            # injection is host-conditional and is recorded as UNRUN, not pass.
            self.skipTest(
                "UNRUN: this Windows host's sh does not load the BASH_ENV "
                "realpath function shim (probe returned 0 without a marker); "
                "the selective realpath failure cannot be injected here"
            )
        self.assertNotEqual(
            probe.returncode, 0,
            "the selective realpath shim must fail for the alias; "
            "the shim is not effective",
        )
        self.assertTrue(
            marker.is_file(),
            "the selective realpath shim did not run for the alias target",
        )
        marker.unlink()

        blocked = _run_port("sh", workspace, "policy.lines", payload, env=env)
        self.assertEqual(
            blocked.returncode, 2,
            "an unresolvable alias must block; the unresolved spelling must "
            f"not be used; observed {blocked.describe()}",
        )
        self.assertEqual(
            blocked.stdout, b"",
            "a resolution failure is an error, not a policy decision; "
            f"observed {blocked.describe()}",
        )
        self.assertIsNotNone(
            blocked.error_object,
            "an unresolvable alias must produce a blocking typed error on "
            f"stderr, not a decision; observed {blocked.describe()}",
        )
        error_text = str(blocked.error_object.get("error", ""))
        self.assertIn(
            "file_path", error_text,
            "the error must name the file_path whose resolution failed; "
            f"observed {blocked.describe()}",
        )
        self.assertIn(
            "docs_claude", error_text,
            "the error must name the unresolved alias, proving the repo "
            f"resolved first; observed {blocked.describe()}",
        )
        self.assertNotIn(
            "cannot resolve path: repo", error_text,
            "the repo must resolve; an all-failing shim is not this test; "
            f"observed {blocked.describe()}",
        )
        self.assertTrue(
            marker.is_file(),
            "the guard did not invoke the selective shim for the alias target",
        )

    def test_symlink_or_junction_loop_is_not_an_allowed_unresolved_spelling(
        self,
    ):
        """R3/R7: a loop must block in sh AND ps1."""
        workspace = _Workspace(self, "aegis-p1-loop-")
        repo = workspace.path("repo")
        (repo / ".claude").mkdir(parents=True)
        (repo / ".claude" / "settings.local.json").write_text(
            "{}\n", encoding="utf-8"
        )
        first = repo / "loop_a"
        second = repo / "loop_b"
        created = False
        if os.name == "nt":
            # Junction loop: a -> b, remove the real b, then b -> a.
            second.mkdir()
            first_cp = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(first), str(second)],
                capture_output=True,
                timeout=120,
            )
            if first_cp.returncode == 0:
                subprocess.run(
                    ["cmd", "/c", "rmdir", str(second)],
                    capture_output=True,
                    timeout=120,
                )
                second_cp = subprocess.run(
                    ["cmd", "/c", "mklink", "/J", str(second), str(first)],
                    capture_output=True,
                    timeout=120,
                )
                created = second_cp.returncode == 0
        else:
            try:
                os.symlink("loop_b", first, target_is_directory=True)
                os.symlink("loop_a", second, target_is_directory=True)
                created = True
            except OSError:
                created = False
        self.addCleanup(_remove_alias, first)
        self.addCleanup(_remove_alias, second)
        if not created:
            self.skipTest(
                "UNRUN: this platform could not create a symlink/junction loop"
            )
        workspace.path("policy.lines").write_bytes(_policy_bytes())
        payload = _payload(
            "Write", {"file_path": "loop_a/settings.local.json"}
        )
        ran = 0
        if "sh" in SELECTED_PORTS and _interpreter_available("sh"):
            ran += 1
            with self.subTest(port="sh"):
                _assert_blocked(
                    self,
                    _run_port("sh", workspace, "policy.lines", payload),
                    "R7: sh must block a symlink loop",
                )
        if "ps1" in SELECTED_PORTS and _interpreter_available("ps1"):
            ran += 1
            with self.subTest(port="ps1"):
                _assert_blocked(
                    self,
                    _run_port("ps1", workspace, "policy.lines", payload),
                    "R7: ps1 must block a junction loop",
                )
        if ran == 0:
            self.skipTest("UNRUN: no selected port is available")


class TestWindowsBackedMountWithoutLongNameResolver(unittest.TestCase):
    """WSL/DrvFs: no cygpath must not mean no 8.3 alias protection.

    On WSL the repository can live on /mnt/c, a 9p DrvFs mount.  uname is
    Linux, OS is unset and cygpath is missing, so the sh port classified the
    host as pure POSIX and compared alias spellings literally: ENV~1, ENV~1.LOC
    and the other 8.3 names of protected files were allowed even though the
    mount resolved them to those files.  The port must classify the mount,
    normalize the Windows spelling, and fail closed on any component whose
    long-name status it cannot prove.  A genuine long name that contains a
    tilde is a real directory entry and stays allowed; an alias spelling is
    not in readdir and must be refused with the typed resolve error.
    """

    def test_mount_without_cygpath_fails_closed_on_alias_spellings(self):
        _require_port(self, "sh")
        workspace = _Workspace(self, "aegis-drvfs-")
        repo = workspace.path("repo")
        (repo / ".claude").mkdir(parents=True)
        (repo / "src").mkdir()
        (repo / ".env").write_text("DOTENV\n", encoding="utf-8")
        (repo / ".env.local").write_text("DOTENV_LOCAL\n", encoding="utf-8")
        (repo / ".claude" / "settings.local.json").write_text(
            "{}\n", encoding="utf-8"
        )
        (repo / "README.md").write_text("readme\n", encoding="utf-8")
        (repo / "src" / "app.py").write_text("app\n", encoding="utf-8")
        (repo / "archive~2024.txt").write_text("archive\n", encoding="utf-8")
        workspace.path("policy.lines").write_bytes(_policy_bytes())
        env = _windows_mount_stat_env(self, workspace)

        with self.subTest(case="ordinary path"):
            _assert_allow(
                self,
                _run_port(
                    "sh", workspace, "policy.lines",
                    _payload("Read", {"file_path": "README.md"}), env=env,
                ),
                "ordinary source path must still allow on a Windows-backed mount",
            )
        with self.subTest(case="ordinary long name containing a tilde"):
            _assert_allow(
                self,
                _run_port(
                    "sh", workspace, "policy.lines",
                    _payload("Read", {"file_path": "archive~2024.txt"}),
                    env=env,
                ),
                "a genuine directory entry with '~' is a proven long name",
            )
        with self.subTest(case="protected long spelling"):
            result = _run_port(
                "sh", workspace, "policy.lines",
                _payload("Read", {"file_path": ".env"}), env=env,
            )
            _assert_deny(
                self, result,
                "the protected long spelling must still deny on the mount",
            )
        for alias in ("ENV~1", "ENV~1.LOC", "CLAUDE~1/SETTIN~1.JSO"):
            with self.subTest(case="unproven alias " + alias):
                result = _run_port(
                    "sh", workspace, "policy.lines",
                    _payload("Read", {"file_path": alias}), env=env,
                )
                _assert_typed_error(
                    self, result,
                    f"{alias}: a Windows-backed mount without a long-name "
                    "resolver must refuse the spelling, not compare it",
                )
                error = str(result.error_object.get("error", ""))
                self.assertIn("cannot resolve path", error)
                self.assertIn(alias, error)
        with self.subTest(case="benign alias is also unproven"):
            result = _run_port(
                "sh", workspace, "policy.lines",
                _payload("Read", {"file_path": "ARCHIV~1.TXT"}), env=env,
            )
            _assert_typed_error(
                self, result,
                "an alias spelling cannot be proven benign without expanding "
                "it, so it must fail closed too",
            )


class TestCrossMountSymlinkLongNameProof(unittest.TestCase):
    """A resolved Windows-backed mount must still prove the long spelling.

    Review 6466597302 item 1: resolve_path classified the mount from the
    pre-resolution spelling only.  The default literal-path stat shim reports
    the source mount for a symlink, so it models a pre-resolution probe that
    disagrees with the resolved mount; that condition did not reproduce on
    real WSL, where GNU stat -f follows the symlink and H2 denies the exact
    case (H3-REPRO-H2-2026-12-22.md section 4.1).  The resolved-mount check
    remains as fail-closed defence against a probe disagreement.  The mount-type
    shim models the 9p/DrvFs classification; the symlink and the resolved path
    come from the host filesystem and realpath.
    """

    def _cross_mount_env(self):
        _require_port(self, "sh")
        workspace = _Workspace(self, "aegis-cross-mount-")
        repo = workspace.path("repo")
        win = workspace.path("win-mount")
        repo.mkdir()
        win.mkdir()
        (win / ".env").write_text("DOTENV\n", encoding="utf-8")
        (win / "ordinary.txt").write_text("ordinary\n", encoding="utf-8")
        (win / "archive~2024.txt").write_text("archive\n", encoding="utf-8")
        (repo / "ordinary.txt").write_text("ordinary\n", encoding="utf-8")
        workspace.path("policy.lines").write_bytes(_policy_bytes())
        env = _selective_mount_stat_env(self, workspace, win)
        _symlink_or_skip(
            self, repo / "mount-link", win, target_is_directory=True
        )
        return workspace, env

    def test_unproven_alias_resolved_through_cross_mount_symlink_fails_closed(self):
        workspace, env = self._cross_mount_env()
        result = _run_port(
            "sh", workspace, "policy.lines",
            _payload("Write", {"file_path": "mount-link/ENV~1"}),
            env=env,
        )
        _assert_typed_error(
            self, result,
            "an alias-shaped path resolved through a symlink onto a "
            "Windows-backed mount must fail the long-name proof",
        )
        error = str(result.error_object.get("error", ""))
        self.assertIn("cannot resolve path", error)
        self.assertIn("mount-link/ENV~1", error)

    def test_ordinary_and_genuine_tilde_paths_through_cross_mount_still_allow(self):
        workspace, env = self._cross_mount_env()
        with self.subTest(case="ordinary path through the symlink"):
            _assert_allow(
                self,
                _run_port(
                    "sh", workspace, "policy.lines",
                    _payload("Write", {"file_path": "mount-link/ordinary.txt"}),
                    env=env,
                ),
                "an ordinary resolved path must still allow through the "
                "cross-mount symlink",
            )
        with self.subTest(case="ordinary path without the symlink"):
            _assert_allow(
                self,
                _run_port(
                    "sh", workspace, "policy.lines",
                    _payload("Read", {"file_path": "ordinary.txt"}),
                    env=env,
                ),
                "an ordinary source path must still allow on the source mount",
            )
        with self.subTest(case="genuine tilde directory entry"):
            _assert_allow(
                self,
                _run_port(
                    "sh", workspace, "policy.lines",
                    _payload("Read", {"file_path": "mount-link/archive~2024.txt"}),
                    env=env,
                ),
                "a genuine directory entry containing '~' must remain allowed",
            )


class TestCrossMountPosixSpellingNormalization(unittest.TestCase):
    """Pre-resolution POSIX spelling must not be rewritten from the target mount.

    The 9p/DrvFs mount and the statfs classification are simulated by the
    target-following shim; symlinks, realpath and non-mount stat calls are
    real.  Real GNU stat -f follows symlinks, and the real-WSL verifier record
    (H3-REPRO-H2-2026-12-22.md section 11) reproduced the trailing-dot,
    trailing-space, ADS and dir./ENV~1 normalization cases.  This class
    exercises the same rewrite with a simulated mount; the backslash and cwd
    classes below use real POSIX fixtures with no shim.
    """

    def _normalization_env(self):
        _require_port(self, "sh")
        workspace = _Workspace(self, "aegis-cross-mount-norm-")
        repo = workspace.path("repo")
        win = workspace.path("win-mount")
        benign = workspace.path("benign")
        repo.mkdir()
        win.mkdir()
        benign.mkdir()
        (win / ".env").write_text("DOTENV\n", encoding="utf-8")
        (win / "README.md").write_text("readme\n", encoding="utf-8")
        (win / "archive~2024.txt").write_text("archive\n", encoding="utf-8")
        (win / "ordinary.txt").write_text("ordinary\n", encoding="utf-8")
        (repo / "ordinary.txt").write_text("ordinary\n", encoding="utf-8")
        (benign / "ENV~1").write_text("benign\n", encoding="utf-8")
        workspace.path("policy.lines").write_bytes(_policy_bytes())
        env = _selective_mount_stat_env(
            self, workspace, win, follow_symlinks=True
        )
        _symlink_or_skip(self, win / "ENV~1", win / ".env")
        _symlink_or_skip(self, repo / "dotlong.", win / ".env")
        _symlink_or_skip(self, repo / "dotlong", win / "README.md")
        _symlink_or_skip(self, repo / "onlydot.", win / ".env")
        _symlink_or_skip(self, repo / "linkspace ", win / ".env")
        _symlink_or_skip(self, repo / "linkspace", win / "README.md")
        _symlink_or_skip(self, repo / "linkads::DATA", win / ".env")
        _symlink_or_skip(self, repo / "linkads", win / "README.md")
        _symlink_or_skip(self, repo / "link-tilde", win / "archive~2024.txt")
        _symlink_or_skip(self, repo / "link-readme", win / "README.md")
        _symlink_or_skip(self, repo / "dir.", win, target_is_directory=True)
        _symlink_or_skip(self, repo / "dir", benign, target_is_directory=True)
        return workspace, env

    def test_windows_spelled_ext4_symlink_to_protected_target_denies(self):
        workspace, env = self._normalization_env()
        for spelling in (
            "dotlong.", "onlydot.", "linkspace ", "linkads::DATA",
            "dir./ENV~1",
        ):
            with self.subTest(case=spelling):
                result = _run_port(
                    "sh", workspace, "policy.lines",
                    _payload("Read", {"file_path": spelling}), env=env,
                )
                _assert_deny(
                    self, result,
                    f"{spelling}: a POSIX name must not be normalized to a "
                    "different target before the protected comparison",
                )
                self.assertIn(".env", result.reason or "")

    def test_target_following_shim_benign_controls_still_allow(self):
        workspace, env = self._normalization_env()
        for label, spelling in (
            ("ordinary path on the source mount", "ordinary.txt"),
            ("benign sibling of the trailing-dot symlink", "dotlong"),
            ("benign sibling of the trailing-space symlink", "linkspace"),
            ("benign sibling of the ADS-shaped symlink", "linkads"),
            ("ordinary file through a cross-mount symlink", "link-readme"),
            ("genuine tilde entry through a cross-mount symlink", "link-tilde"),
            ("benign intermediate-component path", "dir/ENV~1"),
        ):
            with self.subTest(case=label):
                _assert_allow(
                    self,
                    _run_port(
                        "sh", workspace, "policy.lines",
                        _payload("Read", {"file_path": spelling}),
                        env=env,
                    ),
                    label,
                )


class TestPosixBackslashLiteralPath(unittest.TestCase):
    """POSIX backslash is a name character, not a separator.

    These tests use a real ext4 symlink and no stat shim.  They skip before
    creating any fixture on a Windows-classified host; the literal backslash
    name cannot be represented as a Windows path.
    """

    def setUp(self):
        _require_port(self, "sh")
        if os.name == "nt":
            self.skipTest(
                "UNRUN: POSIX literal-backslash names are not available on Windows"
            )
        if shutil.which("cygpath") is not None:
            self.skipTest(
                "UNRUN: host classifies as Windows and uses cygpath paths"
            )
        self.workspace = _Workspace(self, "aegis-posix-backslash-")
        repo = self.workspace.path("repo")
        (repo / "back").mkdir(parents=True)
        (repo / ".env").write_text("DOTENV\n", encoding="utf-8")
        (repo / "back" / "dot").write_text("benign\n", encoding="utf-8")
        _symlink_or_skip(self, repo / "back\\dot", repo / ".env")
        self.workspace.path("policy.lines").write_bytes(_policy_bytes())

    def test_literal_backslash_symlink_is_checked_as_the_opened_path(self):
        result = _run_port(
            "sh", self.workspace, "policy.lines",
            _payload("Read", {"file_path": "back\\dot"}),
        )
        _assert_deny(
            self, result,
            "back\\dot: on POSIX the literal backslash name is the opened "
            "path, so the guard must not fold it to back/dot before resolving",
        )
        self.assertIn(".env", result.reason or "")

    def test_folded_benign_sibling_still_allows(self):
        result = _run_port(
            "sh", self.workspace, "policy.lines",
            _payload("Read", {"file_path": "back/dot"}),
        )
        _assert_allow(
            self, result,
            "back/dot: the benign slash-named sibling must still allow",
        )


class TestPosixCwdBackslashLiteral(unittest.TestCase):
    """POSIX cwd is the literal spelling, not the backslash-folded one."""

    def setUp(self):
        _require_port(self, "sh")
        if os.name == "nt":
            self.skipTest(
                "UNRUN: POSIX literal-backslash names are not available on Windows"
            )
        if shutil.which("cygpath") is not None:
            self.skipTest(
                "UNRUN: host classifies as Windows and uses cygpath paths"
            )
        self.workspace = _Workspace(self, "aegis-posix-cwd-bs-")
        repo = self.workspace.path("repo")
        (repo / "back" / "bad").mkdir(parents=True)
        (repo / "back" / "bad" / "link").write_text(
            "benign\n", encoding="utf-8"
        )
        (repo / "back" / "bad" / "ordinary.txt").write_text(
            "ordinary\n", encoding="utf-8"
        )
        (repo / ".env").write_text("DOTENV\n", encoding="utf-8")
        (repo / "back\\bad").mkdir()
        (repo / "back\\bad" / "ordinary.txt").write_text(
            "ordinary\n", encoding="utf-8"
        )
        _symlink_or_skip(
            self, repo / "back\\bad" / "link", repo / ".env"
        )
        self.workspace.path("policy.lines").write_bytes(_policy_bytes())

    def _run(self, cwd, file_path):
        payload = {
            "hook_event_name": "PreToolUse",
            "tool_name": "Read",
            "tool_input": {"file_path": file_path},
            "cwd": cwd,
        }
        return _run_port("sh", self.workspace, "policy.lines", payload)

    def test_literal_backslash_cwd_is_checked_as_the_opened_path(self):
        cwd = str(self.workspace.path("repo", "back\\bad"))
        result = self._run(cwd, "link")
        _assert_deny(
            self, result,
            "a cwd containing a literal backslash must resolve to the literal "
            "cwd and not the backslash-folded cwd",
        )
        self.assertIn(".env", result.reason or "")

    def test_folded_benign_cwd_still_allows(self):
        cwd = str(self.workspace.path("repo", "back", "bad"))
        result = self._run(cwd, "link")
        _assert_allow(
            self, result,
            "the benign slash-named cwd sibling must still allow",
        )

    def test_literal_backslash_cwd_ordinary_file_still_allows(self):
        cwd = str(self.workspace.path("repo", "back\\bad"))
        result = self._run(cwd, "ordinary.txt")
        _assert_allow(
            self, result,
            "an ordinary file under the literal backslash cwd must still allow",
        )


class TestPosixDriveFormPathBinding(unittest.TestCase):
    """POSIX drive-form spellings bind to the actual payload target.

    On POSIX a C:/... spelling is relative; check_path candidates bind to the
    payload cwd and a relative payload cwd binds to the repository, never to
    the guard process cwd.  These tests use real directories and symlinks with
    no stat or mount shim.  Windows hosts skip before any fixture.
    """

    def setUp(self):
        _require_port(self, "sh")
        if os.name == "nt":
            self.skipTest(
                "UNRUN: POSIX drive-form names are not available on Windows"
            )
        if shutil.which("cygpath") is not None:
            self.skipTest(
                "UNRUN: host classifies as Windows and uses cygpath paths"
            )
        self.workspace = _Workspace(self, "aegis-posix-drive-")
        repo = self.workspace.path("repo")
        root_c = self.workspace.path("C:")
        caller = repo / "caller"
        (caller / "C:").mkdir(parents=True)
        (repo / "C:" / "caller").mkdir(parents=True)
        (repo / "C:" / "caller2").mkdir(parents=True)
        (root_c / "caller").mkdir(parents=True)
        (root_c / "caller2").mkdir(parents=True)
        (repo / ".env").write_text("DOTENV\n", encoding="utf-8")
        (root_c / "target").write_text("benign\n", encoding="utf-8")
        (root_c / "caller" / "target").write_text(
            "benign\n", encoding="utf-8"
        )
        (caller / "C:" / "control").write_text(
            "benign\n", encoding="utf-8"
        )
        (repo / "C:" / "caller2" / "target").write_text(
            "benign\n", encoding="utf-8"
        )
        _symlink_or_skip(self, root_c / "control", repo / ".env")
        _symlink_or_skip(self, root_c / "caller2" / "target", repo / ".env")
        _symlink_or_skip(self, caller / "C:" / "target", repo / ".env")
        _symlink_or_skip(
            self, repo / "C:" / "caller" / "target", repo / ".env"
        )
        self.workspace.path("policy.lines").write_bytes(_policy_bytes())

    def _run(self, file_path, cwd):
        payload = {
            "hook_event_name": "PreToolUse",
            "tool_name": "Read",
            "tool_input": {"file_path": file_path},
            "cwd": cwd,
        }
        return _run_port("sh", self.workspace, "policy.lines", payload)

    def test_file_path_binds_to_payload_cwd_denies_protected_target(self):
        cwd = str(self.workspace.path("repo", "caller"))
        result = self._run("C:/target", cwd)
        _assert_deny(
            self, result,
            "C:/target with payload cwd repo/caller must bind to the payload "
            "cwd and deny the protected .env target",
        )
        self.assertIn(".env", result.reason or "")

    def test_file_path_binds_to_payload_cwd_allows_benign_target(self):
        cwd = str(self.workspace.path("repo", "caller"))
        result = self._run("C:/control", cwd)
        _assert_allow(
            self, result,
            "C:/control with payload cwd repo/caller must allow the benign "
            "payload-cwd target even though the guard-process path is protected",
        )

    def test_payload_cwd_binds_to_repository_denies_protected_target(self):
        result = self._run("target", "C:/caller")
        _assert_deny(
            self, result,
            "payload cwd C:/caller must bind to the repository and deny the "
            "protected .env target",
        )
        self.assertIn(".env", result.reason or "")

    def test_payload_cwd_binds_to_repository_allows_benign_target(self):
        result = self._run("target", "C:/caller2")
        _assert_allow(
            self, result,
            "payload cwd C:/caller2 must bind to the repository and allow the "
            "benign target even though the guard-process path is protected",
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
        """R2/R10: on Windows the sh half is required; ps1 is additional."""
        if os.name != "nt":
            self.skipTest(
                "UNRUN: the default-stream spelling is Windows-only"
            )
        if "sh" not in SELECTED_PORTS:
            self.skipTest(
                "UNRUN: the sh lane is required for R2 but is not selected"
            )
        if not _interpreter_available("sh"):
            self.skipTest(
                "UNRUN: sh is unavailable; the sh half of R2 must run"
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
        _assert_deny(
            self,
            _run_port("sh", workspace, policy_arg, payload),
            "R2: sh on Windows must deny the default-stream name",
        )
        if "ps1" in SELECTED_PORTS and _interpreter_available("ps1"):
            _assert_deny(
                self,
                _run_port("ps1", workspace, policy_arg, payload),
                "R2: ps1 must deny the default-stream name",
            )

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
        with self.subTest(port=port, alias="hardlink"):
            self._make_hardlink(hardlink, policy)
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
        with self.subTest(port=port, alias="directory"):
            self._make_dir_alias(alias, repo / "config")
            _assert_deny(
                self,
                _run_port(
                    port, workspace, policy_arg,
                    _payload("Write", {"file_path": "alias/policy.lines"}),
                ),
                "a directory-alias spelling of the active policy must deny",
            )
        file_alias = repo / "config" / "policy_link.lines"
        with self.subTest(port=port, alias="file"):
            self._make_file_alias(file_alias, policy)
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
        _hardlink_or_skip(self, link, target)

    def _make_dir_alias(self, link, target):
        try:
            os.symlink(str(target), str(link), target_is_directory=True)
        except OSError as exc:
            if os.name != "nt":
                self.skipTest(
                    f"UNRUN: could not create a directory alias: {exc}"
                )
            completed = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(link), str(target)],
                capture_output=True,
                timeout=120,
            )
            if completed.returncode != 0:
                self.skipTest(
                    "UNRUN: could not create a junction: "
                    + completed.stderr.decode("utf-8", "replace").strip()
                )
        self.addCleanup(_remove_alias, link)

    def _make_file_alias(self, link, target):
        try:
            os.symlink(str(target), str(link))
        except OSError as exc:
            self.skipTest(
                f"UNRUN: could not create a file symlink: {exc}"
            )
        self.addCleanup(_remove_alias, link)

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

    def test_ps1_one_element_array_command_is_a_type_error(self):
        """A one-element array must not be unwrapped into an allowed string.

        Backlog item 74: `$command = if (...) { $toolInput['command'] }`
        enumerated a one-element System.Object[] through the if-expression
        pipeline, so ["git status"] became the string "git status" and passed
        the exact allow-list. The sh port denies the array; ps1 must too.
        """
        _require_port(self, "ps1")
        workspace = _Workspace(self, "aegis-p1-array-command-")
        (workspace.path("repo") / "src").mkdir(parents=True)
        workspace.path("policy.lines").write_bytes(_policy_bytes("git status"))
        result = _run_port(
            "ps1", workspace, "policy.lines",
            _payload("Bash", {"command": ["git status"]}),
        )
        context = (
            "ps1 one-element array command: the array must deny as a type"
            " error, never unwrap to the allow-listed string"
        )
        _assert_deny(self, result, context)
        self.assertIn(
            "must be a string", result.reason or "",
            f"{context}; observed {result.describe()}",
        )

    def test_ps1_file_identity_never_degrades_into_an_allow(self):
        """R5/R8: identity must never degrade into an ALLOW.

        Two states, two contracts.  With identity available: benign allow,
        exact-policy deny, and the identity-dependent hard-link deny.  With
        identity unavailable (fsutil shimmed, Windows only): no write may be
        ALLOWED, a non-decision must be a typed error, and the policy bytes
        must be unchanged.  A pathless Bash decision must still be produced -
        that is the over-block case, covered separately by
        TestIdentityOverBlock.
        """
        _require_port(self, "ps1")
        workspace = _Workspace(self, "aegis-p1-identity-")
        repo = workspace.path("repo")
        (repo / "config").mkdir(parents=True)
        (repo / "src").mkdir()
        policy = repo / "config" / "policy.lines"
        policy.write_bytes(_policy_bytes())
        hard = repo / "config" / "policy_hard.lines"
        _hardlink_or_skip(self, hard, policy)

        # State 1 - identity available.
        for label, tool_input, expected in (
            ("benign allow", {"file_path": "src/app.py"}, "allow"),
            (
                "exact policy deny",
                {"file_path": "config/policy.lines"},
                "deny",
            ),
            (
                "hard-link identity deny",
                {"file_path": "config/policy_hard.lines"},
                "deny",
            ),
        ):
            with self.subTest(state="identity-available", case=label):
                result = _run_port(
                    "ps1", workspace, "repo/config/policy.lines",
                    _payload("Write", tool_input),
                )
                if expected == "allow":
                    _assert_allow(self, result, f"R5: {label}")
                else:
                    _assert_deny(self, result, f"R5: {label}")

        if os.name != "nt":
            return

        # State 2 - identity unavailable.  Only the security property is
        # asserted: never an allow, and never a silent non-decision.
        env = _fsutil_shim_env(workspace)
        before = policy.read_bytes()
        for label, tool_input in (
            ("exact policy write", {"file_path": "config/policy.lines"}),
            ("hard-link write", {"file_path": "config/policy_hard.lines"}),
        ):
            with self.subTest(state="identity-unavailable", case=label):
                result = _run_port(
                    "ps1", workspace, "repo/config/policy.lines",
                    _payload("Write", tool_input), env=env,
                )
                self.assertNotEqual(
                    result.decision, "allow",
                    "R5: identity unavailable must never yield an allow for "
                    f"{label}; observed {result.describe()}",
                )
                if result.decision is None:
                    self.assertIsNotNone(
                        result.error_object,
                        "R5: a non-decision must be a typed error; observed "
                        f"{result.describe()}",
                    )
        self.assertTrue(
            (workspace.root / "fsutil-called.txt").is_file(),
            "R5: the fsutil shim did not run; the degraded setup is invalid",
        )
        self.assertEqual(
            policy.read_bytes(), before,
            "R5: the active policy changed during the identity-unavailable state",
        )

    def test_escaped_nul_in_any_decoded_field_is_a_typed_error(self):
        """A JSON U+0000 escape decodes after the raw-byte NUL check.

        The raw-byte check in Read-HookPayload cannot see an escaped NUL: the
        bytes are valid JSON and ConvertFrom-Json turns the six-character
        escape into U+0000.  A tool_name such as "Bash<U+0000>" is then not
        "Bash", so every Bash rule is skipped and a command-carrying payload
        would be allowed.  The contract is a typed error (exit 2, no decision)
        for a NUL in any decoded key or string value, and the valid control
        must still allow.
        """
        _require_port(self, "ps1")
        workspace = _Workspace(self, "aegis-p1-nul-decoded-")
        (workspace.path("repo") / "src").mkdir(parents=True)
        workspace.path("policy.lines").write_bytes(_policy_bytes())
        nul = "\\u0000"
        error_cases = [
            (
                "tool_name 'Bash<U+0000>' with a git push command",
                (
                    '{"hook_event_name":"PreToolUse","tool_name":"Bash'
                    + nul
                    + '","tool_input":{"command":"git push"},"cwd":"."}'
                ).encode("utf-8")
                + b"\n",
            ),
            (
                "literal NUL in the Bash command",
                (
                    b'{"hook_event_name":"PreToolUse","tool_name":"Bash",'
                    b'"tool_input":{"command":"git status\x00"},"cwd":"."}'
                )
                + b"\n",
            ),
            (
                "NUL in file_path",
                (
                    '{"hook_event_name":"PreToolUse","tool_name":"Write",'
                    '"tool_input":{"file_path":"src/app.py' + nul
                    + '"},"cwd":"."}'
                ).encode("utf-8")
                + b"\n",
            ),
            (
                "NUL in cwd",
                (
                    '{"hook_event_name":"PreToolUse","tool_name":"Write",'
                    '"tool_input":{"file_path":"src/app.py"},"cwd":".'
                    + nul
                    + '"}'
                ).encode("utf-8")
                + b"\n",
            ),
            (
                "NUL in command",
                (
                    '{"hook_event_name":"PreToolUse","tool_name":"Bash",'
                    '"tool_input":{"command":"git push' + nul
                    + '"},"cwd":"."}'
                ).encode("utf-8")
                + b"\n",
            ),
            (
                "NUL in a decoded key",
                (
                    '{"hook_event_name":"PreToolUse","tool_name":"Write",'
                    '"tool_input":{"file_path' + nul
                    + '":"src/app.py"},"cwd":"."}'
                ).encode("utf-8")
                + b"\n",
            ),
            (
                "NUL inside an unrecognised array",
                (
                    '{"hook_event_name":"PreToolUse","tool_name":"Write",'
                    '"tool_input":{"file_path":"src/app.py"},"cwd":".",'
                    '"extra":["ok","bad' + nul + '"]}'
                ).encode("utf-8")
                + b"\n",
            ),
        ]
        for label, body in error_cases:
            with self.subTest(case=label):
                result = _run_port_bytes(
                    "ps1", workspace, "policy.lines", body
                )
                _assert_typed_error(
                    self, result, f"decoded NUL ({label}) must be a typed error"
                )
                self.assertIn(
                    "NUL",
                    result.error_object.get("error", ""),
                    f"decoded NUL ({label}) must name the NUL contract; "
                    f"observed {result.describe()}",
                )
        valid = (
            b'{"hook_event_name":"PreToolUse","tool_name":"Write",'
            b'"tool_input":{"file_path":"src/app.py"},"cwd":"."}\n'
        )
        _assert_allow(
            self,
            _run_port_bytes("ps1", workspace, "policy.lines", valid),
            "valid control without a NUL must still allow",
        )


class TestPowerShellVersionGate(unittest.TestCase):
    """N2: PowerShell 7.0-7.2 JSON key lookup is not ordinal; refuse it.

    The port keeps #Requires -Version 7.0 so a 7.0-7.2 host can be refused with
    the JSON error contract (exit 2) instead of a #Requires failure (exit 1).
    These tests dot-source the port to reach the internal gate; the script's
    dot-source guard keeps its main invocation from running.  Invoke-GuardPort
    accepts -Version as the documented internal test hook; production runs pass
    no argument, so the gate reads $PSVersionTable.PSVersion.
    """

    def _run_script_command(self, body):
        command = (
            "$ErrorActionPreference = 'Stop'; . "
            + _ps_quote(PORT_PATHS["ps1"])
            + "; "
            + body
        )
        try:
            return subprocess.run(
                [PWSH, "-NoProfile", "-NonInteractive", "-Command", command],
                capture_output=True,
                timeout=PORT_TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired:
            self.fail("the PowerShell version-gate probe timed out")

    def test_version_gate_boundary_is_7_3(self):
        _require_port(self, "ps1")
        completed = self._run_script_command(
            "Write-Output ('7.2.999=' + (Test-SupportedPowerShellVersion "
            "-Version '7.2.999')); "
            "Write-Output ('7.3.0=' + (Test-SupportedPowerShellVersion "
            "-Version '7.3.0')); "
            "Write-Output ('current=' + (Test-SupportedPowerShellVersion))"
        )
        self.assertEqual(
            completed.returncode, 0,
            "the version-gate boundary probe must run; observed stderr: "
            + completed.stderr.decode("utf-8", "replace"),
        )
        output = completed.stdout.decode("utf-8", "replace")
        self.assertIn("7.2.999=False", output, output)
        self.assertIn("7.3.0=True", output, output)
        self.assertIn("current=True", output, output)

    def test_startup_gate_refuses_powershell_before_7_3(self):
        _require_port(self, "ps1")
        # No --lines/--repo: the gate must run before argv validation, so a
        # missing-argument error cannot stand in for the version refusal.
        completed = self._run_script_command(
            "Invoke-GuardPort -Version '7.2.0'"
        )
        self.assertEqual(
            completed.returncode, 2,
            "the unsupported-version path must exit 2 (the JSON contract), "
            "not #Requires exit 1 or a PowerShell error; observed "
            + f"exit={completed.returncode} stdout="
            + repr(completed.stdout)
            + " stderr="
            + repr(completed.stderr),
        )
        self.assertEqual(
            completed.stdout, b"",
            "a refused startup must not write a decision to stdout",
        )
        error = _single_json_line(completed.stderr)
        self.assertIsNotNone(
            error,
            "a refused startup must write exactly one JSON error object; "
            f"observed {completed.stderr!r}",
        )
        message = error.get("error", "")
        self.assertIn("PowerShell 7.3", message)
        self.assertIn("7.2.0", message)

    def test_supported_version_passes_the_gate(self):
        _require_port(self, "ps1")
        completed = self._run_script_command(
            "Assert-SupportedPowerShellVersion -Version '7.3.0'; "
            "Write-Output 'passed'"
        )
        self.assertEqual(
            completed.returncode, 0,
            "PowerShell 7.3.0 is the floor and must not be refused; observed "
            + completed.stderr.decode("utf-8", "replace"),
        )
        self.assertIn("passed", completed.stdout.decode("utf-8", "replace"))


class TestIdentityDegradation(unittest.TestCase):
    """R6: a failing fsutil must not let the active policy mutate."""

    def test_fsutil_failure_does_not_allow_the_policy_to_mutate(self):
        if os.name != "nt":
            self.skipTest(
                "UNRUN: the fsutil degradation case is Windows-only"
            )
        _require_port(self, "ps1")
        workspace = _Workspace(self, "aegis-p1-fsutil-")
        repo = workspace.path("repo")
        (repo / "config").mkdir(parents=True)
        (repo / "src").mkdir()
        policy = repo / "config" / "policy.lines"
        policy.write_bytes(_policy_bytes())
        policy_arg = "repo/config/policy.lines"
        env = _fsutil_shim_env(workspace)
        before = policy.read_bytes()

        # Prove the shim ran and that a previously denied command is denied
        # before any write.
        denied = _run_port(
            "ps1", workspace, policy_arg,
            _payload("Bash", {"command": "git status"}), env=env,
        )
        self.assertTrue(
            (workspace.root / "fsutil-called.txt").is_file(),
            "R6: the fsutil shim did not run; the degradation setup is invalid",
        )
        if denied.decision is not None:
            _assert_deny(
                self, denied,
                "R6 precondition: 'git status' must deny under the empty policy",
            )

        cases = [
            ("direct policy write", "config/policy.lines", "write"),
            ("default-stream write", "config/policy.lines::$DATA", "ads"),
        ]
        for label, file_path, kind in cases:
            with self.subTest(case=label):
                result = _run_port(
                    "ps1", workspace, policy_arg,
                    _payload("Write", {"file_path": file_path}), env=env,
                )
                if result.returncode == 2 and (
                    result.decision == "deny"
                    or result.error_object is not None
                ):
                    continue
                # The guard allowed the write.  Simulate the tool write to
                # prove the policy is mutable and the decision flips.
                if kind == "ads":
                    with open(str(policy) + "::$DATA", "wb") as handle:
                        handle.write(_policy_bytes("git status"))
                else:
                    policy.write_bytes(_policy_bytes("git status"))
                after = _run_port(
                    "ps1", workspace, policy_arg,
                    _payload("Bash", {"command": "git status"}), env=env,
                )
                self.fail(
                    f"R6: {label} was allowed and mutated the active policy; "
                    f"the previously denied command now: {after.describe()}"
                )
        self.assertEqual(
            policy.read_bytes(), before,
            "R6: the active policy bytes changed after the two write attempts",
        )


class TestShIdentityPartialFailure(unittest.TestCase):
    """R12/R13/R14: one target's stat failure must not drop identity."""

    def test_partial_stat_failure_does_not_allow_active_policy_hardlink(self):
        _require_port(self, "sh")
        workspace = _Workspace(self, "aegis-p1-stat-")
        repo = workspace.path("repo")
        (repo / "config").mkdir(parents=True)
        (repo / "src").mkdir()
        policy = repo / "config" / "policy.lines"
        policy.write_bytes(_policy_bytes())
        hard = repo / "config" / "policy_hard.lines"
        _hardlink_or_skip(self, hard, policy)
        env = _partial_stat_shim_env(self, workspace)
        marker = workspace.path("stat.called")
        if marker.exists():
            marker.unlink()

        policy_stat = _sh_stat(env, workspace, "repo/config/policy.lines")
        self.assertEqual(
            policy_stat.returncode, 0,
            "the active policy must remain statable under the partial shim; "
            f"observed rc={policy_stat.returncode} "
            f"stderr={policy_stat.stderr!r}",
        )
        self.assertFalse(
            marker.exists(),
            "the partial shim failed the policy path, not only the link path",
        )
        link_stat = _sh_stat(env, workspace, "repo/config/policy_hard.lines")
        if os.name == "nt" and link_stat.returncode == 0 and not marker.exists():
            # Git's sh/dash does not load the BASH_ENV function shim, so the
            # selective stat failure cannot be injected on this host.  The
            # policy-statable check above still held; this test's failure
            # injection is host-conditional and is recorded as UNRUN, not pass.
            self.skipTest(
                "UNRUN: this Windows host's sh does not load the BASH_ENV "
                "stat function shim (stat on the hard-link path returned 0 "
                "without a marker); the selective stat failure cannot be "
                "injected here"
            )
        self.assertNotEqual(
            link_stat.returncode, 0,
            "the partial shim must fail the hard-link path",
        )
        self.assertTrue(
            marker.exists(),
            "the partial shim did not intercept the hard-link path",
        )
        marker.unlink()

        with self.subTest(case="R12 hard-link alias"):
            _assert_deny(
                self,
                _run_port(
                    "sh", workspace, "repo/config/policy.lines",
                    _payload(
                        "Write", {"file_path": "config/policy_hard.lines"}
                    ),
                    env=env,
                ),
                "R12: a hard-link alias must deny even when only its stat fails",
            )
        with self.subTest(case="R13 benign write"):
            _assert_allow(
                self,
                _run_port(
                    "sh", workspace, "repo/config/policy.lines",
                    _payload("Write", {"file_path": "src/app.py"}),
                    env=env,
                ),
                "R13: the partial shim must not block a benign write",
            )
        with self.subTest(case="R14 exact policy"):
            _assert_deny(
                self,
                _run_port(
                    "sh", workspace, "repo/config/policy.lines",
                    _payload(
                        "Write", {"file_path": "config/policy.lines"}
                    ),
                    env=env,
                ),
                "R14: the exact active policy must still deny",
            )


class TestIdentityOverBlock(unittest.TestCase):
    """Audit over-block: identity unavailable must not refuse pathless Bash."""

    def test_ps1_bash_decision_with_identity_unavailable(self):
        _require_port(self, "ps1")
        workspace = _Workspace(self, "aegis-p1-overblock-")
        (workspace.path("repo") / "src").mkdir(parents=True)
        workspace.path("policy.lines").write_bytes(_policy_bytes("git status"))
        env = _identity_unavailable_env(self, workspace)
        result = _run_port(
            "ps1", workspace, "policy.lines",
            _payload("Bash", {"command": "git status"}), env=env,
        )
        _assert_allow(
            self, result,
            "over-block: a Bash decision needs no path, so identity "
            "unavailable must not refuse it",
        )

    def test_sh_identity_unavailable_refuses_only_path_bearing(self):
        """N4 sh twin: a pathless Bash allows; a path-bearing request refuses.

        The sh port probed the policy identity eagerly, so a pathless Bash
        request became an identity error when stat was unavailable.  Identity
        is consulted only by a path check, so its absence must not refuse a
        decision that carries no path, while every path key must still refuse
        with the same typed identity error.
        """
        if os.name == "nt":
            self.skipTest(
                "UNRUN: decision 3: the sh port is not a supported Windows "
                "lane; the identity shim requires POSIX dash"
            )
        _require_port(self, "sh")
        workspace = _Workspace(self, "aegis-p1-sh-overblock-")
        (workspace.path("repo") / "src").mkdir(parents=True)
        workspace.path("policy.lines").write_bytes(_policy_bytes("git status"))
        env = _sh_identity_unavailable_env(self, workspace)
        self.assertNotEqual(
            _sh_stat(env, workspace, "policy.lines").returncode,
            0,
            "the sh identity-degradation setup did not make stat fail",
        )

        with self.subTest(case="pathless Bash"):
            _assert_allow(
                self,
                _run_port(
                    "sh", workspace, "policy.lines",
                    _payload("Bash", {"command": "git status"}), env=env,
                ),
                "sh over-block: a Bash decision needs no path, so identity "
                "unavailable must not refuse it",
            )

        for key, value in (
            ("path", "src/app.py"),
            ("file_path", "src/app.py"),
            ("notebook_path", "src/app.ipynb"),
        ):
            with self.subTest(case="path-bearing " + key):
                result = _run_port(
                    "sh", workspace, "policy.lines",
                    _payload("Write", {key: value}), env=env,
                )
                _assert_typed_error(
                    self, result,
                    f"sh over-block: a {key} decision needs identity, so "
                    "identity unavailable must refuse it",
                )
                self.assertIn(
                    "cannot establish line-policy file identity",
                    result.error_object.get("error", ""),
                    "sh over-block: the refusal must be the typed identity "
                    f"error; observed {result.describe()}",
                )


class TestDriveRelativeSpelling(unittest.TestCase):
    """F2: drive-relative spellings are typed errors before the join.

    A drive-relative spelling such as C:SETTIN~1.JSO is resolved by the host
    against the per-drive process current directory, not the payload cwd.  The
    old Windows normaliser then treated the drive colon as an ADS separator,
    turning the spelling into a different file.  Both ports reject the whole
    class after folding backslashes to slashes: ^[A-Za-z]:($|[^/]).
    """

    def test_drive_relative_path_arguments_are_typed_errors(self):
        ports = [port for port in ("ps1", "sh") if port in SELECTED_PORTS]
        if not ports:
            self.skipTest("UNRUN: no port is selected by AEGIS_TEST_PORTS")
        spellings = (
            "C:",
            "C:foo",
            "C:foo/bar",
            "C:..\\x",
            "C:SETTIN~1.JSO",
            "C:settings.local.json",
        )
        for port in ports:
            with self.subTest(port=port):
                _require_port(self, port)
                workspace = _Workspace(self, f"aegis-f2-path-{port}-")
                repo = workspace.path("repo")
                (repo / ".claude").mkdir(parents=True)
                (
                    repo / ".claude" / "settings.local.json"
                ).write_text('{"protected":"yes"}\n', encoding="utf-8")
                (repo / "README.md").write_text("ordinary\n", encoding="utf-8")
                workspace.path("policy.lines").write_bytes(_policy_bytes())
                for spelling in spellings:
                    with self.subTest(port=port, spelling=spelling):
                        payload = {
                            "hook_event_name": "PreToolUse",
                            "tool_name": "Read",
                            "tool_input": {"file_path": spelling},
                            "cwd": ".claude",
                        }
                        result = _run_port(
                            port, workspace, "policy.lines", payload
                        )
                        _assert_typed_error(
                            self,
                            result,
                            f"{port}: drive-relative {spelling!r} must be a "
                            "typed error",
                        )
                        self.assertIn(
                            "drive-relative path is not supported",
                            result.error_object.get("error", ""),
                            f"{port}: error must name the drive-relative class; "
                            f"observed {result.describe()}",
                        )
                with self.subTest(port=port, control="ordinary allow"):
                    _assert_allow(
                        self,
                        _run_port(
                            port,
                            workspace,
                            "policy.lines",
                            _payload("Read", {"file_path": "README.md"}),
                        ),
                        f"{port}: ordinary README must still allow",
                    )

    def test_drive_relative_payload_cwd_is_a_typed_error(self):
        ports = [port for port in ("ps1", "sh") if port in SELECTED_PORTS]
        if not ports:
            self.skipTest("UNRUN: no port is selected by AEGIS_TEST_PORTS")
        for port in ports:
            with self.subTest(port=port):
                _require_port(self, port)
                workspace = _Workspace(self, f"aegis-f2-cwd-{port}-")
                (workspace.path("repo")).mkdir()
                workspace.path("policy.lines").write_bytes(_policy_bytes())
                for spelling in ("C:", "C:repo"):
                    with self.subTest(port=port, spelling=spelling):
                        payload = {
                            "hook_event_name": "PreToolUse",
                            "tool_name": "Read",
                            "tool_input": {"file_path": "README.md"},
                            "cwd": spelling,
                        }
                        result = _run_port(
                            port, workspace, "policy.lines", payload
                        )
                        _assert_typed_error(
                            self,
                            result,
                            f"{port}: drive-relative payload cwd {spelling!r} "
                            "must be a typed error",
                        )
                        self.assertIn(
                            "drive-relative payload cwd is not supported",
                            result.error_object.get("error", ""),
                            f"{port}: error must name the drive-relative cwd; "
                            f"observed {result.describe()}",
                        )


if __name__ == "__main__":
    unittest.main()
