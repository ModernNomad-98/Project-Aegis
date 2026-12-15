"""Host-owned SQLite count store for automatic revision enforcement.

The database is created only by an explicit initialize() call. Opening an
existing store is read/write and never creates, migrates or resets it. All
count changes happen inside BEGIN IMMEDIATE transactions so concurrent
sessions, worktrees and branches reserve one count for one revision.
"""

from __future__ import annotations

import os
import re
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


SCHEMA_VERSION = 1


class StoreError(RuntimeError):
    """A state-store precondition or integrity failure (fail closed)."""


SCHEMA_SQL = """
CREATE TABLE meta(
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
) STRICT;
CREATE TABLE items(
    key TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    revision INTEGER NOT NULL CHECK(revision >= 0),
    frozen INTEGER NOT NULL DEFAULT 0 CHECK(frozen IN (0,1)),
    active_revision INTEGER,
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL
) STRICT;
CREATE TABLE aliases(
    alias TEXT PRIMARY KEY,
    canonical TEXT NOT NULL REFERENCES items(key),
    created_at INTEGER NOT NULL
) STRICT;
CREATE TABLE permits(
    key TEXT NOT NULL REFERENCES items(key),
    revision INTEGER NOT NULL,
    hash TEXT NOT NULL,
    dispatch_id TEXT NOT NULL,
    agent_id TEXT NOT NULL,
    session TEXT NOT NULL,
    host TEXT NOT NULL,
    host_version TEXT NOT NULL,
    adapter_version TEXT NOT NULL,
    adapter_digest TEXT NOT NULL,
    route TEXT NOT NULL,
    launch_config_digest TEXT NOT NULL,
    origin TEXT NOT NULL,
    source TEXT NOT NULL,
    limits_proof TEXT NOT NULL,
    ruling_digest TEXT,
    state TEXT NOT NULL CHECK(state IN ('reserved','started','completed','abandoned','revoked')),
    created_at INTEGER NOT NULL,
    started_at INTEGER,
    finished_at INTEGER,
    expires_at INTEGER NOT NULL,
    outcome TEXT,
    receipt TEXT,
    PRIMARY KEY (key, revision),
    UNIQUE (key, dispatch_id),
    UNIQUE (key, hash)
) STRICT;
CREATE UNIQUE INDEX one_live_permit ON permits(key)
    WHERE state IN ('reserved','started');
CREATE TABLE log(
    key TEXT NOT NULL,
    revision INTEGER NOT NULL,
    dispatch_id TEXT NOT NULL,
    hash TEXT NOT NULL,
    kind TEXT NOT NULL,
    origin TEXT NOT NULL,
    source TEXT NOT NULL,
    limits_proof TEXT NOT NULL,
    ruling_digest TEXT,
    recorded_at INTEGER NOT NULL,
    PRIMARY KEY (key, revision),
    UNIQUE (key, dispatch_id)
) STRICT;
CREATE TABLE audit(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at INTEGER NOT NULL,
    key TEXT NOT NULL,
    revision INTEGER NOT NULL,
    dispatch_id TEXT NOT NULL,
    action TEXT NOT NULL,
    detail TEXT NOT NULL
) STRICT;
CREATE TABLE help(
    key TEXT NOT NULL,
    revision INTEGER NOT NULL,
    request_id TEXT NOT NULL UNIQUE,
    blocker TEXT NOT NULL,
    cause TEXT NOT NULL,
    batch_correction TEXT NOT NULL,
    test TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    delivery_state TEXT NOT NULL DEFAULT 'queued'
        CHECK(delivery_state IN ('queued','sent','failed')),
    delivery_anchor TEXT,
    acknowledged_at INTEGER,
    PRIMARY KEY (key, revision)
) STRICT;
CREATE TABLE rulings(
    digest TEXT PRIMARY KEY,
    key TEXT NOT NULL,
    action TEXT NOT NULL,
    at INTEGER NOT NULL,
    through INTEGER NOT NULL,
    source TEXT NOT NULL,
    verified_at INTEGER NOT NULL,
    verified_by TEXT NOT NULL,
    record_json TEXT NOT NULL
) STRICT;
CREATE TABLE hosts(
    host TEXT NOT NULL,
    host_version TEXT NOT NULL,
    adapter_version TEXT NOT NULL,
    adapter_digest TEXT NOT NULL,
    route TEXT NOT NULL,
    launch_config_digest TEXT NOT NULL,
    proof_digest TEXT NOT NULL,
    proof_json TEXT NOT NULL,
    verified_at INTEGER NOT NULL,
    expires_at INTEGER,
    PRIMARY KEY (host, host_version, adapter_version, adapter_digest, route, launch_config_digest)
) STRICT;

CREATE TABLE imports(
    key TEXT NOT NULL,
    revision INTEGER NOT NULL,
    call_hash TEXT NOT NULL,
    evidence TEXT NOT NULL,
    limits_proof TEXT NOT NULL,
    source TEXT NOT NULL,
    expires_at INTEGER NOT NULL,
    seed_digest TEXT NOT NULL,
    imported_at INTEGER NOT NULL,
    PRIMARY KEY (key, revision)
) STRICT;

CREATE TRIGGER imports_no_update BEFORE UPDATE ON imports
BEGIN SELECT RAISE(ABORT, 'imports are immutable'); END;
CREATE TRIGGER imports_no_delete BEFORE DELETE ON imports
BEGIN SELECT RAISE(ABORT, 'imports are immutable'); END;

CREATE TRIGGER meta_no_update BEFORE UPDATE ON meta
BEGIN SELECT RAISE(ABORT, 'store identity is immutable'); END;
CREATE TRIGGER meta_no_delete BEFORE DELETE ON meta
BEGIN SELECT RAISE(ABORT, 'store identity is immutable'); END;

CREATE TRIGGER items_no_delete BEFORE DELETE ON items
BEGIN SELECT RAISE(ABORT, 'retain item lineage'); END;
CREATE TRIGGER items_no_shrink BEFORE UPDATE ON items
WHEN NEW.revision < OLD.revision OR NEW.key <> OLD.key OR NEW.kind <> OLD.kind
BEGIN SELECT RAISE(ABORT, 'retain item lineage'); END;
CREATE TRIGGER items_no_unfreeze BEFORE UPDATE OF frozen ON items
WHEN OLD.frozen = 1 AND NEW.frozen = 0
BEGIN SELECT RAISE(ABORT, 'retain freeze'); END;

CREATE TRIGGER aliases_no_delete BEFORE DELETE ON aliases
BEGIN SELECT RAISE(ABORT, 'retain alias lineage'); END;
CREATE TRIGGER aliases_no_change BEFORE UPDATE ON aliases
BEGIN SELECT RAISE(ABORT, 'retain alias lineage'); END;

CREATE TRIGGER log_no_update BEFORE UPDATE ON log
BEGIN SELECT RAISE(ABORT, 'log is immutable'); END;
CREATE TRIGGER log_no_delete BEFORE DELETE ON log
BEGIN SELECT RAISE(ABORT, 'log is immutable'); END;

CREATE TRIGGER audit_no_update BEFORE UPDATE ON audit
BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END;
CREATE TRIGGER audit_no_delete BEFORE DELETE ON audit
BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END;

CREATE TRIGGER help_no_delete BEFORE DELETE ON help
BEGIN SELECT RAISE(ABORT, 'retain help lineage'); END;
CREATE TRIGGER help_content_fixed BEFORE UPDATE OF key, revision, request_id,
    blocker, cause, batch_correction, test, created_at ON help
BEGIN SELECT RAISE(ABORT, 'help content is immutable'); END;

CREATE TRIGGER rulings_no_update BEFORE UPDATE ON rulings
BEGIN SELECT RAISE(ABORT, 'rulings are immutable'); END;
CREATE TRIGGER rulings_no_delete BEFORE DELETE ON rulings
BEGIN SELECT RAISE(ABORT, 'rulings are immutable'); END;

CREATE TRIGGER permits_no_delete BEFORE DELETE ON permits
BEGIN SELECT RAISE(ABORT, 'retain permit lineage'); END;
CREATE TRIGGER permits_no_shrink BEFORE UPDATE ON permits
WHEN NEW.key <> OLD.key OR NEW.revision <> OLD.revision
   OR (OLD.started_at IS NOT NULL AND NEW.started_at IS NOT OLD.started_at)
   OR (NEW.dispatch_id = OLD.dispatch_id AND NEW.hash <> OLD.hash)
BEGIN SELECT RAISE(ABORT, 'retain permit lineage'); END;

CREATE TRIGGER hosts_no_delete BEFORE DELETE ON hosts
BEGIN SELECT RAISE(ABORT, 'retain host proof lineage'); END;
"""


