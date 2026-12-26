import logging
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.order import Order
from backend.app.schemas.orders import OrderSummary
from datetime import date, datetime
from zoneinfo import ZoneInfo

from backend.app.models.order import OrderStatus
from backend.app.schemas.orders import OrderStatusResponse


logger = logging.getLogger(__name__)

MAX_ORDER_LIMIT = 20


def get_customer_orders(
    db: Session,
    customer_id: UUID,
    limit: int = 5,
) -> list[OrderSummary]:

    if not 1 <= limit <= MAX_ORDER_LIMIT:
        raise ValueError(
            f"Limit must be between 1 and {MAX_ORDER_LIMIT}."
        )

    statement = (
        select(Order)
        .where(Order.customer_id == customer_id)
        .order_by(
            Order.created_at.desc(),
            Order.id.desc(),
        )
        .limit(limit)
    )

    orders = db.scalars(statement).all()

    logger.info(
        "Customer orders retrieved: count=%d",
        len(orders),
    )

    return [
        OrderSummary.model_validate(order)
        for order in orders
    ]


def calculate_delivery_delay(
    status: OrderStatus,
    expected_delivery_date: date | None,
    current_date: date,
) -> tuple[bool, int]:

    if expected_delivery_date is None:
        return False, 0

    if status in {
        OrderStatus.DELIVERED,
        OrderStatus.CANCELLED,
    }:
        return False, 0

    days_overdue = (
        current_date - expected_delivery_date
    ).days

    if days_overdue > 0:
        return True, days_overdue

    return False, 0


def get_order_status(
    db: Session,
    customer_id: UUID,
    order_number: str,
) -> OrderStatusResponse | None:

    statement = select(Order).where(
        Order.customer_id == customer_id,
        Order.order_number == order_number.strip().upper(),
    )

    order = db.scalar(statement)

    if order is None:
        return None

    current_date = datetime.now(
        ZoneInfo("Asia/Riyadh")
    ).date()

    is_delayed, days_overdue = calculate_delivery_delay(
        status=order.status,
        expected_delivery_date=order.expected_delivery_date,
        current_date=current_date,
    )

    summary = OrderSummary.model_validate(order)

    return OrderStatusResponse(
        **summary.model_dump(),
        tracking_number=order.tracking_number,
        delivered_at=order.delivered_at,
        is_delayed=is_delayed,
        days_overdue=days_overdue,
    )