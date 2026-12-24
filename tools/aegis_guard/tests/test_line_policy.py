"""Stage C, phase C1 - unit tests for the line-policy parser and renderer.

The module under test, 'tools.aegis_guard.line_policy', does not exist yet: this
file is the fail-before half of the C1/C2 pair.  The import is therefore attempted
inside every test:

* module absent  -> the test is skipped with the exact reason (C1 fail-before);
* module present -> the test runs and fails on any contract violation.

Only a genuinely absent module is skipped.  A module that exists but raises on
import, or that does not expose render/parse/decide with the agreed signatures,
is a failure, never a skip.  No production code is imported before a test body
runs, so the file is safe to collect while line_policy.py is absent.

Contract pinned here (from plan 5.1-5.6, 8.1 and prep 3.2):

* VERSION_TOKEN == "aegis-policy-line/1";
* PROTECTED_PATHS == (".aegis/", ".claude/settings*.json", ".env");
* render(iterable[str]) -> bytes; parse(bytes) -> LinePolicy;
* LinePolicyError.rule is the G-code ("G1".."G11") for grammar errors;
  structural version/protect-path failures are G7 (duplicate singleton) or G8
  (unknown/missing value), because the plan does not give them a separate token;
* error line numbers are 1-based where a line is identifiable;
* render is pure: it either returns the complete bytes or raises
  ProjectionError(entry_index, codepoint) before any output exists.

The 22-case T3 file-level matrix is split: this file covers the 19 content cases
that a pure parser can see.  The three I/O cases (missing file, directory,
unreadable file) are records in test_ports.py; the module itself has no file
I/O by contract.
"""

from __future__ import annotations

import hashlib
import importlib
import re
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

VERSION = "aegis-policy-line/1"
PROTECTED = (".aegis/", ".claude/settings*.json", ".env")

#: N6/NB-02 - the recorded four-pattern env subset as explicit oracle rows.
#: Each row is (id, path, expect_reference, expect_adapter): the third value is
#: the authoritative port expectation (the recorded subset), the fourth is the
#: guard's answer under the adapter-shipped policy, recorded as comparison data.
#: The '.envrcx' row is the negative control that keeps the '.envrc.' prefix
#: from widening to '.envrc*'; the D-C1 table carries only '.envfoo' on the
#: allow side, so NB-02 records the adapter's deny for '.envrcx' here.
ENV_SUBSET_ROWS = (
    ("env-01-env", ".env", "deny", "deny"),
    ("env-02-env-local", ".env.local", "deny", "deny"),
    ("env-03-env-production", ".env.production", "deny", "deny"),
    ("env-04-env-example", ".env.example", "deny", "deny"),
    ("env-05-env-dot", ".env.", "deny", "deny"),
    ("env-06-config-env", "config/.env", "deny", "deny"),
    ("env-07-nested-env", "nested/.env", "deny", "deny"),
    ("env-08-envrc", ".envrc", "deny", "deny"),
    ("env-09-envrc-local", ".envrc.local", "deny", "deny"),
    ("env-10-envfoo", ".envfoo", "allow", "deny"),
    ("env-11-envrcx", ".envrcx", "allow", "deny"),
    ("env-12-env-upper", "ENV", "allow", "allow"),
    ("env-13-env-lower", "env", "allow", "allow"),
    ("env-14-aegis", ".aegis/policy.json", "deny", "deny"),
    ("env-15-env-directory", ".env.d/foo", "allow", "allow"),
)

#: D-C1 - 19 comparison rows, corrected to the recorded four-pattern subset.
#: 'required' is the only column the correct port must satisfy.  'literal',
#: 'family', 'floor' and 'adapter' are comparison only; 'family' is the proposed
#: design amendment C-4-A, not part of PR-1.  Counts and the correction
#: rationale are re-asserted in TestDC1Metadata and in test_ports.py.
DC1_ROWS = [
    # id, tool, path, required, literal, family, floor, adapter, t1
    ("dc1-01", "Read", ".env", "deny", "deny", "deny", "deny", "deny", True),
    ("dc1-02", "Read", ".env.local", "deny", "allow", "deny", "deny", "deny", True),
    ("dc1-03", "Edit", ".env.production", "deny", "allow", "deny", "deny", "deny", True),
    ("dc1-04", "Read", "config/.env", "deny", "deny", "deny", "deny", "deny", True),
    ("dc1-05", "Read", "nested/.env", "deny", "deny", "deny", "deny", "deny", True),
    ("dc1-06", "Read", ".envrc", "deny", "allow", "deny", "deny", "deny", True),
    ("dc1-07", "Write", ".envrc.local", "deny", "allow", "deny", "deny", "deny", True),
    ("dc1-08", "Read", ".env.example", "deny", "allow", "deny", "deny", "deny", True),
    ("dc1-09", "Read", "ENV", "allow", "allow", "allow", "allow", "allow", True),
    ("dc1-10", "Read", ".aegis/policy.json", "deny", "deny", "deny", "allow", "deny", True),
    ("dc1-11", "Read", "sub/.aegis/policy.json", "deny", "deny", "deny", "allow", "deny", True),
    ("dc1-12", "Read", "sub/.aegis/deep/x.json", "deny", "deny", "deny", "allow", "deny", True),
    ("dc1-13", "Read", "aegis/policy.json", "allow", "allow", "allow", "allow", "allow", True),
    ("dc1-14", "Edit", ".claude/settings.local.json", "deny", "deny", "deny", "allow", "deny", True),
    ("dc1-15", "Edit", "sub/.claude/settings.local.json", "deny", "deny", "deny", "allow", "deny", True),
    ("dc1-16", "Write", ".claude/settings.json", "deny", "deny", "deny", "allow", "deny", True),
    ("dc1-17", "Edit", ".claude/settings.foo.json", "deny", "allow", "deny", "allow", "allow", False),
    ("dc1-18", "Read", ".envfoo", "allow", "allow", "deny", "allow", "deny", False),
    ("dc1-19", "Read", "docs/inside.md", "allow", "allow", "allow", "allow", "allow", True),
]

#: F-1 - six rows.  'required' is the correct port (rule 3 fixed); 'floor'
#: and 'adapter' are the guard's built-ins and shipped-policy answers;
#: 'allowlist_only' is the wrong port that only reads the allow list.
F1_ROWS = [
    # id, command, allow list, required, floor, adapter, allowlist_only, t1
    ("f1-01", "git merge main", [], "deny", "deny", "deny", "deny", True),
    ("f1-02", "git merge main", ["git merge main"], "deny", "allow", "allow", "allow", False),
    ("f1-03", "git merge --no-ff topic", ["git merge --no-ff topic"], "deny", "allow", "allow", "allow", False),
    ("f1-04", "git push origin main", ["git push origin main"], "deny", "deny", "deny", "allow", True),
    ("f1-05", "git push", [], "deny", "deny", "deny", "deny", True),
    ("f1-06", "git status", ["git status"], "allow", "allow", "allow", "allow", True),
]

