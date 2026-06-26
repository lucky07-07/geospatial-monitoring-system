from fastapi import APIRouter, HTTPException

from app.core.config import settings
from app.schemas.telemetry import StreamPublishResponse, TelemetryEnvelope
from app.services.kafka_client import kafka_producer

router = APIRouter(prefix="/streams", tags=["streams"])


_DOMAIN_TOPICS = {
    "satellite": settings.kafka_topic_satellite,
    "aircraft": settings.kafka_topic_aircraft,
    "weather": settings.kafka_topic_weather,
}


@router.get("")
async def list_streams() -> dict:
    """List configured Kafka telemetry topics by domain."""
    return {
        "streams": [
            {"domain": domain, "topic": topic, "schema_version": "v1"}
            for domain, topic in _DOMAIN_TOPICS.items()
        ]
    }


@router.post("/publish", response_model=StreamPublishResponse)
async def publish_event(envelope: TelemetryEnvelope) -> StreamPublishResponse:
    """Publish a telemetry envelope to the appropriate Kafka topic.

    Useful for synthetic data generation during local development and for
    bridging ingestion adapters that prefer HTTP over native Kafka clients.
    """
    topic = _DOMAIN_TOPICS.get(envelope.domain)
    if not topic:
        raise HTTPException(status_code=400, detail=f"Unknown domain: {envelope.domain}")

    await kafka_producer.send(
        topic=topic,
        value=envelope.model_dump(mode="json"),
        key=envelope.event_id,
    )
    return StreamPublishResponse(
        topic=topic, accepted=True, event_id=envelope.event_id
    )
