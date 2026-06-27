"""
Order Service — Event consumer.

Listens for:
  - payment.success  → marks order COMPLETED
  - payment.failed   → marks order FAILED (Saga compensation)
  - inventory.failed → marks order FAILED (insufficient stock)
"""

import logging
from uuid import UUID
from datetime import datetime, timezone

from sqlalchemy import select, update

from order_service.database import async_session
from order_service.models import Order
from shared.broker import RabbitMQBroker
from shared.config import INVENTORY_EXCHANGE, PAYMENT_EXCHANGE, RABBITMQ_URL

logger = logging.getLogger(__name__)


async def _update_order_status(order_id: str, new_status: str) -> None:
    """Update an order's status in the database."""
    async with async_session() as session:
        result = await session.execute(
            select(Order).where(Order.id == UUID(order_id))
        )
        order = result.scalar_one_or_none()
        if order is None:
            logger.warning("Order %s not found — cannot update to %s", order_id, new_status)
            return

        order.status = new_status
        order.updated_at = datetime.now(timezone.utc)
        await session.commit()
        logger.info("Order %s status updated to %s", order_id, new_status)


async def handle_payment_success(data: dict) -> None:
    """Handle PaymentSuccess event — mark order as COMPLETED."""
    order_id = data["order_id"]
    logger.info("💰 Payment succeeded for order %s", order_id)
    await _update_order_status(order_id, "COMPLETED")


async def handle_payment_failed(data: dict) -> None:
    """Handle PaymentFailed event — mark order as FAILED (Saga compensation)."""
    order_id = data["order_id"]
    reason = data.get("reason", "unknown")
    logger.info("❌ Payment failed for order %s: %s", order_id, reason)
    await _update_order_status(order_id, "FAILED")


async def handle_inventory_failed(data: dict) -> None:
    """Handle InventoryFailed event — mark order as FAILED."""
    order_id = data["order_id"]
    reason = data.get("reason", "unknown")
    logger.info("📦 Inventory reservation failed for order %s: %s", order_id, reason)
    await _update_order_status(order_id, "FAILED")


async def _dispatch_event(data: dict) -> None:
    """Route incoming events to the appropriate handler."""
    event_type = data.get("event_type", "")
    handlers = {
        "payment.success": handle_payment_success,
        "payment.failed": handle_payment_failed,
        "inventory.failed": handle_inventory_failed,
    }
    handler = handlers.get(event_type)
    if handler:
        await handler(data)
    else:
        logger.warning("Order consumer received unhandled event type: %s", event_type)


async def start_order_consumer() -> RabbitMQBroker:
    """
    Start the Order Service event consumer.

    Binds to payment and inventory exchanges to receive
    terminal state events for order status updates.
    """
    broker = RabbitMQBroker(RABBITMQ_URL)
    await broker.connect()

    # Listen for payment outcomes
    await broker.consume(
        queue_name="order_service.payment_events",
        exchange_name=PAYMENT_EXCHANGE,
        routing_keys=["payment.success", "payment.failed"],
        callback=_dispatch_event,
    )

    # Listen for inventory failures
    await broker.consume(
        queue_name="order_service.inventory_events",
        exchange_name=INVENTORY_EXCHANGE,
        routing_keys=["inventory.failed"],
        callback=_dispatch_event,
    )

    logger.info("🚀 Order Service consumer started — listening for payment and inventory events")
    return broker
