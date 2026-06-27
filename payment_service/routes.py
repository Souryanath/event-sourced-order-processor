"""
Payment Service — API routes.

GET /transactions — List all payment transactions.
"""

import logging

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from payment_service.database import get_session
from payment_service.models import Transaction
from payment_service.schemas import TransactionResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.get(
    "",
    response_model=list[TransactionResponse],
    summary="List all transactions",
    description="Returns all payment transactions. Useful for debugging and verifying the saga flow.",
)
async def list_transactions(
    session: AsyncSession = Depends(get_session),
) -> list[TransactionResponse]:
    """Retrieve all transactions, newest first."""
    result = await session.execute(
        select(Transaction).order_by(Transaction.created_at.desc())
    )
    txns = result.scalars().all()
    return [TransactionResponse.model_validate(t) for t in txns]
