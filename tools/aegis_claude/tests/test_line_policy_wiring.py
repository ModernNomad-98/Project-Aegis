"""Stage C phase C3: install/doctor wiring to the generated line policy.

These tests are the adapter-side companion to the C2 line-policy module:

* install renders the line file beside the JSON policy, reads it back, parses
  it and compares the projection to the JSON (write/readback);
* an absent line file is information only when the policy projects no bash
  entries; a missing non-empty projection is a doctor failure;
* an unprojectable or invalid policy warns, removes any stale line file,
  leaves the JSON and settings alone and exits 0, but a removal failure exits
  1 and leaves the stale file because it would keep old allow rules active;
* a line file that parses but differs from the projection is pair drift, named
  in both directions by doctor, including a comment-only edit whose parsed
  tuple is identical;
* a policy path ending in ``.lines``, including a Win32 trailing-dot or
  trailing-space alias, is refused as a usage error (exit 2) before any write,
  so the policy is never overwritten or unlinked;
* install never calls the guard's policy loader (the adapter's own checks are
  the install contract, so V7/V9/V10 stay out of the install path).

The tests are black-box where behaviour is observable and static where the
contract is an import boundary.
"""

from __future__ import annotations

import ast
import os
import subprocess
import sys
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from test_aegis_claude import AdapterTestCase, read_json, run_cli, write_json

from tools.aegis_claude import cli
from tools.aegis_guard import line_policy


class LinePolicyWiringTestCase(AdapterTestCase):
    """Shared fixtures for the install/doctor line-policy tests."""

    def line_path(self) -> Path:
        return cli.line_policy_path(self.policy)

    def custom_policy(self, allow=()) -> dict:
        policy = cli.default_policy()
        policy["bash_allowlist"] = list(allow)
        return policy

    def install_policy(self, allow=()) -> tuple[int, str, str]:
        write_json(self.policy, self.custom_policy(allow))
        return self.install()

    def deny_line_unlink(self, line_path: Path):
        """Patch Path.unlink to fail only for *line_path*.

        Returned as a context manager so install sees a removal failure while
        every other unlink in the process still works.
        """

        from unittest import mock

        line_key = line_path.resolve()
        original_unlink = Path.unlink

        def deny(path: Path, *args, **kwargs) -> None:
            if path.resolve() == line_key:
                raise PermissionError(13, "Permission denied", str(path))
            original_unlink(path, *args, **kwargs)

        return mock.patch.object(Path, "unlink", deny)

    def deny_line_replace(self):
        """Patch os.replace to fail only for the generated line path."""

        from unittest import mock

        line_key = self.line_path().resolve()
        original_replace = os.replace

        def deny(source, destination) -> None:
            if Path(destination).resolve() == line_key:
                raise PermissionError(13, "Permission denied", str(destination))
            original_replace(source, destination)

        return mock.patch("tools.aegis_claude.cli.os.replace", deny)


