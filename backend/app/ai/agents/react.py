from collections.abc import Sequence

from langchain.agents import create_agent
from langchain.agents.middleware import (
    ModelCallLimitMiddleware,
    ToolCallLimitMiddleware,
)
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph.state import CompiledStateGraph

from backend.app.ai.context import AgentContext
from backend.app.core.config import get_settings


def build_react_agent(
    llm: BaseChatModel,
    tools: Sequence[BaseTool],
    system_prompt: str,
    checkpointer: BaseCheckpointSaver | None = None,
) -> CompiledStateGraph:

    settings = get_settings()

    if not tools:
        raise ValueError("At least one tool is required")

    if not system_prompt.strip():
        raise ValueError("System prompt cannot be empty")

    tool_names = [tool.name for tool in tools]

    if len(tool_names) != len(set(tool_names)):
        raise ValueError("Duplicate tool names are not allowed")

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

    return create_agent(
        model=llm,
        tools=list(tools),
        system_prompt=system_prompt,
        context_schema=AgentContext,
        middleware=middleware,
        checkpointer=checkpointer,
    )