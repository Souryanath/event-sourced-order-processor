"""
Order Service — FastAPI application entry point.

Runs on port 8001. Uses lifespan context manager to:
  - Initialize the database on startup
  - Start the event consumer as a background task
  - Gracefully shut down on exit
"""

import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from order_service.consumer import start_order_consumer
from order_service.database import close_db, init_db
from order_service.routes import router
from shared.config import ORDER_SERVICE_PORT

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | ORDER-SERVICE | %(levelname)s | %(message)s",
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
    logger.info("Initializing Order Service...")
    await init_db()
    logger.info("Database tables created")

    broker = await start_order_consumer()

    yield

    # ── Shutdown ──
    logger.info("Shutting down Order Service...")
    await broker.close()
    await close_db()
    logger.info("Order Service stopped")


app = FastAPI(
    title="Order Service",
    description="Entry point for the Event-Sourced Order Processor. "
    "Receives customer orders and triggers the distributed workflow.",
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

# Serve the dashboard UI
import os
_dashboard_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "dashboard")
if os.path.isdir(_dashboard_dir):
    app.mount("/dashboard", StaticFiles(directory=_dashboard_dir, html=True), name="dashboard")


@app.get("/health", tags=["Health"])
async def health_check():
    """Service health check endpoint."""
    return {"service": "order-service", "status": "healthy"}


if __name__ == "__main__":
    uvicorn.run(
        "order_service.main:app",
        host="0.0.0.0",
        port=ORDER_SERVICE_PORT,
        reload=False,
    )