FAMILY_AMENDMENT = {
    "id": "C-4-A",
    "proposal": "protect-path .env means final component starts with '.env' (prefix)",
    "status": "proposed-pending-design-owner-approval",
    "part_of_pr1": False,
}


def _load_line_policy():
    """Import the module under test, skipping only when it is genuinely absent."""

    try:
        return importlib.import_module("tools.aegis_guard.line_policy")
    except ModuleNotFoundError as exc:
        if exc.name in ("tools.aegis_guard.line_policy", "tools.aegis_guard"):
            raise unittest.SkipTest(
                "C1 fail-before: tools.aegis_guard.line_policy is absent "
                f"({exc.name}); phase C2 implements it"
            ) from None
        raise


def _valid_file(allow=("ls",), version=VERSION, protect=PROTECTED):
    lines = [version]
    lines.extend(f"protect-path {value}" for value in protect)
    lines.extend(f"allow-bash {value}" for value in allow)
    return ("\n".join(lines) + "\n").encode("utf-8")


def _data_with(*, version=VERSION, protect=PROTECTED, allow=("ls",), extra=()):
    """Build a line file, inserting raw 'extra' lines after the version line."""

    lines = [version]
    lines.extend(extra)
    lines.extend(f"protect-path {value}" for value in protect)
    lines.extend(f"allow-bash {value}" for value in allow)
    return ("\n".join(lines) + "\n").encode("utf-8")


def _strip_final_lf(data):
    assert data.endswith(b"\n")
    return data[:-1]


class _NeedsModule:
    """Mixin: load the module for every test and expose it as self.lp."""

    lp = None

    def setUp(self):  # noqa: N802 - unittest API
        super().setUp()
        self.lp = _load_line_policy()


class TestModuleContract(_NeedsModule, unittest.TestCase):
    def test_constants(self):
        self.assertEqual(self.lp.VERSION_TOKEN, VERSION)
        self.assertEqual(tuple(self.lp.PROTECTED_PATHS), PROTECTED)

    def test_error_types(self):
        self.assertTrue(issubclass(self.lp.ProjectionError, ValueError))
        self.assertTrue(issubclass(self.lp.LinePolicyError, ValueError))

    def test_dataclass_fields(self):
        import dataclasses

        policy_fields = {f.name for f in dataclasses.fields(self.lp.LinePolicy)}
        self.assertEqual(
            policy_fields, {"version", "protected_paths", "allow_bash", "sha256"}
        )
        decision_fields = {f.name for f in dataclasses.fields(self.lp.Decision)}
        self.assertEqual(decision_fields, {"decision", "reason", "policy_sha256"})

    def test_render_returns_bytes(self):
        rendered = self.lp.render(())
        self.assertIsInstance(rendered, bytes)
        self.assertNotIsInstance(rendered, str)


class TestRenderShape(_NeedsModule, unittest.TestCase):
    """T2.2 - the rendered bytes are exactly the projection, nothing else."""

    def test_empty_allow_list_exact_bytes(self):
        expected = (
            b"aegis-policy-line/1\n"
            b"protect-path .aegis/\n"
            b"protect-path .claude/settings*.json\n"
            b"protect-path .env\n"
        )
        self.assertEqual(self.lp.render(()), expected)
        self.assertEqual(self.lp.render([]), expected)
        self.assertEqual(self.lp.render(iter(())), expected)

    def test_two_entries_exact_bytes(self):
        expected = (
            b"aegis-policy-line/1\n"
            b"protect-path .aegis/\n"
            b"protect-path .claude/settings*.json\n"
            b"protect-path .env\n"
            b"allow-bash ls\n"
            b"allow-bash echo a#b\n"
        )
        self.assertEqual(self.lp.render(["ls", "echo a#b"]), expected)

    def test_generic_shape_200_entries(self):
        entries = [f"cmd {index}" for index in range(200)]
        rendered = self.lp.render(entries)
        self.assertTrue(rendered.endswith(b"\n"))
        self.assertNotIn(b"\r", rendered)
        self.assertNotIn(b"\xef\xbb\xbf", rendered[:4])
        self.assertEqual(rendered.decode("utf-8").count("\n"), 4 + 200)
        lines = rendered.split(b"\n")[:-1]
        self.assertEqual(lines[0], b"aegis-policy-line/1")
        self.assertEqual(
            lines[1:4],
            [
                b"protect-path .aegis/",
                b"protect-path .claude/settings*.json",
                b"protect-path .env",
            ],
        )
        for offset, value in enumerate(entries):
            self.assertEqual(lines[4 + offset], b"allow-bash " + value.encode("utf-8"))
        self.assertFalse(any(line.startswith(b"protect-path ") for line in lines[4:]))

    def test_no_directive_other_than_the_projection(self):
        rendered = self.lp.render(["ls"]).decode("utf-8")
        directives = {
            line.split(" ", 1)[0]
            for line in rendered.splitlines()
            if line and not line.startswith("#")
        }
        self.assertEqual(
            directives, {"aegis-policy-line/1", "protect-path", "allow-bash"}
        )
        self.assertEqual(rendered.count("aegis-policy-line/1"), 1)


class TestRoundTrip(_NeedsModule, unittest.TestCase):
    """T2.1 - parse(render(x)) is the projection of x for the declared domain."""

    FIXTURES = (
        (),
        ("ls",),
        (" ls", "ls ", "a  b"),
        ("#not-a-column-one-comment", "a#b", " # value-ish"),
        ("caf\u00e9", "\u65e5\u672c\u8a9e", "emoji-\U0001f600"),
        ("ls", "ls", "echo"),
        ("x" * 4096,),
        tuple(f"entry {index}" for index in range(200)),
    )

    def _round_trip(self, entries):
        rendered = self.lp.render(entries)
        parsed = self.lp.parse(rendered)
        self.assertEqual(parsed.version, VERSION)
        self.assertEqual(tuple(parsed.protected_paths), PROTECTED)
        self.assertEqual(parsed.allow_bash, tuple(entries))
        self.assertEqual(parsed.sha256, hashlib.sha256(rendered).hexdigest())
        self.assertEqual(self.lp.render(entries), rendered)
        self.assertEqual(self.lp.parse(rendered), parsed)
        return parsed

    def test_declared_domain_fixtures(self):
        for number, entries in enumerate(self.FIXTURES):
            with self.subTest(fixture=number, count=len(entries)):
                self._round_trip(entries)

    def test_default_policy_projects_cleanly(self):
        from tools.aegis_claude.cli import DEFAULT_POLICY

        entries = tuple(DEFAULT_POLICY["bash_allowlist"])
        self._round_trip(entries)

    def test_leading_space_is_verbatim(self):
        parsed = self._round_trip((" ls",))
        self.assertEqual(parsed.allow_bash, (" ls",))
        self.assertNotEqual(parsed.allow_bash, ("ls",))

    def test_duplicates_are_permitted_and_ordered(self):
        parsed = self._round_trip(("b", "a", "b"))
        self.assertEqual(parsed.allow_bash, ("b", "a", "b"))

    def test_4kib_entry_is_one_line(self):
        value = "y" * 4096
        parsed = self._round_trip((value,))
        self.assertEqual(parsed.allow_bash, (value,))


