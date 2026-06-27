# 🏗️ Event-Sourced Order Processor

A production-grade **microservices ecosystem** demonstrating event-driven architecture, the **Saga pattern** with compensating transactions, and asynchronous inter-service communication via **RabbitMQ**.

---

## Architecture Overview

```mermaid
flowchart TB
    subgraph Client["🌐 Client"]
        HTTP["HTTP Request"]
    end

    subgraph OrderService["📦 Order Service :8001"]
        O_API["FastAPI<br/>POST /orders<br/>GET /orders/{id}"]
        O_DB[("Order DB<br/>PostgreSQL :5433")]
        O_Consumer["Event Listener<br/>payment.success<br/>payment.failed<br/>inventory.failed"]
    end

    subgraph InventoryService["📋 Inventory Service :8002"]
        I_API["FastAPI<br/>GET /stock"]
        I_DB[("Inventory DB<br/>PostgreSQL :5434")]
        I_Consumer["Event Listener<br/>order.created<br/>payment.failed"]
    end

    subgraph PaymentService["💳 Payment Service :8003"]
        P_API["FastAPI<br/>GET /transactions"]
        P_DB[("Payment DB<br/>PostgreSQL :5435")]
        P_Consumer["Event Listener<br/>inventory.reserved"]
    end

    subgraph RabbitMQ["🐇 RabbitMQ :5672"]
        E1["order_events<br/>(topic exchange)"]
        E2["inventory_events<br/>(topic exchange)"]
        E3["payment_events<br/>(topic exchange)"]
    end

    HTTP -->|"POST /orders"| O_API
    O_API --> O_DB
    O_API -->|"publish"| E1

    E1 -->|"order.created"| I_Consumer
    I_Consumer --> I_DB
    I_Consumer -->|"publish"| E2

    E2 -->|"inventory.reserved"| P_Consumer
    P_Consumer --> P_DB
    P_Consumer -->|"publish"| E3

    E3 -->|"payment.success / failed"| O_Consumer
    E3 -->|"payment.failed"| I_Consumer
    E2 -->|"inventory.failed"| O_Consumer

    O_Consumer --> O_DB

    style RabbitMQ fill:#FF6B35,color:#fff
    style O_DB fill:#4A90D9,color:#fff
    style I_DB fill:#4A90D9,color:#fff
    style P_DB fill:#4A90D9,color:#fff
    style Client fill:#2ECC71,color:#fff
```

---

## ✨ Key Features

| Feature | Description |
|---|---|
| **Event-Driven Architecture** | Services communicate exclusively through RabbitMQ events — zero direct API calls between services |
| **Saga Pattern** | Choreography-based saga with compensating transactions for distributed rollbacks |
| **Database Isolation** | Each service owns its PostgreSQL database — no shared schemas or cross-service queries |
| **3NF Normalized Schemas** | All database tables comply with Third Normal Form |
| **Async Everything** | FastAPI + aio-pika + async SQLAlchemy for non-blocking I/O throughout |
| **OOP Design** | Abstract base classes (`BaseEvent`, `MessageBroker`) enforcing clean code contracts |
| **Failure Injection** | Hardcoded payment decline for user "Bob" to demonstrate saga compensation |

---

## 🛠️ Tech Stack

| Component | Technology | Purpose |
|---|---|---|
| Backend Framework | Python 3.11+ / FastAPI | High-performance async HTTP APIs |
| Message Broker | RabbitMQ 3.13 | AMQP-based inter-service messaging |
| Message Client | aio-pika | Async Python AMQP client |
| Database | PostgreSQL 16 | ACID-compliant relational database |
| ORM | SQLAlchemy 2.0 (async) | Object-relational mapping with asyncpg driver |
| Validation | Pydantic v2 | Request/response schema validation |
| Containerization | Docker Compose | Infrastructure orchestration |

---

## 🚀 Quick Start

### Prerequisites
- **Docker Desktop** (for RabbitMQ and PostgreSQL)
- **Python 3.11+**
- **pip** (Python package manager)

### Windows (PowerShell)

```powershell
# Full pipeline — one command does everything
.\run.ps1 all

# Or step by step:
.\run.ps1 up          # Start Docker containers
.\run.ps1 install     # Install Python dependencies
.\run.ps1 init-db     # Create tables & seed stock
.\run.ps1 run         # Start all 3 services
```

### macOS/Linux (Makefile)

```bash
# Full pipeline
make all

# Or step by step:
make up          # Start Docker containers
make install     # Install Python dependencies
make init-db     # Create tables & seed stock
make run         # Start all 3 services
```

### Access Points

| Service | URL |
|---|---|
| Order Service API | http://localhost:8001/docs |
| Inventory Service API | http://localhost:8002/docs |
| Payment Service API | http://localhost:8003/docs |
| RabbitMQ Dashboard | http://localhost:15672 (guest/guest) |

