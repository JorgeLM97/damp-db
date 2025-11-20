"""SQLite helpers for damp-db."""

from __future__ import annotations

import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, List

from .exceptions import DampDbError, MigrationApplyError
from .fs import MigrationFile

IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def connect(database: str) -> sqlite3.Connection:
    """Create a SQLite connection to the provided database path or URI."""

    target = _resolve_database_path(database)
    if target not in {
        ":memory:",
        "file::memory:?cache=shared",
    } and not target.startswith("file:"):
        path = Path(target).expanduser()
        if path.parent:
            path.parent.mkdir(parents=True, exist_ok=True)
        target = str(path)
    conn = sqlite3.connect(target, uri=target.startswith("file:"))
    conn.row_factory = sqlite3.Row
    return conn


def _resolve_database_path(database: str) -> str:
    if database.startswith("sqlite:///"):
        return database[len("sqlite:///") :]
    return database


def _iter_statements(sql: str) -> Iterable[str]:
    buffer = ""
    for line in sql.splitlines():
        buffer += line + "\n"
        if sqlite3.complete_statement(buffer):
            statement = buffer.strip()
            if statement:
                yield statement
            buffer = ""
    remainder = buffer.strip()
    if remainder:
        yield remainder


def ensure_metadata_table(conn: sqlite3.Connection, table_name: str) -> None:
    ident = _quote_identifier(table_name)
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {ident} (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            version TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            applied_at TEXT NOT NULL
        )
        """
    )


def fetch_applied_rows(conn: sqlite3.Connection, table_name: str) -> List[sqlite3.Row]:
    ident = _quote_identifier(table_name)
    cur = conn.execute(
        f"SELECT version, name, applied_at FROM {ident} ORDER BY version"
    )
    return list(cur.fetchall())


def applied_versions(rows: Iterable[sqlite3.Row]) -> Dict[str, sqlite3.Row]:
    return {row["version"]: row for row in rows}


def apply_migration(
    conn: sqlite3.Connection,
    table_name: str,
    migration: MigrationFile,
    sql: str,
) -> None:
    """Apply a single migration inside an active transaction."""

    ident = _quote_identifier(table_name)
    timestamp = datetime.now(timezone.utc).isoformat()
    try:
        if sql.strip():
            for statement in _iter_statements(sql):
                conn.execute(statement)
        conn.execute(
            f"INSERT INTO {ident} (version, name, applied_at) VALUES (?, ?, ?)",
            (migration.version, migration.name, timestamp),
        )
    except sqlite3.DatabaseError as exc:
        raise MigrationApplyError(
            f"Failed to apply migration {migration.name}: {exc}"
        ) from exc


def _quote_identifier(name: str) -> str:
    if not IDENT_RE.match(name):
        raise DampDbError(f"Invalid identifier: {name}")
    return f'"{name}"'


__all__ = [
    "connect",
    "ensure_metadata_table",
    "fetch_applied_rows",
    "applied_versions",
    "apply_migration",
]