class InstallLinePolicyTests(LinePolicyWiringTestCase):
    def test_install_writes_and_reads_back_the_projection(self) -> None:
        allow = ("npm run build", "ls -la", "caf\u00e9")
        write_json(self.policy, self.custom_policy(allow))
        policy_bytes = self.policy.read_bytes()

        code, _out, err = self.install()
        self.assertEqual(code, 0, err)

        line_path = self.line_path()
        self.assertTrue(line_path.is_file(), "line file was not written")
        data = line_path.read_bytes()
        self.assertEqual(data, line_policy.render(allow))
        parsed = line_policy.parse(data)
        self.assertEqual(parsed.allow_bash, allow)
        self.assertEqual(parsed.protected_paths, line_policy.PROTECTED_PATHS)
        self.assertEqual(parsed.sha256, line_policy.digest(data))
        self.assertEqual(self.policy.read_bytes(), policy_bytes)
        self.assertEqual(
            list(line_path.parent.glob(line_path.name + ".*.tmp")), []
        )

    def test_install_creates_the_default_projection(self) -> None:
        code, _out, err = self.install()
        self.assertEqual(code, 0, err)
        line_path = self.line_path()
        self.assertTrue(line_path.is_file())
        self.assertEqual(line_path.read_bytes(), line_policy.render(()))
        self.assertEqual(
            line_policy.parse(line_path.read_bytes()).allow_bash, ()
        )

    def test_install_regenerates_every_run(self) -> None:
        self.assertEqual(self.install_policy(("npm run build",))[0], 0)
        first = self.line_path().read_bytes()

        self.assertEqual(self.install()[0], 0)
        self.assertEqual(self.line_path().read_bytes(), first)

        # A hand-widened line file is replaced whole, not merely created.
        self.line_path().write_bytes(first + b"allow-bash rm -rf build\n")
        code, _out, err = self.install()
        self.assertEqual(code, 0, err)
        self.assertEqual(self.line_path().read_bytes(), first)

    def test_unprojectable_policy_warns_removes_stale_and_exits_zero(self) -> None:
        self.assertEqual(self.install_policy(("ls",))[0], 0)
        settings_before = self.settings.read_bytes()

        bad = self.custom_policy(("ls", "bad\nentry"))
        write_json(self.policy, bad)
        policy_before = self.policy.read_bytes()
        self.line_path().write_bytes(line_policy.render(("stale",)))

        code, _out, err = self.install()
        self.assertEqual(code, 0, err)
        self.assertFalse(self.line_path().exists(), "stale line file survived")
        self.assertEqual(self.policy.read_bytes(), policy_before)
        self.assertEqual(self.settings.read_bytes(), settings_before)
        self.assertIn("line policy not emitted", err)
        self.assertIn("entry 1", err)

    def test_readable_but_invalid_policy_removes_stale_and_exits_zero(self) -> None:
        self.assertEqual(self.install_policy(("ls",))[0], 0)
        self.line_path().write_bytes(line_policy.render(("stale",)))

        write_json(self.policy, {"schema": "not-aegis"})
        policy_before = self.policy.read_bytes()
        code, _out, err = self.install()
        self.assertEqual(code, 0, err)
        self.assertFalse(self.line_path().exists())
        self.assertEqual(self.policy.read_bytes(), policy_before)
        self.assertIn("line policy not emitted", err)
        self.assertIn("schema", err)

    def test_malformed_settings_still_removes_the_stale_line_file(self) -> None:
        self.assertEqual(self.install_policy(("ls",))[0], 0)
        line_path = self.line_path()
        line_path.write_bytes(line_policy.render(("stale",)))
        write_json(self.policy, {"schema": "not-aegis"})
        policy_before = self.policy.read_bytes()
        self.settings.write_bytes(b"{not json")
        settings_before = self.settings.read_bytes()

        code, _out, err = self.install()
        self.assertEqual(code, 1, err)
        self.assertIn("not valid JSON", err)
        self.assertFalse(
            os.path.lexists(line_path), "stale line file survived"
        )
        self.assertEqual(self.policy.read_bytes(), policy_before)
        self.assertEqual(self.settings.read_bytes(), settings_before)
        self.assertIn("line policy not emitted", err)

    def test_line_file_is_regenerated_before_malformed_settings_fail(
        self,
    ) -> None:
        self.assertEqual(self.install_policy(("ls",))[0], 0)
        write_json(self.policy, self.custom_policy(("ls", "pwd")))
        policy_before = self.policy.read_bytes()
        self.settings.write_bytes(b"{not json")
        settings_before = self.settings.read_bytes()

        code, _out, err = self.install()
        self.assertEqual(code, 1, err)
        self.assertIn("not valid JSON", err)
        self.assertEqual(
            self.line_path().read_bytes(),
            line_policy.render(("ls", "pwd")),
        )
        self.assertEqual(self.policy.read_bytes(), policy_before)
        self.assertEqual(self.settings.read_bytes(), settings_before)

    def test_line_write_failure_keeps_the_previous_line_file(self) -> None:
        self.assertEqual(self.install_policy(("ls",))[0], 0)
        line_path = self.line_path()
        line_before = line_path.read_bytes()
        # The new policy projects a different allow list. A failed write must
        # not delete the last known good projection; the pair is then visibly
        # drifted, so doctor cannot report a green install afterwards.
        write_json(self.policy, self.custom_policy(("ls", "pwd")))

        with self.deny_line_replace():
            code, _out, err = self.install()
        self.assertEqual(code, 1, err)
        # Read the previous projection before checking the message: the old
        # behaviour deleted this file, so this assertion is the data-loss pin.
        self.assertEqual(line_path.read_bytes(), line_before)
        self.assertIn("previous line file was left unchanged", err)
        self.assertEqual(
            list(line_path.parent.glob(line_path.name + ".*.tmp")), []
        )

        code, out, _err = self.doctor()
        self.assertEqual(code, 1, out)
        self.assertIn("line policy: pair drift", out)
        self.assertIn("entries only in the JSON: 'pwd'", out)

    def test_line_readback_failure_keeps_the_previous_line_file(self) -> None:
        from unittest import mock

        self.assertEqual(self.install_policy(("ls",))[0], 0)
        line_path = self.line_path()
        line_before = line_path.read_bytes()
        write_json(self.policy, self.custom_policy(("ls", "pwd")))

        original_read_bytes = Path.read_bytes

        def corrupt_temporary(path: Path) -> bytes:
            data = original_read_bytes(path)
            if path.name.startswith(line_path.name + ".") and path.name.endswith(
                ".tmp"
            ):
                return data + b"# read-back mismatch\n"
            return data

        with mock.patch.object(Path, "read_bytes", corrupt_temporary):
            code, _out, err = self.install()
        self.assertEqual(code, 1, err)
        # The previous projection is the last known good file; a read-back
        # failure must not replace or delete it before doctor sees the pair.
        self.assertEqual(line_path.read_bytes(), line_before)
        self.assertIn("read-back bytes differ", err)
        self.assertIn("any previous line file was left unchanged", err)
        self.assertEqual(
            list(line_path.parent.glob(line_path.name + ".*.tmp")), []
        )

    def test_line_parse_failure_keeps_the_previous_line_file(self) -> None:
        from unittest import mock

        self.assertEqual(self.install_policy(("ls",))[0], 0)
        line_path = self.line_path()
        line_before = line_path.read_bytes()
        write_json(self.policy, self.custom_policy(("ls", "pwd")))
        failure = line_policy.LinePolicyError(
            "G1", "forced parse failure", 1
        )

        with mock.patch.object(
            cli.line_policy, "parse", side_effect=failure
        ):
            code, _out, err = self.install()
        self.assertEqual(code, 1, err)
        self.assertEqual(line_path.read_bytes(), line_before)
        self.assertIn("read-back is not a valid line file", err)
        self.assertIn("any previous line file was left unchanged", err)
        self.assertEqual(
            list(line_path.parent.glob(line_path.name + ".*.tmp")), []
        )

    def test_install_does_not_apply_the_guard_only_checks(self) -> None:
        # V9 (denied_paths glob compilation) and V10 (required_session_files
        # normalisation) are guard loader checks. A policy the guard would
        # reject there still installs today, so it must still install here and
        # still project its bash allow list.
        policy = self.custom_policy(("ls",))
        policy["denied_paths"] = ["[z-a]"]
        policy["required_session_files"] = ["../outside"]
        write_json(self.policy, policy)
        policy_before = self.policy.read_bytes()

        code, _out, err = self.install()
        self.assertEqual(code, 0, err)
        self.assertEqual(self.policy.read_bytes(), policy_before)
        self.assertEqual(
            self.line_path().read_bytes(), line_policy.render(("ls",))
        )

    def test_unreadable_policy_exits_one_and_leaves_the_line_file(self) -> None:
        from unittest import mock

        self.assertEqual(self.install_policy(("ls",))[0], 0)
        line_before = self.line_path().read_bytes()
        original_read_bytes = Path.read_bytes

        policy_key = self.policy.resolve()

        def deny_policy_read(path: Path) -> bytes:
            if path.resolve() == policy_key:
                raise PermissionError(13, "Permission denied", str(path))
            return original_read_bytes(path)

        with mock.patch.object(Path, "read_bytes", deny_policy_read):
            code, _out, err = self.install()
        self.assertEqual(code, 1)
        self.assertIn("unreadable", err)
        self.assertEqual(self.line_path().read_bytes(), line_before)

    def test_probe_bytes_are_validated_without_a_second_policy_read(self) -> None:
        from unittest import mock

        self.assertEqual(self.install_policy(("ls",))[0], 0)
        policy_bytes = self.policy.read_bytes()
        policy_key = self.policy.resolve()
        original_read_bytes = Path.read_bytes
        policy_reads = 0

        def first_read_succeeds_then_denied(path: Path) -> bytes:
            nonlocal policy_reads
            if path.resolve() == policy_key:
                policy_reads += 1
                if policy_reads > 1:
                    raise PermissionError(13, "Permission denied", str(path))
                return policy_bytes
            return original_read_bytes(path)

        with mock.patch.object(Path, "read_bytes", first_read_succeeds_then_denied):
            code, _out, err = self.install()

        # The probe succeeded, so its bytes are what install validates. A
        # second read that fails must not be reclassified as a content
        # problem: doing that warns, removes the line file and exits 0.
        self.assertEqual(policy_reads, 1, "install re-read the policy after its probe")
        self.assertEqual(code, 0, err)
        self.assertNotIn("line policy not emitted", err)
        self.assertEqual(
            self.line_path().read_bytes(), line_policy.render(("ls",))
        )

    def test_unlink_failure_is_a_hard_failure_and_keeps_the_stale_file(
        self,
    ) -> None:
        self.adopt()
        self.assertEqual(self.install_policy(("ls",))[0], 0)
        line_path = self.line_path()
        write_json(self.policy, {"schema": "not-aegis"})
        policy_before = self.policy.read_bytes()

        with self.deny_line_unlink(line_path):
            code, _out, err = self.install()
        self.assertEqual(code, 1, err)
        self.assertTrue(line_path.is_file(), "the stale line file is gone")
        self.assertEqual(self.policy.read_bytes(), policy_before)
        self.assertIn("line policy not emitted", err)
        self.assertIn("could not remove stale line file", err)
        self.assertIn("Permission denied", err)

        code, out, _err = self.doctor()
        self.assertEqual(code, 1)
        self.assertIn("line policy: stale or unverifiable", out)
        self.assertIn(line_path.name, out)

    def test_unlink_success_still_exits_zero(self) -> None:
        self.adopt()
        self.assertEqual(self.install_policy(("ls",))[0], 0)
        line_path = self.line_path()
        write_json(self.policy, {"schema": "not-aegis"})
        policy_before = self.policy.read_bytes()

        code, _out, err = self.install()
        self.assertEqual(code, 0, err)
        self.assertFalse(line_path.exists(), "stale line file survived")
        self.assertEqual(self.policy.read_bytes(), policy_before)
        self.assertIn("line policy not emitted", err)
        self.assertNotIn("could not remove stale line file", err)

    def test_missing_line_module_warns_and_keeps_existing_line_file(
        self,
    ) -> None:
        from unittest import mock

        self.assertEqual(self.install_policy(("ls",))[0], 0)
        line_path = self.line_path()
        line_before = line_path.read_bytes()
        settings_before = self.settings.read_bytes()

        with mock.patch.object(cli, "line_policy", None), self.deny_line_unlink(
            line_path
        ):
            code, _out, err = self.install()
        self.assertEqual(code, 0, err)
        self.assertTrue(
            line_path.is_file(), "the existing line file was removed"
        )
        self.assertEqual(line_path.read_bytes(), line_before)
        self.assertEqual(self.settings.read_bytes(), settings_before)
        self.assertIn("the line policy module is unavailable", err)
        self.assertIn("left intact", err)
        self.assertNotIn("could not remove stale line file", err)

    def test_missing_line_module_keeps_the_n5_removal_failure_fatal(
        self,
    ) -> None:
        from unittest import mock

        self.assertEqual(self.install_policy(("ls",))[0], 0)
        line_path = self.line_path()
        write_json(self.policy, {"schema": "not-aegis"})
        policy_before = self.policy.read_bytes()

        with mock.patch.object(cli, "line_policy", None), self.deny_line_unlink(
            line_path
        ):
            code, _out, err = self.install()
        self.assertEqual(code, 1, err)
        self.assertTrue(line_path.is_file(), "the stale line file is gone")
        self.assertEqual(self.policy.read_bytes(), policy_before)
        self.assertIn("line policy not emitted", err)
        self.assertIn("could not remove stale line file", err)

    def test_projection_error_is_fatal_when_stale_removal_fails(self) -> None:
        from unittest import mock

        self.assertEqual(self.install_policy(("ls",))[0], 0)
        line_path = self.line_path()
        failure = line_policy.ProjectionError(
            0, problem="synthetic projection failure"
        )

        with mock.patch.object(
            cli.line_policy, "render", side_effect=failure
        ), self.deny_line_unlink(line_path):
            code, _out, err = self.install()
        self.assertEqual(code, 1, err)
        self.assertTrue(line_path.is_file(), "the stale line file is gone")
        self.assertIn("line policy not emitted", err)
        self.assertIn("synthetic projection failure", err)
        self.assertIn("could not remove stale line file", err)

    def test_install_does_not_call_the_guard_policy_loader(self) -> None:
        source = Path(cli.__file__).read_text(encoding="utf-8")
        self.assertNotIn("load_policy", source)
        self.assertNotIn("aegis_guard.cli", source)

        tree = ast.parse(source)
        imports: list[tuple[str, tuple[str, ...]]] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                imports.append(
                    (node.module or "", tuple(alias.name for alias in node.names))
                )
            elif isinstance(node, ast.Import):
                imports.extend(
                    (alias.name, ()) for alias in node.names
                )
        self.assertFalse(
            [
                (module, names)
                for module, names in imports
                if "aegis_guard.cli" in module or "load_policy" in names
            ]
        )

        from unittest import mock

        import tools.aegis_guard.cli as guard_cli

        with mock.patch.object(
            guard_cli,
            "load_policy",
            side_effect=AssertionError("install must not call load_policy"),
        ):
            code, _out, err = self.install()
        self.assertEqual(code, 0, err)
        self.assertTrue(self.line_path().is_file())


