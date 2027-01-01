from functools import cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Values from the environment, or from the `.env` file in the repository."""

    model_config = SettingsConfigDict(env_prefix="KNITOVA_", env_file=ROOT / ".env", extra="ignore")

    database_url: SecretStr
    migration_database_url: SecretStr
    web_url: str = "http://localhost:3000"
    # Descriptions are read by this model on our own computer, or by Claude when only a key is
    # given. Without both they cannot be read and nothing is sent.
    local_model: str | None = None
    anthropic_api_key: SecretStr | None = None
    ai_daily_limit: int = 50  # Requests of one company in 24 hours.


@cache
def settings() -> Settings:
    return Settings()
