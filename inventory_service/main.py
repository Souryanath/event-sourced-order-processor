"""
Inventory Service — FastAPI application entry point.

Runs on port 8002. Uses lifespan context manager to:
  - Initialize the database on startup
  - Start the event consumer as a background task
  - Gracefully shut down on exit
"""

import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from inventory_service.consumer import start_inventory_consumer
from inventory_service.database import close_db, init_db
from inventory_service.routes import router
from shared.config import INVENTORY_SERVICE_PORT

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | INVENTORY-SERVICE | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.

    Startup:
      1. Initialize database tables (create_all)
      2. Start RabbitMQ consumer for incoming events

    Shutdown:
      1. Close broker connection
      2. Dispose database engine
    """
    # ── Startup ──
    logger.info("Initializing Inventory Service...")
    await init_db()
    logger.info("Database tables created")

    broker = await start_inventory_consumer()

    yield

    # ── Shutdown ──
    logger.info("Shutting down Inventory Service...")
    await broker.close()
    await close_db()
    logger.info("Inventory Service stopped")


app = FastAPI(
    title="Inventory Service",
    description="Manages stock levels and reservations. Listens for order events "
    "and performs inventory operations including saga compensations.",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS: Allow the dashboard (served from file:// or any origin) to call APIs
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health", tags=["Health"])
async def health_check():
    """Service health check endpoint."""
    return {"service": "inventory-service", "status": "healthy"}


if __name__ == "__main__":
    uvicorn.run(
        "inventory_service.main:app",
        host="0.0.0.0",
        port=INVENTORY_SERVICE_PORT,
        reload=False,
    )
