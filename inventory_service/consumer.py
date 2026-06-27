"""
Inventory Service — Event consumer.

Listens for:
  - order.created   → reserves stock (decrements quantity) or fails
  - payment.failed  → compensating transaction (restores stock) — SAGA PATTERN
"""

import logging
from datetime import datetime, timezone

from sqlalchemy import select

from inventory_service.database import async_session
from inventory_service.models import Stock
from shared.broker import RabbitMQBroker
from shared.config import (
    INVENTORY_EXCHANGE,
    ORDER_EXCHANGE,
    PAYMENT_EXCHANGE,
    RABBITMQ_URL,
)
from shared.events import InventoryFailed, InventoryReserved

logger = logging.getLogger(__name__)


async def handle_order_created(data: dict, broker: RabbitMQBroker) -> None:
    """
    Handle OrderCreated event — attempt to reserve inventory.

    If sufficient stock exists:
      - Decrement quantity_available
      - Publish InventoryReserved event

    If insufficient stock:
      - Publish InventoryFailed event
    """
    order_id = data["order_id"]
    item_name = data["item_name"]
    quantity = data.get("quantity", 1)
    user_name = data["user_name"]

    async with async_session() as session:
        result = await session.execute(
            select(Stock).where(Stock.item_name == item_name)
        )
        stock = result.scalar_one_or_none()

        if stock is None:
            # Item doesn't exist in inventory
            logger.warning("📦 Item '%s' not found in inventory", item_name)
            event = InventoryFailed(
                order_id=order_id,
                item_name=item_name,
                reason=f"Item '{item_name}' does not exist in inventory",
            )
            await broker.publish(INVENTORY_EXCHANGE, event.event_type, event)
            return

        if stock.quantity_available < quantity:
            # Insufficient stock
            logger.warning(
                "📦 Insufficient stock for '%s': available=%d, requested=%d",
                item_name,
                stock.quantity_available,
                quantity,
            )
            event = InventoryFailed(
                order_id=order_id,
                item_name=item_name,
                reason=f"Insufficient stock: available={stock.quantity_available}, requested={quantity}",
            )
            await broker.publish(INVENTORY_EXCHANGE, event.event_type, event)
            return

        # ── Reserve stock ──
        stock.quantity_available -= quantity
        stock.updated_at = datetime.now(timezone.utc)
        await session.commit()

        logger.info(
            "✅ Stock reserved: item='%s' qty=%d remaining=%d for order %s",
            item_name,
            quantity,
            stock.quantity_available,
            order_id,
        )

        event = InventoryReserved(
            order_id=order_id,
            item_name=item_name,
            quantity=quantity,
            user_name=user_name,
        )
        await broker.publish(INVENTORY_EXCHANGE, event.event_type, event)


async def handle_payment_failed(data: dict) -> None:
    """
    Handle PaymentFailed event — SAGA COMPENSATING TRANSACTION.

    Restores the stock that was previously reserved, effectively
    rolling back the inventory reservation when payment fails.
    """
    order_id = data["order_id"]
    item_name = data.get("item_name", "")
    quantity = data.get("quantity", 1)

    if not item_name:
        logger.error("PaymentFailed event missing item_name — cannot compensate for order %s", order_id)
        return

    async with async_session() as session:
        result = await session.execute(
            select(Stock).where(Stock.item_name == item_name)
        )
        stock = result.scalar_one_or_none()

        if stock is None:
            logger.error("Cannot compensate — item '%s' not found in inventory", item_name)
            return

        # ── Compensating transaction: restore stock ──
        stock.quantity_available += quantity
        stock.updated_at = datetime.now(timezone.utc)
        await session.commit()

        logger.info(
            "🔄 SAGA COMPENSATION: Restored %d unit(s) of '%s' (order %s). New qty=%d",
            quantity,
            item_name,
            order_id,
            stock.quantity_available,
        )


async def _dispatch_order_event(data: dict, broker: RabbitMQBroker) -> None:
    """Route order exchange events."""
    event_type = data.get("event_type", "")
    if event_type == "order.created":
        await handle_order_created(data, broker)
    else:
        logger.warning("Inventory consumer received unhandled order event: %s", event_type)


async def _dispatch_payment_event(data: dict) -> None:
    """Route payment exchange events."""
    event_type = data.get("event_type", "")
    if event_type == "payment.failed":
        await handle_payment_failed(data)
    else:
        logger.warning("Inventory consumer received unhandled payment event: %s", event_type)


async def start_inventory_consumer() -> RabbitMQBroker:
    """
    Start the Inventory Service event consumer.

    Binds to:
      - order_events exchange for order.created
      - payment_events exchange for payment.failed (saga compensation)
    """
    broker = RabbitMQBroker(RABBITMQ_URL)
    await broker.connect()

    # Listen for new orders — need broker reference for publishing responses
    await broker.consume(
        queue_name="inventory_service.order_events",
        exchange_name=ORDER_EXCHANGE,
        routing_keys=["order.created"],
        callback=lambda data: _dispatch_order_event(data, broker),
    )

    # Listen for payment failures — saga compensation
    await broker.consume(
        queue_name="inventory_service.payment_events",
        exchange_name=PAYMENT_EXCHANGE,
        routing_keys=["payment.failed"],
        callback=_dispatch_payment_event,
    )

    logger.info("🚀 Inventory Service consumer started — listening for orders and payment failures")
    return broker