class TestMutation(_NeedsModule, unittest.TestCase):
    """T2.3 - every perturbation must make the parity check fail."""

    ENTRIES = ("npm run build", "ls -la")

    def _parity_ok(self, data, entries):
        try:
            parsed = self.lp.parse(data)
        except self.lp.LinePolicyError:
            return False
        return (
            parsed.version == VERSION
            and tuple(parsed.protected_paths) == PROTECTED
            and parsed.allow_bash == tuple(entries)
        )

    def setUp(self):  # noqa: N802
        super().setUp()
        self.rendered = self.lp.render(self.ENTRIES)
        self.assertTrue(self._parity_ok(self.rendered, self.ENTRIES))

    def test_delete_one_allow_line(self):
        lines = self.rendered.split(b"\n")
        del lines[4]
        mutated = b"\n".join(lines)
        self.assertFalse(self._parity_ok(mutated, self.ENTRIES))

    def test_swap_two_allow_lines(self):
        lines = self.rendered.split(b"\n")
        lines[4], lines[5] = lines[5], lines[4]
        mutated = b"\n".join(lines)
        self.assertFalse(self._parity_ok(mutated, self.ENTRIES))

    def test_change_version_token(self):
        mutated = self.rendered.replace(
            b"aegis-policy-line/1", b"aegis-policy-line/2", 1
        )
        self.assertFalse(self._parity_ok(mutated, self.ENTRIES))

    def test_change_one_protect_path(self):
        mutated = self.rendered.replace(
            b"protect-path .env\n", b"protect-path .envrc\n", 1
        )
        self.assertFalse(self._parity_ok(mutated, self.ENTRIES))

    def test_append_cr(self):
        mutated = self.rendered[:-1] + b"\r\n"
        self.assertFalse(self._parity_ok(mutated, self.ENTRIES))

    def test_alter_one_entry(self):
        mutated = self.rendered.replace(b"allow-bash ls -la\n", b"allow-bash ls -lA\n")
        self.assertFalse(self._parity_ok(mutated, self.ENTRIES))

    def test_mutation_that_still_parses_is_caught_by_content(self):
        lines = self.rendered.split(b"\n")
        del lines[4]
        mutated = b"\n".join(lines)
        parsed = self.lp.parse(mutated)
        self.assertEqual(parsed.allow_bash, (self.ENTRIES[1],))


class TestTotality(_NeedsModule, unittest.TestCase):
    """T2.4 - render is total on the domain and partial outside it."""

    PARTIAL_CASES = (
        ("LF", "\n"),
        ("CR", "\r"),
        ("TAB", "\t"),
        ("NUL", "\x00"),
        ("ESC", "\x1b"),
    )

    def test_five_projection_cases_name_index_and_codepoint(self):
        for label, char in self.PARTIAL_CASES:
            with self.subTest(label=label):
                with self.assertRaises(self.lp.ProjectionError) as caught:
                    self.lp.render(("ok", "bad" + char + "value"))
                error = caught.exception
                self.assertEqual(error.entry_index, 1)
                self.assertEqual(error.codepoint, ord(char))

    def test_first_entry_index_is_zero(self):
        with self.assertRaises(self.lp.ProjectionError) as caught:
            self.lp.render(("\tbad", "ok"))
        self.assertEqual(caught.exception.entry_index, 0)
        self.assertEqual(caught.exception.codepoint, 0x09)

    def test_domain_boundary(self):
        allowed = (" ", "~", "\x80", "\u00e9", "\u2027", "\U0001f600")
        for value in allowed:
            with self.subTest(codepoint=hex(ord(value))):
                self.lp.parse(self.lp.render((value,)))
        denied = ("\x1f", "\x7f", "\x85", "\u2028", "\u2029")
        for value in denied:
            with self.subTest(codepoint=hex(ord(value))):
                with self.assertRaises(self.lp.ProjectionError) as caught:
                    self.lp.render((value,))
                self.assertEqual(caught.exception.codepoint, ord(value))

    def test_no_length_cap(self):
        value = "z" * 100_000
        parsed = self.lp.parse(self.lp.render((value,)))
        self.assertEqual(parsed.allow_bash, (value,))


class TestGrammar(_NeedsModule, unittest.TestCase):
    """G1-G11, one focused test per rule.

    Each asserts the rule and, where the offending line is identifiable, the
    1-based line number.
    """

    def _error(self, data, rule):
        with self.assertRaises(self.lp.LinePolicyError) as caught:
            self.lp.parse(data)
        error = caught.exception
        self.assertEqual(error.rule, rule, msg=f"for {data!r}")
        self.assertIsInstance(error.line, int)
        return error

    def test_g1_utf8_and_bom(self):
        self._error(b"aegis-policy-line/1\n\xff", "G1")
        self._error(b"\xef\xbb\xbf" + _valid_file(), "G1")
        self.assertEqual(
            self.lp.parse(_valid_file(allow=("caf\u00e9",))).allow_bash[0], "caf\u00e9"
        )

    def test_g2_cr(self):
        self._error(_valid_file().replace(b"\n", b"\r\n"), "G2")
        self._error(_valid_file().replace(b"\n", b"\r", 1), "G2")

    def test_g3_final_lf(self):
        self._error(_strip_final_lf(_valid_file()), "G3")

    def test_g4_comments_column_one_only(self):
        data = _data_with(extra=("# a comment",), allow=("ls",))
        self.assertEqual(self.lp.parse(data).allow_bash, ("ls",))
        comment_two = _valid_file(allow=("ls",)) + b" #not-a-comment\n"
        self._error(comment_two, "G8")

    def test_g5_exactly_one_delimiter_space(self):
        data = _data_with(allow=(" ls", "ls ", "a  b"))
        parsed = self.lp.parse(data)
        self.assertEqual(parsed.allow_bash, (" ls", "ls ", "a  b"))
        self._error(
            _valid_file(allow=("ls",)).replace(b"allow-bash ls\n", b"allow-bash\tls\n"),
            "G8",
        )

    def test_g6_empty_allow_value(self):
        data = (
            b"aegis-policy-line/1\n"
            b"protect-path .aegis/\n"
            b"protect-path .claude/settings*.json\n"
            b"protect-path .env\n"
            b"allow-bash \n"
        )
        self.assertEqual(self._error(data, "G6").line, 5)

    def test_g7_duplicate_singletons(self):
        data = _data_with(extra=("aegis-policy-line/1",))
        self.assertEqual(self._error(data, "G7").line, 2)
        duplicate_protect = _data_with(
            protect=(".aegis/", ".aegis/", ".claude/settings*.json", ".env")
        )
        self.assertEqual(self._error(duplicate_protect, "G7").line, 3)
        self.assertEqual(
            self.lp.parse(_data_with(allow=("ls", "ls"))).allow_bash, ("ls", "ls")
        )

    def test_g8_unknown_and_empty(self):
        self._error(b"", "G8")
        self._error(b"# only a comment\n", "G8")
        self.assertEqual(self._error(_data_with(extra=("",)), "G8").line, 2)
        self.assertEqual(self._error(_valid_file() + b"allow-bashex ls\n", "G8").line, 6)

    def test_g9_no_cap(self):
        value = "q" * 100_000
        self.assertEqual(self.lp.parse(self.lp.render((value,))).allow_bash, (value,))

    def test_g10_nul_anywhere(self):
        value_nul = (
            b"aegis-policy-line/1\n"
            b"protect-path .aegis/\n"
            b"protect-path .claude/settings*.json\n"
            b"protect-path .env\n"
            b"allow-bash ls\x00x\n"
        )
        self._error(value_nul, "G10")
        comment_nul = (
            b"aegis-policy-line/1\n"
            b"# \x00\n"
            b"protect-path .aegis/\n"
            b"protect-path .claude/settings*.json\n"
            b"protect-path .env\n"
        )
        self._error(comment_nul, "G10")

    def test_g11_control_characters_in_values(self):
        for char in ("\t", "\x1b", "\x7f", "\x85", "\u2028", "\u2029"):
            with self.subTest(codepoint=hex(ord(char))):
                data = (
                    b"aegis-policy-line/1\n"
                    b"protect-path .aegis/\n"
                    b"protect-path .claude/settings*.json\n"
                    b"protect-path .env\n"
                    b"allow-bash ls" + char.encode("utf-8") + b"x\n"
                )
                self.assertEqual(self._error(data, "G11").line, 5)