---

## 📡 API Endpoints

### Order Service (`:8001`)

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/orders` | Place a new order |
| `GET` | `/orders` | List all orders |
| `GET` | `/orders/{id}` | Get order by ID |
| `GET` | `/health` | Health check |

**Create Order Request:**
```json
{
  "user_name": "Alice",
  "item_name": "Laptop",
  "quantity": 1
}
```

### Inventory Service (`:8002`)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/stock` | List all stock items |
| `GET` | `/health` | Health check |

### Payment Service (`:8003`)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/transactions` | List all transactions |
| `GET` | `/health` | Health check |

---

## 🔄 Event Flow

### Happy Path (e.g., User "Alice")

```mermaid
sequenceDiagram
    participant C as Client
    participant OS as Order Service
    participant RMQ as RabbitMQ
    participant IS as Inventory Service
    participant PS as Payment Service

    C->>OS: POST /orders {Alice, Laptop}
    OS->>OS: INSERT order (PENDING)
    OS->>RMQ: publish order.created
    OS-->>C: 200 OK {order_id, PENDING}
    
    RMQ->>IS: consume order.created
    IS->>IS: Decrement stock (10→9)
    IS->>RMQ: publish inventory.reserved
    
    RMQ->>PS: consume inventory.reserved
    PS->>PS: INSERT transaction (PENDING)
    PS->>PS: sleep(2) — simulate processing
    PS->>PS: UPDATE transaction → SUCCESS
    PS->>RMQ: publish payment.success
    
    RMQ->>OS: consume payment.success
    OS->>OS: UPDATE order → COMPLETED ✅
```

### Saga Compensation (User "Bob" — Payment Declined)

```mermaid
sequenceDiagram
    participant C as Client
    participant OS as Order Service
    participant RMQ as RabbitMQ
    participant IS as Inventory Service
    participant PS as Payment Service

    C->>OS: POST /orders {Bob, Phone}
    OS->>OS: INSERT order (PENDING)
    OS->>RMQ: publish order.created
    OS-->>C: 200 OK {order_id, PENDING}
    
    RMQ->>IS: consume order.created
    IS->>IS: Decrement stock (25→24)
    IS->>RMQ: publish inventory.reserved
    
    RMQ->>PS: consume inventory.reserved
    PS->>PS: INSERT transaction (PENDING)
    PS->>PS: sleep(2) — simulate processing
    PS->>PS: Detect user "Bob" → DECLINE
    PS->>PS: UPDATE transaction → DECLINED
    PS->>RMQ: publish payment.failed ❌
    
    Note over RMQ: Saga Compensation Begins
    
    RMQ->>IS: consume payment.failed
    IS->>IS: 🔄 COMPENSATE: Restore stock (24→25)
    
    RMQ->>OS: consume payment.failed
    OS->>OS: UPDATE order → FAILED ❌
```

### Insufficient Stock

```mermaid
sequenceDiagram
    participant C as Client
    participant OS as Order Service
    participant RMQ as RabbitMQ
    participant IS as Inventory Service

    C->>OS: POST /orders {Alice, Laptop}
    OS->>OS: INSERT order (PENDING)
    OS->>RMQ: publish order.created
    OS-->>C: 200 OK {order_id, PENDING}
    
    RMQ->>IS: consume order.created
    IS->>IS: Check stock: quantity = 0
    IS->>RMQ: publish inventory.failed ❌
    
    RMQ->>OS: consume inventory.failed
    OS->>OS: UPDATE order → FAILED ❌
```

---

## 🗄️ Database Schemas

All schemas are normalized to **Third Normal Form (3NF)**:
- **1NF**: All columns contain atomic values, no repeating groups
- **2NF**: All non-key attributes depend on the full primary key
- **3NF**: No transitive dependencies between non-key attributes

### Order DB (`orders` table)

| Column | Type | Constraints |
|---|---|---|
| `id` | UUID | PRIMARY KEY, auto-generated |
| `user_name` | VARCHAR(100) | NOT NULL |
| `item_name` | VARCHAR(100) | NOT NULL |
| `quantity` | INTEGER | NOT NULL, DEFAULT 1 |
| `status` | VARCHAR(20) | NOT NULL, DEFAULT 'PENDING' |
| `created_at` | TIMESTAMP(tz) | DEFAULT NOW() |
| `updated_at` | TIMESTAMP(tz) | DEFAULT NOW(), auto-update |

### Inventory DB (`stock` table)

| Column | Type | Constraints |
|---|---|---|
| `id` | SERIAL | PRIMARY KEY |
| `item_name` | VARCHAR(100) | UNIQUE, NOT NULL |
| `quantity_available` | INTEGER | NOT NULL, DEFAULT 0 |
| `updated_at` | TIMESTAMP(tz) | DEFAULT NOW(), auto-update |