def _require_regular_file(path: Path) -> None:
    try:
        st = os.lstat(path)
    except OSError as exc:
        raise StoreError("NO_STORE") from exc
    if not os.path.isfile(path) or os.path.islink(path):
        raise StoreError("BAD_STORE")


class StateStore:
    """An opened, existing revision-state database."""

    def __init__(self, path: str | os.PathLike[str]):
        self.path = Path(path)
        _require_regular_file(self.path)
        try:
            self.conn = sqlite3.connect(
                str(self.path), timeout=5.0, isolation_level=None
            )
        except sqlite3.Error as exc:
            raise StoreError("BAD_STORE") from exc
        self.conn.row_factory = sqlite3.Row
        try:
            self.conn.execute("PRAGMA busy_timeout=5000")
            self.conn.execute("PRAGMA synchronous=FULL")
            self.conn.execute("PRAGMA foreign_keys=ON")
            version = self.conn.execute("PRAGMA user_version").fetchone()[0]
            quick = self.conn.execute("PRAGMA quick_check").fetchone()
            tables = {
                row[0]
                for row in self.conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
        except sqlite3.Error as exc:
            self.close()
            raise StoreError("BAD_STORE") from exc
        required = {
            "meta", "items", "aliases", "permits", "log", "audit", "help", "rulings",
            "hosts", "imports",
        }
        project_id = None
        if required.issubset(tables):
            try:
                row = self.conn.execute(
                    "SELECT value FROM meta WHERE key='project_id'"
                ).fetchone()
                project_id = row[0] if row is not None else None
            except sqlite3.Error:
                project_id = None
        if (
            version != SCHEMA_VERSION
            or not quick
            or quick[0] != "ok"
            or not required.issubset(tables)
            or not isinstance(project_id, str)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,199}", project_id)
        ):
            self.close()
            raise StoreError("BAD_STORE")
        self.project_id = project_id

    @classmethod
    def initialize(
        cls, path: str | os.PathLike[str], project_id: str
    ) -> "StateStore":
        """Create a new store for one canonical project. Refuses an existing path."""
        if (
            not isinstance(project_id, str)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,199}", project_id)
        ):
            raise StoreError("BAD_PROJECT_ID")
        target = Path(path)
        if target.exists() or target.is_symlink():
            raise StoreError("STATE_EXISTS")
        parent = target.parent
        if not parent.is_dir():
            raise StoreError("NO_PARENT")
        conn = None
        try:
            conn = sqlite3.connect(str(target), timeout=5.0, isolation_level=None)
            conn.execute("PRAGMA journal_mode=DELETE")
            conn.executescript(SCHEMA_SQL)
            conn.execute(
                "INSERT INTO meta(key, value) VALUES('project_id', ?)", (project_id,)
            )
            conn.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
            conn.commit()
            conn.close()
        except sqlite3.Error as exc:
            try:
                conn.close()  # type: ignore[possibly-undefined]
            except Exception:
                pass
            raise StoreError("BAD_STORE") from exc
        try:
            os.chmod(target, 0o600)
        except OSError:
            pass
        return cls(target)

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """A serialized write transaction; rolls back on any error."""
        try:
            self.conn.execute("BEGIN IMMEDIATE")
        except sqlite3.Error as exc:
            raise StoreError("DISPATCH_STATE_UNAVAILABLE") from exc
        try:
            yield self.conn
        except BaseException:
            try:
                self.conn.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            raise
        else:
            self.conn.execute("COMMIT")

    def close(self) -> None:
        try:
            self.conn.close()
        except sqlite3.Error:
            pass

    # Read helpers -------------------------------------------------------
    def item(self, key: str) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM items WHERE key=?", (key,)).fetchone()

    def alias(self, alias: str) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM aliases WHERE alias=?", (alias,)).fetchone()

    def items(self) -> list[sqlite3.Row]:
        return list(self.conn.execute("SELECT * FROM items ORDER BY key"))

    def permit_by_dispatch(self, key: str, dispatch_id: str) -> sqlite3.Row | None:
        return self.conn.execute(
            "SELECT * FROM permits WHERE key=? AND dispatch_id=?", (key, dispatch_id)
        ).fetchone()

    def help_row(self, key: str, revision: int) -> sqlite3.Row | None:
        return self.conn.execute(
            "SELECT * FROM help WHERE key=? AND revision=?", (key, revision)
        ).fetchone()

    def parse_time(self) -> int:
        return int(time.time())
