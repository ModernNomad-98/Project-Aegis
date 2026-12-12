"""Scratch-repository acceptance probes for the WS5 staged-upgrade design.

Companion to docs/design/consumer-native-install-v1.md (WS5). These tests
exercise the git procedures the page specifies for H1 (record path),
H2 (index/worktree repair), H4 (byte-preserving stage-install), H5 (rollback
restore), H6 (NUL-safe stage-diff set) and H7 (literal pathspecs). They do not
implement an installer, a lifecycle verb or a capability: each test builds a
disposable repository under the OS temp root with an aegis-ws5- prefix and
never writes the checkout.

Run:
    python -m unittest discover -s tools/distributed_payload/tests -p "test_ws5*.py" -v
"""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
PAGE = REPO_ROOT / "docs" / "design" / "consumer-native-install-v1.md"
GIT = shutil.which("git")
STAGE_DIFF = ("diff", "--name-status", "-z", "--no-ext-diff", "--no-renames")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_name_status_z(raw: bytes) -> list:
    """Parse the page's NUL-delimited stage-diff records.

    Each record is a status letter, NUL, the path, NUL. A malformed record,
    a rename/copy record (which carries a second path) or an unexpected
    status is a refusal, not a row to skip.
    """
    parts = raw.split(b"\0")
    if parts and parts[-1] == b"":
        parts.pop()
    if len(parts) % 2:
        raise ValueError("odd number of NUL-delimited fields")
    result = []
    for index in range(0, len(parts), 2):
        status = parts[index]
        path = parts[index + 1]
        if status not in (b"A", b"M", b"D", b"T", b"R", b"C"):
            raise ValueError("unexpected status: %r" % (status,))
        if not path:
            raise ValueError("empty path")
        result.append((status.decode("ascii"), path))
    return result