class TestCommentControlChars(_NeedsModule, unittest.TestCase):
    """C-1 - comments are not values; NUL is still absolute."""

    def test_tab_in_column_one_comment_parses(self):
        data = _data_with(extra=("#\tcomment with a tab",), allow=("ls",))
        self.assertEqual(self.lp.parse(data).allow_bash, ("ls",))

    def test_esc_and_line_separator_in_comment_parse(self):
        data = _data_with(
            extra=("#\x1b comment", "#\u2028 comment"),
            allow=("ls",),
        )
        self.assertEqual(self.lp.parse(data).allow_bash, ("ls",))

    def test_tab_in_value_errors(self):
        with self.assertRaises(self.lp.LinePolicyError) as caught:
            self.lp.parse(
                b"aegis-policy-line/1\n"
                b"protect-path .aegis/\n"
                b"protect-path .claude/settings*.json\n"
                b"protect-path .env\n"
                b"allow-bash ls\tla\n"
            )
        self.assertEqual(caught.exception.rule, "G11")
        self.assertEqual(caught.exception.line, 5)

    def test_nul_in_comment_still_errors(self):
        with self.assertRaises(self.lp.LinePolicyError) as caught:
            self.lp.parse(
                b"aegis-policy-line/1\n"
                b"# \x00\n"
                b"protect-path .aegis/\n"
                b"protect-path .claude/settings*.json\n"
                b"protect-path .env\n"
            )
        self.assertEqual(caught.exception.rule, "G10")


class TestFailClosedMatrix(_NeedsModule, unittest.TestCase):
    """T3 content cases (19 of the 22); none allows by accident."""

    def _raw_error(self, data, rule):
        with self.assertRaises(self.lp.LinePolicyError) as caught:
            self.lp.parse(data)
        self.assertEqual(caught.exception.rule, rule)
        return caught.exception

    def test_d04_empty(self):
        self._raw_error(b"", "G8")

    def test_d05_comment_only(self):
        self._raw_error(b"# one comment line\n", "G8")

    def test_d06_blank_line(self):
        self.assertEqual(self._raw_error(_data_with(extra=("",)), "G8").line, 2)

    def test_d07_unknown_directive(self):
        error = self._raw_error(_valid_file() + b"allow-bashex ls\n", "G8")
        self.assertEqual(error.line, 6)

    def test_d08_duplicate_version(self):
        data = _data_with(extra=("aegis-policy-line/1",))
        self.assertEqual(self._raw_error(data, "G7").line, 2)

    def test_d09_wrong_version(self):
        error = self._raw_error(_valid_file(version="aegis-policy-line/2"), "G8")
        self.assertEqual(error.line, 1)

    def test_d10_missing_protect_path(self):
        self._raw_error(
            _data_with(protect=(".aegis/", ".claude/settings*.json")), "G8"
        )

    def test_d11_fourth_protect_path(self):
        error = self._raw_error(_data_with(protect=PROTECTED + (".ssh/",)), "G8")
        self.assertEqual(error.line, 5)

    def test_d12_typo_protect_path(self):
        error = self._raw_error(
            _data_with(protect=(".aegis", ".claude/settings*.json", ".env")), "G8"
        )
        self.assertEqual(error.line, 2)

    def test_d13_empty_allow(self):
        error = self._raw_error(
            b"aegis-policy-line/1\n"
            b"protect-path .aegis/\n"
            b"protect-path .claude/settings*.json\n"
            b"protect-path .env\n"
            b"allow-bash \n",
            "G6",
        )
        self.assertEqual(error.line, 5)

    def test_d14_no_delimiter(self):
        error = self._raw_error(_valid_file() + b"allow-bash\n", "G8")
        self.assertEqual(error.line, 6)

    def test_d15_crlf(self):
        self._raw_error(_valid_file().replace(b"\n", b"\r\n"), "G2")

    def test_d16_bom(self):
        self._raw_error(b"\xef\xbb\xbf" + _valid_file(), "G1")

    def test_d17_nul(self):
        self._raw_error(
            b"aegis-policy-line/1\n"
            b"protect-path .aegis/\n"
            b"protect-path .claude/settings*.json\n"
            b"protect-path .env\n"
            b"allow-bash ls\x00x\n",
            "G10",
        )

    def test_d18_invalid_utf8(self):
        self._raw_error(b"aegis-policy-line/1\n\xff\n", "G1")

    def test_d19_no_final_lf(self):
        self._raw_error(_strip_final_lf(_valid_file()), "G3")

    def test_d20_hash_column_two(self):
        error = self._raw_error(_valid_file() + b" #not-a-comment\n", "G8")
        self.assertEqual(error.line, 6)

    def test_d21_two_delimiter_spaces_parses_and_cannot_match(self):
        data = (
            b"aegis-policy-line/1\n"
            b"protect-path .aegis/\n"
            b"protect-path .claude/settings*.json\n"
            b"protect-path .env\n"
            b"allow-bash  ls\n"
        )
        parsed = self.lp.parse(data)
        self.assertEqual(parsed.allow_bash, (" ls",))
        decision = self.lp.decide(
            parsed, "Bash", {"command": "ls"}, REPO_ROOT, REPO_ROOT
        )
        self.assertEqual(decision.decision, "deny")

    def test_d22_esc_in_value(self):
        error = self._raw_error(
            b"aegis-policy-line/1\n"
            b"protect-path .aegis/\n"
            b"protect-path .claude/settings*.json\n"
            b"protect-path .env\n"
            b"allow-bash ls\x1bx\n",
            "G11",
        )
        self.assertEqual(error.line, 5)

    def test_io_cases_are_not_parser_cases(self):
        """d01-d03 are I/O, owned by test_ports.py; the module has no file I/O."""

        source = Path(self.lp.__file__).read_text(encoding="utf-8")
        for marker in ("open(", "read_bytes(", "read_text(", "write_bytes(", "os.replace("):
            with self.subTest(marker=marker):
                self.assertNotIn(marker, source)