class LinePolicyImportBoundaryTests(LinePolicyWiringTestCase):
    """Old7: degrade only when the line-policy module is genuinely absent.

    A transitive import failure inside the module must not look like "module
    unavailable": that silently disables line support and lets install remove
    the line file. Only the module's own absence, or its guard package's
    absence, selects the degraded path.
    """

    def load_with(self, failure: BaseException) -> object:
        from unittest import mock

        with mock.patch.object(
            cli.importlib, "import_module", side_effect=failure
        ):
            return cli._import_line_policy()

    def test_absent_module_returns_none(self) -> None:
        for name in ("tools.aegis_guard.line_policy", "tools.aegis_guard"):
            with self.subTest(missing=name):
                failure = ModuleNotFoundError(
                    f"No module named {name!r}", name=name
                )
                self.assertIsNone(self.load_with(failure))

    def test_transitive_missing_dependency_is_re_raised(self) -> None:
        failure = ModuleNotFoundError(
            "No module named 'third_party_dep'", name="third_party_dep"
        )
        with self.assertRaises(ModuleNotFoundError) as caught:
            self.load_with(failure)
        self.assertIs(caught.exception, failure)

    def test_unrelated_import_error_is_re_raised(self) -> None:
        failure = ImportError("line_policy could not import a name")
        with self.assertRaises(ImportError) as caught:
            self.load_with(failure)
        self.assertIs(caught.exception, failure)

    def test_transitive_dependency_makes_install_fail_loudly(self) -> None:
        self.assertEqual(self.install_policy(("ls",))[0], 0)
        line_path = self.line_path()
        line_before = line_path.read_bytes()
        policy_before = self.policy.read_bytes()
        script = (
            "import importlib.abc, runpy, sys\n"
            "class Block(importlib.abc.MetaPathFinder):\n"
            "    def find_spec(self, fullname, path=None, target=None):\n"
            "        if fullname == 'tools.aegis_guard.line_policy':\n"
            "            raise ModuleNotFoundError(\n"
            "                'No module named third_party_dep',\n"
            "                name='third_party_dep',\n"
            "            )\n"
            "        return None\n"
            "sys.meta_path.insert(0, Block())\n"
            "sys.argv = [\n"
            "    'aegis_claude', 'install',\n"
            "    '--repo', sys.argv[1],\n"
            "    '--aegis-path', sys.argv[2],\n"
            "    '--policy', sys.argv[3],\n"
            "]\n"
            "runpy.run_module('tools.aegis_claude', run_name='__main__')\n"
        )
        env = os.environ.copy()
        env["PYTHONPATH"] = str(self.aegis)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        result = subprocess.run(
            [
                sys.executable,
                "-P",
                "-c",
                script,
                str(self.repo),
                str(self.aegis),
                str(self.policy),
            ],
            cwd=str(self.aegis),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
            check=False,
        )
        self.assertNotEqual(
            result.returncode, 0, result.stdout + result.stderr
        )
        self.assertIn("ModuleNotFoundError", result.stderr)
        self.assertIn("third_party_dep", result.stderr)
        self.assertEqual(line_path.read_bytes(), line_before)
        self.assertEqual(self.policy.read_bytes(), policy_before)


