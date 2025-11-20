"""Core orchestration logic for damp-db."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import List

from . import db, fs
from .config import Settings
from .exceptions import DampDbError, MigrationApplyError


@dataclass(frozen=True)
class MigrationStatus:
    """Represents the state of a migration relative to the database."""

    version: str
    name: str
    applied: bool
    applied_at: str | None
    exists_on_disk: bool = True

    def order_key(self) -> tuple[int, str]:
        return (int(self.version), self.version)


def init(settings: Settings) -> Path:
    """Initialize the migrations directory and metadata table."""

    migrations_dir = settings.migrations_path
    fs.ensure_migrations_dir(migrations_dir)
    with db.connect(settings.database) as conn:
        db.ensure_metadata_table(conn, settings.metadata_table)
    return migrations_dir


def new(settings: Settings, description: str) -> Path:
    """Create a new migration file with the next incremental version."""

    migrations_dir = settings.migrations_path
    fs.ensure_migrations_dir(migrations_dir)
    existing = fs.load_migration_files(migrations_dir)
    version = fs.next_version(existing)
    slug = fs.slugify_description(description)
    return fs.create_migration_file(migrations_dir, version, slug)


def up(settings: Settings) -> List[fs.MigrationFile]:
    """Apply all pending migrations and return the list that were applied."""

    migrations_dir = settings.migrations_path
    if not migrations_dir.exists():
        raise DampDbError(
            "Migrations directory does not exist. Run 'damp-db init' first."
        )

    migrations = fs.load_migration_files(migrations_dir)

    conn = db.connect(settings.database)
    applied: List[fs.MigrationFile] = []
    try:
        db.ensure_metadata_table(conn, settings.metadata_table)
        applied_rows = db.fetch_applied_rows(conn, settings.metadata_table)
        applied_map = db.applied_versions(applied_rows)
        pending = [
            migration
            for migration in migrations
            if migration.version not in applied_map
        ]

        conn.commit()

        if not pending:
            return []

        try:
            conn.execute("BEGIN")
        except sqlite3.DatabaseError as exc:
            raise MigrationApplyError(
                f"Failed to start migration transaction: {exc}"
            ) from exc

        try:
            for migration in pending:
                sql = fs.read_sql(migration.path)
                db.apply_migration(conn, settings.metadata_table, migration, sql)
                applied.append(migration)
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        return applied
    finally:
        conn.close()


def status(settings: Settings) -> List[MigrationStatus]:
    """Return migration status entries sorted by version."""

    migrations_dir = settings.migrations_path
    migrations = fs.load_migration_files(migrations_dir)

    with db.connect(settings.database) as conn:
        db.ensure_metadata_table(conn, settings.metadata_table)
        applied_rows = db.fetch_applied_rows(conn, settings.metadata_table)
    applied_map = db.applied_versions(applied_rows)

    entries: List[MigrationStatus] = []
    for migration in migrations:
        row = applied_map.get(migration.version)
        entries.append(
            MigrationStatus(
                version=migration.version,
                name=migration.name,
                applied=row is not None,
                applied_at=row["applied_at"] if row else None,
            )
        )

    missing_versions = set(applied_map.keys()) - {m.version for m in migrations}
    for version in missing_versions:
        row = applied_map[version]
        entries.append(
            MigrationStatus(
                version=version,
                name=row["name"],
                applied=True,
                applied_at=row["applied_at"],
                exists_on_disk=False,
            )
        )

    entries.sort(key=lambda entry: entry.order_key())
    return entries


__all__ = ["init", "new", "up", "status", "MigrationStatus"]