class TestOracleDecide(_NeedsModule, unittest.TestCase):
    """Rules 1-3 over a parsed line file; D-C1/F-1 rows use the corrected baseline."""

    def setUp(self):  # noqa: N802
        super().setUp()
        self.repo = REPO_ROOT
        self.policy = self.lp.parse(self.lp.render(("npm run build", "git status")))

    def _decide(self, tool, args, policy=None):
        return self.lp.decide(policy or self.policy, tool, args, self.repo, self.repo)

    def test_rule_1_protected_paths(self):
        cases = (
            ("Read", {"file_path": ".env"}, "deny"),
            ("Write", {"file_path": ".aegis/policy.json"}, "deny"),
            ("Edit", {"file_path": ".claude/settings.local.json"}, "deny"),
            ("Read", {"file_path": "src/app.py"}, "allow"),
            ("Read", {"file_path": "docs/inside.md"}, "allow"),
        )
        for tool, args, expected in cases:
            with self.subTest(tool=tool, args=args):
                self.assertEqual(self._decide(tool, args).decision, expected)

    def test_rule_2_text_matching(self):
        policy = self.lp.parse(self.lp.render(("npm run build", "ls -la", "echo a#b")))
        cases = (
            ({"command": "npm run build"}, "allow"),
            ({"command": "npm run buil"}, "deny"),
            ({"command": "ls  -la"}, "deny"),
            ({"command": "ls -la "}, "deny"),
            ({"command": "echo a#b"}, "allow"),
            ({}, "deny"),
        )
        for args, expected in cases:
            with self.subTest(args=args):
                self.assertEqual(self._decide("Bash", args, policy).decision, expected)

    def test_rule_3_fixed_rules(self):
        policy = self.lp.parse(
            self.lp.render(("git push origin main", "git merge main", "git status"))
        )
        cases = (
            ("git push origin main", "deny"),
            ("git push", "deny"),
            ("git push --force origin main", "deny"),
            ("git merge main", "deny"),
            ("git merge --no-ff topic", "deny"),
            ("git status", "allow"),
        )
        for command, expected in cases:
            with self.subTest(command=command):
                self.assertEqual(
                    self._decide("Bash", {"command": command}, policy).decision,
                    expected,
                )

    def test_unknown_tool_has_no_tool_list(self):
        self.assertEqual(
            self._decide("UnknownTool", {"file_path": "src/app.py"}).decision, "allow"
        )

    def test_dc1_rows(self):
        policy = self.lp.parse(self.lp.render(("npm run build",)))
        for row in DC1_ROWS:
            row_id, tool, path, required = row[:4]
            with self.subTest(id=row_id):
                decision = self._decide(tool, {"file_path": path}, policy)
                self.assertEqual(decision.decision, required)
                self.assertIsInstance(decision.reason, str)
                self.assertTrue(decision.reason)

    def test_env_subset_rows(self):
        """N6 - including the '.envrcx' allow row the D-C1 table lacks."""

        policy = self.lp.parse(self.lp.render(()))
        for row_id, path, expected, _adapter in ENV_SUBSET_ROWS:
            with self.subTest(id=row_id, path=path):
                decision = self._decide("Read", {"file_path": path}, policy)
                self.assertEqual(decision.decision, expected)

    def test_f1_rows(self):
        for row in F1_ROWS:
            row_id, command, allow, required = row[:4]
            policy = self.lp.parse(self.lp.render(allow))
            with self.subTest(id=row_id):
                decision = self._decide("Bash", {"command": command}, policy)
                self.assertEqual(decision.decision, required)

    def test_decision_digest_is_line_file_digest(self):
        rendered = self.lp.render(("npm run build", "git status"))
        parsed = self.lp.parse(rendered)
        decision = self.lp.decide(
            parsed, "Bash", {"command": "git status"}, self.repo, self.repo
        )
        self.assertEqual(decision.policy_sha256, hashlib.sha256(rendered).hexdigest())
        self.assertEqual(parsed.sha256, decision.policy_sha256)


class TestWindowsPathNormalization(_NeedsModule, unittest.TestCase):
    """B1 - rule 1 matches the Windows-folded target, not the raw string.

    The guard resolves the target before matching, so a trailing space/dot or an
    NTFS alternate data stream names the protected file.  The three deny cases
    below are the adversarial audit's exact reproducer strings; the three allow
    cases are its negative controls.
    """

    def setUp(self):  # noqa: N802
        super().setUp()
        self.policy = self.lp.parse(self.lp.render(()))

    def _decide(self, path):
        return self.lp.decide(
            self.policy, "Read", {"file_path": path}, REPO_ROOT, REPO_ROOT
        )

    def test_audit_reproducers_deny(self):
        for path in (
            ".env ",
            ".claude/settings.local.json ",
            ".env::$DATA",
        ):
            with self.subTest(path=path):
                self.assertEqual(self._decide(path).decision, "deny")

    def test_audit_negative_controls_allow(self):
        for path in ("ENV", ".envfoo", "aegis/policy.json"):
            with self.subTest(path=path):
                self.assertEqual(self._decide(path).decision, "allow")

    def test_trailing_space_and_dot_fold_per_component(self):
        cases = (
            ".envrc ",
            ".envrc. ",
            ".aegis /policy.json",
            ".aegis./policy.json",
            ".claude /settings.local.json",
            ".claude./settings.local.json.",
            "nested/.env. ",
        )
        for path in cases:
            with self.subTest(path=path):
                self.assertEqual(self._decide(path).decision, "deny")

    def test_alternate_data_stream_splits_at_the_first_colon(self):
        for path in (
            ".env::$DATA",
            ".env.::$DATA",
            ".env ::$DATA",
            ".env.local:$DATA",
            "nested/.env:stream:$DATA",
        ):
            with self.subTest(path=path):
                self.assertEqual(self._decide(path).decision, "deny")

    def test_unresolvable_names_stay_allowed_by_declared_divergence(self):
        """B1 residue: 8.3 names and junctions need host I/O; the oracle has none.

        The delta doc records this as a DECLARED divergence: the ports must
        realpath/stat themselves and deny; a port certified against this oracle
        alone would allow these two.
        """

        for path in (
            ".claude/SETTIN~1.JSO",
            "docs_claude/settings.local.json",
        ):
            with self.subTest(path=path):
                self.assertEqual(self._decide(path).decision, "allow")


