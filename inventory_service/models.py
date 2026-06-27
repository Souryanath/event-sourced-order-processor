"""
Inventory Service — SQLAlchemy ORM models.

3NF-normalized schema for the stock table.
"""

from datetime import datetime, timezone

from sqlalchemy import Integer, String, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from inventory_service.database import Base


class Stock(Base):
    """
    Represents the inventory stock level for a product.

    3NF Compliance:
      - All columns contain atomic values (1NF)
      - All non-key attributes depend on the full primary key (2NF)
      - No transitive dependencies between non-key attributes (3NF)

    The item_name column has a UNIQUE constraint to prevent duplicates.
    quantity_available is decremented on reservation and restored on saga compensation.
    """

    __tablename__ = "stock"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    item_name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    quantity_available: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    def __repr__(self) -> str:
        return f"<Stock item={self.item_name} qty={self.quantity_available}>"
