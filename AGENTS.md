
# AGENTS.md — Guide for Coding Agents

This file provides predictable, explicit instructions for AI coding agents working on **damp-db**.

---

## Project intent

damp-db is a **minimal, file-based database migration tool**.  
It uses:

- **Typer** for the CLI
- **Pydantic** for simple configuration
- **sqlite3 (stdlib)** for database access
- **pytest** for tests
- **ruff** for formatting and linting

Migrations are **pure SQL files only**.  
No ORM. No SQLAlchemy. No rollback support in v0.

---

## Key rules for agents

### Migration model
- Migrations live in a folder specified by configuration (default `migrations/`).
- Valid migration filename format:
````

<NUMBER>_<name>.sql

````
where:
- `<NUMBER>` = zero-padded integer
- `<name>` = lowercase, underscores only
- Gaps in numbering are **allowed**.
- Duplicate numbers are **not allowed**.

### Metadata table
- Must exist as:

```sql
CREATE TABLE IF NOT EXISTS dampdb_migrations (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  version     TEXT NOT NULL UNIQUE,
  name        TEXT NOT NULL,
  applied_at  TEXT NOT NULL
);
````

* Store at minimum:

  * `version`
  * `name`
  * `applied_at` (UTC ISO8601 string)

### Migration application behavior

* On `up`:

  1. Ensure metadata table exists.
  2. Load migration files from migrations directory.
  3. Parse versions and sort ascending.
  4. Query metadata table for already applied versions.
  5. Execute pending migrations in order inside a **transaction**.
  6. On success, record in metadata table.
  7. On failure, rollback the transaction and return an error.

* No down/rollback support in v0.

---

## CLI requirements

Commands to implement:

* `damp-db init`
* `damp-db new "description"`
* `damp-db up`
* `damp-db status`

Each command must:

* Use Typer.
* Delegate logic to internal modules (`core.py`, `db.py`, `fs.py`) to keep CLI thin.
* Return proper exit codes on success/failure.

---

## Dependency instructions

### Allowed dependencies:

* `typer`
* `pydantic`
* `pytest`
* `ruff`

### Do **not**:

* Add SQLAlchemy or ORMs.
* Add async dependencies.
* Modify Typer or Pydantic defaults unless 100% necessary.
* Add external libraries for filesystem or environment parsing (stdlib is sufficient).

---

## Testing instructions for agents

* All public logic must have pytest coverage.
* Use `tmp_path` to simulate filesystem and SQLite databases.
* Use `sqlite3.connect` directly for DB operations.
* Test both:

  * core logic (pure functions)
  * CLI behavior (`typer.testing.CliRunner`)
* Use simple, direct asserts—avoid overengineering.

Example tests:

* `test_new_creates_next_migration_file`
* `test_up_applies_migrations_and_updates_metadata`
* `test_status_reports_correct_state`
* `test_init_creates_metadata_table`

---

## Linting / Formatting

* Always run `ruff check .` and `ruff format .`.
* Keep ruff defaults; do not introduce custom rules unless required by code generation issues.

---

## PR guidance for agents / contributions

* Keep implementation **small and simple**.
* Prefer pure functions where possible.
* Keep CLI (`cli.py`) tiny and readable.
* Ensure type hints on all public interfaces.
* Every new feature must include:

  * tests
  * docstring
  * minimal README.md update if relevant