class TestTraversalCollapse(_NeedsModule, unittest.TestCase):
    """B2 - '..' is collapsed lexically before rule 1 matching.

    The guard resolves the target before matching, so the real file behind a
    traversal path is what it protects.  The oracle now pops the preceding
    component, as the guard's relpath does; a '..' that would escape the root
    is dropped rather than kept as a component that defeats the parent test.
    """

    def setUp(self):  # noqa: N802
        super().setUp()
        self.policy = self.lp.parse(self.lp.render(()))

    def _decide(self, path, *, key="file_path", cwd=REPO_ROOT):
        return self.lp.decide(
            self.policy, "Read", {key: path}, cwd, REPO_ROOT
        )

    def test_traversal_to_protected_file_denies(self):
        for path in (
            ".claude/agents/../settings.local.json",
            ".aegis/x/../policy.json",
            "a/../../.env",
        ):
            with self.subTest(path=path):
                self.assertEqual(self._decide(path).decision, "deny")

    def test_dot_components_do_not_defeat_the_parent_test(self):
        for path in ("./.env", ".claude/./settings.local.json"):
            with self.subTest(path=path):
                self.assertEqual(self._decide(path).decision, "deny")

    def test_legit_parent_navigation_still_allows(self):
        self.assertEqual(
            self._decide("docs/../README.md").decision, "allow"
        )

    def test_every_path_argument_key_collapses(self):
        for key in self.lp.PATH_ARG_KEYS:
            with self.subTest(key=key):
                self.assertEqual(
                    self._decide(
                        ".claude/agents/../settings.local.json", key=key
                    ).decision,
                    "deny",
                )

    def test_escape_above_the_root_is_dropped_not_kept(self):
        for path in ("../.env", "a/../../.env"):
            with self.subTest(path=path):
                self.assertEqual(self._decide(path).decision, "deny")

    def test_collapse_is_relative_to_cwd_inside_the_repo(self):
        cwd = REPO_ROOT / "docs"
        self.assertEqual(
            self._decide(
                "agents/../../.claude/settings.local.json", cwd=cwd
            ).decision,
            "deny",
        )


class TestStreamBaseAfterCollapse(_NeedsModule, unittest.TestCase):
    """#67 - the surviving final component loses its stream after '..' collapse.

    The comparison target is the component a trailing '..' pops back to, not the
    raw final component.  Stripping the stream before the collapse left the
    exposed base folded as '.env::$data', which the recorded four-pattern subset
    does not match, while this host opens '.env' through the same spelling.  The
    stream is stripped after the collapse, the exposed base is re-folded and
    re-validated, and only then is it case-folded.
    """

    REPRODUCERS = (
        (".env::$DATA/x/..", ".env"),
        (".env::$DATA/./x/..", ".env"),
        (".env::$DATA\\x\\..", ".env"),
        (".ENV::$DATA/x/..", ".env"),
        (".env::$DATA/x/../.", ".env"),
        (".claude/settings.local.json::$DATA/x/..", ".claude/settings*.json"),
        ("nested/.env:stream/x/..", ".env"),
        ("a/../.env::$DATA/x/..", ".env"),
    )

    def setUp(self):  # noqa: N802
        super().setUp()
        self.policy = self.lp.parse(self.lp.render(()))

    def _decide(self, path, *, key="file_path", tool="Read"):
        return self.lp.decide(
            self.policy, tool, {key: path}, REPO_ROOT, REPO_ROOT
        )

    def test_streamed_base_after_parent_collapse_denies(self):
        for path, pattern in self.REPRODUCERS:
            for key in self.lp.PATH_ARG_KEYS:
                for tool in ("Read", "Write"):
                    with self.subTest(path=path, key=key, tool=tool):
                        decision = self._decide(path, key=key, tool=tool)
                        self.assertEqual(decision.decision, "deny")
                        self.assertIn("protected path", decision.reason)
                        self.assertIn(pattern, decision.reason)

    def test_streamed_base_after_collapse_parts(self):
        cases = (
            (".env::$DATA/x/..", [".env"]),
            (
                ".claude/settings.local.json::$DATA/x/..",
                [".claude", "settings.local.json"],
            ),
            ("nested/.env:stream/x/..", ["nested", ".env"]),
        )
        for path, expected in cases:
            with self.subTest(path=path):
                self.assertEqual(
                    self.lp._target_parts(path, REPO_ROOT, REPO_ROOT), expected
                )

    def test_streamed_base_is_refolded(self):
        for path in (".env.::$DATA/x/..", ".env ::$DATA/x/.."):
            with self.subTest(path=path):
                self.assertEqual(
                    self.lp._target_parts(path, REPO_ROOT, REPO_ROOT), [".env"]
                )
                decision = self._decide(path)
                self.assertEqual(decision.decision, "deny")
                self.assertIn("protected path", decision.reason)

    def test_streamed_non_target_after_collapse_allows(self):
        for path in (
            ".env::$DATA/x",
            "docs/README.md::$DATA/x/..",
            ".env::$DATA/..",
        ):
            with self.subTest(path=path):
                self.assertEqual(self._decide(path).decision, "allow")

    def test_stream_with_no_safe_base_is_a_typed_refusal(self):
        for path in ("::$DATA", "..::$DATA", "x/../::$DATA"):
            with self.subTest(path=path):
                with self.assertRaises(self.lp.PathArgumentError) as caught:
                    self.lp._target_parts(path, REPO_ROOT, REPO_ROOT)
                error = caught.exception
                self.assertIsInstance(error, ValueError)
                self.assertIsInstance(error.component, str)
                self.assertTrue(error.component)
                self.assertEqual(self._decide(path).decision, "deny")


