"""Shared validation for agent input."""

from backend.app.core.config import get_settings
from backend.app.core.exceptions import AppException


def validate_message(message: str) -> str:
    """Validate and normalize a customer message."""

    settings = get_settings()

    message = message.strip()

    if not message:
        raise AppException(
            message="Message cannot be empty.",
            code="EMPTY_MESSAGE",
            status_code=400,
        )

    if len(message) > settings.agent_max_input_length:
        raise AppException(
            message="Message exceeds the allowed length.",
            code="MESSAGE_TOO_LONG",
            status_code=400,
        )

    return message