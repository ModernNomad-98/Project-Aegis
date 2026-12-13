"""Real-fixture regression tests for the starter-receipt gate.

WHY THIS EXISTS
    The unit tests in test_aegis_adopt.py build receipt-shaped tables with the
    reader's own header and unbackticked cells. They never exercised the
    published v1 install record, whose first line is
    '# Consumer install record (v1)' and whose startup path and SHA-256 cells
    are wrapped in one pair of backticks. The gate therefore let a pinned v1
    install through and rewrote both pinned startup files.

    These tests use the unmodified 6,738-byte v1 receipt (sha256 31005b7b...)
    and the real v1 AGENTS.md / CLAUDE.md files it pins, plus the published
    v2 41-row record rows. Every fixture is checked in byte-exact under
    fixtures/. The v1 receipt's original 61 CR bytes are stored as LF-only
    Base64 in consumer-install-record.md.fixture.b64; the tests decode it
    strictly before use. The other fixtures are LF-only and stored raw.

COVERAGE
    F1 unmodified v1 receipt: exit 1, tree before == tree after, no .aegis.
    F2/F3 either startup file pinned alone: exit 1, zero changes.
    F4 published v2 41-row receipt alone: exit 1, zero changes.
    F5 documented two-receipt upgrade layout (v1 + v2): exit 1, zero changes.
    F6 ordinary unpinned adoption: still succeeds and writes the block.
    F7 the fixtures are the real bytes, not a synthetic table.
    F8 the Stage D probe D-P1: a startup row trimmed to three cells still
       pins its file and still refuses.
"""

from __future__ import annotations

import base64
import contextlib
import hashlib
import io
import re
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.aegis_adopt.cli import BLOCK_BEGIN, main

FIXTURES = Path(__file__).resolve().parent / "fixtures"
V1 = FIXTURES / "starter-v1"
V2 = FIXTURES / "starter-v2"
V1_RECEIPT = V1 / "consumer-install-record.md.fixture.b64"

RECEIPT = "docs/consumer-install-record.md"
RECEIPT_V2 = "docs/consumer-install-record-v2.md"
V1_BYTES = 6738
V1_SHA256 = "31005b7b8b128ee4b800fb05d8e628056b44be460af4fc33a687b74846503f9a"
AGENTS_SHA256 = "02628bd7a224ec8dbb1534baccbc18fe1f805b225f644d49b0003b1d42d862fc"
CLAUDE_SHA256 = "760afd104f1b058cfe08dac6cf2648c5391eace1db5e7cd86ee7ed6cd8cafb6c"
V2_ROWS = 41
PROBE_BYTES = 6399
PROBE_SHA256 = "c9fbf9b1c402a2eb34daa4106e77bca5376cab7600053ee28d7cdf5875068eb0"
PIN_CELLS = 3


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def three_cell_pin_probe() -> bytes:
    """The v2 record with the CLAUDE row deleted and the AGENTS row cut to 3 cells.

    The AGENTS.md row keeps the file name and the 64-hex SHA-256 but loses its
    fourth cell ("| AGENTS.md | 25228 | <sha256> |"). That is the Stage D probe
    D-P1 input, 6,399 B / c9fbf9b1...8eb0.
    """
    kept: list[str] = []
    for line in (V2 / "consumer-install-record-v2.md.fixture").read_bytes(
    ).decode("utf-8").splitlines(keepends=True):
        if line.startswith("| CLAUDE.md |"):
            continue
        if line.startswith("| AGENTS.md |"):
            kept.append("| AGENTS.md | 25228 | %s |\n" % AGENTS_SHA256)
            continue
        kept.append(line)
    return "".join(kept).encode("utf-8")


def decode_base64_fixture(path: Path) -> bytes:
    """Decode an LF-only Base64 fixture strictly back to its original bytes."""
    encoded = path.read_bytes()
    if b"\r" in encoded:
        raise ValueError(f"{path} contains a CR; encoded fixtures must be LF-only")
    return base64.b64decode(encoded.replace(b"\n", b""), validate=True)


def tree_snapshot(root: Path) -> dict[str, tuple[str, str | None]]:
    """Every entry under root as path -> (kind, sha256 or None)."""
    entries: dict[str, tuple[str, str | None]] = {}
    for item in sorted(root.rglob("*")):
        relative = item.relative_to(root).as_posix()
        if item.is_dir():
            entries[relative] = ("dir", None)
        elif item.is_file():
            entries[relative] = ("file", sha256_bytes(item.read_bytes()))
        else:
            entries[relative] = ("other", None)
    return entries


def run_cli(*argv: str) -> tuple[int, str, str]:
    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        try:
            code = main(list(argv))
        except SystemExit as exc:
            code = int(exc.code or 0)
    return code, stdout.getvalue(), stderr.getvalue()