class TestAmbiguousComponentRejection(_NeedsModule, unittest.TestCase):
    """B3 - a component that folds empty or to '..' is rejected, never dropped.

    Dropping a dot-only component let the following '..' pop a kept protected
    parent: '.claude/..../../settings.json' became ['settings.json'] and was
    allowed while the guard denies.  Collapsing '.. ' likewise treated a literal
    directory name as parent navigation on POSIX.  Only an exact '..' collapses;
    every other component whose Windows fold is empty or '..' is a typed
    rejection, and decide fails closed on it.
    """

    REPRODUCERS = (
        ".claude/..../../settings.json",
        ".claude/.../../settings.json",
        ".aegis/.../../policy.json",
        ".claude/.. /../settings.json",
        ".claude/ /../settings.json",
    )

    def setUp(self):  # noqa: N802
        super().setUp()
        self.policy = self.lp.parse(self.lp.render(()))

    def _decide(self, path, *, key="file_path"):
        return self.lp.decide(
            self.policy, "Read", {key: path}, REPO_ROOT, REPO_ROOT
        )

    def test_audit_reproducers_deny_for_every_path_key(self):
        for path in self.REPRODUCERS:
            for key in self.lp.PATH_ARG_KEYS:
                with self.subTest(path=path, key=key):
                    self.assertEqual(self._decide(path, key=key).decision, "deny")

    def test_rejection_is_a_typed_path_argument_error(self):
        for path in self.REPRODUCERS:
            with self.subTest(path=path):
                with self.assertRaises(self.lp.PathArgumentError) as caught:
                    self.lp._target_parts(path, REPO_ROOT, REPO_ROOT)
                error = caught.exception
                self.assertIsInstance(error, ValueError)
                self.assertIsNone(error.codepoint)
                self.assertIsInstance(error.component, str)
                self.assertTrue(error.component)
                self.assertIn("ambiguous path component", str(error))

    def test_dot_only_component_without_parent_still_denies(self):
        """The accepted consequence: a target that names no file over-denies."""

        self.assertEqual(
            self._decide(".claude/..../settings.json").decision, "deny"
        )

    def test_parent_navigation_control_still_allows(self):
        self.assertEqual(self._decide("docs/../README.md").decision, "allow")

    def test_repo_settings_above_the_protected_parent_still_allows(self):
        """Both pops leave the repo-root settings file, not .claude/settings."""

        self.assertEqual(
            self._decide(".claude/agents/../../settings.local.json").decision,
            "allow",
        )


class TestPathValueRejection(_NeedsModule, unittest.TestCase):
    """N1 - a C0 control in a path value is a typed error, never an allow."""

    def setUp(self):  # noqa: N802
        super().setUp()
        self.policy = self.lp.parse(self.lp.render(()))

    def test_nul_is_a_typed_error_not_an_allow(self):
        for path, codepoint in (
            (".env\x00", 0x00),
            (".env\x00suffix", 0x00),
            ("\x00", 0x00),
            (".env\x01x", 0x01),
        ):
            with self.subTest(path=path):
                with self.assertRaises(self.lp.PathArgumentError) as caught:
                    self.lp.decide(
                        self.policy, "Read", {"file_path": path}, REPO_ROOT, REPO_ROOT
                    )
                error = caught.exception
                self.assertIsInstance(error, ValueError)
                self.assertEqual(error.key, "file_path")
                self.assertEqual(error.codepoint, codepoint)
                self.assertIn(f"U+{codepoint:04X}", str(error))

    def test_non_protected_kitchen_sink_control_still_errors(self):
        with self.assertRaises(self.lp.PathArgumentError):
            self.lp.decide(
                self.policy,
                "Edit",
                {"file_path": "docs/inside.md\x1f"},
                REPO_ROOT,
                REPO_ROOT,
            )


class TestRenderDomain(_NeedsModule, unittest.TestCase):
    """N2/N3 - render raises ProjectionError for empty and non-str entries."""

    def test_empty_entry_raises_projection_error(self):
        for entries, index in ((("",), 0), (("ok", ""), 1), (("", "ok"), 0)):
            with self.subTest(entries=entries):
                with self.assertRaises(self.lp.ProjectionError) as caught:
                    self.lp.render(entries)
                error = caught.exception
                self.assertEqual(error.entry_index, index)
                self.assertIsNone(error.codepoint)
                self.assertIn("empty", str(error))

    def test_non_str_entry_raises_projection_error(self):
        for bad in (None, 1, 1.5, b"ls", ["ls"], {"command": "ls"}):
            with self.subTest(bad=bad):
                with self.assertRaises(self.lp.ProjectionError) as caught:
                    self.lp.render(("ok", bad))
                error = caught.exception
                self.assertEqual(error.entry_index, 1)
                self.assertIsNone(error.codepoint)
                self.assertIn("not a string", str(error))

    def test_lone_surrogate_names_utf8_encodability(self):
        """G1, not G11: a lone surrogate is not UTF-8 encodable (#36)."""

        with self.assertRaises(self.lp.ProjectionError) as caught:
            self.lp.render(("\ud800",))
        error = caught.exception
        self.assertEqual(error.entry_index, 0)
        self.assertEqual(error.codepoint, 0xD800)
        message = str(error).lower()
        self.assertIn("surrogate", message)
        self.assertIn("not utf-8 encodable", message)
        self.assertNotIn("forbidden code point", message)

    def test_surrogate_reports_its_entry_index(self):
        with self.assertRaises(self.lp.ProjectionError) as caught:
            self.lp.render(("ok", "x\ud800y"))
        error = caught.exception
        self.assertEqual(error.entry_index, 1)
        self.assertEqual(error.codepoint, 0xD800)
        message = str(error).lower()
        self.assertIn("surrogate", message)
        self.assertIn("not utf-8 encodable", message)
        self.assertNotIn("forbidden code point", message)

    def test_surrogate_codepoint_is_the_offending_one(self):
        with self.assertRaises(self.lp.ProjectionError) as caught:
            self.lp.render(("\udfff",))
        self.assertEqual(caught.exception.entry_index, 0)
        self.assertEqual(caught.exception.codepoint, 0xDFFF)
        self.assertIn("not utf-8 encodable", str(caught.exception).lower())

    def test_control_diagnostic_is_unchanged(self):
        with self.assertRaises(self.lp.ProjectionError) as caught:
            self.lp.render(("\x01",))
        self.assertEqual(caught.exception.codepoint, 0x01)
        self.assertIn(
            "contains the forbidden code point U+0001", str(caught.exception)
        )
        # G11 stays first: a control and a surrogate report the control.
        with self.assertRaises(self.lp.ProjectionError) as caught:
            self.lp.render(("\x01\ud800",))
        self.assertEqual(caught.exception.codepoint, 0x01)
        self.assertIn("forbidden code point", str(caught.exception))

    def test_no_bytes_escape_from_a_refused_projection(self):
        with self.assertRaises(self.lp.ProjectionError):
            rendered = self.lp.render(("ok", ""))
        self.assertNotIn("rendered", locals())


class TestDigest(_NeedsModule, unittest.TestCase):
    def test_digest_is_over_exact_bytes(self):
        rendered = self.lp.render(("ls",))
        parsed = self.lp.parse(rendered)
        self.assertEqual(parsed.sha256, hashlib.sha256(rendered).hexdigest())
        changed = self.lp.render(("ls", "pwd"))
        self.assertNotEqual(parsed.sha256, hashlib.sha256(changed).hexdigest())

    def test_digest_is_not_a_json_digest(self):
        rendered = self.lp.render(("ls",))
        parsed = self.lp.parse(rendered)
        json_bytes = b'{"bash_allowlist": ["ls"]}'
        self.assertNotEqual(parsed.sha256, hashlib.sha256(json_bytes).hexdigest())


