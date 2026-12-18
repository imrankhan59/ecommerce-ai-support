import argparse
import logging
from datetime import date

from backend.app.core.config import get_settings
from backend.app.core.logging import configure_logging
from backend.app.db.session import SessionLocal

from scripts.seed.customers import seed_customers
from scripts.seed.orders import seed_orders
from scripts.seed.order_items import seed_order_items
from scripts.seed.support_teams import seed_support_teams

logger = logging.getLogger(__name__)


def main() -> None:
    configure_logging()
    settings = get_settings()

    parser = argparse.ArgumentParser(
        description="Seed synthetic development data"
    )

    parser.add_argument(
        "--reference-date",
        type=date.fromisoformat,
        required=True,
    )

    args = parser.parse_args()

    # Prevent accidental execution outside local development.
    if (
        settings.app_env != "development"
        or settings.postgres_host not in {"127.0.0.1", "localhost"}
        or settings.postgres_db != "ecommerce_support"
        or settings.postgres_port != 5433
    ):
        raise RuntimeError(
            "Seeding is restricted to the local development database."
        )

    logger.info("Synthetic data seeding started")

    try:
        with SessionLocal.begin() as db:

            customers = seed_customers(db)

            orders = seed_orders(
                db,
                customers,
                args.reference_date,
            )

            items = seed_order_items(db, orders)

            teams = seed_support_teams(db)

        logger.info(
            "Seeding completed: customers=%s, orders=%s, items=%s, teams=%s",
            len(customers),
            len(orders),
            len(items),
            len(teams),
        )

    except Exception as exc:
        logger.error(
            "Seeding failed: %s",
            type(exc).__name__,
        )
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()