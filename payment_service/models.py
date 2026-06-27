"""
Payment Service — SQLAlchemy ORM models.

3NF-normalized schema for the transactions table.
"""

import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import DateTime, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from payment_service.database import Base


class Transaction(Base):
    """
    Represents a payment transaction for an order.

    3NF Compliance:
      - All columns contain atomic values (1NF)
      - All non-key attributes depend on the full primary key (2NF)
      - No transitive dependencies between non-key attributes (3NF)

    Status transitions:
      PENDING → SUCCESS   (payment approved)
      PENDING → DECLINED  (payment rejected, e.g., user "Bob")
    """

    __tablename__ = "transactions"

    transaction_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    order_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=True, default=Decimal("0.00")
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="PENDING")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    def __repr__(self) -> str:
        return f"<Transaction {self.transaction_id} order={self.order_id} status={self.status}>"
