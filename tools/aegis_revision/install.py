"""Repository-local install, upgrade and doctor for revision enforcement.

This module writes only inside the repository named by --repo. It never edits a
user-level or global host configuration, never installs a plugin, never creates
or resets the revision state store, and never changes the counts it protects.
The state store is host-owned and lives outside every checkout.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import __version__
from .policy import Policy, PolicyError


RULE_BEGIN = "<!-- AEGIS-REVISION-RULE:BEGIN v1 -->"
RULE_END = "<!-- AEGIS-REVISION-RULE:END -->"
RULE_FILES = ("AGENTS.md", "CLAUDE.md")
INSTALL_SCHEMA = "aegis.revision-install/1"
PACKAGE_DIR = Path(__file__).resolve().parent
POLICY_REL = ".aegis/revision/policy.json"
MANIFEST_REL = ".aegis/revision/manifest.json"
DEFAULT_AUTHORITY_REGEX = r"^local:aegis-receipt:[0-9a-f]{16,64}$"


class InstallError(RuntimeError):
    pass


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _rule_text() -> str:
    path = PACKAGE_DIR / "shared-rule.md"
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise InstallError(f"shared rule is missing from the package: {type(exc).__name__}") from exc


def _package_files() -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    for path in sorted(PACKAGE_DIR.rglob("*")):
        if not path.is_file():
            continue
        if "__pycache__" in path.parts or "tests" in path.parts or "standalone" in path.parts:
            continue
        if path.suffix not in {".py", ".md"}:
            continue
        rel = path.relative_to(PACKAGE_DIR).as_posix()
        if rel in {"README.md", "CONTRACT.md", "shared-rule.md"} or rel.startswith("aegis_revision/") is False and path.suffix == ".py":
            files[rel] = path.read_bytes()
    # Always carry the shared rule and executable modules; documentation is optional.
    rule = PACKAGE_DIR / "shared-rule.md"
    if rule.is_file():
        files["shared-rule.md"] = rule.read_bytes()
    return dict(sorted(files.items()))


SKILL_NAME = "automatic-revision-enforcement"
SKILL_TARGET_PREFIX = f".claude/skills/{SKILL_NAME}"


def _skill_files() -> dict[str, bytes]:
    """Files of the standalone skill bundle, relative to the skill folder."""
    bundle = PACKAGE_DIR / "standalone"
    files: dict[str, bytes] = {}
    if not bundle.is_dir():
        return files
    for path in sorted(bundle.rglob("*")):
        if not path.is_file():
            continue
        if "__pycache__" in path.parts or path.suffix in {".pyc", ".tmp"}:
            continue
        rel = path.relative_to(bundle).as_posix()
        files[rel] = path.read_bytes()
    return files


def _newline_of(text: str) -> str:
    crlf = text.count("\r\n")
    lf = text.count("\n") - crlf
    if crlf > lf:
        return "\r\n"
    return "\n"


def _block(rule_text: str, nl: str) -> str:
    body = rule_text.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n")
    return RULE_BEGIN + nl + body.replace("\n", nl) + nl + RULE_END


def merge_rule_text(existing: str, rule_text: str) -> str:
    begins = existing.count(RULE_BEGIN)
    ends = existing.count(RULE_END)
    if begins == 0 and ends == 0:
        nl = _newline_of(existing) if existing else "\n"
        block = _block(rule_text, nl)
        if not existing:
            return block + nl
        return existing + ("" if existing.endswith(("\n", "\r")) else nl) + block + nl
    if begins != 1 or ends != 1:
        raise InstallError("marker file has missing or duplicate revision-rule markers")
    begin_index = existing.find(RULE_BEGIN)
    end_index = existing.find(RULE_END)
    if end_index < begin_index:
        raise InstallError("marker file has revision-rule markers out of order")
    nl = _newline_of(existing)
    block = _block(rule_text, nl)
    return existing[:begin_index] + block + existing[end_index + len(RULE_END):]


def _regular_file_or_absent(path: Path) -> None:
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return
    except OSError as exc:
        raise InstallError(f"cannot inspect {path.name}: {type(exc).__name__}") from exc
    if os.path.islink(path) or not os.path.isfile(path):
        raise InstallError(f"{path.name} is not an ordinary file")


def _ordinary_dir_or_absent(path: Path) -> None:
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return
    except OSError as exc:
        raise InstallError(f"cannot inspect {path.name}: {type(exc).__name__}") from exc
    if os.path.islink(path) or not os.path.isdir(path):
        raise InstallError(f"{path.name} is not an ordinary directory")


def _inside(repo: Path, candidate: Path) -> bool:
    try:
        candidate.resolve().relative_to(repo.resolve())
        return True
    except ValueError:
        return False


def _atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=".aegis-revision-", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def _source_revision() -> str | None:
    try:
        proc = subprocess.run(
            ["git", "-C", str(PACKAGE_DIR), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=10,
            encoding="utf-8",
            errors="strict",
            shell=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    value = proc.stdout.strip()
    return value if re.fullmatch(r"[0-9a-f]{40}", value) else None


def default_policy_dict(
    authority_regexes: list[str] | None = None,
) -> dict[str, Any]:
    patterns = authority_regexes or [DEFAULT_AUTHORITY_REGEX]
    return {
        "schema": "aegis.revision-policy/1",
        "description": (
            "Aegis automatic revision enforcement policy. Tighten only. "
            "Counts live in a host-owned store outside every checkout."
        ),
        "authority_source_patterns": patterns,
        "rulings": {"mode": "host"},
    }


def install_repo(
    repo: str | os.PathLike[str],
    *,
    authority_regexes: list[str] | None = None,
    now: str | None = None,
    include_skill: bool | None = None,
) -> dict[str, Any]:
    """Install or upgrade the rule, local guard and optional standalone skill."""
    root = Path(repo)
    if not root.is_dir():
        raise InstallError("the repository directory does not exist")
    root = root.resolve()
    if (root / "tools" / "aegis_revision" / "core.py").exists() and (
        root / "AGENTS.md"
    ).exists() and (root / ".claude" / "skills").is_dir() and root.name != "" and (root / "docs" / "skills-catalog.md").exists():
        # Installing into the Aegis source library is not the consumer route.
        raise InstallError(
            "this is the Project Aegis source library; use its own AGENTS.md and tools directly"
        )
    rule_text = _rule_text()
    policy_path = root / POLICY_REL
    manifest_path = root / MANIFEST_REL
    _ordinary_dir_or_absent(root / ".aegis")
    _ordinary_dir_or_absent(root / ".aegis" / "revision")
    # Default: preserve an existing skill-bundle install on upgrade.
    if include_skill is None:
        include_skill = False
        if manifest_path.exists():
            try:
                prior_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                prior_files = prior_manifest.get("files", {}) if isinstance(prior_manifest, dict) else {}
                include_skill = any(
                    isinstance(rel, str) and rel.startswith(SKILL_TARGET_PREFIX + "/")
                    for rel in prior_files
                )
            except (OSError, UnicodeError, json.JSONDecodeError):
                include_skill = False
    skill_files: dict[str, bytes] = {}
    if include_skill:
        skill_files = _skill_files()
        if not skill_files:
            raise InstallError("the standalone skill bundle is missing from the package")
        _ordinary_dir_or_absent(root / ".claude")
        _ordinary_dir_or_absent(root / ".claude" / "skills")
        _ordinary_dir_or_absent(root / ".claude" / "skills" / SKILL_NAME)
    for rel in RULE_FILES:
        _regular_file_or_absent(root / rel)
    _regular_file_or_absent(policy_path)
    _regular_file_or_absent(manifest_path)

    new_rule_files: dict[str, bytes] = {}
    for rel in RULE_FILES:
        path = root / rel
        try:
            existing = path.read_bytes().decode("utf-8") if path.exists() else ""
        except UnicodeError as exc:
            raise InstallError(f"{rel} is not valid UTF-8") from exc
        merged = merge_rule_text(existing, rule_text)
        data = merged.encode("utf-8")
        if not _inside(root, path):
            raise InstallError(f"{rel} resolves outside the repository")
        new_rule_files[rel] = data

    policy_created = False
    if policy_path.exists():
        try:
            raw_policy = json.loads(policy_path.read_text(encoding="utf-8"))
            Policy.from_dict(raw_policy)
        except (OSError, UnicodeError, json.JSONDecodeError, PolicyError) as exc:
            raise InstallError(
                "the existing policy is invalid and was not overwritten; fix it first"
            ) from exc
        policy_bytes = policy_path.read_bytes()
    else:
        policy = Policy.from_dict(default_policy_dict(authority_regexes))
        policy_bytes = (json.dumps(default_policy_dict(authority_regexes), indent=2, sort_keys=True) + "\n").encode("utf-8")
        policy_created = True
        _ = policy  # validation above is the contract

    files = _package_files()
    if "shared-rule.md" not in files:
        raise InstallError("the package does not contain shared-rule.md")

    previous_installed_at = None
    if manifest_path.exists():
        try:
            prior = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            prior = {}
        if isinstance(prior, dict) and isinstance(prior.get("installed_at"), str):
            previous_installed_at = prior["installed_at"]

    stamp = now or _now()
    manifest_files: dict[str, str] = {}
    package_root_rel = ".aegis/revision"
    for rel, data in files.items():
        if rel == "shared-rule.md":
            target_rel = f"{package_root_rel}/shared-rule.md"
        elif rel.endswith(".py"):
            target_rel = f"{package_root_rel}/aegis_revision/{rel}"
        else:
            target_rel = f"{package_root_rel}/{rel}"
        manifest_files[target_rel] = _sha256(data)
    for rel, data in skill_files.items():
        manifest_files[f"{SKILL_TARGET_PREFIX}/{rel}"] = _sha256(data)
    manifest = {
        "schema": INSTALL_SCHEMA,
        "version": __version__,
        "source_revision": _source_revision(),
        "installed_at": previous_installed_at or stamp,
        "updated_at": stamp,
        "rule_sha256": _sha256(rule_text.encode("utf-8")),
        "authority_source_patterns": json.loads(policy_bytes.decode("utf-8")).get(
            "authority_source_patterns", []
        ),
        "files": manifest_files,
    }
    manifest_bytes = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")

    # All preflight validation is done. Writes happen only now.
    for rel, data in new_rule_files.items():
        _atomic_write(root / rel, data)
    if policy_created:
        _atomic_write(policy_path, policy_bytes)
    for rel, data in files.items():
        if rel == "shared-rule.md":
            target = root / package_root_rel / "shared-rule.md"
        elif rel.endswith(".py"):
            target = root / package_root_rel / "aegis_revision" / rel
        else:
            target = root / package_root_rel / rel
        if not _inside(root, target):
            raise InstallError("package target resolves outside the repository")
        _atomic_write(target, data)
    for rel, data in skill_files.items():
        target = root / SKILL_TARGET_PREFIX / rel
        if not _inside(root, target):
            raise InstallError("skill target resolves outside the repository")
        _atomic_write(target, data)
    _atomic_write(manifest_path, manifest_bytes)
    return {
        "ok": True,
        "code": "INSTALLED",
        "repo": str(root),
        "version": __version__,
        "manifest": str(manifest_path),
        "policy": str(policy_path),
        "policy_created": policy_created,
        "files": len(files),
        "rule_files": list(new_rule_files),
        "skill_installed": bool(skill_files),
        "skill_path": f"{SKILL_TARGET_PREFIX}/SKILL.md" if skill_files else None,
        "state_created": False,
        "hooks_installed": [],
    }


def doctor(repo: str | os.PathLike[str]) -> tuple[bool, list[str]]:
    """Read-only verification of an installed enforcement copy."""
    root = Path(repo)
    findings: list[str] = []
    if not root.is_dir():
        return False, ["repository directory does not exist"]
    root = root.resolve()
    manifest_path = root / MANIFEST_REL
    if not manifest_path.is_file():
        return False, ["FAIL: .aegis/revision/manifest.json is missing"]
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return False, [f"FAIL: manifest cannot be read: {type(exc).__name__}"]
    if not isinstance(manifest, dict) or manifest.get("schema") != INSTALL_SCHEMA:
        findings.append("FAIL: manifest schema is not aegis.revision-install/1")
        return False, findings
    if manifest.get("version") != __version__:
        findings.append(
            f"WARN: installed version {manifest.get('version')} differs from package {__version__}"
        )
    files = manifest.get("files")
    if not isinstance(files, dict) or not files:
        findings.append("FAIL: manifest has no files")
        files = {}
    for rel, digest in files.items():
        if not isinstance(rel, str) or rel.startswith("/") or ".." in Path(rel).parts:
            findings.append(f"FAIL: unsafe manifest path {rel!r}")
            continue
        target = root / rel
        if not target.is_file():
            findings.append(f"FAIL: missing installed file {rel}")
            continue
        if _sha256(target.read_bytes()) != digest:
            findings.append(f"FAIL: installed file differs {rel}")
    rule_text = _rule_text()
    for rel in RULE_FILES:
        path = root / rel
        if not path.is_file():
            findings.append(f"FAIL: {rel} is missing")
            continue
        try:
            text = path.read_bytes().decode("utf-8")
        except UnicodeError:
            findings.append(f"FAIL: {rel} is not UTF-8")
            continue
        if text.count(RULE_BEGIN) != 1 or text.count(RULE_END) != 1:
            findings.append(f"FAIL: {rel} has no single revision-rule block")
            continue
        block = _block(rule_text, _newline_of(text))
        if block not in text:
            findings.append(f"FAIL: {rel} revision-rule block does not match the package rule")
    policy_path = root / POLICY_REL
    if not policy_path.is_file():
        findings.append("FAIL: .aegis/revision/policy.json is missing")
    else:
        try:
            Policy.from_dict(json.loads(policy_path.read_text(encoding="utf-8")))
        except (OSError, UnicodeError, json.JSONDecodeError, PolicyError) as exc:
            findings.append(f"FAIL: installed policy is invalid: {type(exc).__name__}")
    for state_name in ("state.sqlite", "state.db", "revision.sqlite"):
        if (root / ".aegis" / "revision" / state_name).exists() or (
            root / ".aegis" / "revision" / "state" / state_name
        ).exists():
            findings.append("FAIL: state lives inside the checkout; move it to a host-owned path")
    return (len([f for f in findings if f.startswith("FAIL")]) == 0), findings
