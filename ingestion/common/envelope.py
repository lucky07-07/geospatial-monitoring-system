"""Helpers for building the canonical TelemetryEnvelope shape."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Literal


Domain = Literal["satellite", "aircraft", "weather"]


def envelope(
    domain: Domain,
    source: str,
    payload: dict[str, Any],
    *,
    longitude: float | None = None,
    latitude: float | None = None,
    altitude_m: float | None = None,
    recorded_at: datetime | None = None,
    event_id: str | None = None,
) -> dict[str, Any]:
    """Build a TelemetryEnvelope-shaped dict ready for JSON serialization."""

    position: dict[str, Any] | None = None
    if longitude is not None and latitude is not None:
        position = {
            "longitude": float(longitude),
            "latitude": float(latitude),
            "altitude_m": float(altitude_m) if altitude_m is not None else None,
        }

    return {
        "domain": domain,
        "source": source,
        "event_id": event_id or str(uuid.uuid4()),
        "recorded_at": (recorded_at or datetime.now(timezone.utc)).isoformat(),
        "position": position,
        "payload": payload,
    }
