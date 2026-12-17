import pytest
from pydantic import ValidationError

from backend.app.core.config import Settings, get_settings


def test_settings_load_environment_variables(monkeypatch):
    monkeypatch.setenv("APP_ENV", "testing")
    monkeypatch.setenv("APP_NAME", "Test Application")
    monkeypatch.setenv("DEBUG", "false")

    settings = Settings(_env_file=None)

    assert settings.app_env == "testing"
    assert settings.app_name == "Test Application"
    assert settings.debug is False


def test_invalid_application_environment(monkeypatch):
    monkeypatch.setenv("APP_ENV", "invalid")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_invalid_log_level(monkeypatch):
    monkeypatch.setenv("LOG_LEVEL", "INVALID")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_settings_are_cached():
    first_settings = get_settings()
    second_settings = get_settings()

    assert first_settings is second_settings