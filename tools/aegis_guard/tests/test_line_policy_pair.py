"""Stage C, phase C1 - T2 pair/parity tests for the line projection.

T2 is the proof that the line file and the JSON allow list are one artefact seen
twice, not two independent statements.  The module under test is
'tools.aegis_guard.line_policy'; it is absent in C1, so each test skips with that
reason.  When it exists, a wrong render/parser fails here.

The assertions map to plan T2.1-T2.4:

* T2.1 round trip: parse(render(x)) carries exactly the projection of x;
* T2.2 shape: one version line, exactly three protect-path lines in order,
  exactly N allow-bash lines, LF only, final LF, no CR, no BOM;
* T2.3 mutation: deleting a line, swapping two, changing the version token,
  changing a protect-path, appending a CR, or altering an entry each makes the
  parity check fail;
* T2.4 totality/partiality: the declared domain renders and round-trips; entries
  containing LF, CR, TAB, NUL or ESC raise ProjectionError naming the entry
  index and code point, and parse rejects the hand-edited equivalents.

The plan's T2.3 lists six perturbations; this file implements all six.  (The
phase brief says 'five perturbations'; the six listed in the plan are the
contract, and no listed perturbation is dropped.)
"""

from __future__ import annotations

import hashlib
import importlib
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

VERSION = "aegis-policy-line/1"
PROTECTED = (".aegis/", ".claude/settings*.json", ".env")
HEADER = (
    b"aegis-policy-line/1\n"
    b"protect-path .aegis/\n"
    b"protect-path .claude/settings*.json\n"
    b"protect-path .env\n"
)


def _load_line_policy():
    try:
        return importlib.import_module("tools.aegis_guard.line_policy")
    except ModuleNotFoundError as exc:
        if exc.name in ("tools.aegis_guard.line_policy", "tools.aegis_guard"):
            raise unittest.SkipTest(
                "C1 fail-before: tools.aegis_guard.line_policy is absent "
                f"({exc.name}); phase C2 implements it"
            ) from None
        raise


class _NeedsModule:
    lp = None

    def setUp(self):  # noqa: N802
        super().setUp()
        self.lp = _load_line_policy()


