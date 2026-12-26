"""Coordinate customer conversations and agent execution."""

import logging
from uuid import UUID

from anyio import to_thread
from langgraph.graph.state import CompiledStateGraph

from backend.app.ai.context import AgentContext
from backend.app.ai.execution import execute_agent
from backend.app.ai.memory.locking import acquire_customer_lock
from backend.app.ai.response import extract_final_response
from backend.app.ai.validation import validate_message
from backend.app.db.session import SessionLocal
from backend.app.services.conversations import (
    get_or_create_conversation,
)


logger = logging.getLogger(__name__)


def prepare_conversation(customer_id: UUID) -> UUID:
    """Prepare a conversation and commit the transaction."""

    with SessionLocal.begin() as db:
        conversation = get_or_create_conversation(
            db=db,
            customer_id=customer_id,
        )

        return conversation.id


async def process_customer_message(
    agent: CompiledStateGraph,
    customer_id: UUID,
    message: str,
) -> dict:
    """Execute a customer message with isolated persistent memory."""

    message = validate_message(message)

    async with acquire_customer_lock(customer_id):

        conversation_id = await to_thread.run_sync(
            prepare_conversation,
            customer_id,
        )

        context = AgentContext(
            customer_id=customer_id,
        )

        result = await execute_agent(
            agent=agent,
            message=message,
            context=context,
            thread_id=conversation_id,
        )

        response = extract_final_response(result)

        logger.info("Customer message processed successfully")

        return {
            "conversation_id": str(conversation_id),
            "response": response,
        }