@unittest.skipUnless(GIT, "git is required for the WS5 scratch probes")
class GitFixture(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = Path(tempfile.mkdtemp(prefix="aegis-ws5-test-"))
        self.addCleanup(shutil.rmtree, str(self._tmp), True)
        self.root = self._tmp
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self._global_config = self.root / "gitconfig"
        self._global_config.write_text("", encoding="utf-8")
        self.env = os.environ.copy()
        self.env.update(
            {
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_CONFIG_GLOBAL": str(self._global_config),
                "GIT_TERMINAL_PROMPT": "0",
                "GIT_AUTHOR_NAME": "WS5 Probe",
                "GIT_AUTHOR_EMAIL": "ws5@example.invalid",
                "GIT_COMMITTER_NAME": "WS5 Probe",
                "GIT_COMMITTER_EMAIL": "ws5@example.invalid",
            }
        )
        self.git("init", "-q")
        self.git("symbolic-ref", "HEAD", "refs/heads/main")
        for key, value in (
            ("user.name", "WS5 Probe"),
            ("user.email", "ws5@example.invalid"),
            ("core.autocrlf", "false"),
            ("commit.gpgsign", "false"),
        ):
            self.git("config", key, value)

    def git(self, *args, cwd=None, env=None, input_bytes=None, check=True):
        command = [GIT] + [str(arg) for arg in args]
        merged = self.env.copy()
        if env:
            merged.update(env)
        proc = subprocess.run(
            command,
            cwd=str(cwd or self.repo),
            env=merged,
            input=input_bytes,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        if check and proc.returncode != 0:
            self.fail(
                "git %s failed (%d): %s"
                % (" ".join(str(arg) for arg in args), proc.returncode,
                   proc.stderr.decode("utf-8", "replace"))
            )
        return proc

    def rev_parse(self, ref: str, cwd=None) -> str:
        return self.git("rev-parse", ref, cwd=cwd).stdout.strip().decode("ascii")

    def write(self, rel: str, data: bytes) -> Path:
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def read(self, rel: str) -> bytes:
        return (self.repo / rel).read_bytes()

    def commit_all(self, message: str) -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.rev_parse("HEAD")

    def tree_entry(self, rev: str, rel: str):
        proc = self.git("ls-tree", "-z", rev, "--", rel)
        if not proc.stdout:
            return None
        record = proc.stdout.split(b"\0", 1)[0]
        meta, _, path = record.partition(b"\t")
        mode, kind, oid = meta.split(b" ")
        if path.decode("utf-8", "surrogateescape") != rel:
            return None
        return mode.decode("ascii"), kind.decode("ascii"), oid.decode("ascii")

    def index_entry(self, rel: str, env=None):
        proc = self.git("ls-files", "-s", "-z", "--", rel, env=env)
        if not proc.stdout:
            return None
        record = proc.stdout.split(b"\0", 1)[0]
        meta, _, path = record.partition(b"\t")
        mode, oid, stage = meta.split(b" ")
        if stage != b"0" or path.decode("utf-8", "surrogateescape") != rel:
            return None
        return mode.decode("ascii"), oid.decode("ascii")

    def cat_file(self, spec: str, cwd=None) -> bytes:
        return self.git("cat-file", "blob", spec, cwd=cwd).stdout

    def build_stage_clear(self, pre: str, old_paths) -> str:
        index = self.root / "clear-index"
        env = {"GIT_INDEX_FILE": str(index)}
        self.git("read-tree", pre, env=env)
        for rel in old_paths:
            self.git(
                "update-index", "--force-remove", "--", rel, env=env
            )
        tree = self.git("write-tree", env=env).stdout.strip().decode("ascii")
        return self.git(
            "commit-tree", tree, "-p", pre, "-m", "stage-clear"
        ).stdout.strip().decode("ascii")

    def build_stage(self, old_paths, files, modes=None, message="stage-install"):
        pre = self.rev_parse("main")
        clear = self.build_stage_clear(pre, old_paths)
        index = self.root / "stage-index"
        env = {"GIT_INDEX_FILE": str(index)}
        self.git("read-tree", clear, env=env)
        blobs = {}
        for rel, data in files.items():
            oid = self.git(
                "hash-object", "-w", "--no-filters", "--stdin", input_bytes=data
            ).stdout.strip().decode("ascii")
            mode = (modes or {}).get(rel, "100644")
            self.git(
                "update-index", "--add", "--cacheinfo",
                "%s,%s,%s" % (mode, oid, rel), env=env,
            )
            blobs[rel] = (mode, oid)
        tree = self.git("write-tree", env=env).stdout.strip().decode("ascii")
        stage = self.git(
            "commit-tree", tree, "-p", clear, "-m", message
        ).stdout.strip().decode("ascii")
        self.git("update-ref", "refs/heads/stage", stage)
        return {
            "pre": pre,
            "clear": clear,
            "stage": stage,
            "blobs": blobs,
            "files": files,
        }

    def activate(self, info) -> None:
        self.git("update-ref", "refs/heads/main", info["stage"], info["pre"])
        self.git("read-tree", info["stage"])
        for rel in info["files"]:
            data = self.cat_file("%s:%s" % (info["stage"], rel))
            self.write(rel, data)


class DesignContractTests(unittest.TestCase):
    """Document checks for the six in-scope WS5 findings."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.text = PAGE.read_text(encoding="utf-8")

    def test_h1_record_path_is_in_the_activation_write_set(self) -> None:
        self.assertIn("every declared package path **plus the new record path**", self.text)
        self.assertIn("Verify the **new record path**", self.text)
        self.assertIn("the new record path is absent", self.text)

    def test_h2_index_and_worktree_repair_are_explicit(self) -> None:
        self.assertIn("git read-tree STAGE_HEAD", self.text)
        self.assertIn("Ref advanced, files or index lag", self.text)
        self.assertIn("set it to the recorded stage blob", self.text)
        self.assertIn("create it by writing the recorded stage bytes", self.text)

    def test_h4_stage_install_is_built_from_raw_blobs(self) -> None:
        self.assertIn("git hash-object -w --no-filters -- PATH", self.text)
        self.assertIn("git update-index --add --cacheinfo", self.text)
        self.assertIn("git read-tree -m -u PRE_UPGRADE_COMMIT STAGE_CLEAR", self.text)
        self.assertIn("a 120000 symlink entry", self.text)

    def test_h5_rollback_uses_expected_head_and_later_commits_survive(self) -> None:
        self.assertIn("EXPECTED_POST_ROLLBACK_HEAD", self.text)
        self.assertIn("recorded last revert commit", self.text)
        self.assertIn("non-affected later commits are retained", self.text)
        self.assertNotIn(
            "HEAD is the pre-upgrade commit, or after a revert the reverted tree "
            "equals the pre-upgrade tree",
            self.text,
        )

    def test_h6_stage_diff_is_nul_delimited(self) -> None:
        self.assertIn(
            "git diff --name-status -z --no-ext-diff --no-renames", self.text
        )
        self.assertIn("Parse the output as NUL-delimited records in code", self.text)

    def test_h7_literal_pathspecs_cover_path_commands(self) -> None:
        self.assertIn("Literal path discipline", self.text)
        self.assertIn("GIT_LITERAL_PATHSPECS=1 git ls-tree", self.text)
        self.assertIn("git ls-files --error-unmatch", self.text)
        self.assertIn("check-ignore", self.text)
        self.assertIn("pathspec magic not supported by this command", self.text)


class StageClearTests(GitFixture):
    def test_temporary_index_and_two_tree_merge_clear_the_stage_worktree(self) -> None:
        self.write("skills/a.md", b"a\n")
        self.write("skills/b.md", b"b\n")
        pre = self.commit_all("pre")
        stage_wt = self.root / "stage-wt"
        self.git("worktree", "add", "-q", "-b", "stage", str(stage_wt), pre)
        index = self.root / "clear-index"
        env = {"GIT_INDEX_FILE": str(index)}
        self.git("read-tree", pre, cwd=stage_wt, env=env)
        for rel in ("skills/a.md", "skills/b.md"):
            self.git(
                "update-index", "--force-remove", "--", rel, cwd=stage_wt, env=env
            )
        tree = self.git("write-tree", cwd=stage_wt, env=env).stdout.strip().decode()
        clear = self.git(
            "commit-tree", tree, "-p", pre, "-m", "stage-clear", cwd=stage_wt
        ).stdout.strip().decode()
        self.git("update-ref", "refs/heads/stage", clear, pre, cwd=stage_wt)
        self.git("read-tree", "-m", "-u", pre, clear, cwd=stage_wt)
        self.assertFalse((stage_wt / "skills/a.md").exists())
        self.assertFalse((stage_wt / "skills/b.md").exists())
        self.assertEqual(
            self.git(
                "status", "--porcelain=v1", "-z", "--untracked-files=all",
                cwd=stage_wt,
            ).stdout,
            b"",
        )

    def test_old_read_tree_u_form_is_invalid_without_m_or_reset(self) -> None:
        self.write("skills/a.md", b"a\n")
        pre = self.commit_all("pre")
        index = self.root / "clear-index"
        env = {"GIT_INDEX_FILE": str(index)}
        self.git("read-tree", pre, env=env)
        self.git("update-index", "--force-remove", "--", "skills/a.md", env=env)
        tree = self.git("write-tree", env=env).stdout.strip().decode()
        clear = self.git(
            "commit-tree", tree, "-p", pre, "-m", "stage-clear"
        ).stdout.strip().decode()
        proc = self.git("read-tree", "-u", clear, check=False)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn(b"-u is meaningless without -m, --reset, or --prefix", proc.stderr)
        self.assertTrue((self.repo / "skills/a.md").exists())


class BytePreservingStageCommitTests(GitFixture):
    def test_raw_blob_commit_keeps_stage_bytes_under_converting_attributes(self) -> None:
        self.write(".gitattributes", b"*.md text eol=crlf\n")
        self.write("skills/a.md", b"pre\r\n")
        self.commit_all("pre")
        info = self.build_stage(
            ["skills/a.md"], {"skills/a.md": b"stage\r\n"}
        )
        committed = self.cat_file("%s:skills/a.md" % info["stage"])
        self.assertEqual(committed, b"stage\r\n")
        self.assertEqual(sha256_bytes(committed), sha256_bytes(b"stage\r\n"))
        clean_oid = self.git(
            "hash-object", "-w", "--path=skills/a.md", "--stdin",
            input_bytes=b"stage\r\n",
        ).stdout.strip().decode()
        raw_oid = info["blobs"]["skills/a.md"][1]
        self.assertNotEqual(clean_oid, raw_oid)
        self.assertEqual(self.cat_file(raw_oid), b"stage\r\n")
        self.assertNotEqual(self.cat_file(clean_oid), b"stage\r\n")

    def test_stage_commit_records_a_symlink_mode_for_the_policy_check(self) -> None:
        self.write("skills/a.md", b"a\n")
        self.commit_all("pre")
        info = self.build_stage(
            ["skills/a.md"], {"skills/link": b"a.md"},
            modes={"skills/link": "120000"},
        )
        entry = self.tree_entry(info["stage"], "skills/link")
        self.assertEqual(entry[0], "120000")
        self.assertIn("a 120000 symlink entry", PAGE.read_text(encoding="utf-8"))


class RecordPathActivationTests(GitFixture):
    def test_new_record_path_is_written_indexed_and_verified(self) -> None:
        self.write("skills/a.md", b"pre a\n")
        self.write("records/old.json", b"old receipt\n")
        self.write("consumer.txt", b"consumer\n")
        self.commit_all("pre")
        old_receipt = self.read("records/old.json")
        info = self.build_stage(
            ["skills/a.md"],
            {
                "skills/a.md": b"stage a\n",
                "records/new.json": b"new receipt\n",
            },
        )
        self.activate(info)
        self.assertTrue((self.repo / "records/new.json").is_file())
        self.assertEqual(
            self.read("records/new.json"),
            self.cat_file("%s:records/new.json" % info["stage"]),
        )
        entry = self.index_entry("records/new.json")
        self.assertEqual(entry, ("100644", info["blobs"]["records/new.json"][1]))
        self.assertEqual(self.read("records/old.json"), old_receipt)
        self.assertEqual(
            self.git("diff", "--cached", "--quiet", info["stage"]).returncode, 0
        )


class IndexWorktreeRepairTests(GitFixture):
    def _repair(self, info) -> bool:
        stage = info["stage"]
        for rel in info["files"]:
            stage_entry = self.tree_entry(stage, rel)
            pre_entry = self.tree_entry(info["pre"], rel)
            index_entry = self.index_entry(rel)
            if index_entry is None:
                self.git(
                    "update-index", "--add", "--cacheinfo",
                    "%s,%s,%s" % (stage_entry[0], stage_entry[2], rel),
                )
            elif pre_entry and index_entry == (pre_entry[0], pre_entry[2]):
                self.git(
                    "update-index", "--add", "--cacheinfo",
                    "%s,%s,%s" % (stage_entry[0], stage_entry[2], rel),
                )
            elif index_entry != (stage_entry[0], stage_entry[2]):
                return False
            target = self.repo / rel
            current = target.read_bytes() if target.exists() else None
            stage_bytes = self.cat_file("%s:%s" % (stage, rel))
            pre_bytes = (
                self.cat_file("%s:%s" % (info["pre"], rel)) if pre_entry else None
            )
            if current is None:
                self.write(rel, stage_bytes)
            elif pre_bytes is not None and current == pre_bytes:
                self.write(rel, stage_bytes)
            elif current != stage_bytes:
                return False
        return True

    def _setup(self):
        self.write("skills/a.md", b"pre a\n")
        self.write("records/old.json", b"old receipt\n")
        self.commit_all("pre")
        info = self.build_stage(
            ["skills/a.md"],
            {
                "skills/a.md": b"stage a\n",
                "records/new.json": b"new receipt\n",
            },
        )
        self.activate(info)
        return info

    def test_ref_lag_repair_restores_index_and_worktree(self) -> None:
        info = self._setup()
        self.git("read-tree", info["pre"])
        self.write("skills/a.md", b"pre a\n")
        (self.repo / "records/new.json").unlink()
        self.assertTrue(self._repair(info))
        self.assertEqual(
            self.git("diff", "--cached", "--quiet", info["stage"]).returncode, 0
        )
        self.assertEqual(self.read("skills/a.md"), b"stage a\n")
        self.assertEqual(self.read("records/new.json"), b"new receipt\n")

    def test_ref_lag_repair_refuses_an_unexpected_user_edit(self) -> None:
        info = self._setup()
        self.git("read-tree", info["pre"])
        self.write("skills/a.md", b"user edit\n")
        self.assertFalse(self._repair(info))
        self.assertEqual(self.read("skills/a.md"), b"user edit\n")


class RollbackTests(GitFixture):
    def _setup(self):
        self.write("skills/a.md", b"pre a\n")
        self.write("records/old.json", b"old receipt\n")
        self.write("consumer.txt", b"consumer\n")
        self.commit_all("pre")
        info = self.build_stage(
            ["skills/a.md"],
            {
                "skills/a.md": b"stage a\n",
                "records/new.json": b"new receipt\n",
            },
        )
        self.activate(info)
        return info

    def test_revert_path_keeps_later_commits_and_checks_expected_head(self) -> None:
        info = self._setup()
        self.write("consumer.txt", b"consumer later\n")
        self.commit_all("later")
        self.git("revert", "--no-commit", "%s..%s" % (info["pre"], info["stage"]))
        self.git("commit", "-q", "-m", "rollback")
        expected = self.rev_parse("HEAD")
        self.assertNotEqual(
            self.git("diff", "--quiet", info["pre"], check=False).returncode, 0
        )
        self.assertEqual(self.git("diff", "--quiet", expected).returncode, 0)
        self.assertEqual(
            self.git("diff", "--cached", "--quiet", expected).returncode, 0
        )
        self.assertEqual(self.read("skills/a.md"), b"pre a\n")
        self.assertFalse((self.repo / "records/new.json").exists())
        self.assertEqual(self.read("consumer.txt"), b"consumer later\n")

    def test_compare_and_swap_path_expected_head_is_pre_upgrade(self) -> None:
        info = self._setup()
        self.git("update-ref", "refs/heads/main", info["pre"], info["stage"])
        self.git("read-tree", info["pre"])
        self.write("skills/a.md", b"pre a\n")
        (self.repo / "records/new.json").unlink()
        expected = self.rev_parse("HEAD")
        self.assertEqual(expected, info["pre"])
        self.assertEqual(self.git("diff", "--quiet", expected).returncode, 0)
        self.assertEqual(
            self.git("diff", "--cached", "--quiet", expected).returncode, 0
        )


class NulStageDiffTests(GitFixture):
    def _tree(self, entries) -> str:
        data = b"".join(
            mode.encode("ascii") + b" " + name + b"\0" + bytes.fromhex(oid)
            for mode, name, oid in sorted(entries, key=lambda entry: entry[1])
        )
        return self.git(
            "hash-object", "-w", "-t", "tree", "--stdin", input_bytes=data
        ).stdout.strip().decode("ascii")

    def test_weird_paths_round_trip_through_name_status_z(self) -> None:
        base_oid = self.git(
            "hash-object", "-w", "--stdin", input_bytes=b"base\n"
        ).stdout.strip().decode()
        stage_oid = self.git(
            "hash-object", "-w", "--stdin", input_bytes=b"stage\n"
        ).stdout.strip().decode()
        names = [
            b"plain.txt",
            b"new\nline.txt",
            b"tab\tname.txt",
            b"star*name.txt",
            b"lead-dash.txt",
            b"\xc3\xbcn\xc3\xafcode.txt",
        ]
        first = self._tree([("100644", name, base_oid) for name in names])
        first_commit = self.git(
            "commit-tree", first, "-m", "first"
        ).stdout.strip().decode()
        changed = {b"new\nline.txt", b"star*name.txt"}
        second_entries = [
            ("100644", name, stage_oid if name in changed else base_oid)
            for name in names
        ]
        second_entries.append(("100644", b"added*file.txt", stage_oid))
        second = self._tree(second_entries)
        second_commit = self.git(
            "commit-tree", second, "-p", first_commit, "-m", "second"
        ).stdout.strip().decode()
        raw = self.git(*STAGE_DIFF, "%s..%s" % (first_commit, second_commit)).stdout
        parsed = parse_name_status_z(raw)
        self.assertEqual(
            sorted(parsed),
            sorted(
                [
                    ("A", b"added*file.txt"),
                    ("M", b"new\nline.txt"),
                    ("M", b"star*name.txt"),
                ]
            ),
        )
        self.assertIn(b"new\nline.txt\0", raw)
        self.assertIn(b"star*name.txt\0", raw)

    def test_malformed_record_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            parse_name_status_z(b"M\0path\0M")
        with self.assertRaises(ValueError):
            parse_name_status_z(b"X\0path\0")


class LiteralPathspecTests(GitFixture):
    def test_glob_expansion_and_check_ignore_literal_forms(self) -> None:
        self.write("alpha.md", b"a\n")
        self.write("beta.md", b"b\n")
        self.write(".gitignore", b"ignored.txt\n")
        self.commit_all("files")
        env_literal = {"GIT_LITERAL_PATHSPECS": "1"}
        normal = self.git("ls-files", "--error-unmatch", "--", "*.md", check=False)
        self.assertEqual(normal.returncode, 0)
        literal = self.git(
            "ls-files", "--error-unmatch", "--", "*.md", env=env_literal,
            check=False,
        )
        self.assertEqual(literal.returncode, 1)
        ignored = self.git(
            "check-ignore", "-q", "-z", "--stdin",
            input_bytes=b"ignored.txt\0", check=False,
        )
        self.assertEqual(ignored.returncode, 0)
        magic = self.git(
            "check-ignore", "-q", "-z", "--stdin",
            input_bytes=b"ignored.txt\0", env=env_literal, check=False,
        )
        self.assertEqual(magic.returncode, 128)
        self.assertIn(b"pathspec magic not supported by this command", magic.stderr)
        self.assertEqual(
            self.git(
                "diff", "--quiet", "HEAD", "--", "alpha.md", env=env_literal,
                check=False,
            ).returncode,
            0,
        )
        self.assertEqual(
            self.git(
                "status", "--porcelain=v1", "-z", "--untracked-files=all",
                "--ignored", "--", "alpha.md", env=env_literal,
            ).stdout,
            b"",
        )
        self.write("-lead.md", b"lead\n")
        self.commit_all("leading dash")
        self.assertEqual(
            self.git(
                "ls-files", "--error-unmatch", "--", "-lead.md", env=env_literal,
                check=False,
            ).returncode,
            0,
        )


class PageLinkTests(unittest.TestCase):
    def test_page_exists_and_is_non_empty(self) -> None:
        self.assertTrue(PAGE.is_file())
        self.assertGreater(PAGE.stat().st_size, 1000)


if __name__ == "__main__":
    unittest.main()
