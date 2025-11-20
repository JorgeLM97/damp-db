from __future__ import annotations

import sqlite3

import pytest

from dampdb import core
from dampdb.config import Settings
from dampdb.exceptions import MigrationApplyError


def make_settings(tmp_path) -> Settings:
    return Settings(
        database=str(tmp_path / "test.db"),
        migrations_dir=str(tmp_path / "migrations"),
        metadata_table="dampdb_migrations",
    )


def test_new_creates_incremental_migration(tmp_path):
    settings = make_settings(tmp_path)
    core.init(settings)

    first = core.new(settings, "Add Users")
    second = core.new(settings, "Add Inventory Table")

    assert first.name.endswith("001_add_users.sql")
    assert second.name.endswith("002_add_inventory_table.sql")
    assert first.read_text(encoding="utf-8").startswith("-- 001_add_users.sql")


def test_up_applies_pending_migrations(tmp_path):
    settings = make_settings(tmp_path)
    core.init(settings)

    first = core.new(settings, "init schema")
    second = core.new(settings, "add items")

    first.write_text(
        """
        CREATE TABLE example (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL
        );
        """.strip(),
        encoding="utf-8",
    )
    second.write_text("INSERT INTO example(name) VALUES ('widget');", encoding="utf-8")

    applied = core.up(settings)

    assert [migration.name for migration in applied] == [
        "001_init_schema.sql",
        "002_add_items.sql",
    ]

    with sqlite3.connect(settings.database) as conn:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='example'"
        ).fetchall()
        assert rows
        inserted = conn.execute("SELECT COUNT(*) FROM example").fetchone()[0]
        assert inserted == 1
        meta_rows = conn.execute(
            "SELECT version FROM dampdb_migrations ORDER BY version"
        ).fetchall()
        assert [row[0] for row in meta_rows] == ["001", "002"]


def test_status_marks_applied_and_pending(tmp_path):
    settings = make_settings(tmp_path)
    core.init(settings)

    first = core.new(settings, "init schema")
    first.write_text("CREATE TABLE one(id INTEGER PRIMARY KEY);", encoding="utf-8")

    # Apply only the first migration
    core.up(settings)

    _pending = core.new(settings, "add pending table")

    report = core.status(settings)

    assert len(report) == 2
    assert report[0].applied is True
    assert report[0].name == "001_init_schema.sql"
    assert report[1].applied is False
    assert report[1].name == "002_add_pending_table.sql"


def test_up_rolls_back_failed_migration(tmp_path):
    settings = make_settings(tmp_path)
    core.init(settings)

    first = core.new(settings, "good migration")
    bad = core.new(settings, "broken migration")

    first.write_text("CREATE TABLE one(id INTEGER PRIMARY KEY);", encoding="utf-8")
    bad.write_text("INSERT INTO missing_table(name) VALUES ('oops');", encoding="utf-8")

    with pytest.raises(MigrationApplyError):
        core.up(settings)

    with sqlite3.connect(settings.database) as conn:
        table_rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE name='one'"
        ).fetchall()
        assert not table_rows
        meta_count = conn.execute("SELECT COUNT(*) FROM dampdb_migrations").fetchone()[
            0
        ]
        assert meta_count == 0


def test_up_creates_metadata_table_when_no_migrations(tmp_path):
    settings = make_settings(tmp_path)
    settings.migrations_path.mkdir(parents=True)

    with pytest.raises(sqlite3.OperationalError):
        with sqlite3.connect(settings.database) as conn:
            conn.execute("SELECT 1 FROM dampdb_migrations").fetchone()

    applied = core.up(settings)
    assert applied == []

    with sqlite3.connect(settings.database) as conn:
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE name='dampdb_migrations'"
        ).fetchall()
        assert tables
