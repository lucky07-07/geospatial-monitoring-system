"""Unified ingestion runner.

Starts the satellite, aircraft and weather adapters concurrently against a
single shared Kafka producer. This is what the `ingestion` Docker service
executes as its entrypoint.
"""
from __future__ import annotations

import asyncio
import logging
import os
import signal

from ingestion.aircraft.adapter import run as run_aircraft
from ingestion.common.producer import IngestionProducer
from ingestion.satellite.adapter import run as run_satellite
from ingestion.weather.adapter import run as run_weather

logger = logging.getLogger("ingestion.runner")


async def main() -> None:
    logging.basicConfig(
        level=os.environ.get("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    bootstrap = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
    producer = IngestionProducer(bootstrap_servers=bootstrap, client_id="ingest-runner")
    await producer.start()

    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, stop.set)
        except NotImplementedError:
            # Windows doesn't support add_signal_handler for SIGTERM in some modes
            pass

    tasks: list[asyncio.Task] = []

    enabled = {
        "satellite": os.environ.get("INGEST_ENABLE_SATELLITE", "true").lower() != "false",
        "aircraft": os.environ.get("INGEST_ENABLE_AIRCRAFT", "true").lower() != "false",
        "weather": os.environ.get("INGEST_ENABLE_WEATHER", "true").lower() != "false",
    }
    logger.info("ingestion_runner_starting enabled=%s", enabled)

    if enabled["satellite"]:
        tasks.append(asyncio.create_task(run_satellite(producer), name="satellite"))
    if enabled["aircraft"]:
        tasks.append(asyncio.create_task(run_aircraft(producer), name="aircraft"))
    if enabled["weather"]:
        tasks.append(asyncio.create_task(run_weather(producer), name="weather"))

    stop_task = asyncio.create_task(stop.wait(), name="stop")

    try:
        done, _ = await asyncio.wait(
            tasks + [stop_task],
            return_when=asyncio.FIRST_COMPLETED,
        )
        for d in done:
            if d is not stop_task and d.exception() is not None:
                logger.error("adapter_crashed name=%s err=%s", d.get_name(), d.exception())
    finally:
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        await producer.stop()
        logger.info("ingestion_runner_stopped")


if __name__ == "__main__":
    asyncio.run(main())
