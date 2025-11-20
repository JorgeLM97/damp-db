# damp-db

**damp-db** (DAMPDB – _Database Alteration Migration Process for DBs_) is a tiny, file-based migration runner for SQLite projects.  
It intentionally sticks to the Python standard library plus **Typer** and **Pydantic** so migrations stay transparent, deterministic, and easy to review.

```
pip install -e .
damp-db init --database ./dev.db
damp-db new "init schema"
# edit migrations/001_init_schema.sql
damp-db up
```

No ORMs, no models, no magic—just SQL files committed alongside your application code.

---

## Why damp-db?

- Pure SQL migrations only (`migrations/001_add_user.sql`, `migrations/002_add_index.sql`, …).
- Self-managed metadata table that records every applied migration with a UTC timestamp.
- Typer-powered CLI with four ergonomic commands: `init`, `new`, `up`, and `status`.
- Safe, deterministic “up” migrations executed sequentially inside a transaction.
- Pydantic-based configuration so the CLI, environment variables, and defaults stay in sync.
- pytest test suite plus Ruff lint/format (stdlib defaults—no heavy configs).

---

## Migration model

```
project/
├─ migrations/
│  ├─ 001_init.sql
│  ├─ 002_add_inventory.sql
│  └─ ...
├─ dampdb/
│  ├─ cli.py
│  ├─ config.py
│  ├─ core.py
│  ├─ db.py
│  └─ fs.py
└─ tests/
```

File naming rules:

1. `<NUMBER>_<name>.sql`
2. `<NUMBER>` is a zero-padded integer (`001`, `014`, `122`, …).
3. `<name>` is lowercase with underscores.
4. Gaps are fine; duplicate numbers are not.

### Metadata table

`damp-db` tracks state in `dampdb_migrations` (override via config if required):

```sql
CREATE TABLE IF NOT EXISTS dampdb_migrations (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  version     TEXT NOT NULL UNIQUE,
  name        TEXT NOT NULL,
  applied_at  TEXT NOT NULL
);
```

- `version`: the numeric prefix (`"001"`).
- `name`: the full filename (`"001_init.sql"`).
- `applied_at`: UTC ISO8601 timestamp.

---

## CLI overview

| Command | Purpose | Example |
| --- | --- | --- |
| `damp-db init` | Create `migrations/` (if missing) and ensure metadata table exists. | `damp-db init --database ./dev.db` |
| `damp-db new "description"` | Generate the next migration file. | `damp-db new "add user table"` → `migrations/003_add_user_table.sql` |
| `damp-db up` | Apply pending migrations inside a transaction. | `damp-db up --database ./dev.db` |
| `damp-db status` | Show applied/pending migrations. | `damp-db status --database ./dev.db` |

> There is deliberately **no rollback/down** command in v0—only forward (“up”) migrations to keep things predictable.

---

## Configuration

Configuration flows through a `Settings` model backed by Pydantic:

| Field | Default | Description |
| --- | --- | --- |
| `database` | `./dev.db` | SQLite DB path or `sqlite:///file.db` URI. |
| `migrations_dir` | `migrations` | Directory that stores migration files. |
| `metadata_table` | `dampdb_migrations` | Table name for migration metadata. |

Override order (lowest precedence first):

1. Defaults inside `config.py`.
2. Environment variables (`DAMPDB_DATABASE`, `DAMPDB_MIGRATIONS_DIR`, …).
3. CLI options (`damp-db up --database path/to.db`).

---

## Development

This repository purposely keeps tooling lean:

### Dependencies

- Runtime: `typer`, `pydantic`, Python stdlib (`sqlite3`, `pathlib`, `datetime`, …).
- Dev: `pytest`, `ruff`.

### Testing

- Use `pytest` with the standard layout in `tests/`.
- Prefer the `tmp_path` fixture for filesystem/db isolation.
- Exercise both pure helpers (e.g., parsers) and CLI behavior (via `typer.testing.CliRunner`).
- Suggested coverage:
  - filename parsing and validation
  - migration ordering & duplicate detection
  - `new` file creation workflow
  - metadata table creation / updates
  - full `up` happy-path + failure rollback
  - `status` reporting

Run locally:

```bash
pytest
```

### Lint & format

```bash
ruff check .
ruff format .
```

Ruff uses its defaults—no custom configuration expected.

---

## Example workflow

```bash
# 1. Bootstrap
damp-db init --database ./dev.db

# 2. Create a new migration
damp-db new "add inventory tables"
# edit migrations/002_add_inventory_tables.sql

# 3. Apply and verify
damp-db up --database ./dev.db
damp-db status --database ./dev.db

# 4. Run CI checks
pytest
ruff check .
```

---

## Contributing

1. Keep implementations small, explicit, and dependency-light.
2. Add or update pytest coverage for every behavioral change.
3. Update this README (and `AGENTS.md` when necessary) if you introduce new UX or concepts.
4. Run Ruff + pytest before submitting PRs.

damp-db should feel boring—in the best way possible. Simple migrations, simple tooling, predictable results.
