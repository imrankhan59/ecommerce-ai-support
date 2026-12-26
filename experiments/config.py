from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


EXPERIMENTS_DIR = Path(__file__).resolve().parent


class EvaluationSettings(BaseSettings):
    """Independent configuration for evaluation experiments."""

    # Judge connection
    judge_model: str = "openai/gpt-oss-120b"
    judge_base_url: str = "https://api.groq.com/openai/v1"
    judge_api_key: SecretStr

    # Generation configuration
    judge_temperature: float = Field(default=0.0, ge=0, le=2)
    judge_timeout: float = Field(default=120, gt=0)

    # Reliability configuration
    judge_max_retries: int = Field(default=2, ge=0)
    judge_retry_base_delay: float = Field(default=2, gt=0)
    judge_retry_max_delay: float = Field(default=60, gt=0)

    # Rate limiting configuration
    judge_requests_per_minute: int = Field(default=10, ge=1)
    judge_tokens_per_minute: int = Field(default=8000, ge=1)

    # Evaluation thresholds
    faithfulness_threshold: float = Field(default=0.8, ge=0, le=1)
    relevance_threshold: float = Field(default=0.8, ge=0, le=1)
    task_completion_threshold: float = Field(default=0.8, ge=0, le=1)
    business_compliance_threshold: float = Field(default=1.0, ge=0, le=1)

    model_config = SettingsConfigDict(
        env_file=EXPERIMENTS_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="forbid",
        hide_input_in_errors=True,
    )


@lru_cache
def get_evaluation_settings() -> EvaluationSettings:
    return EvaluationSettings()