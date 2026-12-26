"""Unit tests for shared message validation."""

import pytest

from backend.app.ai.validation import validate_message
from backend.app.core.config import get_settings
from backend.app.core.exceptions import AppException


def test_valid_message():
    assert validate_message("Where is my order?") == "Where is my order?"


def test_message_whitespace_removed():
    assert validate_message("  Hello  ") == "Hello"


@pytest.mark.parametrize("message", ["", "   ", "\n\t"])
def test_empty_message_rejected(message):
    with pytest.raises(AppException) as exc:
        validate_message(message)

    assert exc.value.code == "EMPTY_MESSAGE"
    assert exc.value.status_code == 400


def test_oversized_message_rejected():
    settings = get_settings()

    message = "a" * (settings.agent_max_input_length + 1)

    with pytest.raises(AppException) as exc:
        validate_message(message)

    assert exc.value.code == "MESSAGE_TOO_LONG"
    assert exc.value.status_code == 400


def test_maximum_allowed_message():
    settings = get_settings()

    message = "a" * settings.agent_max_input_length

    assert validate_message(message) == message