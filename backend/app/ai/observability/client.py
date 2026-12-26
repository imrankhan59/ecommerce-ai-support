"""Manage the Langfuse client lifecycle."""

import logging

from langfuse import Langfuse

from backend.app.core.config import get_settings


logger = logging.getLogger(__name__)

_client: Langfuse | None = None


def initialize_langfuse() -> None:
    """Initialize a shared Langfuse client."""

    global _client

    settings = get_settings()

    if not settings.langfuse_enabled:
        logger.info("Langfuse observability disabled")
        return

    if _client is not None:
        return

    if not (
        settings.langfuse_public_key
        and settings.langfuse_secret_key.get_secret_value()
    ):
        logger.warning("Langfuse credentials not configured")
        return

    try:
        _client = Langfuse(
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key.get_secret_value(),
            base_url=settings.langfuse_base_url,
            environment=settings.app_env,
            release=settings.app_version,
        )

        logger.info("Langfuse client initialized")

    except Exception as exc:
        _client = None

        logger.warning(
            "Langfuse initialization failed: %s",
            type(exc).__name__,
        )


def get_langfuse_client() -> Langfuse | None:
    """Return the shared Langfuse client."""

    return _client


def shutdown_langfuse() -> None:
    """Flush pending traces and shut down the client."""

    global _client

    if _client is None:
        return

    try:
        _client.shutdown()

        logger.info("Langfuse client shut down")

    except Exception as exc:
        logger.warning(
            "Langfuse shutdown failed: %s",
            type(exc).__name__,
        )

    finally:
        _client = None