import logging

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from backend.app.core.exceptions import AppException
from backend.app.core.security import decode_access_token
from backend.app.db.session import get_db
from backend.app.models.customer import Customer
from uuid import UUID
from backend.app.db.session import SessionLocal


logger = logging.getLogger(__name__)

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_customer(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
    db: Session = Depends(get_db),
) -> Customer:

    if credentials is None:
        raise AppException(
            message="Authentication required.",
            code="AUTHENTICATION_REQUIRED",
            status_code=401,
        )

    try:
        customer_id = decode_access_token(
            credentials.credentials
        )

    except (jwt.InvalidTokenError, ValueError):
        logger.warning("Invalid access token")

        raise AppException(
            message="Invalid or expired access token.",
            code="INVALID_TOKEN",
            status_code=401,
        ) from None

    customer = db.get(Customer, customer_id)

    if customer is None or not customer.is_active:
        raise AppException(
            message="Invalid or inactive customer.",
            code="INVALID_CUSTOMER",
            status_code=401,
        )

    return customer
def get_current_customer_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> UUID:
    """Authenticate the customer and return their ID."""

    with SessionLocal() as db:
        customer = get_current_customer(
            credentials=credentials,
            db=db,
        )

        return customer.id