import logging
import random
import uuid
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from backend.app.models.customer import Customer
from backend.app.models.order import Order, OrderStatus, PaymentStatus

logger = logging.getLogger(__name__)


def seed_orders(
    db: Session,
    customers: list[Customer],
    reference_date: date,
) -> list[Order]:

    rng = random.Random(42)

    orders = []

    cities = ["Riyadh", "Jeddah", "Dammam", "Al Khobar", "Al Kharj"]

    statuses = list(OrderStatus)

    for i in range(1, 151):

        order_id = uuid.uuid5(
            uuid.NAMESPACE_URL,
            f"novacart-synthetic-order-{i}",
        )

        # Leave customer 29 without orders.
        customer = customers[(i - 1) % 28]

        status = rng.choice(statuses)

        order_date = reference_date - timedelta(
            days=rng.randint(1, 60)
        )

        expected_delivery = order_date + timedelta(days=5)

        # Controlled scenarios for AI evaluation.
        if i == 1:
            status = OrderStatus.SHIPPED
            order_date = reference_date - timedelta(days=8)
            expected_delivery = reference_date - timedelta(days=3)

        elif i == 2:
            status = OrderStatus.DELIVERED
            order_date = reference_date - timedelta(days=10)
            expected_delivery = reference_date - timedelta(days=5)

        elif i == 3:
            status = OrderStatus.PROCESSING
            order_date = reference_date - timedelta(days=1)
            expected_delivery = reference_date + timedelta(days=4)

        elif i == 4:
            status = OrderStatus.CANCELLED

        # Determine payment status.
        if status == OrderStatus.CANCELLED:
            payment_status = PaymentStatus.REFUNDED
        elif status == OrderStatus.PENDING:
            payment_status = PaymentStatus.PENDING
        else:
            payment_status = PaymentStatus.PAID

        if i == 5:
            status = OrderStatus.PENDING
            payment_status = PaymentStatus.FAILED

        # Tracking is available after shipment.
        tracking_number = None

        if status in {
            OrderStatus.SHIPPED,
            OrderStatus.OUT_FOR_DELIVERY,
            OrderStatus.DELIVERED,
        }:
            tracking_number = f"TRK-{i:06d}"

        # Actual delivery timestamp.
        delivered_at = None

        if status == OrderStatus.DELIVERED:
            delivery_date = min(
                expected_delivery,
                reference_date,
            )

            delivered_at = datetime.combine(
                delivery_date,
                time(12, 0),
                tzinfo=timezone.utc,
            )

        shipping_city = rng.choice(cities)

        order = db.get(Order, order_id)

        if order is None:
            order = Order(
                id=order_id,
                order_number=f"ORD-{i:06d}",
                customer_id=customer.id,
                status=status,
                payment_status=payment_status,
                total_amount=Decimal("0.00"),
                currency="SAR",
                shipping_city=shipping_city,
                tracking_number=tracking_number,
                expected_delivery_date=expected_delivery,
                delivered_at=delivered_at,
                created_at=datetime.combine(
                    order_date,
                    time(8, 0),
                    tzinfo=timezone.utc,
                ),
            )

            db.add(order)

        orders.append(order)

    db.flush()

    logger.info("Synthetic orders prepared: %s", len(orders))

    return orders