class RealStarterReceiptGateTest(unittest.TestCase):
    """F1-F7: the gate against the published v1 and v2 receipt bytes."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.repo = (self.root / "consumer repo").resolve()
        self.repo.mkdir()
        self.aegis = (self.root / "aegis checkout").resolve()
        run_module = self.aegis / "tools" / "aegis_run" / "__main__.py"
        run_module.parent.mkdir(parents=True)
        (run_module.parent / "__init__.py").write_text(
            '__version__ = "1.1.0"\n', encoding="utf-8")
        run_module.write_text("print('aegis_run 1.1.0')\n", encoding="utf-8")

    # -- helpers --------------------------------------------------------

    def adopt(self, repo: Path | None = None) -> tuple[int, str, str]:
        return run_cli(
            "adopt", "--repo", str(repo or self.repo), "--aegis-path",
            str(self.aegis))

    def install_startup(self, repo: Path | None = None, *,
                        receipt: bytes | None = None,
                        v2_receipt: bytes | None = None) -> None:
        """Write the real startup files and, optionally, the receipt copies."""
        target = repo or self.repo
        (target / "AGENTS.md").write_bytes(
            (V1 / "AGENTS.md.fixture").read_bytes())
        (target / "CLAUDE.md").write_bytes(
            (V1 / "CLAUDE.md.fixture").read_bytes())
        if receipt is not None:
            (target / RECEIPT).parent.mkdir(parents=True, exist_ok=True)
            (target / RECEIPT).write_bytes(receipt)
        if v2_receipt is not None:
            (target / RECEIPT_V2).parent.mkdir(parents=True, exist_ok=True)
            (target / RECEIPT_V2).write_bytes(v2_receipt)

    def assert_refused(self, repo: Path, before: dict, expected: list[str]) -> str:
        code, out, err = self.adopt(repo)
        self.assertEqual(code, 1, err)
        self.assertEqual(out, "", "a refused adopt printed success output")
        self.assertNotIn("Traceback (most recent call last)", err)
        self.assertEqual(before, tree_snapshot(repo),
                         "the refusal changed bytes in the target tree")
        self.assertFalse((repo / ".aegis").exists(),
                         "the refusal created .aegis")
        for snippet in expected:
            self.assertIn(snippet, err)
        return err

    # -- F7: the fixtures are the real published bytes ------------------

    def test_fixtures_are_the_real_published_bytes(self) -> None:
        """F7: the checked-in bytes match the published v1 identities."""
        receipt = decode_base64_fixture(V1_RECEIPT)
        self.assertEqual(V1_BYTES, len(receipt))
        self.assertEqual(V1_SHA256, sha256_bytes(receipt))
        self.assertEqual(b"# Consumer install record (v1)",
                         receipt.splitlines()[0])
        self.assertEqual(61, receipt.count(b"\r"))
        self.assertEqual(61, receipt.count(b"\n"))

        agents = (V1 / "AGENTS.md.fixture").read_bytes()
        claude = (V1 / "CLAUDE.md.fixture").read_bytes()
        self.assertEqual(25228, len(agents))
        self.assertEqual(2687, len(claude))
        self.assertEqual(AGENTS_SHA256, sha256_bytes(agents))
        self.assertEqual(CLAUDE_SHA256, sha256_bytes(claude))

        rows = receipt.decode("utf-8").splitlines()
        self.assertIn(
            "| 38 | `AGENTS.md` | 25228 | 231 | `%s` |" % AGENTS_SHA256,
            rows)
        self.assertIn(
            "| 39 | `CLAUDE.md` | 2687 | 17 | `%s` |" % CLAUDE_SHA256,
            rows)

        v2 = (V2 / "consumer-install-record-v2.md.fixture").read_bytes()
        v2_rows = [
            line for line in v2.decode("utf-8").splitlines()
            if re.fullmatch(
                r"\| [^|]+ \| \d+ \| \d+ \| [0-9a-f]{64} \|", line)
        ]
        self.assertEqual(V2_ROWS, len(v2_rows))
        self.assertIn(
            "| AGENTS.md | 25228 | 231 | %s |" % AGENTS_SHA256,
            v2.decode("utf-8").splitlines())
        self.assertIn(
            "| CLAUDE.md | 2687 | 17 | %s |" % CLAUDE_SHA256,
            v2.decode("utf-8").splitlines())

    # -- F1: the unmodified real v1 receipt -----------------------------

    def test_unmodified_real_v1_receipt_refuses_and_changes_nothing(self) -> None:
        """F1: exit 1, identical tree, no .aegis; 39 rows, not 50."""
        self.install_startup(
            receipt=decode_base64_fixture(V1_RECEIPT))
        before = tree_snapshot(self.repo)
        err = self.assert_refused(self.repo, before, [
            "refusing to adopt:",
            "(v1; 39 rows)",
            "AGENTS.md: receipt sha256 " + AGENTS_SHA256,
            "CLAUDE.md: receipt sha256 " + CLAUDE_SHA256,
        ])
        self.assertNotIn("(v1; 50 rows)", err)

    # -- F2/F3: either startup file pinned alone ------------------------

    def test_each_startup_file_pinned_alone_refuses_and_changes_nothing(
            self) -> None:
        """F2/F3: one pin is enough; exit 1 and zero changed bytes."""
        real = decode_base64_fixture(V1_RECEIPT).decode("utf-8")
        for keep, drop in (("AGENTS.md", "CLAUDE.md"),
                           ("CLAUDE.md", "AGENTS.md")):
            with self.subTest(pinned_alone=keep):
                rows = [
                    line for line in real.splitlines()
                    if ("`%s`" % drop) not in line
                ]
                self.assertEqual(len(real.splitlines()) - 1, len(rows))
                repo = (self.root / ("alone " + keep)).resolve()
                repo.mkdir()
                self.install_startup(
                    repo, receipt=("\n".join(rows) + "\n").encode("utf-8"))
                before = tree_snapshot(repo)
                err = self.assert_refused(repo, before, [
                    "(v1; 38 rows)",
                    keep + ": receipt sha256 "
                    + (AGENTS_SHA256 if keep == "AGENTS.md" else CLAUDE_SHA256),
                    drop + ": receipt sha256 absent",
                ])
                self.assertNotIn("(v1; 39 rows)", err)

    # -- F4: the published v2 41-row receipt alone ----------------------

    def test_published_v2_41_row_receipt_alone_refuses_and_changes_nothing(
            self) -> None:
        """F4: a v2 historical record alone is a refusal with zero changes."""
        self.install_startup(
            receipt=(V2 / "consumer-install-record-v2.md.fixture").read_bytes())
        before = tree_snapshot(self.repo)
        self.assert_refused(self.repo, before, [
            "(v2; 41 rows)",
            "AGENTS.md: receipt sha256 " + AGENTS_SHA256,
            "CLAUDE.md: receipt sha256 " + CLAUDE_SHA256,
        ])

    # -- F5: the documented two-receipt upgrade layout ------------------

    def test_documented_two_receipt_upgrade_layout_refuses_and_changes_nothing(
            self) -> None:
        """F5: real v1 at the ordinary path plus the v2 record refuses."""
        self.install_startup(
            receipt=decode_base64_fixture(V1_RECEIPT),
            v2_receipt=(V2 / "consumer-install-record-v2.md.fixture").read_bytes())
        before = tree_snapshot(self.repo)
        self.assert_refused(self.repo, before, [
            "(v1; 39 rows)",
            "(v2; 41 rows)",
            "AGENTS.md: receipt sha256 " + AGENTS_SHA256,
            "CLAUDE.md: receipt sha256 " + CLAUDE_SHA256,
        ])

    # -- F8: the three-cell startup row still pins -----------------------

    def test_three_cell_startup_row_still_pins_and_refuses(self) -> None:
        """F8: a <4-cell AGENTS.md row still pins, so adopt refuses.

        Stage D finding D-R1: the ">=4 cells and a 64-hex cell" row filter was
        applied before the pins map was built, not only before the reported
        row count. A receipt at a documented path, under a recognised header,
        naming AGENTS.md with its SHA-256 in a three-cell row therefore
        adopted (exit 0, six writes, .aegis created) where the parent refused.
        Only the reported count may be filtered; pin detection must read every
        table row.
        """
        probe = three_cell_pin_probe()
        self.assertEqual(PROBE_BYTES, len(probe))
        self.assertEqual(PROBE_SHA256, sha256_bytes(probe))
        agent_rows = [
            line for line in probe.decode("utf-8").splitlines()
            if line.startswith("| AGENTS.md |")
        ]
        self.assertEqual(1, len(agent_rows))
        self.assertEqual(PIN_CELLS, len(agent_rows[0].strip().strip("|").split("|")))

        self.install_startup(receipt=probe)
        before = tree_snapshot(self.repo)
        self.assert_refused(self.repo, before, [
            "(v2; 39 rows)",
            "AGENTS.md: receipt sha256 " + AGENTS_SHA256,
            "CLAUDE.md: receipt sha256 absent",
        ])

    # -- F6: ordinary unpinned adoption still succeeds ------------------

    def test_ordinary_unpinned_adoption_still_succeeds(self) -> None:
        """F6: no receipt pins the startup files; adopt writes its block."""
        self.install_startup()
        code, out, err = self.adopt()
        self.assertEqual(code, 0, err)
        self.assertIn("adopted", out)
        self.assertTrue((self.repo / ".aegis" / "project.json").is_file())
        self.assertIn(
            BLOCK_BEGIN,
            (self.repo / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertIn(
            BLOCK_BEGIN,
            (self.repo / "CLAUDE.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
