"""
Payment Service — Pydantic request/response schemas.
"""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel


class TransactionResponse(BaseModel):
    """Response schema for a single payment transaction."""

    transaction_id: UUID
    order_id: UUID
    amount: Decimal | None
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}
