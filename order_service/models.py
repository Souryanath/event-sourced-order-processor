"""
Order Service — SQLAlchemy ORM models.

3NF-normalized schema for the orders table.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import String, Integer, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from order_service.database import Base


class Order(Base):
    """
    Represents a customer order in the system.

    3NF Compliance:
      - All columns contain atomic values (1NF)
      - All non-key attributes depend on the full primary key (2NF)
      - No transitive dependencies between non-key attributes (3NF)

    Status transitions:
      PENDING → COMPLETED  (happy path)
      PENDING → FAILED     (payment declined or stock unavailable)
    """

    __tablename__ = "orders"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_name: Mapped[str] = mapped_column(String(100), nullable=False)
    item_name: Mapped[str] = mapped_column(String(100), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="PENDING")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    def __repr__(self) -> str:
        return f"<Order {self.id} user={self.user_name} item={self.item_name} status={self.status}>"
