import logging
import uuid

from faker import Faker
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.customer import Customer

logger = logging.getLogger(__name__)


def seed_customers(db: Session) -> list[Customer]:
    fake = Faker()
    fake.seed_instance(42)

    customers = []

    for i in range(1, 31):
        customer_id = uuid.uuid5(
            uuid.NAMESPACE_URL,
            f"novacart-synthetic-customer-{i}",
        )

        full_name = fake.name()

        customer = db.get(Customer, customer_id)

        if customer is None:
            customer = Customer(
                id=customer_id,
                full_name=full_name,
                email=f"customer{i:03d}@example.com",
                is_active=i != 30,
            )

            db.add(customer)

        customers.append(customer)

    db.flush()

    logger.info("Synthetic customers prepared: %s", len(customers))

    return customers
