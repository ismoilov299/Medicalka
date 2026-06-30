"""Application configuration loaded from environment variables.

Uses pydantic-settings so every setting is typed and validated at startup, and so the
same code reads from a local ``.env`` file or from real environment variables in Docker.
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Application
    project_name: str = "Mini Social Backend"
    api_v1_prefix: str = "/api/v1"
    environment: str = "local"

    # Security / JWT (override in production; must be >= 32 bytes for HS256)
    secret_key: str = "dev-secret-change-me-please-32chars-minimum"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # PostgreSQL
    postgres_host: str = "db"
    postgres_port: int = 5432
    postgres_user: str = "postgres"
    postgres_password: str = "postgres"
    postgres_db: str = "social"
    # Optional full SQLAlchemy URL; overrides the composed Postgres URL when set
    # (e.g. a managed-DB connection string, or sqlite+aiosqlite for a quick local run).
    database_url_override: str | None = Field(default=None, validation_alias="DATABASE_URL")

    # Redis / Celery
    redis_url: str = "redis://redis:6379/0"

    # Email verification & cleanup
    email_verification_ttl_hours: int = 24
    unverified_user_ttl_hours: int = 24

    # Admin technical endpoint
    admin_token: str = "change-me-admin-token"

    # Login rate limit (bruteforce protection)
    login_rate_limit_attempts: int = 5
    login_rate_limit_window_seconds: int = 60

    @property
    def database_url(self) -> str:
        """Async SQLAlchemy URL (asyncpg driver), or an explicit override if provided."""
        if self.database_url_override:
            return self.database_url_override
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def celery_broker_url(self) -> str:
        return self.redis_url

    @property
    def celery_result_backend(self) -> str:
        return self.redis_url


@lru_cache
def get_settings() -> Settings:
    """Cached accessor so settings are parsed only once per process."""
    return Settings()


settings = get_settings()
