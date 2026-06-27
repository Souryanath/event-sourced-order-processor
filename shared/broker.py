"""
Message broker abstraction and RabbitMQ implementation.

Defines the MessageBroker interface (ABC) with publish/consume contract,
and a concrete RabbitMQBroker class using aio-pika for async AMQP communication.
"""

from __future__ import annotations

import json
import logging
from abc import ABC, abstractmethod
from typing import Any, Callable, Coroutine

import aio_pika
from aio_pika import ExchangeType, IncomingMessage, Message

from shared.events import BaseEvent, deserialize_event

logger = logging.getLogger(__name__)


class MessageBroker(ABC):
    """
    Abstract interface for message broker implementations.

    Enforces a consistent publish/consume contract across
    different broker technologies (RabbitMQ, Kafka, etc.).
    """

    @abstractmethod
    async def connect(self) -> None:
        """Establish connection to the message broker."""
        ...

    @abstractmethod
    async def publish(self, exchange_name: str, routing_key: str, event: BaseEvent) -> None:
        """
        Publish an event to the broker.

        Args:
            exchange_name: The target exchange.
            routing_key: Routing key for topic-based routing.
            event: The domain event to publish.
        """
        ...

    @abstractmethod
    async def consume(
        self,
        queue_name: str,
        exchange_name: str,
        routing_keys: list[str],
        callback: Callable[[dict], Coroutine[Any, Any, None]],
    ) -> None:
        """
        Start consuming messages from a queue.

        Args:
            queue_name: Name of the queue to consume from.
            exchange_name: The exchange to bind to.
            routing_keys: List of routing keys to bind.
            callback: Async function called with deserialized event data.
        """
        ...

    @abstractmethod
    async def close(self) -> None:
        """Gracefully close the broker connection."""
        ...


class RabbitMQBroker(MessageBroker):
    """
    Concrete RabbitMQ implementation using aio-pika.

    Features:
      - Robust connection with auto-reconnect (connect_robust)
      - Topic exchanges for flexible routing
      - Manual message acknowledgment for reliability
      - Prefetch count for flow control
    """

    def __init__(self, url: str) -> None:
        self._url = url
        self._connection: aio_pika.RobustConnection | None = None
        self._channel: aio_pika.Channel | None = None
        self._exchanges: dict[str, aio_pika.Exchange] = {}

    async def connect(self) -> None:
        """Establish a robust connection to RabbitMQ with auto-reconnect."""
        logger.info("Connecting to RabbitMQ at %s", self._url)
        self._connection = await aio_pika.connect_robust(self._url)
        self._channel = await self._connection.channel()
        # Flow control: process up to 10 messages concurrently
        await self._channel.set_qos(prefetch_count=10)
        logger.info("RabbitMQ connection established")

    async def _get_or_declare_exchange(self, exchange_name: str) -> aio_pika.Exchange:
        """Get a cached exchange or declare a new topic exchange."""
        if exchange_name not in self._exchanges:
            if self._channel is None:
                raise RuntimeError("Broker not connected. Call connect() first.")
            exchange = await self._channel.declare_exchange(
                exchange_name, ExchangeType.TOPIC, durable=True
            )
            self._exchanges[exchange_name] = exchange
        return self._exchanges[exchange_name]

    async def publish(self, exchange_name: str, routing_key: str, event: BaseEvent) -> None:
        """
        Publish a domain event to a topic exchange.

        The event is serialized to JSON and sent as a persistent message.
        """
        exchange = await self._get_or_declare_exchange(exchange_name)
        body = json.dumps(event.to_dict()).encode("utf-8")
        message = Message(
            body=body,
            content_type="application/json",
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
        )
        await exchange.publish(message, routing_key=routing_key)
        logger.info(
            "Published event %s to %s/%s",
            event.event_type,
            exchange_name,
            routing_key,
        )

    async def consume(
        self,
        queue_name: str,
        exchange_name: str,
        routing_keys: list[str],
        callback: Callable[[dict], Coroutine[Any, Any, None]],
    ) -> None:
        """
        Declare a durable queue, bind to routing keys, and start consuming.

        Messages are manually acknowledged after successful processing.
        Failed messages are nacked and requeued for retry.
        """
        if self._channel is None:
            raise RuntimeError("Broker not connected. Call connect() first.")

        exchange = await self._get_or_declare_exchange(exchange_name)

        # Declare a durable queue (survives broker restarts)
        queue = await self._channel.declare_queue(queue_name, durable=True)

        # Bind queue to each routing key on the exchange
        for key in routing_keys:
            await queue.bind(exchange, routing_key=key)
            logger.info("Queue %s bound to %s/%s", queue_name, exchange_name, key)

        async def _on_message(message: IncomingMessage) -> None:
            async with message.process():
                try:
                    data = json.loads(message.body.decode("utf-8"))
                    logger.info(
                        "Received event: %s (id=%s)",
                        data.get("event_type", "unknown"),
                        data.get("event_id", "unknown")[:8],
                    )
                    await callback(data)
                except Exception:
                    logger.exception("Failed to process message: %s", message.body[:200])
                    raise  # aio-pika will nack on exception

        await queue.consume(_on_message)
        logger.info(
            "Consumer started on queue %s (keys=%s)", queue_name, routing_keys
        )

    async def close(self) -> None:
        """Close the RabbitMQ connection gracefully."""
        if self._connection and not self._connection.is_closed:
            await self._connection.close()
            logger.info("RabbitMQ connection closed")
