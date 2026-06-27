"""
Centralized configuration for all microservices.

Reads connection parameters from environment variables with sensible defaults
for local Docker Compose development.
"""

import os
from dotenv import load_dotenv

load_dotenv()


# ─────────────────────────────────────────────
# RabbitMQ Configuration
# ─────────────────────────────────────────────
RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "localhost")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT", "5672"))
RABBITMQ_USER = os.getenv("RABBITMQ_DEFAULT_USER", "guest")
RABBITMQ_PASS = os.getenv("RABBITMQ_DEFAULT_PASS", "guest")
RABBITMQ_URL = os.getenv(
    "RABBITMQ_URL",
    f"amqp://{RABBITMQ_USER}:{RABBITMQ_PASS}@{RABBITMQ_HOST}:{RABBITMQ_PORT}/",
)

# ─────────────────────────────────────────────
# Database URLs (one per service — strict isolation)
# ─────────────────────────────────────────────
ORDER_DB_USER = os.getenv("POSTGRES_ORDER_USER", "order_user")
ORDER_DB_PASS = os.getenv("POSTGRES_ORDER_PASSWORD", "order_pass")
ORDER_DB_NAME = os.getenv("POSTGRES_ORDER_DB", "order_db")
ORDER_DB_URL = os.getenv(
    "ORDER_DB_URL",
    f"postgresql+asyncpg://{ORDER_DB_USER}:{ORDER_DB_PASS}@localhost:5433/{ORDER_DB_NAME}",
)

INVENTORY_DB_USER = os.getenv("POSTGRES_INVENTORY_USER", "inventory_user")
INVENTORY_DB_PASS = os.getenv("POSTGRES_INVENTORY_PASSWORD", "inventory_pass")
INVENTORY_DB_NAME = os.getenv("POSTGRES_INVENTORY_DB", "inventory_db")
INVENTORY_DB_URL = os.getenv(
    "INVENTORY_DB_URL",
    f"postgresql+asyncpg://{INVENTORY_DB_USER}:{INVENTORY_DB_PASS}@localhost:5434/{INVENTORY_DB_NAME}",
)

PAYMENT_DB_USER = os.getenv("POSTGRES_PAYMENT_USER", "payment_user")
PAYMENT_DB_PASS = os.getenv("POSTGRES_PAYMENT_PASSWORD", "payment_pass")
PAYMENT_DB_NAME = os.getenv("POSTGRES_PAYMENT_DB", "payment_db")
PAYMENT_DB_URL = os.getenv(
    "PAYMENT_DB_URL",
    f"postgresql+asyncpg://{PAYMENT_DB_USER}:{PAYMENT_DB_PASS}@localhost:5435/{PAYMENT_DB_NAME}",
)

# ─────────────────────────────────────────────
# Service Ports
# ─────────────────────────────────────────────
ORDER_SERVICE_PORT = int(os.getenv("ORDER_SERVICE_PORT", "8001"))
INVENTORY_SERVICE_PORT = int(os.getenv("INVENTORY_SERVICE_PORT", "8002"))
PAYMENT_SERVICE_PORT = int(os.getenv("PAYMENT_SERVICE_PORT", "8003"))

# ─────────────────────────────────────────────
# Exchange Names (Topic exchanges for flexible routing)
# ─────────────────────────────────────────────
ORDER_EXCHANGE = "order_events"
INVENTORY_EXCHANGE = "inventory_events"
PAYMENT_EXCHANGE = "payment_events"
