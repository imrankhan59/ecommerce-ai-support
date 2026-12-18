import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.support_team import SupportTeam

logger = logging.getLogger(__name__)


TEAMS = [
    (
        "customer_support",
        "Customer Support",
        "Handles general customer inquiries.",
    ),
    (
        "order_management",
        "Order Management",
        "Handles order cancellations and modifications.",
    ),
    (
        "logistics",
        "Logistics",
        "Handles late deliveries, missing orders and shipping issues.",
    ),
    (
        "returns_support",
        "Returns Support",
        "Handles returns, damaged products and incorrect items.",
    ),
    (
        "finance",
        "Finance",
        "Handles payment issues and refund requests.",
    ),
]


def seed_support_teams(db: Session) -> list[SupportTeam]:
    teams = []

    for code, name, description in TEAMS:

        team = db.scalar(
            select(SupportTeam).where(
                SupportTeam.code == code
            )
        )

        if team is None:
            team = SupportTeam(
                code=code,
                name=name,
                description=description,
                is_active=True,
            )

            db.add(team)

        teams.append(team)

    db.flush()

    logger.info("Support teams prepared: %s", len(teams))

    return teams