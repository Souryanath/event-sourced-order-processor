"""
Order Service — Pydantic request/response schemas.
"""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class OrderCreateRequest(BaseModel):
    """Incoming request to create a new order."""

    user_name: str = Field(..., min_length=1, max_length=100, examples=["Alice"])
    item_name: str = Field(..., min_length=1, max_length=100, examples=["Laptop"])
    quantity: int = Field(default=1, ge=1, le=100, examples=[1])


class OrderResponse(BaseModel):
    """Response schema for a single order."""

    id: UUID
    user_name: str
    item_name: str
    quantity: int
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class OrderCreatedResponse(BaseModel):
    """Response returned immediately after order placement."""

    message: str = "Order placed successfully"
    order_id: UUID
    status: str = "PENDING"
