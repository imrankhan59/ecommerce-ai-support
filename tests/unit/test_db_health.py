from unittest.mock import MagicMock

from sqlalchemy.exc import OperationalError

from backend.app.db.health import check_database_connection


def test_database_connection_success(monkeypatch):
    mock_engine = MagicMock()

    monkeypatch.setattr(
        "backend.app.db.health.engine",
        mock_engine,
    )

    assert check_database_connection() is True

    mock_engine.connect.assert_called_once()

    connection = mock_engine.connect.return_value.__enter__.return_value

    connection.execute.assert_called_once()

    query = connection.execute.call_args.args[0]

    assert str(query) == "SELECT 1"


def test_database_connection_failure(monkeypatch):
    mock_engine = MagicMock()

    mock_engine.connect.side_effect = OperationalError(
        statement=None,
        params=None,
        orig=Exception("Database unavailable"),
    )

    monkeypatch.setattr(
        "backend.app.db.health.engine",
        mock_engine,
    )

    assert check_database_connection() is False

    mock_engine.connect.assert_called_once()