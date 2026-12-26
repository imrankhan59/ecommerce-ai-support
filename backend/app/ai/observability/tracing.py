"""Prepare reusable tracing configuration for agent executions."""

import logging
from uuid import UUID

from langchain_core.runnables import RunnableConfig
from langfuse.langchain import CallbackHandler

from backend.app.ai.observability.client import get_langfuse_client
from backend.app.core.config import get_settings


logger = logging.getLogger(__name__)


def configure_agent_tracing(
    config: RunnableConfig,
    customer_id: UUID,
    conversation_id: UUID | None = None,
) -> RunnableConfig:
    """Attach Langfuse tracing without modifying the original config."""

    client = get_langfuse_client()

    if client is None:
        return config

    settings = get_settings()

    try:
        handler = CallbackHandler(
            public_key=settings.langfuse_public_key,
        )

        metadata = {
            **config.get("metadata", {}),
            "langfuse_user_id": str(customer_id),
            "langfuse_tags": [
                "customer_support",
                f"env:{settings.app_env}",
                f"version:{settings.app_version}",
            ],
        }

        if conversation_id is not None:
            metadata["langfuse_session_id"] = str(
                conversation_id
            )

        callbacks = [
            *(config.get("callbacks") or []),
            handler,
        ]

        return {
            **config,
            "callbacks": callbacks,
            "metadata": metadata,
        }

    except Exception as exc:
        logger.warning(
            "Agent tracing configuration failed: %s",
            type(exc).__name__,
        )

        return config