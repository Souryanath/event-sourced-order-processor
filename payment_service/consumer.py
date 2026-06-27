"""
Payment Service — Event consumer.

Listens for:
  - inventory.reserved → processes mock payment

SAGA FAILURE INJECTION:
  If user_name == "Bob", the payment is automatically DECLINED.
  This triggers the saga compensating transaction flow.
"""

import asyncio
import logging
import uuid
from decimal import Decimal

from payment_service.database import async_session
from payment_service.models import Transaction
from shared.broker import RabbitMQBroker
from shared.config import INVENTORY_EXCHANGE, PAYMENT_EXCHANGE, RABBITMQ_URL
from shared.events import PaymentFailed, PaymentSuccess

logger = logging.getLogger(__name__)

# ── Saga failure configuration ──
# Users in this set will always have their payments declined
BLOCKED_USERS = {"Bob", "bob"}

# Simulated processing delay (seconds)
PAYMENT_PROCESSING_DELAY = 2

# Mock pricing (for demonstration)
MOCK_PRICES = {
    "Laptop": Decimal("82999.00"),
    "Phone": Decimal("57999.00"),
    "Headphones": Decimal("12499.00"),
    "Tablet": Decimal("37499.00"),
    "Monitor": Decimal("28999.00"),
}
DEFAULT_PRICE = Decimal("99.99")


async def handle_inventory_reserved(data: dict, broker: RabbitMQBroker) -> None:
    """
    Handle InventoryReserved event — process mock payment.

    1. Insert a PENDING transaction record.
    2. Simulate processing delay.
    3. If user is in BLOCKED_USERS → DECLINE (saga failure injection).
    4. Otherwise → APPROVE.
    5. Publish appropriate event.
    """
    order_id = data["order_id"]
    item_name = data.get("item_name", "Unknown")
    quantity = data.get("quantity", 1)
    user_name = data.get("user_name", "Unknown")
    amount = MOCK_PRICES.get(item_name, DEFAULT_PRICE) * quantity

    # Step 1: Create pending transaction
    transaction_id = str(uuid.uuid4())
    async with async_session() as session:
        txn = Transaction(
            transaction_id=uuid.UUID(transaction_id),
            order_id=uuid.UUID(order_id),
            amount=amount,
            status="PENDING",
        )
        session.add(txn)
        await session.commit()
    logger.info(
        "💳 Processing payment for order %s — user=%s item=%s amount=$%s",
        order_id, user_name, item_name, amount,
    )

    # Step 2: Simulate payment processing delay
    await asyncio.sleep(PAYMENT_PROCESSING_DELAY)

    # Step 3: Check for saga failure injection
    if user_name in BLOCKED_USERS:
        # ── SAGA FAILURE: Decline Bob's payment ──
        async with async_session() as session:
            from sqlalchemy import select
            result = await session.execute(
                select(Transaction).where(
                    Transaction.transaction_id == uuid.UUID(transaction_id)
                )
            )
            txn = result.scalar_one()
            txn.status = "DECLINED"
            await session.commit()

        logger.warning(
            "❌ SAGA FAILURE: Payment DECLINED for user '%s' (order %s)",
            user_name, order_id,
        )

        event = PaymentFailed(
            order_id=order_id,
            transaction_id=transaction_id,
            reason=f"Payment declined for user '{user_name}' — account flagged",
            user_name=user_name,
            item_name=item_name,
            quantity=quantity,
        )
        await broker.publish(PAYMENT_EXCHANGE, event.event_type, event)
        return

    # Step 4: Approve payment
    async with async_session() as session:
        from sqlalchemy import select
        result = await session.execute(
            select(Transaction).where(
                Transaction.transaction_id == uuid.UUID(transaction_id)
            )
        )
        txn = result.scalar_one()
        txn.status = "SUCCESS"
        await session.commit()

    logger.info("✅ Payment APPROVED for order %s (txn=%s)", order_id, transaction_id[:8])

    event = PaymentSuccess(
        order_id=order_id,
        transaction_id=transaction_id,
    )
    await broker.publish(PAYMENT_EXCHANGE, event.event_type, event)


async def _dispatch_event(data: dict, broker: RabbitMQBroker) -> None:
    """Route incoming events to handlers."""
    event_type = data.get("event_type", "")
    if event_type == "inventory.reserved":
        await handle_inventory_reserved(data, broker)
    else:
        logger.warning("Payment consumer received unhandled event: %s", event_type)


async def start_payment_consumer() -> RabbitMQBroker:
    """
    Start the Payment Service event consumer.

    Binds to the inventory_events exchange for inventory.reserved events.
    """
    broker = RabbitMQBroker(RABBITMQ_URL)
    await broker.connect()

    await broker.consume(
        queue_name="payment_service.inventory_events",
        exchange_name=INVENTORY_EXCHANGE,
        routing_keys=["inventory.reserved"],
        callback=lambda data: _dispatch_event(data, broker),
    )

    logger.info("🚀 Payment Service consumer started — listening for inventory reservations")
    return broker
