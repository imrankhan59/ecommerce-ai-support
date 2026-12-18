import logging

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from backend.app.db.engine import engine


logger = logging.getLogger(__name__)


def check_database_connection() -> bool:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return True

    except SQLAlchemyError as exc:
        logger.warning(
            "Database readiness check failed: %s",
            type(exc).__name__,
        )

        return False