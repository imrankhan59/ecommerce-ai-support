import logging
import secrets

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from uuid import UUID
from pydantic import BaseModel

from backend.app.core.auth import get_current_customer

from backend.app.core.exceptions import AppException
from backend.app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from backend.app.db.session import get_db
from backend.app.models.customer import Customer
from backend.app.schemas.auth import LoginRequest, TokenResponse


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])

DUMMY_PASSWORD_HASH = hash_password(secrets.token_urlsafe(32))


@router.post("/login", response_model=TokenResponse)
def login(
    request: LoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:

    email = request.email.strip().lower()
    password = request.password.get_secret_value()

    if len(password) > 128:
        raise AppException(
            message="Invalid email or password.",
            code="INVALID_CREDENTIALS",
            status_code=401,
        )

    customer = db.scalar(
        select(Customer).where(Customer.email == email)
    )

    stored_hash = (
        customer.password_hash
        if customer and customer.password_hash
        else DUMMY_PASSWORD_HASH
    )

    password_valid = verify_password(password, stored_hash)

    if (
        customer is None
        or not customer.is_active
        or not customer.password_hash
        or not password_valid
    ):
        logger.warning("Customer authentication failed")

        raise AppException(
            message="Invalid email or password.",
            code="INVALID_CREDENTIALS",
            status_code=401,
        )

    token = create_access_token(customer.id)

    logger.info("Customer authentication successful")

    return TokenResponse(access_token=token)


class CustomerResponse(BaseModel):
    id: UUID
    full_name: str
    email: str


@router.get("/me", response_model=CustomerResponse)
def get_me(
    customer: Customer = Depends(get_current_customer),
) -> CustomerResponse:

    return CustomerResponse(
        id=customer.id,
        full_name=customer.full_name,
        email=customer.email,
    )