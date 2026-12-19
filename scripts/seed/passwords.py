from getpass import getpass

from sqlalchemy import select

from backend.app.core.config import get_settings
from backend.app.core.security import hash_password
from backend.app.db.session import SessionLocal
from backend.app.models.customer import Customer


def main() -> None:
    settings = get_settings()

    if (
        settings.app_env != "development"
        or settings.postgres_host not in {"127.0.0.1", "localhost"}
        or settings.postgres_db != "ecommerce_support"
        or settings.postgres_port != 5433
    ):
        raise RuntimeError("Only local development is allowed.")

    password = getpass("Enter synthetic customer password: ")

    if len(password) < 12:
        raise ValueError("Password must contain at least 12 characters.")

    with SessionLocal.begin() as db:
        customers = db.scalars(
            select(Customer).where(
                Customer.email.like("customer%@example.com"),
                Customer.is_active.is_(True),
                Customer.password_hash.is_(None),
            )
        ).all()

        for customer in customers:
            customer.password_hash = hash_password(password)

        print(f"Passwords assigned to {len(customers)} customers.")


if __name__ == "__main__":
    main()