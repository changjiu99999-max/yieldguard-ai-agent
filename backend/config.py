"""Typed application settings loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings with development-safe defaults."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    log_level: str = "INFO"

    database_url: str = "postgresql+psycopg://yieldguard:yieldguard_dev@localhost:5432/yieldguard"
    redis_url: str = "redis://localhost:6379/0"

    llm_provider: Literal["deterministic", "openai"] = "deterministic"
    llm_model: str = "gpt-4.1-mini"
    openai_api_key: str | None = Field(default=None, repr=False)
    openai_base_url: str | None = None


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings object."""

    return Settings()
