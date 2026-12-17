import json
import logging

from backend.app.core.logging import JSONFormatter


def test_json_log_format():
    formatter = JSONFormatter()

    record = logging.LogRecord(
        name="test_logger",
        level=logging.INFO,
        pathname=__file__,
        lineno=10,
        msg="Application started",
        args=(),
        exc_info=None,
    )

    result = json.loads(formatter.format(record))

    assert result["level"] == "INFO"
    assert result["logger"] == "test_logger"
    assert result["message"] == "Application started"
    assert "timestamp" in result


def test_json_log_with_ticket_id():
    formatter = JSONFormatter()

    record = logging.LogRecord(
        name="test_logger",
        level=logging.INFO,
        pathname=__file__,
        lineno=10,
        msg="Ticket received",
        args=(),
        exc_info=None,
    )

    record.ticket_id = "TKT-1001"

    result = json.loads(formatter.format(record))

    assert result["ticket_id"] == "TKT-1001"
    assert result["message"] == "Ticket received"