"""Integration tests for persistent PostgreSQL memory."""

from uuid import uuid4

import pytest
from dotenv import dotenv_values
from langchain_core.messages import HumanMessage
from langgraph.graph import START, END, MessagesState, StateGraph

from backend.app.ai.memory.checkpointer import create_checkpointer
from backend.app.core.config import get_settings


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def local_database(monkeypatch):
    """Use only the local development database."""

    local_env = dotenv_values(".env")

    if (
        local_env.get("APP_ENV") != "development"
        or local_env.get("POSTGRES_HOST") != "127.0.0.1"
        or local_env.get("POSTGRES_PORT") != "5433"
        or local_env.get("POSTGRES_DB") != "ecommerce_support"
    ):
        pytest.fail("Memory tests require the local development database.")

    for key in (
        "POSTGRES_DB",
        "POSTGRES_USER",
        "POSTGRES_PASSWORD",
        "POSTGRES_HOST",
        "POSTGRES_PORT",
    ):
        monkeypatch.setenv(key, local_env[key])

    get_settings.cache_clear()

    yield

    get_settings.cache_clear()


def build_test_graph(checkpointer):
    """Build a deterministic graph without external LLM calls."""

    def process_message(state: MessagesState):
        return {"messages": []}

    graph = StateGraph(MessagesState)

    graph.add_node("process_message", process_message)

    graph.add_edge(START, "process_message")
    graph.add_edge("process_message", END)

    return graph.compile(checkpointer=checkpointer)


def thread_config(thread_id):
    return {
        "configurable": {
            "thread_id": str(thread_id),
        }
    }


@pytest.mark.anyio
async def test_memory_persistence(local_database):
    thread_id = uuid4()
    config = thread_config(thread_id)

    async with create_checkpointer() as checkpointer:
        try:
            graph = build_test_graph(checkpointer)

            await graph.ainvoke(
                {"messages": [HumanMessage(content="My order is ORD-001")]},
                config=config,
            )

            result = await graph.ainvoke(
                {"messages": [HumanMessage(content="When will it arrive?")]},
                config=config,
            )

            messages = result["messages"]

            assert len(messages) == 2
            assert messages[0].content == "My order is ORD-001"
            assert messages[1].content == "When will it arrive?"

        finally:
            await checkpointer.adelete_thread(str(thread_id))


@pytest.mark.anyio
async def test_memory_thread_isolation(local_database):
    first_id = uuid4()
    second_id = uuid4()

    async with create_checkpointer() as checkpointer:
        try:
            graph = build_test_graph(checkpointer)

            await graph.ainvoke(
                {"messages": [HumanMessage(content="Customer A message")]},
                config=thread_config(first_id),
            )

            result = await graph.ainvoke(
                {"messages": [HumanMessage(content="Customer B message")]},
                config=thread_config(second_id),
            )

            assert len(result["messages"]) == 1
            assert result["messages"][0].content == "Customer B message"

        finally:
            await checkpointer.adelete_thread(str(first_id))
            await checkpointer.adelete_thread(str(second_id))


@pytest.mark.anyio
async def test_memory_survives_checkpointer_restart(local_database):
    thread_id = uuid4()
    config = thread_config(thread_id)

    try:
        # First checkpointer instance.
        async with create_checkpointer() as checkpointer:
            graph = build_test_graph(checkpointer)

            await graph.ainvoke(
                {"messages": [HumanMessage(content="Remember ORD-001")]},
                config=config,
            )

        # Open a completely new checkpointer and connection pool.
        async with create_checkpointer() as checkpointer:
            graph = build_test_graph(checkpointer)

            state = await graph.aget_state(config)

            assert state.values["messages"][0].content == "Remember ORD-001"

    finally:
        async with create_checkpointer() as checkpointer:
            await checkpointer.adelete_thread(str(thread_id))


@pytest.mark.anyio
async def test_memory_deletion(local_database):
    first_id = uuid4()
    second_id = uuid4()

    async with create_checkpointer() as checkpointer:
        try:
            graph = build_test_graph(checkpointer)

            await graph.ainvoke(
                {"messages": [HumanMessage(content="Expired conversation")]},
                config=thread_config(first_id),
            )

            await graph.ainvoke(
                {"messages": [HumanMessage(content="Active conversation")]},
                config=thread_config(second_id),
            )

            await checkpointer.adelete_thread(str(first_id))

            deleted = await checkpointer.aget_tuple(
                thread_config(first_id)
            )

            remaining = await graph.aget_state(
                thread_config(second_id)
            )

            assert deleted is None

            assert (
                remaining.values["messages"][0].content
                == "Active conversation"
            )

        finally:
            await checkpointer.adelete_thread(str(first_id))
            await checkpointer.adelete_thread(str(second_id))