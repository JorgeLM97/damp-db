"""Typer-based CLI entrypoint for damp-db."""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Sequence, TYPE_CHECKING

import typer

from . import core
from .config import load_settings
from .core import MigrationStatus
from .exceptions import DampDbError

if TYPE_CHECKING:  # pragma: no cover - typing aid
    from .config import Settings

app = typer.Typer(help="Simple SQLite migration runner using pure SQL files.")


def _build_settings(
    *,
    database: Optional[str],
    migrations_dir: Optional[Path],
    metadata_table: Optional[str],
) -> "Settings":
    overrides = {
        "database": database,
        "migrations_dir": str(migrations_dir) if migrations_dir else None,
        "metadata_table": metadata_table,
    }
    return load_settings(**overrides)


def _handle_error(exc: DampDbError) -> None:
    typer.secho(str(exc), err=True, fg=typer.colors.RED)
    raise typer.Exit(code=1) from exc


@app.command(help="Initialize migrations directory and metadata table")
def init(
    database: Optional[str] = typer.Option(
        None, "--database", "-d", help="SQLite database path or sqlite:/// URI"
    ),
    migrations_dir: Optional[Path] = typer.Option(
        None, "--migrations-dir", "-m", help="Directory for migration files"
    ),
    metadata_table: Optional[str] = typer.Option(
        None, "--metadata-table", help="Metadata table name"
    ),
) -> None:
    settings = _build_settings(
        database=database, migrations_dir=migrations_dir, metadata_table=metadata_table
    )
    try:
        migrations_path = core.init(settings)
    except DampDbError as exc:  # pragma: no cover - defensive
        _handle_error(exc)
    typer.echo(f"Initialized migrations directory at {migrations_path}")


@app.command(help="Create a new migration file")
def new(
    description: str = typer.Argument(..., help="Human description for the migration"),
    database: Optional[str] = typer.Option(
        None, "--database", "-d", help="SQLite database path or sqlite:/// URI"
    ),
    migrations_dir: Optional[Path] = typer.Option(
        None, "--migrations-dir", "-m", help="Directory for migration files"
    ),
    metadata_table: Optional[str] = typer.Option(
        None, "--metadata-table", help="Metadata table name"
    ),
) -> None:
    settings = _build_settings(
        database=database, migrations_dir=migrations_dir, metadata_table=metadata_table
    )
    try:
        path = core.new(settings, description)
    except DampDbError as exc:
        _handle_error(exc)
    typer.echo(f"Created migration {path}")


@app.command(help="Apply pending migrations")
def up(
    database: Optional[str] = typer.Option(
        None, "--database", "-d", help="SQLite database path or sqlite:/// URI"
    ),
    migrations_dir: Optional[Path] = typer.Option(
        None, "--migrations-dir", "-m", help="Directory for migration files"
    ),
    metadata_table: Optional[str] = typer.Option(
        None, "--metadata-table", help="Metadata table name"
    ),
) -> None:
    settings = _build_settings(
        database=database, migrations_dir=migrations_dir, metadata_table=metadata_table
    )
    try:
        applied = core.up(settings)
    except DampDbError as exc:
        _handle_error(exc)
    if not applied:
        typer.echo("No pending migrations.")
    else:
        typer.echo(f"Applied {len(applied)} migration(s).")


@app.command(help="Show applied and pending migrations")
def status(
    database: Optional[str] = typer.Option(
        None, "--database", "-d", help="SQLite database path or sqlite:/// URI"
    ),
    migrations_dir: Optional[Path] = typer.Option(
        None, "--migrations-dir", "-m", help="Directory for migration files"
    ),
    metadata_table: Optional[str] = typer.Option(
        None, "--metadata-table", help="Metadata table name"
    ),
) -> None:
    settings = _build_settings(
        database=database, migrations_dir=migrations_dir, metadata_table=metadata_table
    )
    try:
        entries = core.status(settings)
    except DampDbError as exc:
        _handle_error(exc)
    _render_status(entries)


def _render_status(entries: Sequence[MigrationStatus]) -> None:
    if not entries:
        typer.echo("No migrations found.")
        return

    version_width = max(len(entry.version) for entry in entries)
    name_width = max(len(entry.name) for entry in entries)
    typer.echo(
        f"{'Version'.ljust(version_width)}  {'Name'.ljust(name_width)}  Status     Applied at"
    )
    for entry in entries:
        status_label = "applied" if entry.applied else "pending"
        if entry.applied and not entry.exists_on_disk:
            status_label = "applied (missing file)"
        applied_at = entry.applied_at or "-"
        typer.echo(
            f"{entry.version.ljust(version_width)}  {entry.name.ljust(name_width)}  {status_label.ljust(12)}  {applied_at}"
        )


def main() -> None:  # pragma: no cover - convenience wrapper
    app()


if __name__ == "__main__":  # pragma: no cover
    main()
