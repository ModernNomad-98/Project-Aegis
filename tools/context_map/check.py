#!/usr/bin/env python3
"""Structural validator for the canonical context map.

Checks structure, the recorded scan commit, and that every declared path exists
at that commit -- except domain "map:" pages, which may be added by the change
under review and are checked in the working tree. It does NOT claim semantic
correctness, drift after the scan commit, or that the map is current.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

REQUIRED_SECTIONS = ("Purpose", "Domains", "Important paths", "Known unknowns")
DOMAIN_FIELDS = ("owner", "root", "entry_point", "paths", "map")
HEX40 = re.compile(r"^[0-9a-f]{40}$")


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def parse(text: str) -> dict:
    header: dict[str, str] = {}
    sections: dict[str, list[str]] = {}
    current = None
    for raw in text.replace("\r\n", "\n").split("\n"):
        line = raw.rstrip()
        if line.startswith("## "):
            current = line[3:].strip()
            sections.setdefault(current, [])
            continue
        if current is None:
            if ":" in line:
                key, _, value = line.partition(":")
                header[key.strip()] = value.strip()
            continue
        sections[current].append(line)
    domains = []
    for line in sections.get("Domains", []):
        if line.startswith("### Domain:"):
            domains.append({"name": line.split(":", 1)[1].strip(), "_in_paths": False})
            continue
        if not domains:
            continue
        entry = domains[-1]
        stripped = line.strip()
        if stripped.startswith("- paths:") or stripped == "- paths:":
            entry["paths"] = []
            entry["_in_paths"] = True
            continue
        if entry.get("_in_paths") and stripped.startswith("- "):
            entry["paths"].append(stripped[2:].strip())
            continue
        if stripped.startswith("- ") and ":" in stripped:
            key, _, value = stripped[2:].partition(":")
            key = key.strip()
            if key in DOMAIN_FIELDS:
                entry[key] = value.strip()
                entry["_in_paths"] = False
    return {"header": header, "sections": sections, "domains": domains}


def exists_at(repo: Path, sha: str, path: str) -> bool:
    return git(repo, "cat-file", "-e", sha + ":" + path).returncode == 0


def validate(repo: Path, map_path: Path) -> tuple[list[str], str]:
    if not map_path.is_file():
        return ["map file not found: " + str(map_path)], ""
    return validate_text(repo, map_path.read_text(encoding="utf-8"))


def validate_text(repo: Path, text: str) -> tuple[list[str], str]:
    errors: list[str] = []
    parsed = parse(text)
    header, sections, domains = parsed["header"], parsed["sections"], parsed["domains"]

    sha = header.get("scanned-commit", "")
    if not sha:
        errors.append("header is missing 'scanned-commit'")
    elif not HEX40.match(sha):
        errors.append("'scanned-commit' is not a 40-character lowercase hex SHA: " + sha)
    date = header.get("date", "")
    if not date:
        errors.append("header is missing 'date'")
    elif not re.match(r"^\d{4}-\d{2}-\d{2}$", date):
        errors.append("'date' is not YYYY-MM-DD: " + date)

    for name in REQUIRED_SECTIONS:
        body = [ln for ln in sections.get(name, []) if ln.strip()]
        if name not in sections:
            errors.append("required section missing: " + name)
        elif not body:
            errors.append("required section is empty: " + name)

    summary = ""
    if sha and HEX40.match(sha):
        if git(repo, "cat-file", "-e", sha + "^{commit}").returncode != 0:
            errors.append("'scanned-commit' is not a commit in this repository: " + sha)
        else:
            if git(repo, "merge-base", "--is-ancestor", sha, "HEAD").returncode != 0:
                errors.append("'scanned-commit' is not an ancestor of HEAD: " + sha)
            else:
                distance = git(repo, "rev-list", "--count", sha + "..HEAD").stdout.strip()
                summary = "scanned at " + sha[:12] + " (" + distance + " commits behind HEAD)"

    if len(domains) < 5:
        errors.append("fewer than 5 domains declared: " + str(len(domains)))

    for domain in domains:
        name = domain.get("name", "?")
        for field in DOMAIN_FIELDS:
            if field == "paths":
                if not domain.get("paths"):
                    errors.append("domain '" + name + "' has no paths")
            elif not domain.get(field):
                errors.append("domain '" + name + "' is missing '" + field + "'")
        root = domain.get("root", "")
        root_parts = PurePosixPath(root.rstrip("/")).parts if root else ()
        if root and sha and HEX40.match(sha) and not exists_at(repo, sha, root.rstrip("/")):
            errors.append("domain '" + name + "' root does not exist at scanned commit: " + root)
        for path in domain.get("paths", []):
            parts = PurePosixPath(path.rstrip("/")).parts
            if ".." in parts:
                errors.append("domain '" + name + "' path escapes the repository: " + path)
            elif root_parts and parts[: len(root_parts)] != root_parts:
                errors.append("domain '" + name + "' path is outside its root: " + path)
            if sha and HEX40.match(sha) and not exists_at(repo, sha, path.rstrip("/")):
                errors.append("path does not exist at scanned commit: " + path)
        entry = domain.get("entry_point", "")
        if entry and sha and HEX40.match(sha) and not exists_at(repo, sha, entry):
            errors.append("entry_point does not exist at scanned commit: " + entry)
        mapfile = domain.get("map", "")
        if mapfile and not (repo / "docs" / "context" / mapfile).is_file():
            # A map page may be added by the change under review and therefore may
            # not exist at the scanned commit; map pages are checked in the working tree.
            errors.append("domain '" + name + "' map file not found: " + mapfile)

    important = [
        ln.strip()[2:].strip()
        for ln in sections.get("Important paths", [])
        if ln.strip().startswith("- ")
    ]
    if not important:
        errors.append("'Important paths' names no path")
    for path in important:
        if sha and HEX40.match(sha) and not exists_at(repo, sha, path.rstrip("/")):
            errors.append("important path does not exist at scanned commit: " + path)

    return errors, summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate the canonical context map.")
    parser.add_argument("--repo", default=".", help="repository root")
    parser.add_argument("--map", default=None, help="map path (default: docs/context/INDEX.md)")
    args = parser.parse_args(argv)
    repo = Path(args.repo).resolve()
    map_path = Path(args.map) if args.map else repo / "docs" / "context" / "INDEX.md"
    errors, summary = validate(repo, map_path)
    if errors:
        print("FAIL: " + str(len(errors)) + " problem(s) in " + str(map_path))
        for error in errors:
            print("- " + error)
        return 1
    parsed = parse(map_path.read_text(encoding="utf-8"))
    print("OK: " + str(len(parsed["domains"])) + " domains; " + summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
