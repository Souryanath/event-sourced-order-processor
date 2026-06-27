"""
Inventory Service — Pydantic request/response schemas.
"""

from datetime import datetime

from pydantic import BaseModel


class StockResponse(BaseModel):
    """Response schema for a single stock item."""

    id: int
    item_name: str
    quantity_available: int
    updated_at: datetime

    model_config = {"from_attributes": True}
