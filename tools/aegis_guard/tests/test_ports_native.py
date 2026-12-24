"""Native-host resolution and registration evidence for the line-policy ports.

Closes the P2 native/platform evidence gaps #28, #29 and #32 (2026-12-12):

* #28/#32 - the two B1 declared divergences (an NTFS 8.3 short name and a
  junction) are UNRUN in the portable oracle matrix because the oracle performs
  no file I/O.  This file executes both hook ports against the real host names
  and requires a deny, so the *ports* are no longer proven only by declaration.
* #32 - an ACL-unreadable line-policy file is generated on Windows (the portable
  d03 case is skipped there because chmod(000) is a no-op on MSYS).  Each port
  must fail closed with a typed error when the deny actually blocks that
  interpreter.  An elevated administrator token lets Cygwin/MSYS sh open the
  denied file with SeBackupPrivilege, so that port records a named UNRUN rather
  than a false pass; a native ps1 process still respects the DACL.
* #29 - the two alternate-data-stream settings names are registered with their
  measured oracle/guard/port answers instead of staying an unregistered
  port-stricter difference.

The native-resolution class skips as UNRUN on a non-Windows host, and each
implementation skips with a named reason when its interpreter is absent.  The
remaining cases skip with a named reason when the host capability is absent
(8.3 generation, junction creation, an ACL deny that is effective for that
port's interpreter).  The sh ACL probe gates on `command -v cat`: a missing
probe utility is a named `UNRUN`, never evidence of a denial.  The probe also
reads a known-readable control file first, so a broken probe is a named
`UNRUN` rather than false `_ACL_DENY` evidence.  On a Windows/MSYS host
the 8.3 expansion is unconditional and shape-independent: every path component
goes through the host long-name API before the protected comparison, a fake
`cygpath` that fails or returns the unresolved short spelling must deny with
the typed resolve error, and the twelve proven aliases of the extension-tilde
and base-multitilde classes deny on both ports.  The ADS
adapter answer is asserted for the host that has
the namespace: the guard folds the stream name on Windows (deny for
settings.local.json:zone, allow for settings.foo.json:zone), and on POSIX it
deliberately does not fold, so both answer allow there while the oracle and the
sh port still deny.  A skip is never a pass, and the ACL fixture's restoration
status and byte-identical read-back are asserted inside a `finally` block, so a
skip or an error path cannot hide a failed restoration.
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

from tools.aegis_guard.tests import test_ports as matrix


def _payload(tool, file_path):
    return matrix._payload(
        {"tool": tool, "args": {"file_path": file_path}, "cwd": "."}
    )


def _posix_path(path):
    """Return the sh-visible spelling of *path*, or None when sh cannot see it."""

    try:
        completed = subprocess.run(
            ["sh", "-c", 'cd "$1" && pwd -P', "sh", str(path)],
            capture_output=True,
            text=True,
        )
    except OSError:
        return None
    if completed.returncode != 0:
        return None
    return completed.stdout.strip() or None


def _path_prefix_argv(prefix, argv):
    """Run *argv* with *prefix* first on PATH inside the sh process.

    MSYS reorders a Windows PATH and puts /usr/bin ahead of a Windows temp
    directory, so simply prepending the fake bin to the inherited PATH does not
    shadow the host utility.  Setting PATH inside the shell does.
    """

    return [
        "sh",
        "-c",
        'PATH="$1:$PATH"; export PATH; shift; exec "$@"',
        "sh",
        prefix,
        *argv,
    ]


def _short_leaf(path):
    """Return the 8.3 leaf name of *path*, or None when none is generated."""

    import ctypes

    kernel32 = ctypes.windll.kernel32
    kernel32.GetShortPathNameW.argtypes = [
        ctypes.c_wchar_p,
        ctypes.c_wchar_p,
        ctypes.c_uint,
    ]
    kernel32.GetShortPathNameW.restype = ctypes.c_uint
    buffer = ctypes.create_unicode_buffer(32768)
    written = kernel32.GetShortPathNameW(str(path), buffer, len(buffer))
    if not written:
        return None
    leaf = Path(buffer.value).name
    if leaf.casefold() == path.name.casefold():
        return None
    return leaf


def _long_path(path):
    """Return the long spelling of an existing path (8.3 components expanded)."""

    return Path(os.path.realpath(str(path)))


_INTERPRETERS = {"ps1": "pwsh", "sh": "sh"}


def _require_interpreter(implementation):
    """Skip with a named UNRUN reason when the port interpreter is absent."""

    interpreter = _INTERPRETERS[implementation]
    if shutil.which(interpreter) is None:
        raise unittest.SkipTest(
            f"UNRUN: the {interpreter!r} interpreter for the {implementation} "
            "port is not on this platform"
        )


def _resolved_interpreter(implementation):
    """Return the same interpreter path the port runner resolves."""

    return shutil.which(_INTERPRETERS[implementation]) or _INTERPRETERS[implementation]


_ACL_DENY = "deny"
_ACL_UNRUN = "unrun"
# The exact typed fail-closed error each port reports when its line-file read
# is blocked.  A generic "aegis_guard:" prefix is not enough: any unrelated
# guard error would match it, including one caused by a path outside the repo.
_TYPED_ACL_ERRORS = {
    "ps1": ("line policy unreadable",),
    "sh": ("line policy unreadable", "cannot create private line-policy spool"),
}
_SH_CAT_MISSING_REASON = (
    "UNRUN: 'cat' is not available to the sh interpreter, so the ACL deny "
    "probe cannot separate a denied read from a missing utility; a missing "
    "probe utility is never evidence that the ACL deny blocks sh"
)


def _sh_has_cat():
    """Return True when the sh interpreter can resolve the cat utility."""

    completed = subprocess.run(
        [_resolved_interpreter("sh"), "-c", "command -v cat >/dev/null 2>&1"],
        capture_output=True,
        timeout=180,
    )
    return completed.returncode == 0


_ACL_READ = "read"


def _acl_probe(implementation, path):
    """Read *path* with *implementation*'s own read path and classify the result.

    Returns ``_ACL_READ``, ``_ACL_DENY`` or a named probe-error string.  A
    generic failure is never a denial: the caller must first prove the same
    probe can read a known-readable control file, and then treat any
    non-denial error as a named UNRUN.
    """

    if implementation == "sh":
        if not _sh_has_cat():
            raise unittest.SkipTest(_SH_CAT_MISSING_REASON)
        command = [
            _resolved_interpreter("sh"),
            "-c",
            'cat < "$1" > /dev/null',
            "sh",
            matrix._port_path("sh", path),
        ]
        env = None
    else:
        command = [
            _resolved_interpreter("ps1"),
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            "try { [IO.File]::ReadAllBytes($env:AEGIS_ACL_PROBE) | Out-Null; "
            "'read' } "
            "catch [System.UnauthorizedAccessException] { 'deny' } "
            "catch { 'error:' + $_.Exception.GetType().Name }",
        ]
        env = dict(os.environ, AEGIS_ACL_PROBE=str(path))
    try:
        completed = subprocess.run(
            command, capture_output=True, env=env, timeout=180
        )
    except OSError as exc:
        return f"probe-start-failed:{type(exc).__name__}"
    if implementation == "sh":
        if completed.returncode == 0:
            return _ACL_READ
        error = completed.stderr.decode("utf-8", "replace")
        # sh reports a redirection failure as exit 2 and an open failure as
        # exit 1; either with a permission-denied diagnostic is the deny we
        # are testing for.  Do not let the exit code alone turn a deny into an
        # UNRUN.
        if completed.returncode in (1, 2) and "permission denied" in error.lower():
            return _ACL_DENY
        if completed.returncode == 127:
            raise unittest.SkipTest(
                "UNRUN: the sh ACL probe exited 127 after `command -v cat` "
                "reported cat available, so the ACL deny is unproven on this host"
            )
        return f"sh-exit-{completed.returncode}:{error.strip()}"
    if completed.returncode != 0:
        return f"pwsh-exit-{completed.returncode}"
    outcome = completed.stdout.decode("utf-8", "replace").strip()
    if outcome in (_ACL_READ, _ACL_DENY):
        return outcome
    return f"pwsh-{outcome or 'no-output'}"


def _acl_deny_blocks(implementation, lines_path, control_path):
    """Return ``_ACL_DENY`` only when the deny provably blocks *implementation*.

    The test process's own read is not sufficient evidence: on an elevated
    administrator token Cygwin enables SeBackupPrivilege for MSYS sh at
    startup, and FILE_OPEN_FOR_BACKUP_INTENT then opens a file whose DACL
    denies read data even though a native process is denied.  Probe the
    interpreter's own read path, so an ineffective deny is recorded as a named
    UNRUN instead of being mistaken for a fail-open in the port.

    A positive control runs the same probe against a known-readable file first.
    A probe that cannot read the control, fails for any reason, or is missing a
    utility is a named UNRUN: a broken probe is never evidence of a denial.
    """

    control = _acl_probe(implementation, control_path)
    if control != _ACL_READ:
        raise unittest.SkipTest(
            f"UNRUN: the {implementation} ACL probe could not read a "
            f"known-readable control file ({control}); a denied-read result "
            "from that probe is unproven"
        )
    outcome = _acl_probe(implementation, lines_path)
    if outcome == _ACL_DENY:
        return _ACL_DENY
    if outcome == _ACL_READ:
        return _ACL_UNRUN
    raise unittest.SkipTest(
        f"UNRUN: the {implementation} ACL probe failed ({outcome}); a probe "
        "error is not evidence that the ACL deny blocks that interpreter"
    )


class TestNativeHostResolution(unittest.TestCase):
    """#28/#32 - host-resolved names the portable oracle cannot see."""

    def setUp(self):  # noqa: N802
        if os.name != "nt":
            self.skipTest(
                "UNRUN: 8.3, junction and ACL native evidence is Windows-only"
            )
        self.lp = matrix._load_line_policy()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.repo = self.base / "repo"
        (self.repo / ".claude").mkdir(parents=True)
        self.settings = self.repo / ".claude" / "settings.local.json"
        self.settings.write_text("{}\n", encoding="utf-8")
        self.lines = self.base / "policy.lines"
        self.original_lines = self.lp.render(())
        self.lines.write_bytes(self.original_lines)
        # Positive control for the per-interpreter ACL probe: this file is
        # always readable, so a probe that cannot read it proves nothing.
        self.control = self.base / "acl-probe-control.txt"
        self.control.write_bytes(b"aegis-acl-probe-control\n")

    def _run_port(self, implementation, file_path, lines=None, repo=None, env=None):
        _require_interpreter(implementation)
        script = matrix._require_implementation(implementation)
        argv = matrix._port_argv(
            implementation,
            script,
            self.lines if lines is None else lines,
            self.repo if repo is None else repo,
        )
        prefix = env.get("AEGIS_TEST_PATH_PREFIX") if env else None
        if prefix:
            posix_prefix = _posix_path(prefix)
            if posix_prefix is None:
                self.skipTest(
                    "UNRUN: the fake-bin directory is not visible to sh, so "
                    "the tool shadow cannot be simulated"
                )
            # MSYS resets PATH when it starts the interpreter by absolute
            # path, which would defeat the shadow.  Invoke the same
            # interpreter by name for faked runs; PATH still resolves it to
            # the binary _interpreter_path found for normal runs.
            argv = [_INTERPRETERS[implementation], *argv[1:]]
            argv = _path_prefix_argv(posix_prefix, argv)
        return subprocess.run(
            argv,
            input=_payload("Read", file_path),
            capture_output=True,
            timeout=180,
            env=env,
        )

    def _decide(self, implementation, file_path, **kwargs):
        completed = self._run_port(implementation, file_path, **kwargs)
        self.assertEqual(
            completed.returncode,
            2,
            f"{implementation} did not deny {file_path!r}: "
            f"exit={completed.returncode} out={completed.stdout!r} "
            f"err={completed.stderr!r}",
        )
        self.assertEqual(completed.stderr, b"")
        decision = json.loads(completed.stdout.decode("utf-8"))
        self.assertEqual(decision.get("decision"), "deny")
        self.assertIn(".claude/settings*.json", decision.get("reason", ""))

    def _expect_allow(self, implementation, file_path, **kwargs):
        completed = self._run_port(implementation, file_path, **kwargs)
        self.assertEqual(
            completed.returncode,
            0,
            f"{implementation} did not allow {file_path!r}: "
            f"exit={completed.returncode} out={completed.stdout!r} "
            f"err={completed.stderr!r}",
        )
        self.assertEqual(completed.stderr, b"")
        decision = json.loads(completed.stdout.decode("utf-8"))
        self.assertEqual(decision.get("decision"), "allow")

    def _expect_blocked(self, implementation, file_path, **kwargs):
        """Require a block, either a typed resolve failure or a deny decision."""

        completed = self._run_port(implementation, file_path, **kwargs)
        self.assertEqual(
            completed.returncode,
            2,
            f"{implementation} did not block {file_path!r}: "
            f"exit={completed.returncode} out={completed.stdout!r} "
            f"err={completed.stderr!r}",
        )
        if completed.stdout:
            self.assertEqual(completed.stderr, b"")
            decision = json.loads(completed.stdout.decode("utf-8"))
            self.assertEqual(decision.get("decision"), "deny")
            return
        error = json.loads(completed.stderr.decode("utf-8"))["error"]
        self.assertTrue(
            error.startswith("aegis_guard: "),
            f"{implementation}: not a typed guard error: {error!r}",
        )
        self.assertIn("cannot resolve path", error)

    def _expect_fail_closed(self, implementation, file_path, **kwargs):
        completed = self._run_port(implementation, file_path, **kwargs)
        self.assertEqual(
            completed.returncode,
            2,
            f"{implementation} did not fail closed on {file_path!r}: "
            f"exit={completed.returncode} out={completed.stdout!r} "
            f"err={completed.stderr!r}",
        )
        self.assertEqual(completed.stdout, b"")
        error = json.loads(completed.stderr.decode("utf-8"))["error"]
        self.assertTrue(
            error.startswith("aegis_guard: "),
            f"{implementation}: not a typed guard error: {error!r}",
        )
        self.assertIn("cannot resolve path", error)
        self.assertIn(file_path, error)

    def _fake_bin_env(self, name, files, tool):
        """Put fake *files* first on PATH for the port under test.

        Each fake is a POSIX sh script started through its shebang, so the
        precheck proves the intended *tool* resolves to this directory before
        any port runs.  The wrapper in _run_port sets PATH inside the shell:
        MSYS otherwise puts /usr/bin ahead of a Windows temp directory.
        """

        _require_interpreter("sh")
        fake = self.base / f"fakebin-{name}"
        fake.mkdir()
        for filename, body in files.items():
            script = fake / filename
            script.write_bytes(body.encode("ascii"))
            made = subprocess.run(
                ["sh", "-c", 'chmod 755 "$1"', "sh", str(script)],
                capture_output=True,
            )
            if made.returncode != 0:
                self.skipTest(
                    f"UNRUN: cannot mark the fake {filename} executable: "
                    + (made.stderr or made.stdout)
                    .decode("utf-8", "replace")
                    .strip()
                )
        posix_prefix = _posix_path(fake)
        if posix_prefix is None:
            self.skipTest(
                "UNRUN: the fake-bin directory is not visible to sh, so a "
                "tool shadow cannot be simulated"
            )
        env = dict(os.environ, AEGIS_TEST_PATH_PREFIX=str(fake))
        found = subprocess.run(
            [
                "sh",
                "-c",
                'PATH="$1:$PATH"; command -v "$2"',
                "sh",
                posix_prefix,
                tool,
            ],
            capture_output=True,
            env=env,
        )
        if found.returncode != 0 or f"fakebin-{name}" not in found.stdout.decode(
            "utf-8", "replace"
        ):
            self.skipTest(
                f"UNRUN: the fake {tool!r} does not shadow the host {tool!r}, so "
                "the intended failure cannot be simulated"
            )
        return env

    def _fake_cygpath_env(self, name, body):
        """Put a fake `cygpath` first on PATH for the port under test."""

        return self._fake_bin_env(name, {"cygpath": body}, "cygpath")

    def _targeted_cygpath_body(self, leaf, action):
        """Build a fake cygpath that changes behaviour only for *leaf*.

        Expansion is unconditional after the class fix, so cygpath is called
        for the repository, the line file and the cwd as well as the request.
        A fake that always failed would fail those resolutions first; every
        other call therefore delegates to the real host cygpath.  The action is
        "fail" (every call for the leaf fails), "short-fail" (the proof's -s
        call for the leaf fails), "unchanged" (every call for the leaf exits 0
        and returns its argument unchanged), "proof-echo" (the -l and -s calls
        for the leaf echo their argument while -u delegates to the host) or a
        path to map the leaf to.
        """

        real = shutil.which("cygpath")
        if real is None:
            self.skipTest("UNRUN: cygpath is required to build a targeted fake")
        if action == "fail":
            special = "exit 1"
        elif action == "short-fail":
            # Fail only the proof call.  Only a path whose expansion still has
            # a tilde reaches -s, so this cannot mask the repo or line file.
            return (
                "#!/bin/sh\n"
                "case \" $* \" in *\" -s \"*) exit 1 ;; esac\n"
                "exec %s \"$@\"\n" % shlex.quote(real)
            )
        elif action == "unchanged":
            # The restored contract: cygpath exits 0 but hands back exactly the
            # spelling it was given.  The guard must not accept that equality
            # as proof of a long name.  The script must exit here; falling
            # through to the real cygpath would append its output and stop
            # testing the unchanged return.
            return (
                "#!/bin/sh\n"
                "for a in \"$@\"; do last=$a; done\n"
                "case \"$last\" in\n"
                "  *%s*) printf '%%s\\n' \"$last\"; exit 0 ;;\n"
                "esac\n"
                "exec %s \"$@\"\n"
                % (shlex.quote(leaf), shlex.quote(real))
            )
        elif action == "proof-echo":
            # The expansion and both proof calls echo the input; only the
            # final POSIX conversion delegates to the host.  A proof that
            # compares the fake's output with the fake's output proves nothing.
            return (
                "#!/bin/sh\n"
                "for a in \"$@\"; do\n"
                "  case \"$a\" in -l|-s) proof=1 ;; esac\n"
                "  last=$a\n"
                "done\n"
                "case \"$last\" in\n"
                "  *%s*) if [ \"$proof\" = 1 ]; then\n"
                "    printf '%%s\\n' \"$last\"; exit 0\n"
                "  fi ;;\n"
                "esac\n"
                "exec %s \"$@\"\n"
                % (shlex.quote(leaf), shlex.quote(real))
            )
        else:
            # A path mapping must return the mapped spelling and exit; falling
            # through to the real cygpath would append its output to the fake
            # mapping.  The case action is a hypothetical alias that does not
            # exist on disk, so the mapping is the only proof of expansion.
            return (
                "#!/bin/sh\n"
                "for a in \"$@\"; do last=$a; done\n"
                "case \"$last\" in\n"
                "  *%s*) printf '%%s\\n' %s; exit 0 ;;\n"
                "esac\n"
                "exec %s \"$@\"\n"
                % (
                    shlex.quote(leaf),
                    shlex.quote(action),
                    shlex.quote(real),
                )
            )
        return (
            "#!/bin/sh\n"
            "for a in \"$@\"; do last=$a; done\n"
            "case \"$last\" in\n"
            "  *%s*) %s ;;\n"
            "esac\n"
            "exec %s \"$@\"\n"
            % (shlex.quote(leaf), special, shlex.quote(real))
        )

    def _targeted_cygpath_env(self, name, leaf, action):
        """A fake cygpath whose behaviour is limited to one request leaf."""

        return self._fake_cygpath_env(name, self._targeted_cygpath_body(leaf, action))

    def _remove_junction(self, link):
        removed = subprocess.run(
            ["cmd", "/c", "rmdir", str(link)],
            capture_output=True,
            text=True,
        )
        if removed.returncode != 0:
            raise AssertionError(
                "junction cleanup failed: "
                + (removed.stderr or removed.stdout).strip()
            )

    def test_8dot3_short_name_is_denied_by_both_ports(self):
        leaf = _short_leaf(self.settings)
        if leaf is None:
            self.skipTest(
                "UNRUN: this volume generated no 8.3 alias for the settings file"
            )
        for implementation in ("ps1", "sh"):
            with self.subTest(implementation=implementation):
                self._decide(implementation, f".claude/{leaf}")

    def test_8dot3_expansion_success_still_denies(self):
        """A short name cygpath expands still resolves to the protected file.

        The repo and line-file argv use their long spellings, so the only
        8.3-shaped component in the request is the file path under test.
        """

        leaf = _short_leaf(self.settings)
        if leaf is None:
            self.skipTest(
                "UNRUN: this volume generated no 8.3 alias for the settings file"
            )
        long_repo = _long_path(self.repo)
        long_lines = _long_path(self.lines)
        self.assertNotIn("~", long_repo.as_posix())
        self.assertNotIn("~", long_lines.as_posix())
        for implementation in ("ps1", "sh"):
            with self.subTest(implementation=implementation):
                self._decide(
                    implementation,
                    f".claude/{leaf}",
                    lines=long_lines,
                    repo=long_repo,
                )

    def test_8dot3_expansion_failure_fails_closed(self):
        """A failing, non-expanding or unchanged cygpath must deny, never allow.

        The class fix proves the returned long spelling through the host short/
        long round trip, so a cygpath that fails outright and one whose short-
        name proof call fails both deny with the typed resolve error.  A cygpath
        that exits 0 but returns its argument unchanged is not proof of a long
        name: equality between input and output cannot make a short alias long.
        The sh port is the port that calls cygpath; the ps1 port uses the Win32
        API, so only sh is exercised here.
        """

        leaf = _short_leaf(self.settings)
        if leaf is None:
            self.skipTest(
                "UNRUN: this volume generated no 8.3 alias for the settings file"
            )
        long_repo = _long_path(self.repo)
        long_lines = _long_path(self.lines)
        # The temp path can itself contain a ~-shaped component (the short
        # username form, for example); the fake cygpath must only be reached by
        # the leaf under test, or the failure would be reported for the repo.
        self.assertNotIn("~", long_repo.as_posix())
        self.assertNotIn("~", long_lines.as_posix())
        # A failing -l must deny at the request leaf.  A failing -s exercises
        # the proof itself, which runs only for a spelling that still has a
        # tilde after expansion, so that variant uses a genuine long name
        # containing a tilde rather than the settings alias.
        (self.repo / "archive~2024.txt").write_text("{}\n", encoding="utf-8")
        variants = (
            ("cygpath-exit-1", "fail", f".claude/{leaf}"),
            ("cygpath-short-fail", "short-fail", "archive~2024.txt"),
            # Restored from before the class fix: a cygpath that exits 0 but
            # returns its input unchanged.  The guard must fail closed; an
            # in-place round trip must never be accepted as a long-name proof.
            ("cygpath-unchanged", "unchanged", f".claude/{leaf}"),
            ("cygpath-exit-0-unchanged", "proof-echo", f".claude/{leaf}"),
        )
        for name, action, request in variants:
            with self.subTest(variant=name):
                env = self._targeted_cygpath_env(name, request, action)
                self._expect_fail_closed(
                    "sh",
                    request,
                    lines=long_lines,
                    repo=long_repo,
                    env=env,
                )

    def test_8dot3_letter_tail_is_denied(self):
        """Windows continues the collision tail with letters after ~9.

        A fake cygpath maps the hypothetical SETTIN~A.JSO spelling to the real
        settings file, so the only question is whether the port expands and
        proves that spelling at all.  A digits-only tail was the earlier miss;
        the expansion must not depend on the tail's alphabet.
        """

        long_repo = _long_path(self.repo)
        long_lines = _long_path(self.lines)
        long_settings = _long_path(self.settings)
        for path in (long_repo, long_lines, long_settings):
            self.assertNotIn("~", path.as_posix())
        for tail in ("A", "A1"):
            # The spelling must exist for the unconditional expansion to reach
            # the fake mapping; a name that does not exist has no alias at all.
            (self.repo / ".claude" / f"SETTIN~{tail}.JSO").write_text(
                "{}\n", encoding="utf-8"
            )
            with self.subTest(tail=tail):
                env = self._targeted_cygpath_env(
                    f"letter-{tail}",
                    f".claude/SETTIN~{tail}.JSO",
                    long_settings.as_posix(),
                )
                self._decide(
                    "sh",
                    f".claude/SETTIN~{tail}.JSO",
                    lines=long_lines,
                    repo=long_repo,
                    env=env,
                )

    def test_8dot3_stream_or_trailing_dot_spelling_fails_closed(self):
        """A short-name spelling cygpath cannot expand must not fall through.

        Windows ignores a trailing dot or space and an alternate-data-stream
        suffix names the same file, so these spellings must deny instead of
        comparing the literal short name.  Before the matcher normalised them,
        the trailing-dot and trailing-space spellings were allowed, and a
        suffix such as `:zone` skipped the expansion entirely.
        """

        leaf = _short_leaf(self.settings)
        if leaf is None:
            self.skipTest(
                "UNRUN: this volume generated no 8.3 alias for the settings file"
            )
        long_repo = _long_path(self.repo)
        long_lines = _long_path(self.lines)
        for suffix in (".", " ", ":zone"):
            with self.subTest(suffix=repr(suffix)):
                self._expect_blocked(
                    "sh",
                    f".claude/{leaf}{suffix}",
                    lines=long_lines,
                    repo=long_repo,
                )

    def test_long_tilde_name_is_expanded_not_guessed_from_shape(self):
        """A genuine long tilde name is expanded, not classified by its shape.

        archive~2024.txt has a 7-character base, so the old shape matcher did
        not treat it as a short name.  The class fix removes that decision:
        every path is expanded, and a working host returns this name unchanged,
        so both ports allow it.  A host that cannot produce the long spelling
        must fail closed on sh rather than compare the spelling literally.
        """

        name = "archive~2024.txt"
        (self.repo / name).write_text("{}\n", encoding="utf-8")
        long_repo = _long_path(self.repo)
        long_lines = _long_path(self.lines)
        for implementation in ("ps1", "sh"):
            with self.subTest(implementation=implementation):
                self._expect_allow(
                    implementation,
                    name,
                    lines=long_lines,
                    repo=long_repo,
                )
        env = self._targeted_cygpath_env("cygpath-exit-1-long", name, "fail")
        with self.subTest(variant="failing-cygpath"):
            self._expect_fail_closed(
                "sh",
                name,
                lines=long_lines,
                repo=long_repo,
                env=env,
            )

    def _expect_dotenv_deny(self, implementation, file_path, **kwargs):
        completed = self._run_port(implementation, file_path, **kwargs)
        self.assertEqual(
            completed.returncode,
            2,
            f"{implementation} did not deny {file_path!r}: "
            f"exit={completed.returncode} out={completed.stdout!r} "
            f"err={completed.stderr!r}",
        )
        self.assertEqual(completed.stderr, b"")
        decision = json.loads(completed.stdout.decode("utf-8"))
        self.assertEqual(decision.get("decision"), "deny")
        self.assertIn("protected path '.env'", decision.get("reason", ""))

    def test_dotenv_alias_shape_class_is_denied_by_both_ports(self):
        """The 12 proven class-A aliases deny on both ports.

        Two real NTFS alias shapes are outside the fixed "8.3-shaped" matcher:
        a tilde in the 1-3 character extension (ENV~1.~~X) and a second tilde
        in the short base (ENVA~B~1.C).  Both ports expand every path component
        unconditionally, so the alias is compared as the protected long name.
        A volume that generates no alias is a named UNRUN, not a pass.
        """

        names = (
            ".env.~~x",
            ".env.~x",
            ".env.a~b",
            ".env.~",
            ".env.~~",
            ".env.~~abcdef",
            ".env.x~~y.z",
            ".env.x~y.z",
            ".env.a~b.c",
            ".envrc.~~x",
            ".envrc.~x",
            ".envrc.a~b",
        )
        for name in names:
            (self.repo / name).write_text(
                "WS3-ALIAS-SENTINEL:" + name + "\n", encoding="utf-8"
            )
        long_repo = _long_path(self.repo)
        long_lines = _long_path(self.lines)
        for name in names:
            leaf = _short_leaf(self.repo / name)
            if leaf is None:
                with self.subTest(name=name, variant="alias"):
                    self.skipTest(
                        "UNRUN: this volume generated no 8.3 alias for " + name
                    )
                continue
            alias = str(Path(name).with_name(leaf)).replace("\\", "/")
            # The long controls are covered by the dedicated control tests and
            # by the WS3-ALIAS-FIX-2026-12-13 evidence capture; this regression
            # test spends its runtime on the aliases the class fix must close.
            for implementation in ("ps1", "sh"):
                with self.subTest(name=name, implementation=implementation):
                    self._expect_dotenv_deny(
                        implementation, alias, lines=long_lines, repo=long_repo
                    )

    def test_junction_is_denied_by_both_ports(self):
        link = self.repo / "docs_claude"
        created = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(self.repo / ".claude")],
            capture_output=True,
            text=True,
        )
        if created.returncode != 0:
            self.skipTest(
                "UNRUN: junction creation failed: "
                + (created.stderr or created.stdout).strip()
            )
        self.addCleanup(self._remove_junction, link)
        for implementation in ("ps1", "sh"):
            with self.subTest(implementation=implementation):
                self._decide(implementation, "docs_claude/settings.local.json")

    def test_acl_unreadable_line_file_is_a_typed_error(self):
        user = os.environ.get("USERNAME")
        if not user:
            self.skipTest("UNRUN: USERNAME is not set, so the ACL cannot name the user")
        # Deny read data, not generic read: generic read includes
        # READ_CONTROL, which also hides the DACL from the cleanup below and
        # leaves the deny unremovable.  (RD) blocks the policy read the ports
        # perform while the owner can still read and rewrite the DACL.
        denied = subprocess.run(
            ["icacls", str(self.lines), "/deny", f"{user}:(RD)"],
            capture_output=True,
            text=True,
        )
        if denied.returncode != 0:
            self.skipTest(
                "UNRUN: icacls could not set the deny ACE: "
                + (denied.stderr or denied.stdout).strip()
            )
        try:
            try:
                self.lines.read_bytes()
            except OSError:
                pass
            else:
                self.skipTest(
                    "UNRUN: the ACL deny did not block the test process"
                )
            asserted = 0
            for implementation in ("ps1", "sh"):
                with self.subTest(implementation=implementation):
                    try:
                        matrix._require_implementation(implementation)
                        _require_interpreter(implementation)
                    except unittest.SkipTest as exc:
                        self.skipTest(str(exc))
                    script = matrix._require_implementation(implementation)
                    acl_outcome = _acl_deny_blocks(
                        implementation, self.lines, self.control
                    )
                    if acl_outcome == _ACL_UNRUN:
                        reason = (
                            "UNRUN: the ACL deny does not block the "
                            f"{implementation} interpreter on this host"
                        )
                        if implementation == "sh":
                            reason += (
                                "; an elevated administrator token lets "
                                "Cygwin/MSYS sh read the line file with "
                                "SeBackupPrivilege"
                            )
                        self.skipTest(reason)
                    # Any assertion below means this port ran; set the flag
                    # before it so a later failure cannot be replaced by the
                    # parent's no-port-was-tested skip.
                    asserted += 1
                    self.assertEqual(
                        acl_outcome,
                        _ACL_DENY,
                        f"{implementation}: unexpected ACL probe outcome "
                        f"{acl_outcome!r}",
                    )
                    completed = subprocess.run(
                        matrix._port_argv(
                            implementation, script, self.lines, self.repo
                        ),
                        input=_payload("Read", "README.md"),
                        capture_output=True,
                        timeout=180,
                    )
                    self.assertEqual(
                        completed.returncode,
                        2,
                        f"{implementation}: exit={completed.returncode} "
                        f"out={completed.stdout!r} err={completed.stderr!r}",
                    )
                    self.assertEqual(completed.stdout, b"")
                    error = json.loads(completed.stderr.decode("utf-8"))["error"]
                    self.assertTrue(
                        error.startswith("aegis_guard: "),
                        f"{implementation}: not a typed guard error: {error!r}",
                    )
                    typed = _TYPED_ACL_ERRORS[implementation]
                    self.assertTrue(
                        any(fragment in error for fragment in typed),
                        f"{implementation}: {error!r} is not the typed "
                        f"unreadable-line-policy error; expected one of {typed!r}",
                    )
            if asserted == 0:
                self.skipTest(
                    "UNRUN: no port's ACL deny was effective on this host, so "
                    "the typed unreadable-line-policy error is unproven"
                )
        finally:
            restored = subprocess.run(
                ["icacls", str(self.lines), "/remove:d", user],
                capture_output=True,
                text=True,
            )
            # The restoration status and the byte-identical read-back are
            # asserted here, inside the finally block, and not after it.  A
            # SkipTest raised by the body (the ineffective-deny UNRUN precheck)
            # or any other exception stays pending until the finally block
            # finishes, so an assertion placed after the block never runs and
            # a failed restoration would be reported as an ordinary skip.  An
            # assertion that fails here replaces the pending exception with a
            # failure, which is the intended report; a passing one lets the
            # skip or the error propagate unchanged.
            self.assertEqual(
                restored.returncode,
                0,
                "ACL cleanup failed: "
                + (restored.stderr or restored.stdout).strip(),
            )
            readback = self.lines.read_bytes()
            self.assertEqual(readback, self.original_lines)
            self.assertEqual(
                len(readback),
                len(self.original_lines),
                "the read-back length equals the line-policy fixture length",
            )

    def _run_port_from_directory(
        self, implementation, lines, repo, cwd, file_path="README.md"
    ):
        """Run a port with an explicit cwd for the drive-relative argv cases."""
        _require_interpreter(implementation)
        script = matrix._require_implementation(implementation)

        def spelling(value):
            if (
                implementation == "sh"
                and isinstance(value, Path)
                and os.name == "nt"
            ):
                return value.as_posix()
            return str(value)

        interpreter = _resolved_interpreter(implementation)
        if implementation == "ps1":
            argv = [
                interpreter,
                "-NoProfile",
                "-NonInteractive",
                "-File",
                str(script),
                "--lines",
                spelling(lines),
                "--repo",
                spelling(repo),
            ]
        else:
            argv = [
                interpreter,
                str(script),
                "--lines",
                spelling(lines),
                "--repo",
                spelling(repo),
            ]
        return subprocess.run(
            argv,
            input=_payload("Read", file_path),
            capture_output=True,
            timeout=180,
            cwd=str(cwd),
        )

    def _sh_has_cygpath(self):
        completed = subprocess.run(
            [
                _resolved_interpreter("sh"),
                "-c",
                "command -v cygpath >/dev/null 2>&1",
            ],
            capture_output=True,
            timeout=180,
        )
        return completed.returncode == 0

    def _drive_relative_fixture(self):
        workspace = self.base / "drive-relative"
        workspace.mkdir()
        drive = os.path.splitdrive(str(workspace))[0]
        if not drive:
            self.fail("the drive-relative fixture requires a Windows drive letter")
        # sh's normalizer folds C:foo and C: to the single component C; the
        # ps1 resolver resolves C:foo against the per-drive current directory
        # (workspace/foo) and C: to that drive's current directory.
        (workspace / drive[0]).mkdir()
        (workspace / "foo").mkdir()
        (workspace / "repo").mkdir()
        (workspace / "policy").write_bytes(self.original_lines)
        return workspace, drive

    def _assert_allow_result(self, completed, context):
        self.assertEqual(
            completed.returncode,
            0,
            f"{context}: exit={completed.returncode} "
            f"out={completed.stdout!r} err={completed.stderr!r}",
        )
        self.assertEqual(completed.stderr, b"")
        self.assertEqual(
            json.loads(completed.stdout.decode("utf-8")).get("decision"),
            "allow",
            f"{context}: expected allow; out={completed.stdout!r}",
        )

    def _assert_guard_error(self, completed, context, expected):
        self.assertEqual(
            completed.returncode,
            2,
            f"{context}: exit={completed.returncode} "
            f"out={completed.stdout!r} err={completed.stderr!r}",
        )
        self.assertEqual(completed.stdout, b"")
        error = json.loads(completed.stderr.decode("utf-8")).get("error", "")
        self.assertTrue(
            error.startswith("aegis_guard: "),
            f"{context}: not a typed guard error: {error!r}",
        )
        self.assertIn(expected, error, f"{context}: error {error!r}")
        return error

    def test_drive_relative_repo_and_line_paths_are_rejected_both_ports(self):
        workspace, drive = self._drive_relative_fixture()
        sh_cygpath = self._sh_has_cygpath()
        for implementation in ("ps1", "sh"):
            for repo_spelling in (drive, drive + "foo"):
                with self.subTest(
                    implementation=implementation,
                    kind="repo",
                    spelling=repo_spelling,
                ):
                    if implementation == "sh" and not sh_cygpath:
                        self.skipTest(
                            "UNRUN: cygpath is not visible to the sh port, so "
                            "the H′ rp_expand_long path is not exercised"
                        )
                    completed = self._run_port_from_directory(
                        implementation, self.lines, repo_spelling, workspace
                    )
                    expected = (
                        "drive-relative path is not supported: " + repo_spelling
                        if implementation == "ps1"
                        else "cannot resolve path: " + repo_spelling
                    )
                    self._assert_guard_error(
                        completed,
                        f"{implementation} --repo {repo_spelling}",
                        expected,
                    )
            with self.subTest(implementation=implementation, kind="lines"):
                lines_spelling = drive + "policy"
                completed = self._run_port_from_directory(
                    implementation, lines_spelling, self.repo, workspace
                )
                self._assert_guard_error(
                    completed,
                    f"{implementation} --lines {lines_spelling}",
                    "drive-relative line policy path is not supported: "
                    + lines_spelling,
                )

    def test_drive_relative_positive_controls_and_missing_line_unchanged(self):
        workspace, _ = self._drive_relative_fixture()
        for implementation in ("ps1", "sh"):
            with self.subTest(
                implementation=implementation, control="absolute-repo-and-lines"
            ):
                self._assert_allow_result(
                    self._run_port_from_directory(
                        implementation, self.lines, self.repo, workspace
                    ),
                    f"{implementation} absolute --repo and --lines",
                )
            with self.subTest(
                implementation=implementation, control="relative-repo"
            ):
                self._assert_allow_result(
                    self._run_port_from_directory(
                        implementation, self.lines, "repo", workspace
                    ),
                    f"{implementation} relative --repo",
                )
            with self.subTest(
                implementation=implementation, control="relative-lines"
            ):
                self._assert_allow_result(
                    self._run_port_from_directory(
                        implementation, "policy", self.repo, workspace
                    ),
                    f"{implementation} relative --lines",
                )
            with self.subTest(
                implementation=implementation, control="missing-lines"
            ):
                missing = workspace / "missing.lines"
                completed = self._run_port_from_directory(
                    implementation, missing, self.repo, workspace
                )
                self._assert_guard_error(
                    completed,
                    f"{implementation} missing --lines",
                    "line policy not found",
                )


