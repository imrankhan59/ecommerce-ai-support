import logging
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.models.customer import Customer
from backend.app.models.conversation import Conversation


logger = logging.getLogger(__name__)


def get_active_conversation(
    db: Session,
    customer_id: UUID,
) -> Conversation | None:

    settings = get_settings()

    expiration_time = datetime.now(timezone.utc) - timedelta(
        hours=settings.conversation_ttl_hours
    )

    statement = select(Conversation).where(
        Conversation.customer_id == customer_id,
        Conversation.is_active.is_(True),
        Conversation.last_activity_at > expiration_time,
    )

    return db.scalar(statement)


def get_or_create_conversation(
    db: Session,
    customer_id: UUID,
) -> Conversation:

    settings = get_settings()

    # Prevent concurrent conversation creation.
    customer = db.scalar(
        select(Customer)
        .where(
            Customer.id == customer_id,
            Customer.is_active.is_(True),
        )
        .with_for_update()
    )

    if customer is None:
        raise ValueError("Active customer not found.")

    current_time = datetime.now(timezone.utc)

    expiration_time = current_time - timedelta(
        hours=settings.conversation_ttl_hours
    )

    conversation = db.scalar(
        select(Conversation).where(
            Conversation.customer_id == customer_id,
            Conversation.is_active.is_(True),
        )
    )

    if conversation is not None:
        if conversation.last_activity_at > expiration_time:
            conversation.last_activity_at = current_time

            db.flush()

            logger.info("Existing conversation reused")

            return conversation

        conversation.is_active = False

        db.flush()

        logger.info("Expired conversation deactivated")

    conversation = Conversation(
        customer_id=customer_id,
        last_activity_at=current_time,
    )

    db.add(conversation)
    db.flush()

    logger.info("New conversation prepared")

    return conversation