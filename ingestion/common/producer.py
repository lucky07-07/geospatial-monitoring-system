"""Async Kafka producer used by all ingestion adapters."""
from __future__ import annotations

import asyncio
import json
import logging

from aiokafka import AIOKafkaProducer
from aiokafka.errors import KafkaConnectionError
from tenacity import (
    AsyncRetrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

logger = logging.getLogger("ingestion.producer")


def _serializer(value):
    if isinstance(value, (bytes, bytearray)):
        return bytes(value)
    return json.dumps(value, default=str).encode("utf-8")


class IngestionProducer:
    def __init__(self, bootstrap_servers: str, client_id: str) -> None:
        self.bootstrap_servers = bootstrap_servers
        self.client_id = client_id
        self._producer: AIOKafkaProducer | None = None
        self._lock = asyncio.Lock()

    async def start(self) -> None:
        if self._producer is not None:
            return
        async with self._lock:
            if self._producer is not None:
                return
            async for attempt in AsyncRetrying(
                stop=stop_after_attempt(8),
                wait=wait_exponential(multiplier=1, min=1, max=15),
                retry=retry_if_exception_type(KafkaConnectionError),
                reraise=True,
            ):
                with attempt:
                    producer = AIOKafkaProducer(
                        bootstrap_servers=self.bootstrap_servers,
                        client_id=self.client_id,
                        value_serializer=_serializer,
                        key_serializer=lambda k: k.encode("utf-8") if k else None,
                        enable_idempotence=True,
                        acks="all",
                        linger_ms=50,
                    )
                    await producer.start()
                    self._producer = producer
                    logger.info(
                        "kafka_producer_started bootstrap=%s client=%s",
                        self.bootstrap_servers,
                        self.client_id,
                    )

    async def stop(self) -> None:
        if self._producer is None:
            return
        await self._producer.stop()
        self._producer = None

    async def send(self, topic: str, value: dict, key: str | None = None) -> None:
        if self._producer is None:
            await self.start()
        assert self._producer is not None
        await self._producer.send_and_wait(topic, value=value, key=key)
