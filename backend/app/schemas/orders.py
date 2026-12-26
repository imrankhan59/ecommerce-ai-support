from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from backend.app.models.order import OrderStatus, PaymentStatus


class OrderSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    order_number: str
    status: OrderStatus
    payment_status: PaymentStatus
    total_amount: Decimal
    currency: str
    expected_delivery_date: date | None
    created_at: datetime


class OrderStatusResponse(OrderSummary):
    tracking_number: str | None
    delivered_at: datetime | None
    is_delayed: bool
    days_overdue: int