class InstallLinePolicyCollisionTests(LinePolicyWiringTestCase):
    """B1: a policy path ending in ``.lines`` is refused, not self-overwritten."""

    def install_at(self, policy: Path) -> tuple[int, str, str]:
        return run_cli(
            "install",
            "--repo",
            str(self.repo),
            "--aegis-path",
            str(self.aegis),
            "--policy",
            str(policy),
        )

    def test_valid_json_lines_policy_is_refused_and_left_untouched(self) -> None:
        policy = self.policy.with_name("policy.lines")
        write_json(policy, self.custom_policy(("ls",)))
        before = policy.read_bytes()

        code, _out, err = self.install_at(policy)
        self.assertEqual(code, 2, err)
        self.assertIn("*.lines policy path is not supported", err)
        self.assertEqual(policy.read_bytes(), before)
        self.assertEqual(read_json(policy)["schema"], cli.POLICY_SCHEMA)
        self.assertFalse(self.settings.exists(), "install wrote settings")

    def test_invalid_policy_at_lines_path_is_refused_not_unlinked(self) -> None:
        policy = self.policy.with_name("invalid.lines")
        policy.parent.mkdir(parents=True, exist_ok=True)
        policy.write_bytes(b"{not json\n")
        before = policy.read_bytes()

        code, _out, err = self.install_at(policy)
        self.assertEqual(code, 2, err)
        self.assertIn("*.lines policy path is not supported", err)
        self.assertTrue(policy.is_file(), "the policy was unlinked")
        self.assertEqual(policy.read_bytes(), before)
        self.assertFalse(self.settings.exists(), "install wrote settings")

    def test_case_variant_lines_policy_is_refused(self) -> None:
        policy = self.policy.with_name("POLICY.LINES")
        write_json(policy, self.custom_policy(("ls",)))
        before = policy.read_bytes()

        code, _out, err = self.install_at(policy)
        self.assertEqual(code, 2, err)
        self.assertIn("*.lines policy path is not supported", err)
        self.assertEqual(policy.read_bytes(), before)
        self.assertFalse(self.settings.exists(), "install wrote settings")

    def test_absent_lines_policy_is_not_created(self) -> None:
        policy = self.policy.with_name("new.lines")

        code, _out, err = self.install_at(policy)
        self.assertEqual(code, 2, err)
        self.assertFalse(
            policy.exists(), "install created a policy at a line path"
        )
        self.assertFalse(self.settings.exists(), "install wrote settings")

    @unittest.skipUnless(
        os.name == "nt", "Win32 trailing dot/space aliases are Windows-only"
    )
    def test_absent_lines_policy_with_trailing_dot_is_refused(self) -> None:
        policy = self.policy.with_name("new.lines.")
        line_path = policy.parent / "new.lines"

        code, _out, err = self.install_at(policy)
        self.assertEqual(code, 2, err)
        self.assertIn("*.lines policy path is not supported", err)
        self.assertFalse(line_path.exists(), "install created a .lines file")
        self.assertFalse(self.settings.exists(), "install wrote settings")

    @unittest.skipUnless(
        os.name == "nt", "Win32 trailing dot/space aliases are Windows-only"
    )
    def test_absent_lines_policy_with_trailing_space_is_refused(self) -> None:
        policy = self.policy.with_name("new.lines ")
        line_path = policy.parent / "new.lines"

        code, _out, err = self.install_at(policy)
        self.assertEqual(code, 2, err)
        self.assertIn("*.lines policy path is not supported", err)
        self.assertFalse(line_path.exists(), "install created a .lines file")
        self.assertFalse(self.settings.exists(), "install wrote settings")


