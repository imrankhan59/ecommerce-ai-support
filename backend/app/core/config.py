from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


PROJECT_ROOT = Path(__file__).resolve().parents[3]

class Settings(BaseSettings):
    app_name: str = "E-commerce AI Support"
    app_version: str = "0.1.0"

    app_env: Literal[
        "development",
        "testing",
        "staging",
        "production",
    ] = "development"

    debug: bool = False

    log_level: Literal[
        "DEBUG",
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL",
    ] = "INFO"

    # Database configuration
    postgres_db: str
    postgres_user: str
    postgres_password: SecretStr
    postgres_host: str = "127.0.0.1"
    postgres_port: int = Field(default=5433, ge=1, le=65535)

    # Database connection pool configuration
    db_pool_size: int = Field(default=5, ge=1)
    db_max_overflow: int = Field(default=10, ge=0)
    db_pool_timeout: int = Field(default=30, ge=1)
    db_connect_timeout: int = Field(default=5, ge=1)
    db_pool_recycle: int = Field(default=1800, ge=1)

    # LangGraph checkpoint connection pool
    checkpoint_pool_min_size: int = Field(default=1, ge=1)
    checkpoint_pool_max_size: int = Field(default=5, ge=1)
    checkpoint_pool_timeout: int = Field(default=30, ge=1)

    # Conversation memory configuration
    conversation_ttl_hours: int = Field(default=24, ge=1)
    memory_cleanup_interval_minutes: int = Field(default=60, ge=1)

    
    LLM_MODEL: str 
    jwt_secret_key: SecretStr

    # Langfuse observability settings.
    langfuse_enabled: bool = False
    langfuse_public_key: str = ""
    langfuse_secret_key: SecretStr = SecretStr("")
    langfuse_base_url: str = "https://cloud.langfuse.com"

    # AI evaluation configuration
    groq_api_key: SecretStr | None = None

    # Agent execution limits
    agent_execution_timeout: int = Field(default=60, ge=1)
    agent_recursion_limit: int = Field(default=15, ge=1)
    agent_max_tool_calls: int = Field(default=5, ge=1)
    agent_max_input_length: int = Field(default=4000, ge=1)

    agent_max_model_calls: int = Field(default=10, ge=1)

    # Evaluation settings
    evaluator_api_key: SecretStr | None = None
    evaluator_model: str = "judge-primary"

    jwt_access_token_expire_minutes: int = Field(
        default=60,
        ge=1,
        le=1440,
    )

    jwt_issuer: str = "novacart-auth"

    jwt_audience: str = "novacart-api"
    openrouter_api_key: SecretStr | None = None
    
    # LLM configuration
    openrouter_api_key: SecretStr | None = None
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    llm_model: str = "openrouter/free"
    llm_temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    llm_timeout: int = Field(default=60, ge=1)
    llm_max_retries: int = Field(default=0, ge=0, le=5)

    # LiteLLM Gateway
    litellm_api_key: SecretStr | None = None
    litellm_base_url: str = "http://127.0.0.1:4000/v1"

    guardrail_base_url: str = "http://127.0.0.1:8002"
    guardrail_timeout: float = Field(default=3.0, gt=0)
    
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="forbid",
    )

    # Generate database connection URL
    @property
    def database_url(self) -> URL:
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()