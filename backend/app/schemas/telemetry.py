from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class GeoPoint(BaseModel):
    longitude: float = Field(ge=-180, le=180)
    latitude: float = Field(ge=-90, le=90)
    altitude_m: float | None = None


class TelemetryEnvelope(BaseModel):
    """Canonical envelope for any telemetry event published to Kafka."""

    domain: Literal["satellite", "aircraft", "weather"]
    source: str
    event_id: str
    recorded_at: datetime
    position: GeoPoint | None = None
    payload: dict


class StreamPublishResponse(BaseModel):
    topic: str
    accepted: bool
    event_id: str
