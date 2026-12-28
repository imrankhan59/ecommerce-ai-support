"""Frontend application configuration."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


FRONTEND_DIR = Path(__file__).resolve().parent


class FrontendSettings(BaseSettings):
    backend_api_url: str = "http://127.0.0.1:8000/api/v1"
    api_timeout: float = 75.0
    storage_secret: str

    model_config = SettingsConfigDict(
        env_file=FRONTEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="forbid",
    )


settings = FrontendSettings()