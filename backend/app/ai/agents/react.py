"""ReAct agent construction and middleware configuration."""

import logging
from collections.abc import Sequence

from langchain.agents import create_agent
from langchain.agents.middleware import (
    ModelCallLimitMiddleware,
    ToolCallLimitMiddleware,
)
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool
from langgraph.graph.state import CompiledStateGraph

from backend.app.ai.context import AgentContext
from backend.app.core.config import get_settings
from langgraph.checkpoint.base import BaseCheckpointSaver

logger = logging.getLogger(__name__)


def build_react_agent(
    llm: BaseChatModel,
    tools: Sequence[BaseTool],
    system_prompt: str,
    checkpointer: BaseCheckpointSaver | None = None,
) -> CompiledStateGraph:
    """Build a ReAct agent with configurable execution limits."""

    settings = get_settings()

    # Validate agent configuration.
    if not tools:
        raise ValueError("At least one tool is required.")

    if not system_prompt.strip():
        raise ValueError("System prompt cannot be empty.")

    tool_names = [tool.name for tool in tools]

    if len(tool_names) != len(set(tool_names)):
        raise ValueError("Tool names must be unique.")

    # Configure execution middleware.
    middleware = [
        ToolCallLimitMiddleware(
            run_limit=settings.agent_max_tool_calls,
            exit_behavior="error",
        ),
        ModelCallLimitMiddleware(
            run_limit=settings.agent_max_model_calls,
            exit_behavior="error",
        ),
    ]

    # Build and compile the ReAct agent.
    agent = create_agent(
        model=llm,
        tools=list(tools),
        system_prompt=system_prompt,
        context_schema=AgentContext,
        middleware=middleware,
        checkpointer=checkpointer,
    )

    logger.info(
        "ReAct agent initialized: tools=%d, "
        "tool_call_limit=%d, model_call_limit=%d",
        len(tools),
        settings.agent_max_tool_calls,
        settings.agent_max_model_calls,
    )

    return agent