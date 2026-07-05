"""Typed application configuration.

Uses ``pydantic-settings`` to load configuration from environment variables and
an optional ``.env`` file. Keeping every setting here (and never hard-coding
credentials) is what lets the same image run locally and inside Docker Compose.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- PostgreSQL -------------------------------------------------------
    postgres_user: str = "cloud"
    postgres_password: str = "cloud"
    postgres_db: str = "cloud"
    postgres_host: str = "db"
    postgres_port: int = 5432

    # --- Inter-service / storage -----------------------------------------
    # Base URL of the authentication service, called by the files service to
    # validate tokens through /introspect (kept configurable so auth can move
    # to a separate deployment without touching the files domain).
    auth_base_url: str = "http://localhost:8000"
    # Where physical file contents live (never in the relational DB).
    storage_dir: str = "storage/files"

    # Dev/test convenience: create tables on startup instead of via Aerich.
    # Production relies on Aerich migrations, so this defaults to False.
    generate_schemas: bool = False

    @property
    def database_url(self) -> str:
        return (
            f"postgres://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


settings = Settings()
