"""
Payment Service — FastAPI application entry point.

Runs on port 8003. Uses lifespan context manager to:
  - Initialize the database on startup
  - Start the event consumer as a background task
  - Gracefully shut down on exit
"""

import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from payment_service.consumer import start_payment_consumer
from payment_service.database import close_db, init_db
from payment_service.routes import router
from shared.config import PAYMENT_SERVICE_PORT

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | PAYMENT-SERVICE | %(levelname)s | %(message)s",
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
    logger.info("Initializing Payment Service...")
    await init_db()
    logger.info("Database tables created")

    broker = await start_payment_consumer()

    yield

    # ── Shutdown ──
    logger.info("Shutting down Payment Service...")
    await broker.close()
    await close_db()
    logger.info("Payment Service stopped")


app = FastAPI(
    title="Payment Service",
    description="Processes mock payment transactions. Implements saga failure injection "
    "for user 'Bob' to demonstrate compensating transactions.",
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
    return {"service": "payment-service", "status": "healthy"}


if __name__ == "__main__":
    uvicorn.run(
        "payment_service.main:app",
        host="0.0.0.0",
        port=PAYMENT_SERVICE_PORT,
        reload=False,
    )
