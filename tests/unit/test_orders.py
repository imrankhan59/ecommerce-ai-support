from datetime import date

import pytest

from backend.app.models.order import OrderStatus
from backend.app.services.orders import calculate_delivery_delay


@pytest.mark.parametrize(
    "status, expected_date, expected_result",
    [
        (
            OrderStatus.SHIPPED,
            date(2026, 12, 15),
            (True, 4),
        ),
        (
            OrderStatus.PROCESSING,
            date(2026, 12, 22),
            (False, 0),
        ),
        (
            OrderStatus.DELIVERED,
            date(2026, 12, 15),
            (False, 0),
        ),
        (
            OrderStatus.CANCELLED,
            date(2026, 12, 15),
            (False, 0),
        ),
        (
            OrderStatus.SHIPPED,
            date(2026, 12, 19),
            (False, 0),
        ),
        (
            OrderStatus.SHIPPED,
            None,
            (False, 0),
        ),
    ],
)
def test_calculate_delivery_delay(
    status,
    expected_date,
    expected_result,
):
    result = calculate_delivery_delay(
        status=status,
        expected_delivery_date=expected_date,
        current_date=date(2026, 12, 19),
    )

    assert result == expected_result