"""Filesystem helpers for managing migration files."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List

from .exceptions import MigrationConflictError, MigrationNameError

MIGRATION_PATTERN = re.compile(r"^(?P<version>\d+)_([a-z0-9_]+)\.sql$")


@dataclass(frozen=True)
class MigrationFile:
    """Representation of a migration file on disk."""

    version: str
    name: str
    path: Path

    def order_key(self) -> tuple[int, str]:
        return (int(self.version), self.version)


def ensure_migrations_dir(path: Path) -> None:
    """Ensure the migration directory exists."""

    path.mkdir(parents=True, exist_ok=True)


def slugify_description(description: str) -> str:
    """Convert the provided description into a lowercase underscore slug."""

    slug = description.strip().lower()
    slug = re.sub(r"[^a-z0-9\s_-]", "", slug)
    slug = re.sub(r"[\s-]+", "_", slug)
    slug = re.sub(r"_+", "_", slug).strip("_")
    if not slug:
        raise MigrationNameError(
            "Migration description must contain alphanumeric characters"
        )
    return slug


def parse_migration_file(path: Path) -> MigrationFile:
    """Parse a migration filename into a structured object."""

    match = MIGRATION_PATTERN.match(path.name)
    if not match:
        raise MigrationNameError(f"Invalid migration filename: {path.name}")
    version = match.group("version")
    return MigrationFile(version=version, name=path.name, path=path)


def load_migration_files(migrations_dir: Path) -> List[MigrationFile]:
    """Return all migration files sorted by version."""

    if not migrations_dir.exists():
        return []

    files = [
        parse_migration_file(path) for path in sorted(migrations_dir.glob("*.sql"))
    ]
    check_for_duplicates(files)
    files.sort(key=lambda m: m.order_key())
    return files


def check_for_duplicates(files: Iterable[MigrationFile]) -> None:
    """Ensure there are no repeated migration versions."""

    seen: set[str] = set()
    duplicates: set[str] = set()
    for migration in files:
        if migration.version in seen:
            duplicates.add(migration.version)
        else:
            seen.add(migration.version)
    if duplicates:
        joined = ", ".join(sorted(duplicates))
        raise MigrationConflictError(f"Duplicate migration versions detected: {joined}")


def next_version(files: Iterable[MigrationFile]) -> str:
    """Return the next zero-padded version based on existing files."""

    max_version = 0
    width = 3
    for migration in files:
        max_version = max(max_version, int(migration.version))
        width = max(width, len(migration.version))
    next_value = max_version + 1
    width = max(width, len(str(next_value)))
    return str(next_value).zfill(width)


def create_migration_file(migrations_dir: Path, version: str, slug: str) -> Path:
    """Create a new migration file with a simple SQL stub."""

    filename = f"{version}_{slug}.sql"
    path = migrations_dir / filename
    if path.exists():
        raise MigrationConflictError(f"Migration file already exists: {path}")
    template = f"-- {filename}\n\n"
    path.write_text(template, encoding="utf-8")
    return path


def read_sql(path: Path) -> str:
    """Read the SQL contents of a migration file."""

    return path.read_text(encoding="utf-8")


__all__ = [
    "MigrationFile",
    "ensure_migrations_dir",
    "slugify_description",
    "load_migration_files",
    "next_version",
    "create_migration_file",
    "read_sql",
]