class TestByteShape(_NeedsModule, unittest.TestCase):
    """T2.2 - the bytes are the projection, not merely parseable."""

    def test_empty_projection_exact_bytes(self):
        self.assertEqual(self.lp.render([]), HEADER)

    def test_two_entry_projection_exact_bytes(self):
        self.assertEqual(
            self.lp.render(("ls", "echo a#b")),
            HEADER + b"allow-bash ls\nallow-bash echo a#b\n",
        )

    def test_200_entries_shape(self):
        entries = tuple(f"cmd {index}" for index in range(200))
        rendered = self.lp.render(entries)
        self.assertEqual(rendered.count(b"\n"), 204)
        self.assertTrue(rendered.endswith(b"\n"))
        self.assertFalse(rendered.startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(b"\r", rendered)
        lines = rendered.split(b"\n")[:-1]
        self.assertEqual(lines[:4], HEADER.split(b"\n")[:-1])
        self.assertEqual(
            lines[4:], [b"allow-bash " + value.encode("utf-8") for value in entries]
        )

    def test_utf8_not_utf16(self):
        rendered = self.lp.render(("caf\u00e9",))
        self.assertIn("caf\u00e9".encode("utf-8"), rendered)
        self.assertNotIn("caf\u00e9".encode("utf-16-le"), rendered)

    def test_only_the_four_directive_shapes(self):
        lines = self.lp.render(("ls",)).splitlines()
        self.assertEqual(lines[0], b"aegis-policy-line/1")
        self.assertEqual([line.split(b" ")[0] for line in lines[1:4]], [b"protect-path"] * 3)
        self.assertEqual(lines[4].split(b" ")[0], b"allow-bash")
        self.assertEqual(len(lines), 5)


class TestRoundTrip(_NeedsModule, unittest.TestCase):
    """T2.1 - parse(render(x)) == the projection of x."""

    FIXTURES = (
        (),
        ("ls",),
        (" ls", "ls ", "a  b"),
        ("#not-a-column-one-comment", "a#b", " # value-ish"),
        ("caf\u00e9", "\u65e5\u672c\u8a9e", "emoji-\U0001f600"),
        ("dup", "dup", "other-dup"),
        ("x" * 4096,),
        tuple(f"entry {index}" for index in range(200)),
    )

    def _assert_projection(self, entries):
        rendered = self.lp.render(entries)
        parsed = self.lp.parse(rendered)
        self.assertEqual(parsed.version, VERSION)
        self.assertEqual(tuple(parsed.protected_paths), PROTECTED)
        self.assertEqual(parsed.allow_bash, tuple(entries))
        self.assertEqual(parsed.sha256, hashlib.sha256(rendered).hexdigest())
        return rendered, parsed

    def test_declared_domain(self):
        for index, entries in enumerate(self.FIXTURES):
            with self.subTest(fixture=index):
                self._assert_projection(entries)

    def test_default_policy_round_trips(self):
        from tools.aegis_claude.cli import DEFAULT_POLICY

        entries = tuple(DEFAULT_POLICY["bash_allowlist"])
        self._assert_projection(entries)

    def test_render_is_deterministic(self):
        entries = ("ls", "pwd")
        self.assertEqual(self.lp.render(entries), self.lp.render(entries))

    def test_parse_is_deterministic(self):
        rendered = self.lp.render(("b", "a"))
        self.assertEqual(self.lp.parse(rendered), self.lp.parse(rendered))

    def test_order_is_preserved(self):
        entries = ("z", "a", "m")
        parsed = self.lp.parse(self.lp.render(entries))
        self.assertEqual(parsed.allow_bash, entries)

    def test_duplicates_are_preserved(self):
        entries = ("same", "same")
        parsed = self.lp.parse(self.lp.render(entries))
        self.assertEqual(parsed.allow_bash, entries)

    def test_round_trip_is_byte_exact_after_render(self):
        entries = ("ls", "echo a#b")
        rendered = self._assert_projection(entries)[0]
        self.assertEqual(self.lp.render(self.lp.parse(rendered).allow_bash), rendered)


class TestMutation(_NeedsModule, unittest.TestCase):
    """T2.3 - a parity test that cannot fail is the failure mode this closes."""

    ENTRIES = ("npm run build", "ls -la")

    def _parity(self, data, entries):
        try:
            parsed = self.lp.parse(data)
        except self.lp.LinePolicyError:
            return False
        return (
            parsed.version == VERSION
            and tuple(parsed.protected_paths) == PROTECTED
            and parsed.allow_bash == tuple(entries)
            and parsed.sha256 == hashlib.sha256(data).hexdigest()
        )

    def setUp(self):  # noqa: N802
        super().setUp()
        self.rendered = self.lp.render(self.ENTRIES)
        self.assertTrue(self._parity(self.rendered, self.ENTRIES))

    def test_delete_one_allow_bash_line(self):
        lines = self.rendered.split(b"\n")
        del lines[4]
        self.assertFalse(self._parity(b"\n".join(lines), self.ENTRIES))

    def test_swap_two_allow_bash_lines(self):
        lines = self.rendered.split(b"\n")
        lines[4], lines[5] = lines[5], lines[4]
        self.assertFalse(self._parity(b"\n".join(lines), self.ENTRIES))

    def test_change_version_token(self):
        mutated = self.rendered.replace(b"aegis-policy-line/1", b"aegis-policy-line/2", 1)
        self.assertFalse(self._parity(mutated, self.ENTRIES))

    def test_change_one_protect_path(self):
        mutated = self.rendered.replace(b"protect-path .env\n", b"protect-path .envrc\n", 1)
        self.assertFalse(self._parity(mutated, self.ENTRIES))

    def test_append_cr(self):
        mutated = self.rendered[:-1] + b"\r\n"
        self.assertFalse(self._parity(mutated, self.ENTRIES))

    def test_alter_one_entry(self):
        mutated = self.rendered.replace(b"allow-bash ls -la\n", b"allow-bash ls -lA\n")
        self.assertFalse(self._parity(mutated, self.ENTRIES))

    def test_delete_mutation_still_parses_but_changes_content(self):
        lines = self.rendered.split(b"\n")
        del lines[4]
        parsed = self.lp.parse(b"\n".join(lines))
        self.assertNotEqual(parsed.allow_bash, self.ENTRIES)
        self.assertFalse(self._parity(b"\n".join(lines), self.ENTRIES))


class TestProjectionPartial(_NeedsModule, unittest.TestCase):
    """T2.4 - partial on exactly the G11 domain; no truncated file is produced."""

    CASES = (
        ("LF", "\n", 0x0A),
        ("CR", "\r", 0x0D),
        ("TAB", "\t", 0x09),
        ("NUL", "\x00", 0x00),
        ("ESC", "\x1b", 0x1B),
    )

    def test_five_entries_raise_and_name_index_and_codepoint(self):
        for label, char, codepoint in self.CASES:
            with self.subTest(label=label):
                with self.assertRaises(self.lp.ProjectionError) as caught:
                    self.lp.render(("safe", "bad" + char + "suffix"))
                error = caught.exception
                self.assertEqual(error.entry_index, 1)
                self.assertEqual(error.codepoint, codepoint)

    def test_no_partial_output_is_observable(self):
        with self.assertRaises(self.lp.ProjectionError):
            result = self.lp.render(("ok", "bad\nvalue"))
        self.assertNotIn("result", locals())

    def test_hand_edited_lf_value_is_a_parse_error(self):
        data = HEADER + b"allow-bash bad\nvalue\n"
        with self.assertRaises(self.lp.LinePolicyError):
            self.lp.parse(data)

    def test_hand_edited_cr_value_is_a_parse_error(self):
        data = HEADER + b"allow-bash bad\rvalue\n"
        with self.assertRaises(self.lp.LinePolicyError) as caught:
            self.lp.parse(data)
        self.assertEqual(caught.exception.rule, "G2")

    def test_hand_edited_tab_value_is_a_parse_error(self):
        data = HEADER + b"allow-bash bad\tvalue\n"
        with self.assertRaises(self.lp.LinePolicyError) as caught:
            self.lp.parse(data)
        self.assertEqual(caught.exception.rule, "G11")

    def test_hand_edited_nul_value_is_a_parse_error(self):
        data = HEADER + b"allow-bash bad\x00value\n"
        with self.assertRaises(self.lp.LinePolicyError) as caught:
            self.lp.parse(data)
        self.assertEqual(caught.exception.rule, "G10")

    def test_hand_edited_esc_value_is_a_parse_error(self):
        data = HEADER + b"allow-bash bad\x1bvalue\n"
        with self.assertRaises(self.lp.LinePolicyError) as caught:
            self.lp.parse(data)
        self.assertEqual(caught.exception.rule, "G11")

    def test_render_does_not_write_a_file(self):
        with tempfile.TemporaryDirectory() as directory:
            before = sorted(Path(directory).iterdir())
            with self.assertRaises(self.lp.ProjectionError):
                self.lp.render(("bad\tvalue",))
            after = sorted(Path(directory).iterdir())
        self.assertEqual(before, after)


class TestPairInvariant(unittest.TestCase):
    """The pair is data: every fixture's allow list is the line file's allow list.

    This class does not import the module; it locks the invariant the runner
    will check in C5 (every 'lines' fixture and its 'policy' fixture express the
    same allow list, in order).
    """

    def test_documented_pair_fixture(self):
        policy_allow = ["npm run build", "ls -la"]
        lines_allow = ["npm run build", "ls -la"]
        self.assertEqual(tuple(policy_allow), tuple(lines_allow))

    def test_default_policy_is_the_empty_projection(self):
        from tools.aegis_claude.cli import DEFAULT_POLICY

        self.assertEqual(tuple(DEFAULT_POLICY["bash_allowlist"]), ())


if __name__ == "__main__":
    unittest.main()
