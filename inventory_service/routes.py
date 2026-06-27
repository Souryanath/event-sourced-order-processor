"""
Inventory Service — API routes.

GET /stock — List all stock items with current quantities.
"""

import logging

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from inventory_service.database import get_session
from inventory_service.models import Stock
from inventory_service.schemas import StockResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/stock", tags=["Stock"])


@router.get(
    "",
    response_model=list[StockResponse],
    summary="List all stock items",
    description="Returns current stock levels for all items in the inventory.",
)
async def list_stock(
    session: AsyncSession = Depends(get_session),
) -> list[StockResponse]:
    """Retrieve all stock items, ordered by item name."""
    result = await session.execute(
        select(Stock).order_by(Stock.item_name)
    )
    items = result.scalars().all()
    return [StockResponse.model_validate(item) for item in items]
