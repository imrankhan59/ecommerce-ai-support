from collections.abc import Iterator
from contextlib import asynccontextmanager
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.core.config import Settings, get_settings


@pytest.fixture(autouse=True)
def clear_settings_cache() -> Iterator[None]:
    get_settings.cache_clear()

    yield

    get_settings.cache_clear()


@pytest.fixture(autouse=True)
def configure_test_database_environment(monkeypatch):
    monkeypatch.setenv("POSTGRES_DB", "ecommerce_support_test")
    monkeypatch.setenv("POSTGRES_USER", "test_user")
    monkeypatch.setenv("POSTGRES_PASSWORD", "test_password")
    monkeypatch.setenv("POSTGRES_HOST", "127.0.0.1")
    monkeypatch.setenv("POSTGRES_PORT", "5433")
    monkeypatch.setenv("JWT_SECRET_KEY", "a" * 64)
    monkeypatch.setenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "60")
    monkeypatch.setenv("JWT_ISSUER", "novacart-auth")
    monkeypatch.setenv("JWT_AUDIENCE", "novacart-api")


@pytest.fixture(autouse=True)
def disable_langfuse(monkeypatch):
    monkeypatch.setenv("LANGFUSE_ENABLED", "false")


@pytest.fixture
def app(monkeypatch: pytest.MonkeyPatch) -> FastAPI:
    monkeypatch.setenv("APP_ENV", "testing")
    monkeypatch.setenv("DEBUG", "false")
    monkeypatch.setenv("LOG_LEVEL", "INFO")

    get_settings.cache_clear()

    from backend.app import main

    @asynccontextmanager
    async def mock_checkpointer():
        yield MagicMock()

    monkeypatch.setattr(
        main,
        "create_checkpointer",
        mock_checkpointer,
    )

    monkeypatch.setattr(
        main,
        "create_llm",
        MagicMock(),
    )

    monkeypatch.setattr(
        main,
        "build_react_agent",
        MagicMock(),
    )

    return main.create_app()


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def input_guardrails():
    """Use real orchestration with a deterministic test detector."""
    from unittest.mock import AsyncMock
    from backend.app.ai.guardrails.middleware import InputGuardrailMiddleware
    from backend.app.ai.guardrails.schemas import (
        GuardrailAction, GuardrailDecision, GuardrailReason,
    )

    detector = AsyncMock()
    detector.evaluate.return_value = GuardrailDecision(
        action=GuardrailAction.ALLOW,
        reason=GuardrailReason.NO_INJECTION_DETECTED,
        detector="test-detector",
    )
    return InputGuardrailMiddleware([detector])