### Payment DB (`transactions` table)

| Column | Type | Constraints |
|---|---|---|
| `transaction_id` | UUID | PRIMARY KEY, auto-generated |
| `order_id` | UUID | NOT NULL |
| `amount` | DECIMAL(10,2) | NULLABLE |
| `status` | VARCHAR(20) | NOT NULL, DEFAULT 'PENDING' |
| `created_at` | TIMESTAMP(tz) | DEFAULT NOW() |

---

## 🏛️ OOP Design

### Class Hierarchy

```mermaid
classDiagram
    class BaseEvent {
        <<abstract>>
        +event_id: str
        +timestamp: str
        +event_type: str
        +to_dict() dict
        +from_dict(data) BaseEvent
    }
    
    class MessageBroker {
        <<abstract>>
        +connect()
        +publish(exchange, key, event)
        +consume(queue, exchange, keys, callback)
        +close()
    }
    
    class RabbitMQBroker {
        -_url: str
        -_connection: RobustConnection
        -_channel: Channel
        +connect()
        +publish(exchange, key, event)
        +consume(queue, exchange, keys, callback)
        +close()
    }
    
    BaseEvent <|-- OrderCreated
    BaseEvent <|-- InventoryReserved
    BaseEvent <|-- InventoryFailed
    BaseEvent <|-- PaymentSuccess
    BaseEvent <|-- PaymentFailed
    MessageBroker <|-- RabbitMQBroker
```

---

## 🧪 Testing

### Run End-to-End Tests

```powershell
# Windows
.\run.ps1 test

# macOS/Linux
make test
```

### Manual Testing with curl

```bash
# 1. Happy path — Alice's order should complete
curl -X POST http://localhost:8001/orders \
  -H "Content-Type: application/json" \
  -d '{"user_name": "Alice", "item_name": "Laptop", "quantity": 1}'

# Wait ~5 seconds for async processing...

# 2. Saga failure — Bob's order should fail & stock restored
curl -X POST http://localhost:8001/orders \
  -H "Content-Type: application/json" \
  -d '{"user_name": "Bob", "item_name": "Phone", "quantity": 1}'

# Wait ~5 seconds...

# 3. Verify results
curl http://localhost:8001/orders        # Check order statuses
curl http://localhost:8002/stock          # Check stock levels
curl http://localhost:8003/transactions   # Check payment records
```

### Expected Results

| Scenario | Order Status | Stock Change | Transaction |
|---|---|---|---|
| Alice orders Laptop | `COMPLETED` ✅ | 10 → 9 | `SUCCESS` |
| Bob orders Phone | `FAILED` ❌ | 25 → 25 (restored) | `DECLINED` |
| Out-of-stock order | `FAILED` ❌ | Unchanged | None |

---

## 📁 Project Structure

```
Event-Sourced Order Processor/
├── docker-compose.yml              # RabbitMQ + 3x PostgreSQL
├── requirements.txt                # Python dependencies
├── Makefile                        # Unix/macOS startup script
├── run.ps1                         # Windows PowerShell startup script
├── README.md                       # This file
│
├── shared/                         # Shared OOP base classes
│   ├── __init__.py
│   ├── config.py                   # Centralized configuration
│   ├── events.py                   # BaseEvent ABC + 5 event subclasses
│   └── broker.py                   # MessageBroker ABC + RabbitMQBroker
│
├── order_service/                  # Port 8001
│   ├── __init__.py
│   ├── main.py                     # FastAPI app + lifespan
│   ├── models.py                   # Order SQLAlchemy model
│   ├── database.py                 # Async engine/session
│   ├── schemas.py                  # Pydantic schemas
│   ├── routes.py                   # POST/GET endpoints
│   └── consumer.py                 # Listens: payment.*, inventory.failed
│
├── inventory_service/              # Port 8002
│   ├── __init__.py
│   ├── main.py                     # FastAPI app + lifespan
│   ├── models.py                   # Stock SQLAlchemy model
│   ├── database.py                 # Async engine/session
│   ├── schemas.py                  # Pydantic schemas
│   ├── routes.py                   # GET /stock
│   ├── consumer.py                 # Listens: order.created, payment.failed
│   └── seed.py                     # Initial stock data seeder
│
└── payment_service/                # Port 8003
    ├── __init__.py
    ├── main.py                     # FastAPI app + lifespan
    ├── models.py                   # Transaction SQLAlchemy model
    ├── database.py                 # Async engine/session
    ├── schemas.py                  # Pydantic schemas
    ├── routes.py                   # GET /transactions
    └── consumer.py                 # Listens: inventory.reserved
```

---

## 📜 License

MIT License — feel free to use this as a portfolio project or learning reference.
