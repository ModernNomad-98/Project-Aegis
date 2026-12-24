"""Scratch-repository probes for the WS5 staged-upgrade design.

Companion to docs/design/consumer-native-install-v1.md (WS5). These test
methods exercise the git procedures the page specifies for H1 (record path),
H2 (index/worktree repair), H4 (byte-preserving stage-install), H5 (rollback
restore), H6 (NUL-safe stage-diff set) and H7 (literal pathspecs). Twelve are
executable probes in retained scratch repositories under the OS temp root with
an aegis-ws5- prefix; their scratch is retained until the change is completed
and merged, and no automatic cleanup is registered. Seven are document checks
(six page-substring checks and one page link/section check). The rollback
probe includes the holder-record crash windows for the first and later steps (intent before each revert,
derivation of an existing commit after it, the pending-intent step index and
the initial no-intent start) and the partial/schema-incomplete record refusal,
including acquire-on-partial. They do not implement an installer, a lifecycle
verb or a capability and they never write the checkout.

Run:
    python -m unittest discover -s tools/distributed_payload/tests -p "test_ws5*.py" -v
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
import unittest
from unittest import mock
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


ACCEPTED_STAGE_MODES = ("100644", "100755")


class WriteRefused(RuntimeError):
    """A raw-byte write form refused; the target's bytes were preserved."""


class StageModeRefused(ValueError):
    """The stage tree contains a mode the activation write forms cannot write."""


class RevertStatePresent(RuntimeError):
    """REVERT_HEAD/CHERRY_PICK_HEAD or an unmerged index blocks a write."""


class LockHeld(RuntimeError):
    """The repository lock file already exists; the holder is named."""


class PartialHolderRecord(RuntimeError):
    """The lock file is empty, not JSON, or not a complete holder record."""


def is_link_or_reparse(path: Path) -> bool:
    """True for a symlink, a Windows junction or another reparse point."""
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return False
    if stat.S_ISLNK(info.st_mode):
        return True
    attributes = getattr(info, "st_file_attributes", 0)
    if attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0):
        return True
    is_junction = getattr(path, "is_junction", None)
    return bool(is_junction()) if is_junction is not None else False


def assert_no_follow(root: Path, rel: str) -> None:
    """Refuse a target or ancestor that is a link/reparse point or leaves root.

    Page sections 6.2 and 7.2: lstat the target and every ancestor, check the
    host's reparse-point attribute as well as lstat, and require the resolved
    location to stay under the worktree.  Read and write helpers call this
    before following a path.
    """
    root = root.resolve()
    target = root / rel
    current = root
    for part in Path(rel).parts:
        if part in ("", "."):
            continue
        current = current / part
        if is_link_or_reparse(current):
            raise WriteRefused(
                "refusing to follow a link or reparse point: %s" % rel
            )
    try:
        resolved = target.resolve(strict=False)
    except OSError as exc:
        raise WriteRefused("cannot resolve write target: %s" % rel) from exc
    if not resolved.is_relative_to(root):
        raise WriteRefused(
            "write target resolves outside the worktree: %s" % rel
        )


def git_mode_bits(mode: str) -> int:
    return int(mode, 8) & 0o777


def verify_worktree_mode(target: Path, git_mode: str, rel: str) -> None:
    """Post-rename mode check where the host represents an executable bit."""
    if os.name != "posix":
        return
    expected = git_mode_bits(git_mode)
    actual = stat.S_IMODE(os.stat(target).st_mode)
    if actual != expected:
        raise WriteRefused(
            "worktree mode %o does not match recorded %s for %s"
            % (actual, git_mode, rel)
        )


def path_collides(candidate: str, targets) -> bool:
    """An exact, ancestor or descendant collision against the write set."""
    candidate_parts = tuple(
        part
        for part in candidate.replace("\\", "/").split("/")
        if part not in ("", ".")
    )
    if not candidate_parts:
        return False
    for target in targets:
        target_parts = tuple(
            part
            for part in target.replace("\\", "/").split("/")
            if part not in ("", ".")
        )
        if not target_parts:
            continue
        if candidate_parts[: len(target_parts)] == target_parts:
            return True
        if target_parts[: len(candidate_parts)] == candidate_parts:
            return True
    return False


class RepositoryLock:
    """Lock file whose complete holder record is published and updated atomically.

    Mirrors page section 5.8: the record is written to a same-directory
    temporary file and published by one create-if-absent hard link, so the
    lock path never exposes a partial record; later updates use one atomic
    replace and verify the read-back bytes.  A zero-byte, invalid or
    incomplete record is a defined stopped state and is never overwritten.
    """

    REQUIRED_KEYS = ("record_version", "operation", "phase", "host", "pid", "utc")
    ROLLBACK_KEYS = (
        "live_ref",
        "live_ref_commit",
        "old_receipt_hash",
        "stage_head",
        "range",
        "steps",
        "rule",
        "last_revert",
        "step",
        "intent",
    )
    ROLLBACK_PHASES = (
        "clean-tree",
        "ref",
        "index",
        "worktree",
        "verification",
        "revert",
    )

    def __init__(self, path: Path) -> None:
        self.path = path
        self._held = None

    @staticmethod
    def _encode(holder: dict) -> bytes:
        return json.dumps(holder, sort_keys=True, ensure_ascii=False).encode("utf-8")

    def _temporary(self) -> tuple:
        fd, name = tempfile.mkstemp(
            prefix=self.path.name + ".", suffix=".tmp", dir=str(self.path.parent)
        )
        return fd, Path(name)

    @classmethod
    def validate(cls, record: dict) -> dict:
        """Page section 5.8: a complete generic record, and a complete
        rollback record when the operation is a rollback.  A valid-JSON
        record missing any required field, or carrying a wrong-typed one,
        is partial - not a holder to act on."""
        if not isinstance(record, dict):
            raise PartialHolderRecord("holder record is not an object")
        for key in cls.REQUIRED_KEYS:
            if key not in record:
                raise PartialHolderRecord("holder record missing %s" % key)
        if type(record["record_version"]) is not int or record["record_version"] != 1:
            raise PartialHolderRecord("holder record has unsupported record_version")
        for key in ("operation", "phase", "host", "utc"):
            if not isinstance(record[key], str) or not record[key]:
                raise PartialHolderRecord("holder record has invalid %s" % key)
        if type(record["pid"]) is not int or record["pid"] <= 0:
            raise PartialHolderRecord("holder record has invalid pid")
        if record["operation"] == "rollback":
            for key in cls.ROLLBACK_KEYS:
                if key not in record:
                    raise PartialHolderRecord("rollback record missing %s" % key)
            for key in (
                "live_ref",
                "live_ref_commit",
                "old_receipt_hash",
                "stage_head",
                "rule",
            ):
                if not isinstance(record[key], str) or not record[key]:
                    raise PartialHolderRecord(
                        "rollback record has invalid %s" % key
                    )
            if record["phase"] not in cls.ROLLBACK_PHASES:
                raise PartialHolderRecord("rollback record has invalid phase")
            if record["phase"] == "verification":
                expected = record.get("expected_post_rollback_head")
                if not isinstance(expected, str) or not expected:
                    raise PartialHolderRecord(
                        "rollback verification record has no "
                        "expected_post_rollback_head"
                    )
            span = record["range"]
            if (
                not isinstance(span, (list, tuple))
                or len(span) != 2
                or any(not isinstance(item, str) or not item for item in span)
            ):
                raise PartialHolderRecord("rollback record has invalid range")
            steps = record["steps"]
            if not isinstance(steps, (list, tuple)) or any(
                not isinstance(item, str) or not item for item in steps
            ):
                raise PartialHolderRecord("rollback record has invalid steps")
            if type(record["step"]) is not int or not 0 <= record["step"] <= len(steps):
                raise PartialHolderRecord("rollback record has invalid step")
            last = record["last_revert"]
            if last is not None and (not isinstance(last, str) or not last):
                raise PartialHolderRecord(
                    "rollback record has invalid last_revert"
                )
            intent = record["intent"]
            if intent is not None:
                if not isinstance(intent, dict):
                    raise PartialHolderRecord("rollback record has invalid intent")
                for key in ("step", "source", "pre_revert_head"):
                    if key not in intent:
                        raise PartialHolderRecord(
                            "rollback intent missing %s" % key
                        )
                if (
                    type(intent["step"]) is not int
                    or intent["step"] != record["step"]
                ):
                    raise PartialHolderRecord(
                        "rollback intent step does not match the record step"
                    )
                for key in ("source", "pre_revert_head"):
                    if not isinstance(intent[key], str) or not intent[key]:
                        raise PartialHolderRecord(
                            "rollback intent has invalid %s" % key
                        )
            stop = record.get("stop")
            if stop is not None:
                if not isinstance(stop, dict):
                    raise PartialHolderRecord("rollback record has invalid stop")
                for key in ("reason", "phase", "last_completed_step", "utc"):
                    if key not in stop:
                        raise PartialHolderRecord(
                            "rollback stop record missing %s" % key
                        )
                for key in ("reason", "utc"):
                    if not isinstance(stop[key], str) or not stop[key]:
                        raise PartialHolderRecord(
                            "rollback stop record has invalid %s" % key
                        )
                if stop["phase"] not in cls.ROLLBACK_PHASES:
                    raise PartialHolderRecord(
                        "rollback stop record has invalid phase"
                    )
                if (
                    stop["phase"] != record["phase"]
                    or type(stop["last_completed_step"]) is not int
                    or stop["last_completed_step"] != record["step"]
                ):
                    raise PartialHolderRecord(
                        "rollback stop record does not match the record phase "
                        "and step"
                    )
            release = record.get("lock_release")
            if release is not None:
                if not isinstance(release, dict):
                    raise PartialHolderRecord(
                        "rollback record has invalid lock_release"
                    )
                for key in ("reason", "lock_path", "holder_sha256", "utc"):
                    if not isinstance(release.get(key), str) or not release[key]:
                        raise PartialHolderRecord(
                            "rollback lock_release has invalid %s" % key
                        )
        return record

    @classmethod
    def publish_durable(cls, path: Path, holder: dict) -> None:
        """Page section 5.8: the durable rollback record lives outside the
        lock, uses the same atomic update rule, and survives a lock release.
        An existing durable record is validated before it is replaced; a
        partial, non-rollback or different-rollback record is refused and
        left byte-unchanged."""
        cls.validate(holder)
        if holder["operation"] != "rollback":
            raise PartialHolderRecord(
                "durable rollback record must name a rollback: %s" % path
            )
        if path.exists() or path.is_symlink():
            try:
                existing = cls(path).holder()
            except (PartialHolderRecord, OSError) as exc:
                raise PartialHolderRecord(
                    "durable rollback record is partial; refusing to replace "
                    "it: %s" % path
                ) from exc
            identity = (
                "operation",
                "live_ref",
                "old_receipt_hash",
                "stage_head",
                "range",
            )
            if existing["operation"] != "rollback" or any(
                existing[key] != holder[key] for key in identity
            ):
                raise PartialHolderRecord(
                    "durable rollback record is foreign; refusing to replace "
                    "it: %s" % path
                )
        data = cls._encode(holder)
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(
            prefix=path.name + ".", suffix=".tmp", dir=str(path.parent)
        )
        temporary = Path(name)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(str(temporary), str(path))
            if path.read_bytes() != data:
                raise PartialHolderRecord(
                    "durable rollback record read-back differs after the "
                    "atomic update"
                )
        finally:
            if temporary.exists():
                temporary.unlink()

    def acquire(self, holder: dict) -> None:
        self.validate(holder)
        data = self._encode(holder)
        fd, temporary = self._temporary()
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            try:
                os.link(str(temporary), str(self.path))
            except FileExistsError as exc:
                # A partial file is named as partial, never overwritten by
                # the create; a complete record is a held lock.
                try:
                    self.holder()
                except PartialHolderRecord as partial:
                    raise PartialHolderRecord(
                        "repository lock record is partial: %s" % self.path
                    ) from partial
                raise LockHeld(
                    "repository lock already held: %s" % self.path
                ) from exc
            else:
                self._held = holder
        finally:
            if temporary.exists():
                temporary.unlink()

    def release(self) -> None:
        if not self.path.exists():
            raise LockHeld("cannot release a lock that is not held: %s" % self.path)
        # A partial record is a defined state and is never removed by a
        # holder; a complete record is removable only by the holder that last
        # published it.  holder() raises PartialHolderRecord for the former.
        current = self.holder()
        if self._held is None or current != self._held:
            raise LockHeld(
                "refusing to release a foreign or changed holder record: %s"
                % self.path
            )
        self.path.unlink()
        self._held = None

    def update(self, holder: dict) -> None:
        if not self.path.exists():
            raise LockHeld("cannot update a lock that is not held")
        # Validate the record this update publishes before touching the
        # lock, and stop on a partial current record rather than writing
        # over the evidence.
        self.validate(holder)
        current = self.holder()
        if self._held is None or current != self._held:
            raise LockHeld(
                "refusing to update a foreign or changed holder record: %s"
                % self.path
            )
        data = self._encode(holder)
        fd, temporary = self._temporary()
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(str(temporary), str(self.path))
            if self.path.read_bytes() != data:
                raise PartialHolderRecord(
                    "holder record read-back differs after the atomic update"
                )
            self._held = holder
        finally:
            if temporary.exists():
                temporary.unlink()

    def holder(self) -> dict:
        raw = self.path.read_bytes()
        if not raw:
            raise PartialHolderRecord("empty holder record: %s" % self.path)
        try:
            record = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise PartialHolderRecord(
                "invalid holder record JSON: %s" % self.path
            ) from exc
        return self.validate(record)