class DoctorLinePolicyTests(LinePolicyWiringTestCase):
    def test_absent_line_file_for_an_empty_allow_list_is_information(self) -> None:
        self.adopt()
        self.assertEqual(self.install_policy(())[0], 0)
        self.line_path().unlink()

        code, out, err = self.doctor()
        self.assertEqual(code, 0, out + err)
        self.assertIn("line policy not installed", out)
        self.assertNotIn("OK   line policy", out)
        self.assertFalse(self.line_path().exists(), "doctor wrote a line file")

    def test_absent_line_file_for_a_non_empty_allow_list_is_a_failure(self) -> None:
        self.adopt()
        self.assertEqual(self.install_policy(("ls",))[0], 0)
        self.line_path().unlink()

        code, out, err = self.doctor()
        self.assertEqual(code, 1, out + err)
        self.assertIn("line policy: missing for a non-empty allow list", out)
        self.assertNotIn("line policy not installed", out)
        self.assertFalse(self.line_path().exists(), "doctor wrote a line file")

    def test_dangling_line_symlink_is_a_failure_not_absent(self) -> None:
        self.adopt()
        self.assertEqual(self.install_policy(("ls",))[0], 0)
        line_path = self.line_path()
        missing = line_path.with_name(line_path.name + ".missing-target")
        line_path.unlink()
        try:
            os.symlink(missing, line_path)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"cannot create a symlink on this host: {exc}")
        self.assertTrue(os.path.lexists(line_path))
        self.assertFalse(
            line_path.exists(), "the link target unexpectedly exists"
        )

        code, out, err = self.doctor()
        self.assertEqual(code, 1, out + err)
        self.assertIn("FAIL line policy", out)
        self.assertIn("line policy: not a file", out)
        self.assertNotIn("line policy not installed", out)

    def test_doctor_is_ok_only_when_the_pair_matches(self) -> None:
        self.adopt()
        self.assertEqual(self.install_policy(("ls", "pwd"))[0], 0)

        code, out, err = self.doctor()
        self.assertEqual(code, 0, out + err)
        self.assertIn("OK   line policy:", out)

        self.line_path().write_bytes(
            line_policy.render(("ls", "pwd", "rm -rf build"))
        )
        code, out, _err = self.doctor()
        self.assertEqual(code, 1)
        self.assertNotIn("OK   line policy", out)
        self.assertIn("line policy: pair drift", out)
        self.assertIn("rm -rf build", out)
        self.assertIn("only in the line file", out)

    def test_doctor_names_entries_only_in_the_json(self) -> None:
        self.adopt()
        self.assertEqual(self.install_policy(("ls",))[0], 0)
        write_json(self.policy, self.custom_policy(("ls", "echo added")))

        code, out, _err = self.doctor()
        self.assertEqual(code, 1)
        self.assertIn("line policy: pair drift", out)
        self.assertIn("echo added", out)
        self.assertIn("only in the JSON", out)

    def test_doctor_reports_a_malformed_line_file(self) -> None:
        self.adopt()
        self.assertEqual(self.install_policy(("ls",))[0], 0)
        self.line_path().write_bytes(b"not a policy line file\n")

        code, out, _err = self.doctor()
        self.assertEqual(code, 1)
        self.assertIn("line policy: parse error", out)
        self.assertIn("G8", out)

    def test_doctor_rejects_the_right_tuple_in_different_bytes(self) -> None:
        self.adopt()
        self.assertEqual(self.install_policy(("ls",))[0], 0)
        expected = self.line_path().read_bytes()
        first_line_end = expected.index(b"\n") + 1
        actual = (
            expected[:first_line_end]
            + b"# hand edit: parses to the same allow list\n"
            + expected[first_line_end:]
        )

        # The comment is skipped by the parser, so the tuple matches and only
        # the byte comparison can catch the hand edit.
        self.assertEqual(line_policy.parse(actual).allow_bash, ("ls",))
        self.assertNotEqual(actual, expected)
        self.line_path().write_bytes(actual)

        code, out, _err = self.doctor()
        self.assertEqual(code, 1)
        self.assertIn(
            "line policy: pair drift: the line file bytes are not the projection",
            out,
        )

    def test_doctor_reports_an_unprojectable_policy_with_a_stale_pair(self) -> None:
        self.adopt()
        self.assertEqual(self.install_policy(("ls",))[0], 0)
        write_json(self.policy, self.custom_policy(("ls", "bad\nentry")))

        code, out, _err = self.doctor()
        self.assertEqual(code, 1)
        self.assertIn("line policy: not projectable", out)
        self.assertIn("entry 1", out)

    def test_doctor_reports_unprojectable_without_a_line_file_as_information(
        self,
    ) -> None:
        from unittest import mock

        self.adopt()
        self.assertEqual(self.install_policy(("ls",))[0], 0)
        self.line_path().unlink()
        write_json(self.policy, self.custom_policy(("ls", "bad\nentry")))

        with mock.patch.object(
            cli,
            "_run_session_check",
            return_value=(
                0,
                '{"decision": "allow", "reason": "session requirements satisfied"}',
                "",
            ),
        ):
            code, out, err = self.doctor()
        self.assertEqual(code, 0, out + err)
        self.assertIn("line policy: not projectable", out)
        self.assertIn("entry 1", out)
        self.assertNotIn("FAIL line policy", out)


if __name__ == "__main__":
    unittest.main()
