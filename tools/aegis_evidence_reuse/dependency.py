"""Dependency verification for aegis.evidence-reuse/1 (RU-13).

Fail-closed: every finding blocks a VALID decision. Read-only; no network.
Static delta verification is not behavioural equivalence and does not claim to be.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import typing
from pathlib import Path

DOC_SUFFIXES = (".md", ".txt", ".rst", ".adoc")
TIMEOUT_SECONDS = 30


class GitError(RuntimeError):
    pass


def _env() -> dict:
    env = {key: value for key, value in os.environ.items()
           if key not in ("GIT_DIR", "GIT_WORK_TREE")}
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    return env


def _git(repo_root: Path, *args: str) -> bytes:
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_root), *args],
            capture_output=True, timeout=TIMEOUT_SECONDS, env=_env(),
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise GitError(str(exc)) from exc
    if proc.returncode != 0:
        raise GitError(proc.stderr.decode("utf-8", "replace").strip() or "git failed")
    return proc.stdout


def _text(repo_root: Path, *args: str) -> str:
    return _git(repo_root, *args).decode("utf-8", "replace").strip()


def _object_type(repo_root: Path, sha: str) -> str:
    try:
        return _text(repo_root, "cat-file", "-t", sha)
    except GitError:
        return "missing"


def _is_ancestor(repo_root: Path, ancestor: str, descendant: str) -> bool:
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_root), "merge-base", "--is-ancestor", ancestor, descendant],
            capture_output=True, timeout=TIMEOUT_SECONDS, env=_env(),
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise GitError(str(exc)) from exc
    return proc.returncode == 0


def _delta(repo_root: Path, source: str, target: str) -> typing.List[typing.Tuple[str, str]]:
    raw = _git(repo_root, "-c", "core.quotePath=false", "diff", "--no-renames", "-z",
               "--name-status", source, target)
    parts = raw.split(b"\x00")
    entries: typing.List[typing.Tuple[str, str]] = []
    index = 0
    while index + 1 < len(parts):
        status = parts[index].decode("utf-8", "replace").strip()
        path = parts[index + 1].decode("utf-8", "replace")
        if status:
            entries.append((status, path))
        index += 2
    return entries


def _repo_identity(repo_root: Path) -> typing.Optional[typing.Tuple[str, str]]:
    try:
        url = _text(repo_root, "remote", "get-url", "origin")
    except GitError:
        return None
    parts = url.rstrip("/").replace(":", "/").split("/")
    if len(parts) < 2:
        return None
    name = parts[-1][:-4] if parts[-1].endswith(".git") else parts[-1]
    return parts[-2], name


def verify(
    repo_root: typing.Optional[Path],
    record: typing.Mapping[str, object],
    evidence: typing.Sequence[typing.Mapping[str, object]] = (),
) -> typing.List[typing.Dict[str, str]]:
    findings: typing.List[typing.Dict[str, str]] = []

    def fail(code: str, message: str) -> None:
        findings.append({"code": code, "message": message})

    if repo_root is None:
        fail("RU-13_NO_REPO", "no repository supplied; dependency verification cannot run")
        return findings
    repo_root = Path(repo_root)
    if not repo_root.exists():
        fail("RU-13_NO_REPO", "repository root does not exist: " + str(repo_root))
        return findings

    source = record.get("source") or {}
    target = record.get("target") or {}
    source_head = str(source.get("source_head") or "")
    source_tree = str(source.get("source_tree") or "")
    source_base = str(source.get("source_base") or "")
    target_head = str(target.get("target_head") or "")
    target_tree = str(target.get("target_tree") or "")
    target_base = str(target.get("target_base") or "")

    # D8 evidence binding is independent of git and always runs.
    by_id = {str(item.get("evidence_id")): item for item in evidence if isinstance(item, dict)}
    for check in (record.get("target_delta_checks") or []):
        ref = str(check.get("evidence_ref") or "")
        bound = by_id.get(ref)
        if bound is None:
            fail("RU-13_EVIDENCE_UNBOUND", "evidence_ref does not resolve: " + ref)
        elif str(bound.get("head") or "") != target_head:
            fail("RU-13_EVIDENCE_UNBOUND", "evidence " + ref + " is bound to a different head")

    try:
        # D1 object types
        heads_ok = True
        for label, sha in (("source_head", source_head), ("target_head", target_head)):
            kind = _object_type(repo_root, sha)
            if kind == "missing":
                fail("RU-13_HEADS_UNRESOLVED", label + " does not resolve in this repository")
                heads_ok = False
            elif kind != "commit":
                fail("RU-13_OBJECT_TYPE", label + " is not a commit in this repository (" + kind + ")")
                heads_ok = False
        if not heads_ok:
            return findings
        # D2 ancestry
        if _object_type(repo_root, source_head) == "commit" and _object_type(repo_root, target_head) == "commit":
            if source_head == target_head:
                fail("RU-13_ANCESTRY", "source_head equals target_head")
            elif not _is_ancestor(repo_root, source_head, target_head):
                fail("RU-13_ANCESTRY", "source_head is not an ancestor of target_head")
        # D3 trees
        for label, head, tree in (("source", source_head, source_tree), ("target", target_head, target_tree)):
            if _object_type(repo_root, head) == "commit":
                actual = _text(repo_root, "rev-parse", head + "^{tree}")
                if actual != tree:
                    fail("RU-13_TREE_MISMATCH", label + "_tree does not equal rev-parse " + label + "_head^{tree}")
        # D4 bases
        for label, base, head in (("source_base", source_base, source_head), ("target_base", target_base, target_head)):
            if _object_type(repo_root, base) != "commit":
                fail("RU-13_BASE_UNRESOLVED", label + " is not a commit in this repository")
            elif _object_type(repo_root, head) == "commit" and not _is_ancestor(repo_root, base, head):
                fail("RU-13_BASE_UNRESOLVED", label + " is not an ancestor of its head")
        # D5/D6/D6b delta
        delta = _delta(repo_root, source_head, target_head)
        declared = sorted(str(item) for item in (record.get("affected_inputs") or []))
        actual = sorted(path for _status, path in delta)
        if declared != actual:
            missing = sorted(set(actual) - set(declared))
            extra = sorted(set(declared) - set(actual))
            fail("RU-13_DELTA_MISMATCH",
                 "affected_inputs does not match the delta (missing " + str(missing[:3]) + ", extra " + str(extra[:3]) + ")")
        full_diff = record.get("full_diff") or {}
        if full_diff.get("file_count") != len(delta):
            fail("RU-13_COUNT_MISMATCH",
                 "file_count=" + str(full_diff.get("file_count")) + " but the delta has " + str(len(delta)))
        canonical = "".join(status + "\t" + path + "\n" for status, path in sorted(delta, key=lambda item: item[1]))
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        if full_diff.get("name_only_sha256") != digest:
            fail("RU-13_DIFF_DIGEST", "name_only_sha256 does not match the canonical delta digest")
        diff_ref = str(full_diff.get("name_only_ref") or "")
        if diff_ref and diff_ref not in by_id:
            fail("RU-13_DIFF_REF", "full_diff.name_only_ref does not resolve: " + diff_ref)
        # D7 delta-class compatibility
        if record.get("delta_class") == "DOCS_TEXT_ONLY":
            code_paths = [path for _s, path in delta if not path.lower().endswith(DOC_SUFFIXES)]
            if code_paths:
                fail("RU-13_CLASS_MISMATCH", "DOCS_TEXT_ONLY but the delta contains non-documentation paths: " + str(code_paths[:3]))
        # D9 repository identity
        expected = (record.get("subject") or {}).get("repo") or {}
        identity = _repo_identity(repo_root)
        if not identity:
            fail("RU-13_REPO_MISMATCH", "no origin remote; repository identity cannot be verified")
        else:
            expected_owner = str(expected.get("owner") or "")
            expected_name = str(expected.get("name") or "")
            if identity[1].lower() != expected_name.lower() or identity[0].lower() != expected_owner.lower():
                fail("RU-13_REPO_MISMATCH",
                     "record names " + expected_owner + "/" + expected_name + " but the root is " + identity[0] + "/" + identity[1])
    except GitError as exc:
        fail("RU-13_GIT_FAILURE", "git verification failed: " + str(exc))

    return findings
