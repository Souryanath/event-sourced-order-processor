"""
Order Service — API routes.

POST /orders  — Create a new order and publish OrderCreated event.
GET  /orders  — List all orders (debugging/demo).
GET  /orders/{order_id} — Get a single order by ID.
"""

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from order_service.database import get_session
from order_service.models import Order
from order_service.schemas import OrderCreateRequest, OrderCreatedResponse, OrderResponse
from shared.broker import RabbitMQBroker
from shared.config import ORDER_EXCHANGE, RABBITMQ_URL
from shared.events import OrderCreated

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post(
    "",
    response_model=OrderCreatedResponse,
    status_code=status.HTTP_200_OK,
    summary="Place a new order",
    description="Creates a new order with PENDING status and publishes an OrderCreated event to the message queue.",
)
async def create_order(
    payload: OrderCreateRequest,
    session: AsyncSession = Depends(get_session),
) -> OrderCreatedResponse:
    """
    1. Insert order row with status PENDING.
    2. Publish OrderCreated event to RabbitMQ.
    3. Return 200 OK immediately (async processing continues in background).
    """
    # Step 1: Persist the order
    order = Order(
        user_name=payload.user_name,
        item_name=payload.item_name,
        quantity=payload.quantity,
        status="PENDING",
    )
    session.add(order)
    await session.commit()
    await session.refresh(order)

    logger.info("Order %s created for user=%s item=%s", order.id, order.user_name, order.item_name)

    # Step 2: Publish event to the message broker
    broker = RabbitMQBroker(RABBITMQ_URL)
    try:
        await broker.connect()
        event = OrderCreated(
            order_id=str(order.id),
            user_name=order.user_name,
            item_name=order.item_name,
            quantity=order.quantity,
        )
        await broker.publish(ORDER_EXCHANGE, event.event_type, event)
    finally:
        await broker.close()

    # Step 3: Return immediately
    return OrderCreatedResponse(order_id=order.id, status=order.status)


@router.get(
    "",
    response_model=list[OrderResponse],
    summary="List all orders",
    description="Returns all orders in the system. Useful for debugging and demo purposes.",
)
async def list_orders(
    session: AsyncSession = Depends(get_session),
) -> list[OrderResponse]:
    """Retrieve all orders, newest first."""
    result = await session.execute(
        select(Order).order_by(Order.created_at.desc())
    )
    orders = result.scalars().all()
    return [OrderResponse.model_validate(o) for o in orders]


@router.get(
    "/{order_id}",
    response_model=OrderResponse,
    summary="Get order by ID",
    description="Returns a single order by its UUID.",
)
async def get_order(
    order_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> OrderResponse:
    """Retrieve a specific order by its UUID."""
    result = await session.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order {order_id} not found",
        )
    return OrderResponse.model_validate(order)
