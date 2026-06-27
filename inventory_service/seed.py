"""
Inventory Service — Database seeding script.

Populates the stock table with initial demo products.
Run once after database initialization.
"""

import asyncio
import logging

from sqlalchemy import select

from inventory_service.database import async_session, init_db
from inventory_service.models import Stock

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | SEED | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# Initial stock data
SEED_DATA = [
    {"item_name": "Laptop", "quantity_available": 10},
    {"item_name": "Phone", "quantity_available": 25},
    {"item_name": "Headphones", "quantity_available": 50},
    {"item_name": "Tablet", "quantity_available": 15},
    {"item_name": "Monitor", "quantity_available": 8},
]


async def seed_stock() -> None:
    """
    Insert seed stock items if they don't already exist.

    Idempotent: skips items that are already in the database.
    """
    await init_db()

    async with async_session() as session:
        for item in SEED_DATA:
            result = await session.execute(
                select(Stock).where(Stock.item_name == item["item_name"])
            )
            existing = result.scalar_one_or_none()

            if existing is None:
                stock = Stock(**item)
                session.add(stock)
                logger.info("Seeded: %s (qty=%d)", item["item_name"], item["quantity_available"])
            else:
                logger.info("Skipped (already exists): %s (qty=%d)", existing.item_name, existing.quantity_available)

        await session.commit()
    logger.info("✅ Stock seeding complete")


if __name__ == "__main__":
    asyncio.run(seed_stock())
