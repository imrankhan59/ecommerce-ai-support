"""Centralized execution and error handling for AI agents."""

import asyncio
import logging
from time import perf_counter
from uuid import UUID

from langchain.agents.middleware.model_call_limit import (
    ModelCallLimitExceededError,
)
from langchain.agents.middleware.tool_call_limit import (
    ToolCallLimitExceededError,
)
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.errors import GraphRecursionError
from langgraph.graph.state import CompiledStateGraph

from backend.app.ai.context import AgentContext
from backend.app.ai.validation import validate_message
from backend.app.core.config import get_settings
from backend.app.core.exceptions import AppException
from backend.app.ai.observability.tracing import configure_agent_tracing


logger = logging.getLogger(__name__)


async def execute_agent(
    agent: CompiledStateGraph,
    message: str,
    context: AgentContext,
    callbacks: list[BaseCallbackHandler] | None = None,
    thread_id: UUID | None = None,
) -> dict:
    """Execute an agent with centralized execution controls."""

    settings = get_settings()

    # Validate customer input using shared validation.
    message = validate_message(message)

    # Validate memory configuration.
    if agent.checkpointer is not None and thread_id is None:
        raise ValueError(
            "A thread ID is required for an agent with memory."
        )

    if agent.checkpointer is None and thread_id is not None:
        raise ValueError(
            "A thread ID requires an agent with a checkpointer."
        )

    # Prepare agent execution configuration.
    config: RunnableConfig = {
        "recursion_limit": settings.agent_recursion_limit,
        "callbacks": callbacks or [],
        "run_name": "customer_support_agent",
    }

    # Include the conversation ID when memory is enabled.
    if thread_id is not None:
        config["configurable"] = {
            "thread_id": str(thread_id),
        }

    config = configure_agent_tracing(
    config=config,
    customer_id=context.customer_id,
    conversation_id=thread_id,
    )

    start_time = perf_counter()

    logger.info("Agent execution started")

    try:
        # Execute the agent within the configured deadline.
        async with asyncio.timeout(settings.agent_execution_timeout):
            result = await agent.ainvoke(
                {"messages": [HumanMessage(content=message)]},
                config=config,
                context=context,
            )

        logger.info("Agent execution completed")

        return result

    except TimeoutError as exc:
        logger.warning("Agent execution timed out")

        raise AppException(
            message="The assistant took too long to respond.",
            code="AGENT_TIMEOUT",
            status_code=504,
        ) from exc

    except GraphRecursionError as exc:
        logger.warning("Agent recursion limit exceeded")

        raise AppException(
            message="The assistant could not complete your request.",
            code="AGENT_RECURSION_LIMIT",
            status_code=503,
        ) from exc

    except ToolCallLimitExceededError as exc:
        logger.warning("Agent tool-call limit exceeded")

        raise AppException(
            message="Your request requires too many operations.",
            code="AGENT_TOOL_LIMIT_EXCEEDED",
            status_code=422,
        ) from exc

    except ModelCallLimitExceededError as exc:
        logger.warning("Agent model-call limit exceeded")

        raise AppException(
            message="The assistant could not complete your request.",
            code="AGENT_MODEL_LIMIT_EXCEEDED",
            status_code=503,
        ) from exc

    except AppException:
        raise

    except Exception as exc:
        logger.error(
            "Agent execution failed: %s",
            type(exc).__name__,
        )

        raise AppException(
            message="The assistant is temporarily unavailable.",
            code="AGENT_EXECUTION_FAILED",
            status_code=503,
        ) from exc

    finally:
        logger.info(
            "Agent execution duration: %.3f seconds",
            perf_counter() - start_time,
        )