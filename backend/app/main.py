import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.db.bootstrap import ensure_schema
from app.services.kafka_client import KafkaConsumerClient, kafka_producer
from app.services.persistence import persistence_writer
from app.services.prediction_store import prediction_store
from app.services.snapshot_priming import prime_all as prime_snapshots
from app.services.snapshot_store import snapshot_store
from app.websockets.manager import manager

configure_logging()
logger = get_logger("main")


_DOMAIN_BY_TOPIC = {
    settings.kafka_topic_satellite: "satellite",
    settings.kafka_topic_aircraft: "aircraft",
    settings.kafka_topic_weather: "weather",
}

# Prediction topics route to the prediction store + a dedicated WS channel,
# bypassing the telemetry snapshot/persistence path.
_PREDICTION_DOMAIN_BY_TOPIC = {
    settings.kafka_topic_pred_satellite: "satellite",
    settings.kafka_topic_pred_aircraft: "aircraft",
}


def _entity_key(domain: str, envelope: dict) -> str:
    payload = envelope.get("payload") or {}
    if domain == "satellite":
        return str(payload.get("norad_id") or envelope.get("event_id"))
    if domain == "aircraft":
        return str(payload.get("icao24") or envelope.get("event_id"))
    if domain == "weather":
        return str(payload.get("station_code") or envelope.get("event_id"))
    return str(envelope.get("event_id"))


async def _bridge_kafka(consumer: KafkaConsumerClient) -> None:
    """Bridge each Kafka message into snapshot store, DB queue, and WS channel.

    Telemetry topics → snapshot store + persistence + domain WS channel.
    Prediction topics → prediction store + `predictions` WS channel.
    """
    async for msg in consumer.messages():
        value = msg.value if isinstance(msg.value, dict) else {"raw": msg.value}

        pred_domain = _PREDICTION_DOMAIN_BY_TOPIC.get(msg.topic)
        if pred_domain is not None:
            await prediction_store.update(pred_domain, value)
            await manager.broadcast(
                "predictions",
                {"type": "prediction", "domain": pred_domain, "value": value},
            )
            continue

        domain = _DOMAIN_BY_TOPIC.get(msg.topic, "system")
        key = _entity_key(domain, value)
        await snapshot_store.update(domain, key, value)
        persistence_writer.enqueue(value)

        await manager.broadcast(
            domain,
            {"type": "telemetry", "topic": msg.topic, "key": msg.key, "value": value},
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(
        "startup",
        app=settings.app_name,
        version=settings.app_version,
        env=settings.app_env,
    )

    # 1. Database schema
    try:
        await ensure_schema()
    except Exception as exc:
        logger.warning("db_schema_unavailable", error=str(exc))

    # 1b. Prime snapshot stores from recent PostGIS history so /latest serves
    #     real data immediately, even if upstream ingestion (e.g. OpenSky 429)
    #     is currently stalled.
    try:
        await prime_snapshots(lookback_hours=2)
    except Exception as exc:
        logger.warning("snapshot_prime_failed", error=str(exc))

    # 2. Persistence writer
    await persistence_writer.start()

    # 3. Kafka producer (used by REST publish endpoint)
    try:
        await kafka_producer.start()
    except Exception as exc:
        logger.warning("kafka_producer_unavailable", error=str(exc))

    # 4. Kafka consumer bridge — telemetry + prediction topics
    bridge_task: asyncio.Task | None = None
    consumer = KafkaConsumerClient(
        topics=[
            settings.kafka_topic_satellite,
            settings.kafka_topic_aircraft,
            settings.kafka_topic_weather,
            settings.kafka_topic_pred_satellite,
            settings.kafka_topic_pred_aircraft,
        ],
        group_id=f"{settings.kafka_group_id}-ws",
    )
    try:
        await consumer.start()
        bridge_task = asyncio.create_task(_bridge_kafka(consumer), name="kafka-bridge")
    except Exception as exc:
        logger.warning("kafka_consumer_unavailable", error=str(exc))

    yield

    if bridge_task:
        bridge_task.cancel()
        try:
            await bridge_task
        except (asyncio.CancelledError, Exception):
            pass

    await consumer.stop()
    await kafka_producer.stop()
    await persistence_writer.stop()
    logger.info("shutdown_complete")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Scalable Multi-Domain Geospatial Monitoring System — "
            "real-time satellite, aircraft and weather telemetry."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url=f"{settings.api_v1_prefix}/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    app.include_router(api_router, prefix=settings.api_v1_prefix)

    @app.get("/", tags=["meta"])
    async def root() -> dict:
        return {
            "name": settings.app_name,
            "version": settings.app_version,
            "environment": settings.app_env,
            "docs": "/docs",
            "api": settings.api_v1_prefix,
        }

    return app


app = create_app()
