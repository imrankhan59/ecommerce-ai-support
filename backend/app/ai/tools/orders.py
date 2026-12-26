from typing import Annotated

from langchain.tools import ToolRuntime, tool
from pydantic import Field

from backend.app.ai.context import AgentContext
from backend.app.db.session import SessionLocal
from backend.app.services.orders import (
    get_customer_orders,
    get_order_status,
)


@tool
def list_customer_orders(
    runtime: ToolRuntime[AgentContext],
    limit: Annotated[int, Field(ge=1, le=20)] = 5,
) -> dict:
    """Retrieve the authenticated customer's recent orders.

    Use when the customer asks about their order history
    or wants to see their recent orders.
    """

    with SessionLocal() as db:
        orders = get_customer_orders(
            db=db,
            customer_id=runtime.context.customer_id,
            limit=limit,
        )

    return {
        "count": len(orders),
        "orders": [
            order.model_dump(mode="json")
            for order in orders
        ],
    }


@tool
def track_customer_order(
    order_number: Annotated[
        str,
        Field(min_length=1, max_length=50),
    ],
    runtime: ToolRuntime[AgentContext],
) -> dict:
    """Retrieve the status of a specific customer order.

    Returns order status, tracking information,
    expected delivery date and delivery delay information.
    """

    with SessionLocal() as db:
        order = get_order_status(
            db=db,
            customer_id=runtime.context.customer_id,
            order_number=order_number,
        )

    if order is None:
        return {
            "found": False,
            "message": "Order not found.",
        }

    return {
        "found": True,
        "order": order.model_dump(mode="json"),
    }