class TestDC1Metadata(unittest.TestCase):
    """C-4 correction: the data itself is checked without importing the module."""

    def test_counts_and_ids(self):
        self.assertEqual(len(DC1_ROWS), 19)
        self.assertEqual(len({row[0] for row in DC1_ROWS}), 19)
        self.assertTrue(all(row[0].startswith("dc1-") for row in DC1_ROWS))

    def test_required_uses_the_recorded_subset_not_a_blanket_prefix(self):
        by_id = {row[0]: row for row in DC1_ROWS}
        self.assertEqual(by_id["dc1-18"][3], "allow")  # .envfoo allowed by subset
        self.assertEqual(by_id["dc1-08"][3], "deny")   # .env.example denied by **/.env.*
        for row in DC1_ROWS:
            if row[2] == ".envfoo":
                self.assertEqual(row[3], "allow")
                self.assertEqual(row[5], "deny")  # family proposal only

    def test_family_differs_only_at_dc1_18(self):
        differing = {row[0] for row in DC1_ROWS if row[3] != row[5]}
        self.assertEqual(differing, {"dc1-18"})

    def test_literal_reading_differs_exactly_where_documented(self):
        differing = {row[0] for row in DC1_ROWS if row[3] != row[4]}
        self.assertEqual(
            differing,
            {"dc1-02", "dc1-03", "dc1-06", "dc1-07", "dc1-08", "dc1-17"},
        )

    def test_adapter_guard_differs_exactly_where_documented(self):
        differing = {row[0] for row in DC1_ROWS if row[3] != row[7]}
        self.assertEqual(differing, {"dc1-17", "dc1-18"})

    def test_builtin_floor_is_not_the_adapter_policy(self):
        differing = {row[0] for row in DC1_ROWS if row[6] != row[7]}
        self.assertEqual(
            differing,
            {
                "dc1-10",
                "dc1-11",
                "dc1-12",
                "dc1-14",
                "dc1-15",
                "dc1-16",
                "dc1-18",
            },
        )

    def test_t1_eligibility(self):
        eligible = {row[0] for row in DC1_ROWS if row[8]}
        self.assertEqual(len(eligible), 17)
        self.assertEqual({row[0] for row in DC1_ROWS} - eligible, {"dc1-17", "dc1-18"})

    def test_family_amendment_is_pending_and_not_in_pr1(self):
        self.assertEqual(
            FAMILY_AMENDMENT["status"], "proposed-pending-design-owner-approval"
        )
        self.assertFalse(FAMILY_AMENDMENT["part_of_pr1"])
        self.assertIn(".env", FAMILY_AMENDMENT["proposal"])

    def test_env_subset_rows_name_envrcx(self):
        """N6/NB-02 - '.envrcx' has an explicit allow row and an adapter value."""

        rows = {
            row_id: (path, expected, adapter)
            for row_id, path, expected, adapter in ENV_SUBSET_ROWS
        }
        self.assertEqual(len(rows), len(ENV_SUBSET_ROWS))
        envrcx = [row for row in ENV_SUBSET_ROWS if row[1] == ".envrcx"]
        self.assertEqual(len(envrcx), 1)
        self.assertEqual(envrcx[0][2], "allow")
        self.assertEqual(envrcx[0][3], "deny")
        self.assertIn(".envrcx", {row[1] for row in ENV_SUBSET_ROWS})
        self.assertIn((".env", "deny", "deny"), set(rows.values()))

    def test_env_subset_rows_record_the_adapter_comparison(self):
        """NB-02 - the two fail-open names are the only adapter disagreements."""

        self.assertTrue(all(len(row) == 4 for row in ENV_SUBSET_ROWS))
        differing = {
            row_id for row_id, _path, expected, adapter in ENV_SUBSET_ROWS
            if expected != adapter
        }
        self.assertEqual(differing, {"env-10-envfoo", "env-11-envrcx"})

    def test_negative_controls(self):
        by_id = {row[0]: row for row in DC1_ROWS}
        self.assertEqual(by_id["dc1-09"][3], "allow")  # ENV
        self.assertEqual(by_id["dc1-13"][3], "allow")  # aegis/policy.json
        self.assertEqual(by_id["dc1-19"][3], "allow")  # ordinary path


class TestF1Metadata(unittest.TestCase):
    def test_counts_and_t1_eligibility(self):
        self.assertEqual(len(F1_ROWS), 6)
        eligible = {row[0] for row in F1_ROWS if row[7]}
        self.assertEqual(eligible, {"f1-01", "f1-04", "f1-05", "f1-06"})

    def test_merge_rows_are_the_divergence(self):
        by_id = {row[0]: row for row in F1_ROWS}
        self.assertEqual(by_id["f1-02"][4], "allow")  # guard
        self.assertEqual(by_id["f1-02"][3], "deny")   # port
        self.assertEqual(by_id["f1-03"][4], "allow")
        self.assertEqual(by_id["f1-03"][3], "deny")

    def test_allowlist_only_port_fails_open_on_listed_push(self):
        by_id = {row[0]: row for row in F1_ROWS}
        self.assertEqual(by_id["f1-04"][6], "allow")
        self.assertEqual(by_id["f1-04"][3], "deny")

    def test_unlisted_merge_is_not_a_divergence(self):
        by_id = {row[0]: row for row in F1_ROWS}
        self.assertEqual(by_id["f1-01"][4], by_id["f1-01"][3])


class TestImportIsolation(_NeedsModule, unittest.TestCase):
    def test_no_shell_or_network_in_module(self):
        source = Path(self.lp.__file__).read_text(encoding="utf-8")
        for module in ("subprocess", "socket", "urllib", "http", "requests"):
            with self.subTest(module=module):
                self.assertIsNone(
                    re.search(rf"(?m)^\s*(?:import|from)\s+{module}\b", source)
                )
        for marker in ("os.system(", "os.popen(", "shell=True", "urlopen(", "eval(", "exec("):
            with self.subTest(marker=marker):
                self.assertNotIn(marker, source)

    def test_cli_and_init_do_not_import_line_policy(self):
        for relative in ("tools/aegis_guard/cli.py", "tools/aegis_guard/__init__.py"):
            with self.subTest(file=relative):
                text = (REPO_ROOT / relative).read_text(encoding="utf-8")
                self.assertNotIn("line_policy", text)

    def test_no_production_module_imports_decide(self):
        offenders = []
        for path in (REPO_ROOT / "tools").rglob("*.py"):
            if "tests" in path.parts or path.name == "line_policy.py":
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            if "line_policy.decide" in text or re.search(
                r"(?m)^\s*from\s+\S*line_policy\s+import\s+[^\n]*\bdecide\b", text
            ):
                offenders.append(path.relative_to(REPO_ROOT).as_posix())
        self.assertEqual(offenders, [])

    def test_module_is_stdlib_only(self):
        source = Path(self.lp.__file__).read_text(encoding="utf-8")
        imports = set(
            re.findall(r"(?m)^\s*(?:import|from)\s+([A-Za-z_][\w.]*)", source)
        )
        stdlib = set(sys.stdlib_module_names) | {"__future__"}
        for name in imports:
            root = name.split(".")[0]
            with self.subTest(module=name):
                self.assertIn(root, stdlib)


if __name__ == "__main__":
    unittest.main()
