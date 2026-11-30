# tools/context_map

Structural validator for the canonical context map at `docs/context/INDEX.md`.

    python tools/context_map/check.py --repo .

It checks the header (`date`, `scanned-commit`), that the scan commit is an ancestor
of HEAD, that the four required sections are present and non-empty, that at least five
domains each carry an owner, a root, an entry point, a map file and at least one path
under that root, and that every declared path exists at the scan commit.

It does **not** claim semantic correctness, freshness after the scan commit, or that
untracked files are covered. It never edits the map.

Tests:

    python -m unittest discover -s tools/context_map/tests -p "test_*.py" -v
