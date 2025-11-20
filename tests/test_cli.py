from __future__ import annotations

from typer.testing import CliRunner

from dampdb.cli import app


def test_cli_flow(tmp_path, monkeypatch):
    runner = CliRunner()
    monkeypatch.chdir(tmp_path)
    db_path = tmp_path / "cli.db"

    result = runner.invoke(app, ["init", "--database", str(db_path)])
    assert result.exit_code == 0, result.output

    result = runner.invoke(app, ["new", "init schema", "--database", str(db_path)])
    assert result.exit_code == 0, result.output

    migration_file = next((tmp_path / "migrations").glob("*.sql"))
    migration_file.write_text(
        "CREATE TABLE cli(id INTEGER PRIMARY KEY);", encoding="utf-8"
    )

    result = runner.invoke(app, ["up", "--database", str(db_path)])
    assert "Applied 1 migration" in result.output
    assert result.exit_code == 0

    status_result = runner.invoke(app, ["status", "--database", str(db_path)])
    assert status_result.exit_code == 0
    assert "applied" in status_result.output
    assert "No migrations" not in status_result.output