@unittest.skipUnless(GIT, "git is required for the WS5 scratch probes")
class GitFixture(unittest.TestCase):
    @staticmethod
    def probe_env(global_config: Path) -> dict:
        """An invoking hook or CI environment must not redirect the probe.

        AGENTS.md requires repository-local Git selectors to be cleared: strip
        every inherited GIT_* name (GIT_DIR, GIT_WORK_TREE, GIT_INDEX_FILE,
        GIT_COMMON_DIR, GIT_OBJECT_DIRECTORY, GIT_ALTERNATE_OBJECT_DIRECTORIES,
        GIT_CONFIG*, GIT_ATTR*, ...) before applying only the probe's explicit
        overrides.
        """
        env = {
            key: value
            for key, value in os.environ.items()
            if not key.startswith("GIT_")
        }
        env.update(
            {
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_CONFIG_GLOBAL": str(global_config),
                "GIT_TERMINAL_PROMPT": "0",
                "GIT_AUTHOR_NAME": "WS5 Probe",
                "GIT_AUTHOR_EMAIL": "ws5@example.invalid",
                "GIT_COMMITTER_NAME": "WS5 Probe",
                "GIT_COMMITTER_EMAIL": "ws5@example.invalid",
            }
        )
        return env

    def setUp(self) -> None:
        self._tmp = Path(tempfile.mkdtemp(prefix="aegis-ws5-test-"))
        # AGENTS.md: a work item retains its scratch until the work is
        # completed AND merged; cleanup is a separate, recorded, audited
        # action.  No cleanup hook is registered for the scratch directory.
        print("[ws5] scratch retained: %s" % self._tmp)
        self.root = self._tmp
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self._global_config = self.root / "gitconfig"
        self._global_config.write_text("", encoding="utf-8")
        self.env = self.probe_env(self._global_config)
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
        for rel, mode in (modes or {}).items():
            if mode not in ACCEPTED_STAGE_MODES:
                raise StageModeRefused(
                    "mode %s at %s is not a regular file; refuse before the commit"
                    % (mode, rel)
                )
        pre = self.rev_parse("main")
        for rel in files:
            if rel in old_paths:
                continue
            if self.tree_entry(pre, rel) is not None:
                raise WriteRefused(
                    "new declared path %s already exists at PRE without an "
                    "old receipt row" % rel
                )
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

    def _owned_temp(self, target: Path, data: bytes, suffix: str, mode=None):
        """Create a same-directory temporary with a fresh exclusive name.

        Page section 6.2: the name is not predictable and creation refuses an
        existing path instead of truncating it; the file is owned only while
        lstat still identifies the regular file this call created.
        """
        fd, name = tempfile.mkstemp(
            prefix=target.name + ".",
            suffix=suffix,
            dir=str(target.parent),
        )
        temporary = Path(name)
        info = os.fstat(fd)
        identity = (info.st_dev, info.st_ino)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            if mode is not None:
                self._assert_owned_temp(temporary, identity)
                os.chmod(temporary, git_mode_bits(mode))
            self._assert_owned_temp(temporary, identity)
            if sha256_bytes(temporary.read_bytes()) != sha256_bytes(data):
                raise WriteRefused(
                    "temporary bytes differ for %s" % target.name
                )
        except BaseException:
            self._discard_owned_temp(temporary, identity)
            raise
        return temporary, identity

    def _assert_owned_temp(self, path: Path, identity: tuple) -> None:
        if is_link_or_reparse(path):
            raise WriteRefused(
                "refusing to follow a link or reparse point at a temporary "
                "path: %s" % path
            )
        try:
            info = os.lstat(path)
        except FileNotFoundError as exc:
            raise WriteRefused(
                "temporary path disappeared: %s" % path
            ) from exc
        if (
            not stat.S_ISREG(info.st_mode)
            or (info.st_dev, info.st_ino) != identity
        ):
            raise WriteRefused(
                "temporary path is not the regular file this write created: "
                "%s" % path
            )
        try:
            rel = path.relative_to(self.repo).as_posix()
        except ValueError as exc:
            raise WriteRefused(
                "temporary path is outside the worktree: %s" % path
            ) from exc
        assert_no_follow(self.repo, rel)

    def _discard_owned_temp(self, path: Path, identity: tuple) -> None:
        """Remove only the exact regular file this write created; a link,
        reparse point or swapped path is left untouched and never followed."""
        try:
            info = os.lstat(path)
        except FileNotFoundError:
            return
        if (
            is_link_or_reparse(path)
            or not stat.S_ISREG(info.st_mode)
            or (info.st_dev, info.st_ino) != identity
        ):
            return
        path.unlink()

    def atomic_create(self, rel: str, data: bytes, mode=None) -> None:
        assert_no_follow(self.repo, rel)
        target = self.repo / rel
        if target.exists():
            raise WriteRefused("create target already exists: %s" % rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary, identity = self._owned_temp(target, data, ".ws5-tmp", mode)
        try:
            self._assert_owned_temp(temporary, identity)
            # One atomic create-if-absent publish: the hard link exposes the
            # complete temporary bytes only if the target name is still
            # absent.  A target that appeared after the pre-check is refused,
            # never replaced.
            try:
                os.link(str(temporary), str(target))
            except FileExistsError as exc:
                raise WriteRefused(
                    "create target already exists: %s" % rel
                ) from exc
            if sha256_bytes(target.read_bytes()) != sha256_bytes(data):
                raise WriteRefused("post-create bytes differ for %s" % rel)
            if mode is not None:
                verify_worktree_mode(target, mode, rel)
        finally:
            self._discard_owned_temp(temporary, identity)

    def atomic_replace(
        self, rel, data, expected_old, expected_new_sha=None, mode=None
    ):
        assert_no_follow(self.repo, rel)
        target = self.repo / rel
        current = target.read_bytes()
        if current != expected_old:
            raise WriteRefused(
                "pre-rename target is not the recorded bytes for %s" % rel
            )
        if expected_new_sha is None:
            expected_new_sha = sha256_bytes(data)
        retained, retained_identity = self._owned_temp(
            target, current, ".ws5-retained"
        )
        temporary = None
        temp_identity = None
        try:
            temporary, temp_identity = self._owned_temp(
                target, data, ".ws5-tmp", mode
            )
            if sha256_bytes(temporary.read_bytes()) != expected_new_sha:
                raise WriteRefused("temporary bytes differ for %s" % rel)
            if target.read_bytes() != expected_old:
                raise WriteRefused(
                    "target changed before the rename for %s" % rel
                )
            self._assert_owned_temp(temporary, temp_identity)
            os.replace(temporary, target)
            if sha256_bytes(target.read_bytes()) != expected_new_sha:
                raise WriteRefused("post-rename bytes differ for %s" % rel)
            if mode is not None:
                verify_worktree_mode(target, mode, rel)
        finally:
            if temporary is not None:
                self._discard_owned_temp(temporary, temp_identity)
        self._assert_owned_temp(retained, retained_identity)
        self._discard_owned_temp(retained, retained_identity)

    def materialize_stage(self, info, rel):
        assert_no_follow(self.repo, rel)
        pre_entry = self.tree_entry(info["pre"], rel)
        stage_entry = self.tree_entry(info["stage"], rel)
        stage_bytes = self.cat_file("%s:%s" % (info["stage"], rel))
        target = self.repo / rel
        if pre_entry is None:
            self.atomic_create(rel, stage_bytes, stage_entry[0])
            return "created"
        old_bytes = self.cat_file("%s:%s" % (info["pre"], rel))
        if target.exists() and target.read_bytes() == stage_bytes:
            verify_worktree_mode(target, stage_entry[0], rel)
            return "already-stage"
        self.atomic_replace(
            rel, stage_bytes, old_bytes, sha256_bytes(stage_bytes), stage_entry[0]
        )
        return "replaced"

    def activate(self, info) -> dict:
        self.git("update-ref", "refs/heads/main", info["stage"], info["pre"])
        self.git("read-tree", info["stage"])
        forms = {}
        for rel in info["files"]:
            forms[rel] = self.materialize_stage(info, rel)
        return forms

    def assert_no_revert_state(self, cwd=None) -> None:
        git_dir = Path(
            self.git(
                "rev-parse", "--path-format=absolute", "--git-dir", cwd=cwd
            ).stdout.strip().decode()
        )
        for name in ("REVERT_HEAD", "CHERRY_PICK_HEAD"):
            if (git_dir / name).exists():
                raise RevertStatePresent(name)
        if self.git("ls-files", "-u", cwd=cwd).stdout:
            raise RevertStatePresent("unmerged index")

    def assert_revert_precondition(self, revert_paths, cwd=None) -> None:
        """Page section 5.6: clean is the index tree equal to the live HEAD
        tree, both quiet diffs and no untracked or ignored path in the
        revert write set.  A normal converting checkout passes; a tracked
        dirty path anywhere stops; an ignored file at a path the revert
        writes stops, which a plain status would miss."""
        self.assert_no_revert_state(cwd=cwd)
        index_tree = self.git(
            "write-tree", cwd=cwd
        ).stdout.strip().decode("ascii")
        if index_tree != self.rev_parse("HEAD^{tree}", cwd=cwd):
            raise WriteRefused("the index tree is not the live HEAD tree")
        for args in (
            ("diff", "--quiet", "HEAD"),
            ("diff", "--cached", "--quiet", "HEAD"),
        ):
            proc = self.git(*args, cwd=cwd, check=False)
            if proc.returncode != 0:
                raise WriteRefused(
                    "dirty revert path (%s): %s"
                    % (" ".join(args), proc.stderr.decode("utf-8", "replace"))
                )
        raw = self.git(
            "status", "--porcelain=v1", "-z", "--untracked-files=all",
            "--ignored", cwd=cwd,
        ).stdout
        for record in raw.split(b"\0"):
            if not record:
                continue
            status = record[:2]
            path = record[3:].decode("utf-8", "surrogateescape")
            if status in (b"??", b"!!"):
                if path_collides(path, revert_paths):
                    raise WriteRefused(
                        "untracked or ignored path collides with the revert "
                        "write set: %s" % path
                    )
            else:
                raise WriteRefused("dirty tracked path: %s" % path)


class DesignContractTests(unittest.TestCase):
    """Document checks for the six in-scope WS5 findings."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.text = PAGE.read_text(encoding="utf-8")

    def test_h1_record_path_is_in_the_activation_write_set(self) -> None:
        self.assertIn("every declared package path **plus the new record path**", self.text)
        self.assertIn("Verify the **new record path**", self.text)
        self.assertIn("the new record path is absent", self.text)
        # M3: the pre-write revalidation is scoped to the stage write set.
        self.assertIn(
            "every path **in the stage write set** that exists at "
            "PRE_UPGRADE_COMMIT",
            self.text,
        )
        # Current-advisory: a PRE-tracked path with no old receipt row is an
        # ownership/collision case, and revalidation covers only old rows.
        self.assertIn(
            "ownership/collision case, refused before staging", self.text
        )
        self.assertIn(
            "only old-declared paths with an old receipt row are revalidated",
            self.text,
        )

    def test_h2_index_and_worktree_repair_are_explicit(self) -> None:
        self.assertIn("git read-tree STAGE_HEAD", self.text)
        self.assertIn("Ref advanced, files or index lag", self.text)
        self.assertIn("set it to the recorded stage blob", self.text)
        self.assertIn("create it by writing the recorded stage bytes", self.text)
        self.assertIn(
            "a path that exists at the pre-upgrade tree and is missing from "
            "the worktree or index is a deletion made during the interruption",
            self.text,
        )
        self.assertIn(
            "an existing target discovered by the create form stops the step",
            self.text,
        )

    def test_h4_stage_install_is_built_from_raw_blobs(self) -> None:
        self.assertIn("git hash-object -w --no-filters -- PATH", self.text)
        self.assertIn("git update-index --add --cacheinfo", self.text)
        self.assertIn("git read-tree -m -u PRE_UPGRADE_COMMIT STAGE_CLEAR", self.text)
        self.assertIn("a 120000 symlink entry", self.text)
        self.assertIn(
            "a host or repository that does not represent the worktree "
            "executable bit",
            self.text,
        )
        self.assertIn("atomic create-if-absent publish", self.text)
        self.assertIn(
            "an existing target at that path stops the write", self.text
        )

    def test_h5_rollback_uses_expected_head_and_later_commits_survive(self) -> None:
        self.assertIn("rollback range and rule", self.text)
        self.assertIn("last completed revert commit", self.text)
        self.assertIn("EXPECTED_POST_ROLLBACK_HEAD", self.text)
        self.assertIn("non-affected later commits are retained", self.text)
        self.assertIn("bytes the revert actually wrote", self.text)
        self.assertIn("no row in the net stage diff", self.text)
        self.assertIn(
            "recorded expected pre-rename value supplied by the caller", self.text
        )
        self.assertNotIn(
            "the recorded stage blob for a rollback replacement", self.text
        )
        self.assertNotIn(
            "HEAD is the pre-upgrade commit, or after a revert the reverted tree "
            "equals the pre-upgrade tree",
            self.text,
        )
        # B1: the holder record is crash-consistent and a resumed rollback
        # derives an existing revert commit instead of creating it again.
        self.assertIn("Before creating each revert commit", self.text)
        self.assertIn("crash-consistent atomic update", self.text)
        self.assertIn("existing revert commit is derived", self.text)
        self.assertIn(
            "a null `last_revert` is not read as 'not started'", self.text
        )
        self.assertIn(
            "A partial or empty holder record is a defined state", self.text
        )
        # M1: the dirty revert path has a concrete clean-tree step for
        # converted stage bytes, not only the section 6.2 restore.
        self.assertIn("Clean-tree operator step for a revert path", self.text)
        self.assertIn("converted stage bytes", self.text)
        # B1: the intent branch takes precedence, so a later step whose
        # commit exists but whose update was not recorded is derived.
        self.assertIn(
            "check the recorded `intent` before `last_revert`", self.text
        )
        self.assertIn("this branch applies to every revert step", self.text)
        # M1: the final last_revert and expected head are one record change.
        self.assertIn("one atomic holder update", self.text)
        # B2: the clean-tree inventory includes ignored content and the
        # revert write set decides which ignored paths stop the step.
        self.assertIn(
            "--ignored` is required because a plain status omits ignored content",
            self.text,
        )
        self.assertIn("revert write set", self.text)
        # Current-advisory: parent/descendant collisions, --no-reference
        # revert messages, and expected-holder lock validation.
        self.assertIn("ancestor or descendant", self.text)
        self.assertIn(
            "git revert --no-reference --no-edit <source>", self.text
        )
        self.assertIn("foreign holder", self.text)
        self.assertIn(
            "Every update and the release step compare the current on-disk "
            "record",
            self.text,
        )
        # B4: the clean-tree verdict is git's clean test plus a scoped
        # raw-byte check, not a whole-tree raw-byte test.
        self.assertIn("it is not a whole-tree raw-byte test", self.text)
        # B3/N2/N3: the rollback schema is validated, including the live
        # ref, committed head, old receipt hash, stage head and version.
        self.assertIn("when `operation` is `rollback`", self.text)
        self.assertIn("record_version` is the integer 1", self.text)
        self.assertIn(
            "validates the complete record before publication", self.text
        )
        # High #2: a deliberate-stop lock release must retain the durable
        # rollback record, and a resume must read that record rather than
        # derive missing rollback progress.
        self.assertIn("durable rollback record", self.text)
        self.assertIn("ws5-rollback/progress.json", self.text)
        self.assertIn(
            "never deleted or replaced backwards by a lock release, a "
            "refusal release or a stale-lock removal",
            self.text,
        )
        self.assertIn(
            "A deliberate stop or escalation records the operation in the "
            "durable record's `operation` field, and the phase, stop reason, "
            "last completed step and UTC in `stop`, with the lock release "
            "in `lock_release`, in one atomic durable update before the "
            "lock is deleted; the durable record is retained.",
            self.text,
        )
        self.assertIn(
            "re-acquires the lock with a complete holder record derived from it",
            self.text,
        )
        self.assertIn(
            "removes only the lock file and never the durable rollback record",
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
        # AGENTS.md: no automatic scratch cleanup is registered; the work item
        # retains its scratch until it is completed and merged.
        self.assertEqual(self._cleanups, [])
        # AGENTS.md: inherited repository-local Git selectors never reach the
        # scratch fixture's environment.
        with mock.patch.dict(
            os.environ,
            {
                "GIT_DIR": str(self.root / "victim" / ".git"),
                "GIT_WORK_TREE": str(self.root / "victim"),
                "GIT_INDEX_FILE": str(self.root / "victim-index"),
                "GIT_COMMON_DIR": str(self.root / "victim" / ".git"),
                "GIT_OBJECT_DIRECTORY": str(
                    self.root / "victim" / ".git" / "objects"
                ),
                "GIT_ALTERNATE_OBJECT_DIRECTORIES": str(self.root / "objects"),
                "GIT_CONFIG_COUNT": "1",
                "GIT_CONFIG_KEY_0": "core.autocrlf",
                "GIT_CONFIG_VALUE_0": "true",
                "GIT_ATTR_NOSYSTEM": "1",
            },
        ):
            sanitized = self.probe_env(self._global_config)
        for key in (
            "GIT_DIR",
            "GIT_WORK_TREE",
            "GIT_INDEX_FILE",
            "GIT_COMMON_DIR",
            "GIT_OBJECT_DIRECTORY",
            "GIT_ALTERNATE_OBJECT_DIRECTORIES",
            "GIT_CONFIG_COUNT",
            "GIT_CONFIG_KEY_0",
            "GIT_CONFIG_VALUE_0",
            "GIT_ATTR_NOSYSTEM",
        ):
            self.assertFalse(key in sanitized, key)
        self.assertEqual(
            sanitized["GIT_CONFIG_GLOBAL"], str(self._global_config)
        )
        self.assertEqual(sanitized["GIT_AUTHOR_NAME"], "WS5 Probe")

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

    def test_stage_commit_refuses_a_symlink_mode_before_the_commit(self) -> None:
        self.write("skills/a.md", b"a\n")
        self.commit_all("pre")
        with self.assertRaises(StageModeRefused):
            self.build_stage(
                ["skills/a.md"], {"skills/link": b"a.md"},
                modes={"skills/link": "120000"},
            )
        self.assertNotEqual(
            self.git(
                "rev-parse", "--verify", "refs/heads/stage", check=False
            ).returncode,
            0,
        )
        self.assertIn("a 120000 symlink entry", PAGE.read_text(encoding="utf-8"))
        # A path tracked at PRE but absent from the old receipt is not a new
        # A path: it is an ownership/collision case refused before staging.
        self.write("skills/owned.md", b"consumer\n")
        self.commit_all("tracked but not in the old receipt")
        with self.assertRaises(WriteRefused):
            self.build_stage(
                ["skills/a.md"], {"skills/owned.md": b"package\n"}
            )
        self.assertEqual(self.read("skills/owned.md"), b"consumer\n")
        self.assertNotEqual(
            self.git(
                "rev-parse", "--verify", "refs/heads/stage", check=False
            ).returncode,
            0,
        )
        accepted = self.build_stage(
            ["skills/a.md"], {"skills/a.md": b"stage a\n"},
            modes={"skills/a.md": "100755"},
        )
        self.assertEqual(
            self.tree_entry(accepted["stage"], "skills/a.md")[0], "100755"
        )
        forms = self.activate(accepted)
        self.assertEqual(forms["skills/a.md"], "replaced")
        self.assertEqual(
            self.index_entry("skills/a.md"),
            ("100755", accepted["blobs"]["skills/a.md"][1]),
        )
        # The recorded mode is set on the rename temporary file and verified
        # in the worktree where the host represents an executable bit.
        if os.name == "posix":
            self.assertEqual(
                stat.S_IMODE(os.stat(self.repo / "skills/a.md").st_mode),
                0o755,
            )
        # A link or reparse point at an ancestor is refused and the outside
        # bytes are preserved; where the host cannot create the link, that
        # check is UNRUN here.
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "x.txt").write_bytes(b"outside\n")
        link_dir = self.repo / "linked-dir"
        if os.name == "nt":
            made = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(link_dir), str(outside)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            linked = made.returncode == 0
        else:
            try:
                os.symlink(outside, link_dir, target_is_directory=True)
                linked = True
            except OSError:
                linked = False
        if linked:
            with self.assertRaises(WriteRefused):
                self.atomic_replace(
                    "linked-dir/x.txt", b"stage\n", b"outside\n"
                )
            self.assertEqual((outside / "x.txt").read_bytes(), b"outside\n")
        # A symlink target holding the stage bytes must not be mistaken for
        # the already-stage state, and a file symlink is never followed.
        stage_bytes_path = self.root / "stage-bytes.md"
        stage_bytes_path.write_bytes(b"stage a\n")
        capability_link = self.repo / "link-capability.txt"
        try:
            os.symlink(stage_bytes_path, capability_link)
            file_linked = True
        except (OSError, NotImplementedError):
            file_linked = False
        # M2: a consumer file at an old predictable temporary or retained name
        # is never overwritten or removed; the write forms use fresh exclusive
        # names in the target directory.
        for suffix in (".ws5-tmp", ".ws5-retained"):
            self.write("skills/a.md" + suffix, ("consumer " + suffix).encode())
        self.atomic_replace(
            "skills/a.md", b"stage a\n", b"stage a\n",
            sha256_bytes(b"stage a\n"), "100755"
        )
        for suffix in (".ws5-tmp", ".ws5-retained"):
            self.assertEqual(
                self.read("skills/a.md" + suffix),
                ("consumer " + suffix).encode(),
            )
        self.write("skills/new.md.ws5-tmp", b"consumer new tmp\n")
        self.write("skills/new.md.ws5-retained", b"consumer new retained\n")
        self.atomic_create("skills/new.md", b"new\n")
        self.assertEqual(self.read("skills/new.md"), b"new\n")
        self.assertEqual(self.read("skills/new.md.ws5-tmp"), b"consumer new tmp\n")
        self.assertEqual(
            self.read("skills/new.md.ws5-retained"),
            b"consumer new retained\n",
        )
        if file_linked:
            # A link planted at either predictable name is neither followed
            # nor removed; its outside target stays byte-unchanged.
            link_targets = []
            for rel in (
                "skills/a.md.ws5-tmp",
                "skills/a.md.ws5-retained",
                "skills/new2.md.ws5-tmp",
            ):
                target = outside / ("link-" + rel.replace("/", "-"))
                target.write_bytes(b"outside " + rel.encode())
                self.write(rel, b"consumer before link " + rel.encode())
                (self.repo / rel).unlink()
                os.symlink(target, self.repo / rel)
                link_targets.append((rel, target))
            self.atomic_replace(
                "skills/a.md", b"stage a\n", b"stage a\n",
                sha256_bytes(b"stage a\n"), "100755"
            )
            self.atomic_create("skills/new2.md", b"new2\n")
            for rel, target in link_targets:
                self.assertTrue(is_link_or_reparse(self.repo / rel), rel)
                self.assertEqual(
                    target.read_bytes(), b"outside " + rel.encode(), rel
                )
            # A link at the write's own temporary or retained path is refused
            # and never followed or removed; its outside target is preserved.
            for suffix in (".ws5-tmp", ".ws5-retained"):
                owned_target = outside / ("owned" + suffix)
                owned_target.write_bytes(b"outside owned " + suffix.encode())
                owned_link = self.repo / "skills" / ("owned-link" + suffix)
                os.symlink(owned_target, owned_link)
                with self.assertRaises(WriteRefused):
                    self._assert_owned_temp(owned_link, (0, 0))
                link_info = os.lstat(owned_link)
                self._discard_owned_temp(
                    owned_link, (link_info.st_dev, link_info.st_ino)
                )
                self.assertTrue(is_link_or_reparse(owned_link))
                self.assertEqual(
                    owned_target.read_bytes(),
                    b"outside owned " + suffix.encode(),
                )
        if file_linked:
            staged = self.repo / "skills" / "a.md"
            staged.unlink()
            os.symlink(stage_bytes_path, staged)
            with self.assertRaises(WriteRefused):
                self.materialize_stage(accepted, "skills/a.md")
            self.assertEqual(stage_bytes_path.read_bytes(), b"stage a\n")
            outside_target = outside / "target.txt"
            outside_target.write_bytes(b"outside target\n")
            outside_link = self.repo / "linked.txt"
            os.symlink(outside_target, outside_link)
            with self.assertRaises(WriteRefused):
                self.atomic_replace(
                    "linked.txt", b"stage\n", b"outside target\n"
                )
            self.assertEqual(
                outside_target.read_bytes(), b"outside target\n"
            )


class RecordPathActivationTests(GitFixture):
    def test_new_record_path_is_written_indexed_and_verified(self) -> None:
        self.write("skills/a.md", b"pre a\n")
        self.write("skills/same.md", b"same\n")
        self.write("records/old.json", b"old receipt\n")
        self.write("consumer.txt", b"consumer\n")
        self.commit_all("pre")
        old_receipt = self.read("records/old.json")
        info = self.build_stage(
            ["skills/a.md", "skills/same.md"],
            {
                "skills/a.md": b"stage a\n",
                "skills/same.md": b"same\n",
                "records/new.json": b"new receipt\n",
            },
        )
        # DeepSeek #4: a target that appears after the gate/build and before
        # the create form is refused, not overwritten; the consumer bytes are
        # preserved.  The new record path is a PRE-absent A path.
        self.write("records/new.json", b"consumer appeared\n")
        with self.assertRaises(WriteRefused):
            self.materialize_stage(info, "records/new.json")
        self.assertEqual(self.read("records/new.json"), b"consumer appeared\n")
        (self.repo / "records/new.json").unlink()
        forms = self.activate(info)
        self.assertEqual(forms["skills/a.md"], "replaced")
        self.assertEqual(forms["skills/same.md"], "already-stage")
        self.assertEqual(forms["records/new.json"], "created")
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
        # R3: an unchanged declared path is in the stage write set but has no
        # net stage-diff row. It is classified by existence at PRE, verified,
        # and a post-gate edit to it refuses without being overwritten.
        diff = parse_name_status_z(
            self.git(
                *STAGE_DIFF, "%s..%s" % (info["pre"], info["stage"])
            ).stdout
        )
        self.assertNotIn(b"skills/same.md", [path for _, path in diff])
        self.assertIn("skills/same.md", info["files"])
        self.assertEqual(
            self.materialize_stage(info, "skills/same.md"), "already-stage"
        )
        # M4: exercise the unchanged path's replacement form literally as the
        # page's verified no-op, not only through the already-stage shortcut.
        self.atomic_replace(
            "skills/same.md", b"same\n", b"same\n", sha256_bytes(b"same\n")
        )
        self.assertEqual(self.read("skills/same.md"), b"same\n")
        self.write("skills/same.md", b"user edit\n")
        with self.assertRaises(WriteRefused):
            self.materialize_stage(info, "skills/same.md")
        self.assertEqual(self.read("skills/same.md"), b"user edit\n")


class IndexWorktreeRepairTests(GitFixture):
    def _repair(self, info) -> bool:
        stage = info["stage"]
        for rel in info["files"]:
            stage_entry = self.tree_entry(stage, rel)
            pre_entry = self.tree_entry(info["pre"], rel)
            index_entry = self.index_entry(rel)
            assert_no_follow(self.repo, rel)
            target = self.repo / rel
            stage_bytes = self.cat_file("%s:%s" % (stage, rel))
            pre_bytes = (
                self.cat_file("%s:%s" % (info["pre"], rel)) if pre_entry else None
            )
            current = target.read_bytes() if target.exists() else None
            stage_oid = (stage_entry[0], stage_entry[2])
            if pre_entry is None:
                # A PRE-absent path may be created; a missing index entry or
                # missing worktree file is the normal lag there.
                if index_entry is not None and index_entry != stage_oid:
                    return False
                if current is not None and current != stage_bytes:
                    return False
                if index_entry is None:
                    self.git(
                        "update-index", "--add", "--cacheinfo",
                        "%s,%s,%s" % (stage_entry[0], stage_entry[2], rel),
                    )
                if current is None:
                    self.atomic_create(rel, stage_bytes, stage_entry[0])
                else:
                    verify_worktree_mode(target, stage_entry[0], rel)
                continue
            # A PRE-existing path that is deleted or has no index entry is an
            # unexpected user edit, not a lagging file to recreate.
            pre_oid = (pre_entry[0], pre_entry[2])
            if index_entry is None or current is None:
                return False
            if index_entry not in (pre_oid, stage_oid):
                return False
            if current not in (pre_bytes, stage_bytes):
                return False
            if index_entry == pre_oid and pre_oid != stage_oid:
                self.git(
                    "update-index", "--add", "--cacheinfo",
                    "%s,%s,%s" % (stage_entry[0], stage_entry[2], rel),
                )
            if current == pre_bytes and pre_bytes != stage_bytes:
                self.atomic_replace(
                    rel, stage_bytes, pre_bytes, sha256_bytes(stage_bytes),
                    stage_entry[0],
                )
            else:
                verify_worktree_mode(target, stage_entry[0], rel)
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
        # A PRE-existing path that was deleted during the interruption is a
        # user edit too: ref-lag recovery must not recreate it from STAGE.
        self.write("skills/a.md", b"pre a\n")
        (self.repo / "skills/a.md").unlink()
        self.assertFalse(self._repair(info))
        self.assertFalse((self.repo / "skills/a.md").exists())
        # The same stop applies when only the index entry is missing.
        self.write("skills/a.md", b"pre a\n")
        self.git("rm", "--cached", "-q", "--", "skills/a.md")
        self.assertFalse(self._repair(info))
        self.assertTrue((self.repo / "skills/a.md").exists())
        self.assertIsNone(self.index_entry("skills/a.md"))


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
            modes={"skills/a.md": "100755"},
        )
        self.activate(info)
        # The recorded stage mode is exercised on activation; the rollback
        # loop below restores the pre-upgrade mode.  Where the host does not
        # represent the executable bit, these mode checks are UNRUN.
        if os.name == "posix":
            self.assertEqual(
                stat.S_IMODE(os.stat(self.repo / "skills/a.md").st_mode),
                0o755,
            )
        return info

    def _update_progress(self, lock, holder, durable_path):
        """Page section 5.8: publish the durable rollback record first, read
        it back, and only then mirror the progress into the lock holder."""
        active = dict(holder)
        active.setdefault("stop", None)
        active.setdefault("lock_release", None)
        RepositoryLock.publish_durable(durable_path, active)
        lock.update(holder)

    def _record_intent(self, lock, holder, step, source, durable_path=None):
        record = dict(holder)
        head = self.rev_parse("HEAD")
        record.update(
            {
                "step": step,
                "live_ref_commit": head,
                "intent": {
                    "step": step,
                    "source": source,
                    "pre_revert_head": head,
                },
            }
        )
        if durable_path is None:
            lock.update(record)
        else:
            self._update_progress(lock, record, durable_path)
        return record

    def _derive_revert_commit(self, holder, start_head=None):
        """Page section 5.6: check the recorded intent before last_revert.

        The intent branch applies to every step, including a later step
        whose last_revert still names the previous commit.  A dirty index
        or worktree stops before any branch is taken.  With neither
        marker, the live ref must still be the revert path's start."""
        self.assert_no_revert_state()
        for args in (
            ("diff", "--quiet", "HEAD"),
            ("diff", "--cached", "--quiet", "HEAD"),
        ):
            proc = self.git(*args, check=False)
            if proc.returncode != 0:
                raise WriteRefused(
                    "dirty index or worktree stops the revert resume"
                )
        head = self.rev_parse("HEAD")
        intent = holder.get("intent")
        if intent is not None:
            pre_revert_head = intent["pre_revert_head"]
            source = intent["source"]
            if head == pre_revert_head:
                return None, "not-created"
            count = int(
                self.git(
                    "rev-list", "--count",
                    "%s..%s" % (pre_revert_head, head),
                ).stdout
            )
            message = self.git(
                "log", "-1", "--format=%B"
            ).stdout.decode("utf-8", "replace")
            if (
                count != 1
                or self.rev_parse("HEAD^") != pre_revert_head
                or ("This reverts commit %s." % source) not in message
            ):
                raise WriteRefused(
                    "live ref is not the intent's revert commit; refusing to guess"
                )
            return head, "derived"
        last = holder.get("last_revert")
        if last:
            if head != last:
                raise WriteRefused("live ref is not the recorded last revert commit")
            return last, "recorded"
        if start_head is None:
            raise WriteRefused(
                "no intent and no last_revert; the revert path's start is required"
            )
        if head != start_head:
            raise WriteRefused("live ref is not the revert path start")
        return None, "start"

    def _backup_paths(self, rels, repo_root=None, label="revert"):
        """Record a byte-preserving backup of each existing path, as the
        clean-tree operator step does before it stops on user content."""
        root = Path(repo_root or self.repo)
        directory = self.root / ("backup-" + label)
        directory.mkdir(exist_ok=True)
        manifest = {}
        for rel in sorted(rels):
            assert_no_follow(root, rel)
            target = root / rel
            try:
                info = os.lstat(target)
            except FileNotFoundError:
                continue
            if not stat.S_ISREG(info.st_mode):
                raise WriteRefused(
                    "backup target is not a regular file: %s" % rel
                )
            data = target.read_bytes()
            (directory / rel.replace("/", "__")).write_bytes(data)
            manifest[rel] = sha256_bytes(data)
        return manifest

    def test_revert_range_expected_head_is_last_revert_and_restores_converted_path(self) -> None:
        self.write(".gitattributes", b"*.md text eol=crlf\n")
        self.write("skills/a.md", b"pre\n")
        self.write("records/old.json", b"old receipt\n")
        self.write("consumer.txt", b"consumer\n")
        self.commit_all("pre")
        # The section 5.1 restore leaves the old receipt bytes in the worktree.
        self.write("skills/a.md", b"pre\n")
        info = self.build_stage(
            ["skills/a.md"],
            {"skills/a.md": b"stage\n", "records/new.json": b"new receipt\n"},
        )
        self.activate(info)
        self.write("consumer.txt", b"consumer later\n")
        self.commit_all("later consumer commit")

        # Record the complete rollback record before the first revert: the
        # live ref and its resolved commit, the old receipt hash, the stage
        # head, the linear range, the ordered steps, the rule, last_revert,
        # the step index and intent.  Update it only through the atomic
        # update of section 5.8.
        lock = RepositoryLock(self.root / "ws5-upgrade.lock")
        holder = {
            "record_version": 1,
            "operation": "rollback",
            "phase": "revert",
            "live_ref": "refs/heads/main",
            "live_ref_commit": self.rev_parse("HEAD"),
            "old_receipt_hash": sha256_bytes(self.read("records/old.json")),
            "stage_head": info["stage"],
            "range": [info["pre"], info["stage"]],
            "steps": [info["stage"], info["clear"]],
            "rule": "last completed revert commit",
            "last_revert": None,
            "step": 0,
            "intent": None,
            "host": "ws5-probe",
            "pid": os.getpid(),
            "utc": "2026-12-12T00:00:00Z",
        }
        lock.acquire(holder)
        # High #2: the durable rollback record is published before the first
        # rollback write and is independent of the lock file.
        durable_path = self.root / "ws5-rollback" / "progress.json"
        RepositoryLock.publish_durable(
            durable_path, dict(holder, stop=None, lock_release=None)
        )

        # M2: with neither marker, the live ref must still be the recorded
        # revert path start - here the later consumer commit, which is the
        # commit the revert path starts from; a wrong start refuses.
        start = self.rev_parse("HEAD")
        self.assertEqual(
            self._derive_revert_commit(lock.holder(), start_head=start),
            (None, "start"),
        )
        with self.assertRaises(WriteRefused):
            self._derive_revert_commit(lock.holder(), start_head=info["stage"])

        # B1/M2 crash window 1: intent recorded, revert commit not created.
        holder = self._record_intent(
            lock, holder, 0, info["stage"], durable_path=durable_path
        )
        pending = lock.holder()
        self.assertEqual((pending["step"], pending["intent"]["step"]), (0, 0))
        # M2: a dirty worktree and a dirty index both stop the resume.
        self.write("consumer.txt", b"dirty consumer\n")
        with self.assertRaises(WriteRefused):
            self._derive_revert_commit(pending)
        self.write("consumer.txt", b"staged consumer\n")
        self.git("add", "consumer.txt")
        with self.assertRaises(WriteRefused):
            self._derive_revert_commit(pending)
        self.git("reset", "-q", "--", "consumer.txt")
        self.write("consumer.txt", b"consumer later\n")
        self.assertEqual(self.read("consumer.txt"), b"consumer later\n")
        self.assertEqual(
            self._derive_revert_commit(lock.holder()), (None, "not-created")
        )

        # Crash window 2: the first revert commit exists, but the holder
        # record still carries only the intent (last_revert is null).  The
        # consumer's revert.reference=true must not change the recorded
        # message: the recorded revert uses --no-reference.
        self.git("config", "revert.reference", "true")
        self.assertEqual(
            self.git("config", "--bool", "revert.reference").stdout.strip(),
            b"true",
        )
        self.git("revert", "--no-reference", "--no-edit", info["stage"])
        first = self.rev_parse("HEAD")
        message = self.git("log", "-1", "--format=%B").stdout.decode(
            "utf-8", "replace"
        )
        self.assertIn("This reverts commit %s." % info["stage"], message)
        after_commit = lock.holder()
        self.assertEqual(after_commit["last_revert"], None)
        self.assertEqual(after_commit["intent"]["source"], info["stage"])
        derived, how = self._derive_revert_commit(after_commit)
        self.assertEqual((derived, how), (first, "derived"))
        self.assertNotEqual(first, info["pre"])
        holder = dict(after_commit)
        holder.update(
            {
                "last_revert": derived,
                "live_ref_commit": first,
                "intent": None,
                "step": 1,
            }
        )
        self._update_progress(lock, holder, durable_path)
        self.assertEqual(lock.holder()["last_revert"], first)

        # The pre-fix rule would create the first revert again. Git refuses
        # that duplicate ("nothing to commit") and leaves no revert commit,
        # which is why the resume derives the existing one instead.
        duplicate = self.git("revert", "--no-edit", info["stage"], check=False)
        self.assertNotEqual(duplicate.returncode, 0)
        self.assertEqual(self.rev_parse("HEAD"), first)

        # High #2: a deliberate stop publishes the complete rollback
        # progress record outside the lock before deleting the lock file.
        # The lock is released but the durable rollback record is retained,
        # so a retry can resume instead of treating the partial revert as
        # unstarted.
        holder_sha = sha256_bytes(lock.path.read_bytes())
        stopped = dict(holder)
        stopped.update(
            {
                "stop": {
                    "reason": "revert-conflict",
                    "phase": "revert",
                    "last_completed_step": 1,
                    "utc": "2026-12-12T00:00:01Z",
                },
                "lock_release": {
                    "reason": "deliberate-stop",
                    "lock_path": str(lock.path),
                    "holder_sha256": holder_sha,
                    "utc": "2026-12-12T00:00:02Z",
                },
            }
        )
        RepositoryLock.publish_durable(durable_path, stopped)
        lock_path = lock.path
        lock.release()
        self.assertFalse(lock_path.exists())
        durable = RepositoryLock(durable_path).holder()
        self.assertEqual(durable["last_revert"], first)
        self.assertEqual(durable["step"], 1)
        self.assertEqual(durable["stop"]["reason"], "revert-conflict")
        self.assertEqual(durable["stop"]["phase"], "revert")
        self.assertEqual(durable["stop"]["last_completed_step"], 1)
        self.assertEqual(durable["lock_release"]["reason"], "deliberate-stop")
        self.assertEqual(durable["lock_release"]["lock_path"], str(lock_path))
        self.assertEqual(durable["lock_release"]["holder_sha256"], holder_sha)

        # Resume from the durable record, not from a default holder: the
        # lock is re-acquired with the recorded progress, the stop markers
        # are cleared in the durable record, and the already-completed
        # revert commit is still the recorded last_revert.
        resumed = {
            key: value
            for key, value in durable.items()
            if key not in ("stop", "lock_release")
        }
        resumed.update(
            {
                "host": "ws5-probe-resume",
                "pid": os.getpid() + 1,
                "utc": "2026-12-12T00:00:03Z",
            }
        )
        lock = RepositoryLock(lock_path)
        lock.acquire(resumed)
        self.assertEqual(
            self._derive_revert_commit(lock.holder()), (first, "recorded")
        )
        RepositoryLock.publish_durable(
            durable_path, dict(resumed, stop=None, lock_release=None)
        )
        self.assertIsNone(RepositoryLock(durable_path).holder()["stop"])
        holder = resumed

        # M2: step 1 intent before its commit.  last_revert names the first
        # commit; the pending intent must still resolve to "not-created" for
        # step 1, not be read as "recorded" and skipped.
        holder = self._record_intent(
            lock, holder, 1, info["clear"], durable_path=durable_path
        )
        pending = lock.holder()
        self.assertEqual((pending["last_revert"], pending["step"]), (first, 1))
        self.assertEqual(
            self._derive_revert_commit(pending), (None, "not-created")
        )

        # B1 later-step crash window: the second revert commit exists, but
        # the record still names the previous last_revert and carries the
        # step-1 intent.  The intent branch derives the existing commit; the
        # pre-fix last_revert-first branch refused this state.
        self.git("revert", "--no-reference", "--no-edit", info["clear"])
        final = self.rev_parse("HEAD")
        after_later = lock.holder()
        self.assertEqual(after_later["last_revert"], first)
        self.assertEqual(after_later["intent"]["step"], 1)
        derived, how = self._derive_revert_commit(after_later)
        self.assertEqual((derived, how), (final, "derived"))
        self.assertNotEqual(final, first)

        # M1: the final last_revert and EXPECTED_POST_ROLLBACK_HEAD are one
        # atomic record change.  A crash before it leaves the intent above,
        # so the derived commit is recorded by this single update.
        final_holder = dict(after_later)
        final_holder.update(
            {
                "last_revert": derived,
                "live_ref_commit": final,
                "intent": None,
                "step": 2,
                "phase": "verification",
                "expected_post_rollback_head": final,
            }
        )
        self._update_progress(lock, final_holder, durable_path)
        recorded = lock.holder()
        self.assertEqual(recorded["last_revert"], final)
        self.assertEqual(recorded["expected_post_rollback_head"], final)
        expected = recorded["last_revert"]
        self.assertNotEqual(expected, info["pre"])
        self.assertNotEqual(expected, first)
        lock.release()

        # M3: publication validates an existing durable record before it is
        # replaced; an empty, invalid, partial, non-rollback or different-
        # rollback record is refused and its bytes are preserved.
        durable_before = durable_path.read_bytes()
        durable_cases = {
            "empty": b"",
            "invalid": b'{"operation":"rollback","phase":"revert",',
            "missing-field": json.dumps(
                {
                    key: value
                    for key, value in final_holder.items()
                    if key != "range"
                },
                sort_keys=True,
            ).encode(),
            "foreign-operation": json.dumps(
                {
                    "record_version": 1,
                    "operation": "activation",
                    "phase": "step 2",
                    "host": "ws5-probe",
                    "pid": os.getpid(),
                    "utc": "2026-12-12T00:00:00Z",
                },
                sort_keys=True,
            ).encode(),
            "foreign-rollback": json.dumps(
                dict(final_holder, stage_head="0" * 40), sort_keys=True
            ).encode(),
        }
        for label, raw in durable_cases.items():
            durable_path.write_bytes(raw)
            with self.assertRaises(PartialHolderRecord, msg=label):
                RepositoryLock.publish_durable(
                    durable_path,
                    dict(final_holder, stop=None, lock_release=None),
                )
            self.assertEqual(durable_path.read_bytes(), raw, label)
        durable_path.write_bytes(durable_before)
        self.assertEqual(
            RepositoryLock(durable_path).holder()["last_revert"], final
        )
        updated = dict(
            final_holder,
            stop=None,
            lock_release=None,
            utc="2026-12-12T00:00:06Z",
        )
        RepositoryLock.publish_durable(durable_path, updated)
        self.assertEqual(
            RepositoryLock(durable_path).holder()["utc"], updated["utc"]
        )

        # B3/N1/N2: a valid-JSON record that is not a complete rollback
        # record is partial; the reader, an update and an acquire all refuse
        # it and never overwrite its bytes.  record_version is value-checked
        # (1 only) and a boolean is not accepted as an int.
        partial_path = self.root / "ws5-upgrade.partial.lock"
        partial = RepositoryLock(partial_path)
        generic = {
            "record_version": 1,
            "operation": "rollback",
            "phase": "verification",
            "host": "ws5-probe",
            "pid": os.getpid(),
            "utc": "2026-12-12T00:00:00Z",
        }
        missing_generic = dict(generic)
        missing_generic.pop("utc")
        cases = {
            "empty": b"",
            "truncated": b'{"operation":"rollback","phase":"revert","last_revert":',
            "not-object": b"[]",
            "invalid-utf8": b"\xff\xfe\x00",
            "missing-generic": json.dumps(missing_generic, sort_keys=True).encode(),
            "missing-rollback-fields": json.dumps(generic, sort_keys=True).encode(),
            "wrong-version": json.dumps(
                dict(generic, record_version=2), sort_keys=True
            ).encode(),
            "boolean-version": json.dumps(
                dict(generic, record_version=True), sort_keys=True
            ).encode(),
            "wrong-type-steps": json.dumps(
                dict(final_holder, steps="not-a-list"), sort_keys=True
            ).encode(),
            "missing-expected-head": json.dumps(
                {
                    key: value
                    for key, value in final_holder.items()
                    if key != "expected_post_rollback_head"
                },
                sort_keys=True,
            ).encode(),
        }
        for label, raw in cases.items():
            partial_path.write_bytes(raw)
            with self.assertRaises(PartialHolderRecord, msg=label):
                partial.holder()
            with self.assertRaises(PartialHolderRecord, msg=label):
                partial.update(final_holder)
            self.assertEqual(partial_path.read_bytes(), raw, label)
            with self.assertRaises(PartialHolderRecord, msg=label):
                partial.acquire(final_holder)
            self.assertEqual(partial_path.read_bytes(), raw, label)
        partial_path.unlink()

        # B3: a complete record validates before publish, so an update with
        # an incomplete new record leaves the current bytes unchanged.
        valid_path = self.root / "ws5-upgrade.valid.lock"
        valid = RepositoryLock(valid_path)
        valid.acquire(final_holder)
        before = valid_path.read_bytes()
        incomplete_new = dict(final_holder)
        incomplete_new.pop("last_revert")
        with self.assertRaises(PartialHolderRecord):
            valid.update(incomplete_new)
        self.assertEqual(valid_path.read_bytes(), before)
        valid.update(dict(final_holder))
        self.assertEqual(valid.holder()["expected_post_rollback_head"], final)
        valid.release()

        # The later consumer commit is retained: PRE differs, the recorded
        # expected head matches. This is R1's two-commit range assertion.
        self.assertNotEqual(
            self.git("diff", "--quiet", info["pre"], check=False).returncode, 0
        )
        self.assertEqual(self.git("diff", "--quiet", expected).returncode, 0)
        self.assertEqual(
            self.git("diff", "--cached", "--quiet", expected).returncode, 0
        )
        self.assertEqual(self.read("consumer.txt"), b"consumer later\n")

        # R2: the revert wrote converted bytes. The stage blob is the wrong
        # pre-rename expected value and is refused without a write; the
        # recorded revert-written bytes are the correct value.
        self.assertEqual(self.read("skills/a.md"), b"pre\r\n")
        self.assertEqual(self.cat_file("%s:skills/a.md" % expected), b"pre\n")
        with self.assertRaises(WriteRefused):
            self.atomic_replace(
                "skills/a.md", b"pre\n", b"stage\n", sha256_bytes(b"pre\n")
            )
        self.assertEqual(self.read("skills/a.md"), b"pre\r\n")
        self.atomic_replace(
            "skills/a.md", b"pre\n", b"pre\r\n", sha256_bytes(b"pre\n")
        )
        self.assertEqual(self.read("skills/a.md"), b"pre\n")
        self.assertEqual(
            sha256_bytes(self.read("skills/a.md")), sha256_bytes(b"pre\n")
        )

    def test_compare_and_swap_interrupted_revert_conflict_lock_and_precondition(self) -> None:
        info = self._setup()

        # M3/B4: the precondition is the page's test - index tree equality,
        # the two quiet diffs and the --ignored status - not status alone.
        revert_paths = {"skills/a.md", "records/new.json"}
        self.write("consumer.txt", b"dirty consumer\n")
        with self.assertRaises(WriteRefused):
            self.assert_revert_precondition(revert_paths)
        self.write("consumer.txt", b"consumer\n")
        self.assert_revert_precondition(revert_paths)

        # B4: a normal clean converting checkout has CRLF worktree bytes and
        # LF blob bytes; status and both diffs are clean, so the page's test
        # passes and the converted bytes are preserved.  A whole-tree
        # raw-byte test could never pass here.
        conv_repo = self.root / "converting-repo"
        conv_repo.mkdir()
        self.git("init", "-q", cwd=conv_repo)
        self.git("symbolic-ref", "HEAD", "refs/heads/main", cwd=conv_repo)
        for key, value in (
            ("user.name", "WS5 Probe"),
            ("user.email", "ws5@example.invalid"),
            ("core.autocrlf", "false"),
            ("commit.gpgsign", "false"),
        ):
            self.git("config", key, value, cwd=conv_repo)
        (conv_repo / ".gitattributes").write_bytes(b"*.md text eol=crlf\n")
        (conv_repo / "conv.md").write_bytes(b"clean\n")
        self.git("add", "-A", cwd=conv_repo)
        self.git("commit", "-q", "-m", "converting clean", cwd=conv_repo)
        (conv_repo / "conv.md").unlink()
        self.git("checkout", "--", "conv.md", cwd=conv_repo)
        self.assertEqual((conv_repo / "conv.md").read_bytes(), b"clean\r\n")
        self.assertEqual(
            self.git(
                "status", "--porcelain=v1", "-z", "--untracked-files=all",
                "--ignored", cwd=conv_repo,
            ).stdout,
            b"",
        )
        self.assertEqual(
            self.git(
                "diff", "--quiet", "HEAD", cwd=conv_repo, check=False
            ).returncode,
            0,
        )
        self.assert_revert_precondition({"conv.md"}, cwd=conv_repo)

        # B2: an ignored consumer file at a path the revert writes is
        # invisible to a plain status, and git revert overwrites it
        # silently.  The --ignored inventory and the recorded revert write
        # set stop the step before any write, with the backup kept.
        ignored_repo = self.root / "ignored-repo"
        ignored_repo.mkdir()
        self.git("init", "-q", cwd=ignored_repo)
        self.git("symbolic-ref", "HEAD", "refs/heads/main", cwd=ignored_repo)
        for key, value in (
            ("user.name", "WS5 Probe"),
            ("user.email", "ws5@example.invalid"),
            ("core.autocrlf", "false"),
            ("commit.gpgsign", "false"),
        ):
            self.git("config", key, value, cwd=ignored_repo)
        (ignored_repo / ".gitignore").write_text("*.txt\n", encoding="utf-8")
        self.git("add", "-A", cwd=ignored_repo)
        self.git("commit", "-q", "-m", "ignore rule", cwd=ignored_repo)
        (ignored_repo / "ignored.txt").write_bytes(b"tracked new\n")
        self.git("add", "-f", "ignored.txt", cwd=ignored_repo)
        self.git("commit", "-q", "-m", "adds ignored path", cwd=ignored_repo)
        add_commit = self.rev_parse("HEAD", cwd=ignored_repo)
        (ignored_repo / "ignored.txt").unlink()
        self.git("add", "-A", cwd=ignored_repo)
        self.git("commit", "-q", "-m", "removes ignored path", cwd=ignored_repo)
        (ignored_repo / "ignored.txt").write_bytes(b"user ignored\n")
        self.assertEqual(
            self.git(
                "status", "--porcelain=v1", "-z", "--untracked-files=all",
                cwd=ignored_repo,
            ).stdout,
            b"",
        )
        ignored_rows = self.git(
            "status", "--porcelain=v1", "-z", "--untracked-files=all",
            "--ignored", cwd=ignored_repo,
        ).stdout
        self.assertIn(b"!! ignored.txt", ignored_rows)
        write_set = {
            item.decode("utf-8", "surrogateescape")
            for item in self.git(
                "diff-tree", "-r", "--no-commit-id", "--name-only", "-z",
                add_commit, cwd=ignored_repo,
            ).stdout.split(b"\0")
            if item
        }
        self.assertEqual(write_set, {"ignored.txt"})
        backup = self._backup_paths(write_set, ignored_repo, "ignored")
        self.assertEqual(backup["ignored.txt"], sha256_bytes(b"user ignored\n"))
        with self.assertRaises(WriteRefused):
            self.assert_revert_precondition(write_set, cwd=ignored_repo)
        self.assertEqual(
            (ignored_repo / "ignored.txt").read_bytes(), b"user ignored\n"
        )
        # An ignored path outside the revert write set is preserved content,
        # not a stop.
        (ignored_repo / "ignored.txt").unlink()
        (ignored_repo / "other-ignored.txt").write_bytes(b"other\n")
        self.assert_revert_precondition({"ignored.txt"}, cwd=ignored_repo)
        self.assertEqual(
            (ignored_repo / "other-ignored.txt").read_bytes(), b"other\n"
        )

        # An ignored file at a parent of a revert-written path collides too:
        # git status reports only the parent (!! skills), not skills/a.md, so
        # exact membership would let the revert destroy the file.
        (ignored_repo / ".gitignore").write_text(
            "*.txt\nskills\n", encoding="utf-8"
        )
        self.git("add", "-A", cwd=ignored_repo)
        self.git("commit", "-q", "-m", "ignore parent pattern", cwd=ignored_repo)
        (ignored_repo / "skills").mkdir()
        (ignored_repo / "skills" / "a.md").write_bytes(b"pre a\n")
        self.git("add", "-f", "skills/a.md", cwd=ignored_repo)
        self.git("commit", "-q", "-m", "parent path history", cwd=ignored_repo)
        (ignored_repo / "skills" / "a.md").unlink()
        (ignored_repo / "skills").rmdir()
        self.git("add", "-A", cwd=ignored_repo)
        self.git("commit", "-q", "-m", "remove parent path", cwd=ignored_repo)
        (ignored_repo / "skills").write_bytes(b"consumer parent file\n")
        ignored_parent_rows = self.git(
            "status", "--porcelain=v1", "-z", "--untracked-files=all",
            "--ignored", cwd=ignored_repo,
        ).stdout
        self.assertIn(b"!! skills", ignored_parent_rows)
        with self.assertRaises(WriteRefused):
            self.assert_revert_precondition({"skills/a.md"}, cwd=ignored_repo)
        self.assertEqual(
            (ignored_repo / "skills").read_bytes(), b"consumer parent file\n"
        )
        # The backup helper does not silently skip a non-regular path it was
        # asked to preserve.
        with self.assertRaises(WriteRefused):
            self._backup_paths({"skills"}, label="directory-target")

        # Compare-and-swap path: the expected head is the pre-upgrade commit.
        self.git("update-ref", "refs/heads/main", info["pre"], info["stage"])
        self.git("read-tree", info["pre"])
        expected = self.rev_parse("HEAD")
        self.assertEqual(expected, info["pre"])

        # Deliberate-stop lock release and resume: exclusive create, refusal
        # while held, progress retained in the durable rollback record, and a
        # resume from that record.  The stale-lock step removes only the lock
        # file and records the removal in the same durable record.
        lock_path = self.root / "ws5-upgrade.lock"
        lock = RepositoryLock(lock_path)
        durable_path = self.root / "ws5-rollback" / "progress.json"
        durable_path.parent.mkdir(exist_ok=True)
        holder = {
            "record_version": 1,
            "operation": "rollback",
            "phase": "worktree",
            "live_ref": "refs/heads/main",
            "live_ref_commit": expected,
            "old_receipt_hash": sha256_bytes(self.read("records/old.json")),
            "stage_head": info["stage"],
            "range": [info["pre"], info["stage"]],
            "steps": [],
            "rule": "pre-upgrade commit (compare-and-swap)",
            "last_revert": None,
            "step": 0,
            "intent": None,
            "host": "ws5-probe",
            "pid": os.getpid(),
            "utc": "2026-12-12T00:00:00Z",
        }
        lock.acquire(holder)
        RepositoryLock.publish_durable(
            durable_path, dict(holder, stop=None, lock_release=None)
        )
        self.assertEqual(lock.holder()["phase"], "worktree")
        with self.assertRaises(LockHeld):
            RepositoryLock(lock_path).acquire(
                {
                    "record_version": 1,
                    "operation": "activation",
                    "phase": "step 1",
                    "host": "ws5-probe",
                    "pid": os.getpid(),
                    "utc": "2026-12-12T00:00:00Z",
                }
            )
        # Deliberate stop: update the durable record first, then delete the
        # lock.  The durable record keeps the compare-and-swap path's phase,
        # step and expected-head rule.
        holder_sha = sha256_bytes(lock_path.read_bytes())
        stopped = dict(holder)
        stopped.update(
            {
                "stop": {
                    "reason": "deliberate-stop",
                    "phase": "worktree",
                    "last_completed_step": 0,
                    "utc": "2026-12-12T00:00:01Z",
                },
                "lock_release": {
                    "reason": "deliberate-stop",
                    "lock_path": str(lock_path),
                    "holder_sha256": holder_sha,
                    "utc": "2026-12-12T00:00:02Z",
                },
            }
        )
        RepositoryLock.publish_durable(durable_path, stopped)
        lock.release()
        self.assertFalse(lock_path.exists())
        durable = RepositoryLock(durable_path).holder()
        self.assertEqual(durable["phase"], "worktree")
        self.assertEqual(durable["step"], 0)
        self.assertEqual(durable["stop"]["last_completed_step"], 0)
        self.assertEqual(durable["lock_release"]["holder_sha256"], holder_sha)
        # Resume from the durable record, then simulate a crash that leaves
        # the lock file behind; the stale-lock removal preserves the durable
        # record and records the removal in it.
        resumed = {
            key: value
            for key, value in durable.items()
            if key not in ("stop", "lock_release")
        }
        resumed.update(
            {
                "host": "ws5-probe-resume",
                "pid": os.getpid() + 1,
                "utc": "2026-12-12T00:00:03Z",
            }
        )
        lock = RepositoryLock(lock_path)
        lock.acquire(resumed)
        active = dict(resumed, stop=None, lock_release=None)
        RepositoryLock.publish_durable(durable_path, active)
        stale = dict(active)
        stale["lock_release"] = {
            "reason": "stale-lock",
            "lock_path": str(lock_path),
            "holder_sha256": sha256_bytes(lock_path.read_bytes()),
            "utc": "2026-12-12T00:00:04Z",
        }
        RepositoryLock.publish_durable(durable_path, stale)
        lock_path.unlink()
        self.assertFalse(lock_path.exists())
        recovered = RepositoryLock(durable_path).holder()
        self.assertEqual(recovered["phase"], "worktree")
        self.assertEqual(recovered["range"], holder["range"])
        self.assertEqual(recovered["lock_release"]["reason"], "stale-lock")
        resumed_again = {
            key: value
            for key, value in recovered.items()
            if key not in ("stop", "lock_release")
        }
        resumed_again.update(
            {
                "host": "ws5-probe-resume-2",
                "pid": os.getpid() + 2,
                "utc": "2026-12-12T00:00:05Z",
            }
        )
        lock = RepositoryLock(lock_path)
        lock.acquire(resumed_again)
        lock.release()

        # Ownership/compare-and-swap: release and update validate the complete
        # current holder they last published; a partial, changed or foreign
        # record is refused and its bytes are preserved.
        partial_lock_path = self.root / "ws5-partial.lock"
        partial_lock = RepositoryLock(partial_lock_path)
        partial_holder = dict(holder)
        partial_lock.acquire(partial_holder)
        partial_lock_path.write_bytes(b"")
        with self.assertRaises(PartialHolderRecord):
            partial_lock.update(dict(partial_holder, host="partial-update"))
        self.assertEqual(partial_lock_path.read_bytes(), b"")
        with self.assertRaises(PartialHolderRecord):
            partial_lock.release()
        self.assertEqual(partial_lock_path.read_bytes(), b"")

        late_path = self.root / "ws5-late.lock"
        late = RepositoryLock(late_path)
        late.acquire(holder)
        late_path.unlink()
        successor = RepositoryLock(late_path)
        successor_holder = dict(holder, pid=os.getpid() + 1)
        successor.acquire(successor_holder)
        successor_bytes = late_path.read_bytes()
        with self.assertRaises(LockHeld):
            late.update(dict(holder, host="late-update"))
        with self.assertRaises(LockHeld):
            late.release()
        with self.assertRaises(LockHeld):
            RepositoryLock(late_path).release()
        self.assertEqual(late_path.read_bytes(), successor_bytes)
        successor.release()

        # Interrupted rollback after the ref moved back: finish the worktree
        # leg from the stage bytes, then verify the expected head.
        for rel in info["files"]:
            pre_entry = self.tree_entry(info["pre"], rel)
            if pre_entry is None:
                (self.repo / rel).unlink()
            else:
                pre_bytes = self.cat_file("%s:%s" % (info["pre"], rel))
                stage_bytes = self.cat_file("%s:%s" % (info["stage"], rel))
                self.atomic_replace(
                    rel, pre_bytes, stage_bytes, sha256_bytes(pre_bytes),
                    pre_entry[0],
                )
        if os.name == "posix":
            self.assertEqual(
                stat.S_IMODE(os.stat(self.repo / "skills/a.md").st_mode),
                0o644,
            )
        self.assertEqual(self.git("diff", "--quiet", expected).returncode, 0)
        self.assertEqual(
            self.git("diff", "--cached", "--quiet", expected).returncode, 0
        )

        # R7 and a real revert conflict: a later edit collides with the
        # revert; REVERT_HEAD refuses the next write until the operator aborts.
        self.git("update-ref", "refs/heads/main", info["stage"], info["pre"])
        self.git("read-tree", info["stage"])
        for rel in info["files"]:
            self.materialize_stage(info, rel)
        self.write("skills/a.md", b"user later\n")
        self.commit_all("later edit")
        conflict = self.git("revert", "--no-commit", info["stage"], check=False)
        self.assertNotEqual(conflict.returncode, 0)
        with self.assertRaises(RevertStatePresent):
            self.assert_no_revert_state()
        self.git("revert", "--abort")
        self.assert_no_revert_state()
        self.assertEqual(self.read("skills/a.md"), b"user later\n")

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
    def test_page_exists_and_its_links_and_sections_resolve(self) -> None:
        self.assertTrue(PAGE.is_file())
        text = PAGE.read_text(encoding="utf-8")
        self.assertGreater(len(text), 1000)
        # N5: the page check is more than existence and size - the sections
        # the probes cite are present and every relative link resolves.
        for heading in (
            "## 5. The staged upgrade contract (OP-4)",
            "### 5.6 Verify after activation, or recover",
            "### 5.7 Interruption and recovery states",
            "### 5.8 The repository lock",
        ):
            self.assertIn(heading, text)
        relative = [
            target
            for target in re.findall(r"\]\(([^)\s]+)\)", text)
            if not target.startswith(("http://", "https://", "#"))
        ]
        self.assertTrue(relative)
        for target in relative:
            path = (PAGE.parent / target.split("#", 1)[0]).resolve()
            self.assertTrue(path.is_file(), "missing page link: %s" % target)


if __name__ == "__main__":
    unittest.main()
