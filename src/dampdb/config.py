"""Configuration helpers built on top of Pydantic."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

ENV_MAPPING = {
    "database": "DAMPDB_DATABASE",
    "migrations_dir": "DAMPDB_MIGRATIONS_DIR",
    "metadata_table": "DAMPDB_METADATA_TABLE",
}


class Settings(BaseModel):
    """Runtime settings used by the CLI and core library."""

    database: str = Field(
        default="./dev.db", description="Path or sqlite URI to the database"
    )
    migrations_dir: str = Field(
        default="migrations", description="Directory containing migrations"
    )
    metadata_table: str = Field(
        default="dampdb_migrations",
        description="SQLite table tracking applied migrations",
    )

    model_config = {"frozen": True}

    @property
    def migrations_path(self) -> Path:
        """Return the migrations directory as a Path object."""
        return Path(self.migrations_dir)

    def with_overrides(self, **overrides: Any) -> "Settings":
        """Return a new settings instance with dictionary-style overrides."""
        data = self.model_dump()
        for key, value in overrides.items():
            if value is not None:
                data[key] = value
        return Settings(**data)


def load_settings(**overrides: Any) -> Settings:
    """Load settings from environment variables merged with explicit overrides."""

    data: dict[str, Any] = {}
    for field, env_var in ENV_MAPPING.items():
        value = os.getenv(env_var)
        if value:
            data[field] = value

    for key, value in overrides.items():
        if value is not None:
            data[key] = value

    return Settings(**data)


__all__ = ["Settings", "load_settings"]
