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


def test_database_url():
    settings = Settings(_env_file=None)

    url = settings.database_url

    assert url.drivername == "postgresql+psycopg"
    assert url.database == "ecommerce_support_test"
    assert url.username == "test_user"
    assert url.host == "127.0.0.1"
    assert url.port == 5433


def test_database_password_is_masked():
    settings = Settings(_env_file=None)

    assert "test_password" not in str(settings.database_url)
    assert "test_password" not in repr(settings)


def test_invalid_database_port(monkeypatch):
    monkeypatch.setenv("POSTGRES_PORT", "70000")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)