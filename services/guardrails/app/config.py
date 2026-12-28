from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


SERVICE_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    app_name: str = "Guardrail Service"
    app_version: str = "0.1.0"

    model_repository: str = (
        "bastionsoft/binary-bastion-prompt-protection-deberta-v3-xsmall-v1"
    )
    model_revision: str = "3a5bbe0e8eadf86213378e4806da42a1a3177df8"

    model_file: str = "onnx/model_quantized.onnx"
    tokenizer_file: str = "tokenizer.json"
    model_config_file: str = "config.json"
    calibration_file: str = "temperature.json"

    attack_threshold: float = Field(default=0.85, gt=0, lt=1)
    max_tokens: int = Field(default=512, ge=1, le=512)

    intra_op_threads: int = Field(default=2, ge=1)
    inter_op_threads: int = Field(default=1, ge=1)

    model_config = SettingsConfigDict(
        env_file=SERVICE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="forbid",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()