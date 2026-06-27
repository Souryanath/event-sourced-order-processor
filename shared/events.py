"""
Event definitions for the Event-Sourced Order Processor.

Implements the BaseEvent abstract class with auto-generated event IDs and
timestamps, plus concrete event subclasses for each domain event in the system.
"""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any


class BaseEvent(ABC):
    """
    Abstract base class for all domain events.

    Every event automatically receives:
      - A unique event_id (UUID4)
      - A timestamp (ISO 8601, UTC)
      - An event_type string identifying the event kind

    Subclasses must define `event_type` and implement serialization.
    """

    event_type: str = ""

    def __init__(self, **kwargs: Any) -> None:
        self.event_id: str = kwargs.get("event_id", str(uuid.uuid4()))
        self.timestamp: str = kwargs.get(
            "timestamp", datetime.now(timezone.utc).isoformat()
        )

    @abstractmethod
    def to_dict(self) -> dict:
        """Serialize the event to a dictionary for message publishing."""
        ...

    @classmethod
    @abstractmethod
    def from_dict(cls, data: dict) -> BaseEvent:
        """Reconstruct an event instance from a dictionary."""
        ...

    def _base_dict(self) -> dict:
        """Common fields included in every serialized event."""
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "timestamp": self.timestamp,
        }

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} id={self.event_id[:8]}… type={self.event_type}>"


# ─────────────────────────────────────────────
# Order Domain Events
# ─────────────────────────────────────────────


class OrderCreated(BaseEvent):
    """Published when a new order is placed via the API."""

    event_type = "order.created"

    def __init__(
        self,
        order_id: str,
        user_name: str,
        item_name: str,
        quantity: int = 1,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.order_id = order_id
        self.user_name = user_name
        self.item_name = item_name
        self.quantity = quantity

    def to_dict(self) -> dict:
        return {
            **self._base_dict(),
            "order_id": self.order_id,
            "user_name": self.user_name,
            "item_name": self.item_name,
            "quantity": self.quantity,
        }

    @classmethod
    def from_dict(cls, data: dict) -> OrderCreated:
        return cls(
            order_id=data["order_id"],
            user_name=data["user_name"],
            item_name=data["item_name"],
            quantity=data.get("quantity", 1),
            event_id=data.get("event_id"),
            timestamp=data.get("timestamp"),
        )


# ─────────────────────────────────────────────
# Inventory Domain Events
# ─────────────────────────────────────────────


class InventoryReserved(BaseEvent):
    """Published when stock is successfully reserved for an order."""

    event_type = "inventory.reserved"

    def __init__(
        self,
        order_id: str,
        item_name: str,
        quantity: int,
        user_name: str,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.order_id = order_id
        self.item_name = item_name
        self.quantity = quantity
        self.user_name = user_name

    def to_dict(self) -> dict:
        return {
            **self._base_dict(),
            "order_id": self.order_id,
            "item_name": self.item_name,
            "quantity": self.quantity,
            "user_name": self.user_name,
        }

    @classmethod
    def from_dict(cls, data: dict) -> InventoryReserved:
        return cls(
            order_id=data["order_id"],
            item_name=data["item_name"],
            quantity=data.get("quantity", 1),
            user_name=data["user_name"],
            event_id=data.get("event_id"),
            timestamp=data.get("timestamp"),
        )


class InventoryFailed(BaseEvent):
    """Published when stock reservation fails (e.g., insufficient quantity)."""

    event_type = "inventory.failed"

    def __init__(
        self,
        order_id: str,
        item_name: str,
        reason: str,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.order_id = order_id
        self.item_name = item_name
        self.reason = reason

    def to_dict(self) -> dict:
        return {
            **self._base_dict(),
            "order_id": self.order_id,
            "item_name": self.item_name,
            "reason": self.reason,
        }

    @classmethod
    def from_dict(cls, data: dict) -> InventoryFailed:
        return cls(
            order_id=data["order_id"],
            item_name=data["item_name"],
            reason=data["reason"],
            event_id=data.get("event_id"),
            timestamp=data.get("timestamp"),
        )


# ─────────────────────────────────────────────
# Payment Domain Events
# ─────────────────────────────────────────────


class PaymentSuccess(BaseEvent):
    """Published when a payment transaction completes successfully."""

    event_type = "payment.success"

    def __init__(
        self,
        order_id: str,
        transaction_id: str,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.order_id = order_id
        self.transaction_id = transaction_id

    def to_dict(self) -> dict:
        return {
            **self._base_dict(),
            "order_id": self.order_id,
            "transaction_id": self.transaction_id,
        }

    @classmethod
    def from_dict(cls, data: dict) -> PaymentSuccess:
        return cls(
            order_id=data["order_id"],
            transaction_id=data["transaction_id"],
            event_id=data.get("event_id"),
            timestamp=data.get("timestamp"),
        )


class PaymentFailed(BaseEvent):
    """Published when a payment is declined (e.g., Saga failure for user 'Bob')."""

    event_type = "payment.failed"

    def __init__(
        self,
        order_id: str,
        transaction_id: str,
        reason: str,
        user_name: str,
        item_name: str,
        quantity: int = 1,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.order_id = order_id
        self.transaction_id = transaction_id
        self.reason = reason
        self.user_name = user_name
        self.item_name = item_name
        self.quantity = quantity

    def to_dict(self) -> dict:
        return {
            **self._base_dict(),
            "order_id": self.order_id,
            "transaction_id": self.transaction_id,
            "reason": self.reason,
            "user_name": self.user_name,
            "item_name": self.item_name,
            "quantity": self.quantity,
        }

    @classmethod
    def from_dict(cls, data: dict) -> PaymentFailed:
        return cls(
            order_id=data["order_id"],
            transaction_id=data["transaction_id"],
            reason=data["reason"],
            user_name=data["user_name"],
            item_name=data["item_name"],
            quantity=data.get("quantity", 1),
            event_id=data.get("event_id"),
            timestamp=data.get("timestamp"),
        )


# ─────────────────────────────────────────────
# Event Registry (for deserialization)
# ─────────────────────────────────────────────

EVENT_REGISTRY: dict[str, type[BaseEvent]] = {
    OrderCreated.event_type: OrderCreated,
    InventoryReserved.event_type: InventoryReserved,
    InventoryFailed.event_type: InventoryFailed,
    PaymentSuccess.event_type: PaymentSuccess,
    PaymentFailed.event_type: PaymentFailed,
}


def deserialize_event(data: dict) -> BaseEvent:
    """
    Deserialize an event dictionary into the correct BaseEvent subclass.

    Uses the event_type field to look up the appropriate class from the registry.

    Raises:
        ValueError: If the event_type is unknown.
    """
    event_type = data.get("event_type", "")
    event_cls = EVENT_REGISTRY.get(event_type)
    if event_cls is None:
        raise ValueError(f"Unknown event type: {event_type}")
    return event_cls.from_dict(data)