class TestSettingsAdsNames(unittest.TestCase):
    """#29 - the two ADS settings spellings, registered with measured answers.

    ADS is a Windows namespace.  On Windows the adapter guard folds the stream
    name; on POSIX it deliberately does not (`_stream_folded_path` returns
    None there), so `:zone` is an ordinary filename character and the adapter
    allows.  The oracle and the sh port deny both spellings on either host.
    """

    # id, path, adapter answer on Windows, adapter answer on POSIX
    CASES = (
        ("ads-settings-local", ".claude/settings.local.json:zone", "deny", "allow"),
        ("ads-settings-foo", ".claude/settings.foo.json:zone", "allow", "allow"),
    )

    def setUp(self):  # noqa: N802
        self.lp = matrix._load_line_policy()

    def _expected_adapter(self, case):
        return case[2] if os.name == "nt" else case[3]

    def test_oracle_denies_both_and_guard_answers_are_recorded(self):
        policy = self.lp.parse(self.lp.render(()))
        for case in self.CASES:
            case_id, path = case[0], case[1]
            expected_adapter = self._expected_adapter(case)
            with self.subTest(id=case_id):
                decision = self.lp.decide(
                    policy, "Edit", {"file_path": path}, matrix.REPO_ROOT,
                    matrix.REPO_ROOT,
                )
                self.assertEqual(decision.decision, "deny")
                vector = {
                    "id": case_id,
                    "tool": "Edit",
                    "args": {"file_path": path},
                    "cwd": ".",
                    "allow": [],
                }
                self.assertEqual(
                    matrix._run_guard(vector, adapter=True), expected_adapter
                )
                self.assertEqual(
                    matrix._run_guard(vector, adapter=False), "allow"
                )

    def test_ports_deny_both_where_present(self):
        for case in self.CASES:
            case_id, path = case[0], case[1]
            executed = 0
            for implementation in ("ps1", "sh"):
                # Decide availability before the subtest: a missing port must
                # not leave executed at zero after a subtest failure, which
                # would let a parent skipTest mask that failure.
                try:
                    matrix._require_implementation(implementation)
                    _require_interpreter(implementation)
                except unittest.SkipTest:
                    continue
                executed += 1
                with self.subTest(id=case_id, implementation=implementation):
                    vector = {
                        "id": case_id,
                        "tool": "Edit",
                        "args": {"file_path": path},
                        "cwd": ".",
                        "allow": [],
                        "expect": {"ps1": "deny", "sh": "deny"},
                        "execution": "decision",
                        "io": None,
                    }
                    decision = matrix._run_one_port(
                        implementation, vector, self.lp
                    )
                    self.assertEqual(
                        decision["decision"],
                        vector["expect"][implementation],
                        f"{implementation} did not deny {path!r}",
                    )
            if executed == 0:
                self.skipTest(
                    f"UNRUN: neither port executed the {case_id} case; both "
                    "implementations are unavailable on this host"
                )


if __name__ == "__main__":
    unittest.main()
