from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="MAGNOLIA_", env_file=ROOT / ".env", extra="ignore"
    )

    database_url: str
    allow_registration: bool = False
    cookie_secure: bool = True
    session_hours: int = 12
    login_max_failures: int = 5
    login_window_minutes: int = 15
    vault_path: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
