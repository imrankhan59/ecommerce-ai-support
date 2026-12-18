import logging
import random
import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.order import Order
from backend.app.models.order_item import OrderItem

logger = logging.getLogger(__name__)


PRODUCTS = [
    ("SKU-001", "Laptop", Decimal("2500.00")),
    ("SKU-002", "Wireless Mouse", Decimal("75.00")),
    ("SKU-003", "Mechanical Keyboard", Decimal("180.00")),
    ("SKU-004", "Smartphone", Decimal("1800.00")),
    ("SKU-005", "USB-C Charger", Decimal("85.00")),
    ("SKU-006", "Wireless Headphones", Decimal("250.00")),
    ("SKU-007", "Monitor", Decimal("850.00")),
    ("SKU-008", "Laptop Bag", Decimal("120.00")),
    ("SKU-009", "Cotton T-Shirt", Decimal("65.00")),
    ("SKU-010", "Running Shoes", Decimal("220.00")),
    ("SKU-011", "Desk Lamp", Decimal("95.00")),
    ("SKU-012", "Office Chair", Decimal("450.00")),
]


def seed_order_items(
    db: Session,
    orders: list[Order],
) -> list[OrderItem]:

    rng = random.Random(42)
    all_items = []

    for order in orders:

        selected_products = rng.sample(
            PRODUCTS,
            k=rng.randint(1, 3),
        )

        # Controlled product scenarios for AI evaluation.
        if order.order_number == "ORD-000001":
            selected_products = [PRODUCTS[0], PRODUCTS[1]]

        elif order.order_number == "ORD-000002":
            selected_products = [PRODUCTS[3], PRODUCTS[4]]

        elif order.order_number == "ORD-000003":
            selected_products = [PRODUCTS[2]]

        existing_items = db.scalars(
            select(OrderItem).where(
                OrderItem.order_id == order.id
            )
        ).all()

        if existing_items:
            all_items.extend(existing_items)
            continue

        total_amount = Decimal("0.00")

        for sku, name, price in selected_products:

            quantity = rng.randint(1, 2)

            item_id = uuid.uuid5(
                uuid.NAMESPACE_URL,
                f"novacart-synthetic-item-{order.id}-{sku}",
            )

            item = OrderItem(
                id=item_id,
                order_id=order.id,
                product_sku=sku,
                product_name=name,
                quantity=quantity,
                unit_price=price,
                created_at=order.created_at,
            )

            db.add(item)
            all_items.append(item)

            total_amount += price * quantity

        order.total_amount = total_amount

    db.flush()

    logger.info(
        "Synthetic order items prepared: %s",
        len(all_items),
    )

    return all_items