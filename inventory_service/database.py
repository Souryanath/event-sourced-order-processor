"""
Inventory Service — Database configuration.

Provides async SQLAlchemy engine, session factory, and base model class.
Connects to the isolated Inventory PostgreSQL database.
"""

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from shared.config import INVENTORY_DB_URL

engine = create_async_engine(INVENTORY_DB_URL, echo=False, pool_size=5, max_overflow=10)

async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    """Declarative base for all Inventory Service models."""
    pass


async def get_session() -> AsyncSession:
    """FastAPI dependency: yields an async database session."""
    async with async_session() as session:
        yield session


async def init_db() -> None:
    """Create all tables defined in this service's models."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def close_db() -> None:
    """Dispose of the database engine connection pool."""
    await engine.dispose()
