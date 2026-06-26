import asyncio
import json
from typing import AsyncIterator, Callable, Optional

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from aiokafka.errors import KafkaConnectionError
from tenacity import (
    AsyncRetrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger("kafka")


def _default_serializer(value) -> bytes:
    if isinstance(value, (bytes, bytearray)):
        return bytes(value)
    return json.dumps(value, default=str).encode("utf-8")


def _default_deserializer(value: bytes):
    if value is None:
        return None
    try:
        return json.loads(value.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return value


class KafkaProducerClient:
    """Async Kafka producer with lazy startup and JSON serialization."""

    def __init__(self) -> None:
        self._producer: Optional[AIOKafkaProducer] = None
        self._lock = asyncio.Lock()

    async def start(self) -> None:
        if self._producer is not None:
            return
        async with self._lock:
            if self._producer is not None:
                return

            async for attempt in AsyncRetrying(
                stop=stop_after_attempt(5),
                wait=wait_exponential(multiplier=1, min=1, max=10),
                retry=retry_if_exception_type(KafkaConnectionError),
                reraise=True,
            ):
                with attempt:
                    producer = AIOKafkaProducer(
                        bootstrap_servers=settings.kafka_bootstrap_servers,
                        client_id=settings.kafka_client_id,
                        value_serializer=_default_serializer,
                        key_serializer=lambda k: k.encode("utf-8") if k else None,
                        enable_idempotence=True,
                        acks="all",
                    )
                    await producer.start()
                    self._producer = producer
                    logger.info(
                        "kafka_producer_started",
                        bootstrap=settings.kafka_bootstrap_servers,
                    )

    async def stop(self) -> None:
        if self._producer is None:
            return
        await self._producer.stop()
        self._producer = None
        logger.info("kafka_producer_stopped")

    async def send(self, topic: str, value, key: str | None = None) -> None:
        if self._producer is None:
            await self.start()
        assert self._producer is not None
        await self._producer.send_and_wait(topic, value=value, key=key)

    async def healthy(self) -> bool:
        return self._producer is not None and not self._producer._closed  # noqa: SLF001


class KafkaConsumerClient:
    """Async Kafka consumer wrapper with a simple iterator API."""

    def __init__(
        self,
        topics: list[str],
        group_id: str | None = None,
        client_id: str | None = None,
    ) -> None:
        self.topics = topics
        self.group_id = group_id or settings.kafka_group_id
        self.client_id = client_id or settings.kafka_client_id
        self._consumer: Optional[AIOKafkaConsumer] = None

    async def start(self) -> None:
        if self._consumer is not None:
            return
        consumer = AIOKafkaConsumer(
            *self.topics,
            bootstrap_servers=settings.kafka_bootstrap_servers,
            group_id=self.group_id,
            client_id=self.client_id,
            value_deserializer=_default_deserializer,
            key_deserializer=lambda k: k.decode("utf-8") if k else None,
            enable_auto_commit=True,
            auto_offset_reset="earliest",
        )
        await consumer.start()
        self._consumer = consumer
        logger.info("kafka_consumer_started", topics=self.topics, group=self.group_id)

    async def stop(self) -> None:
        if self._consumer is None:
            return
        await self._consumer.stop()
        self._consumer = None
        logger.info("kafka_consumer_stopped")

    async def messages(self) -> AsyncIterator:
        if self._consumer is None:
            await self.start()
        assert self._consumer is not None
        async for msg in self._consumer:
            yield msg

    async def run(self, handler: Callable[[dict], "asyncio.Future | None"]) -> None:
        async for msg in self.messages():
            try:
                result = handler(msg.value)
                if asyncio.iscoroutine(result):
                    await result
            except Exception as exc:
                logger.exception(
                    "kafka_handler_error",
                    topic=msg.topic,
                    error=str(exc),
                )


kafka_producer = KafkaProducerClient()
