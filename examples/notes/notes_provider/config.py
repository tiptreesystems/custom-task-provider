"""Provider settings, read from `NOTES_PROVIDER_*` environment variables or a `.env` file."""

from pathlib import Path
from urllib.parse import urlparse

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # .env also holds keys for docker compose, so unknown keys are ignored.
    model_config = SettingsConfigDict(
        env_prefix="NOTES_PROVIDER_", env_file=".env", extra="ignore"
    )

    # Must equal the "name" the user enters in Althea; Althea addresses the
    # registry by it, and a mismatch hides every task.
    name: str = "notes-provider"
    # Althea sends task calls to this URL, not to the one entered in Althea.
    base_url: str
    api_key: SecretStr = Field(min_length=16)
    host: str = "127.0.0.1"
    port: int = 4910
    database_path: Path = Path("data/notes.db")

    @field_validator("base_url")
    @classmethod
    def _require_http_url(cls, base_url: str) -> str:
        parsed = urlparse(base_url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError(f"must start with http:// or https://, got {base_url!r}")
        # Task URLs are built as f"{base_url}/{service}/{task}".
        return base_url.rstrip("/")
