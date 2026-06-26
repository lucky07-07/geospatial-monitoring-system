"""Snapshot-store priming from PostGIS on backend startup.

Phase-2 telemetry is fan-out-only by default: the in-memory snapshot store is
populated by Kafka -> WS bridge events, so a backend restart leaves it empty
until the next telemetry batch arrives. That is fine for fast streams
(satellites, 10 s) but visibly broken for slow / rate-limited streams: OpenSky's
anonymous tier returns HTTP 429 in long bursts, during which the aircraft
adapter backs off 600 s. If the backend restarts inside that window the
``AIR`` count visibly drops to zero in the dashboard until fresh telemetry
arrives.

This module reconstructs the most recent telemetry envelope per entity from
the PostGIS history and seeds the snapshot store. After priming, ``/latest``
endpoints serve recent data immediately even when ingestion is stalled — and
the live WS stream simply overlays fresh updates on top.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import text

from app.core.logging import get_logger
from app.db.session import engine
from app.services.snapshot_store import snapshot_store

logger = get_logger("snapshot.prime")


def _isoformat(value) -> str:
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value)


async def _prime_aircraft(lookback_hours: int) -> int:
    since = datetime.now(timezone.utc) - timedelta(hours=lookback_hours)
    sql = text(
        """
        SELECT DISTINCT ON (a.id)
            a.icao24,
            a.callsign,
            a.origin_country,
            at.recorded_at,
            at.altitude_m,
            at.velocity_ms,
            at.heading_deg,
            at.vertical_rate_ms,
            COALESCE(at.on_ground, 0) AS on_ground,
            ST_X(at.position::geometry) AS lon,
            ST_Y(at.position::geometry) AS lat
        FROM aircraft_telemetry at
        JOIN aircraft a ON a.id = at.aircraft_id
        WHERE at.recorded_at >= :since
          AND at.position IS NOT NULL
        ORDER BY a.id, at.recorded_at DESC
        """
    )
    async with engine.connect() as conn:
        result = await conn.execute(sql, {"since": since})
        rows = result.fetchall()

    primed = 0
    for r in rows:
        envelope = {
            "domain": "aircraft",
            "source": "snapshot-prime",
            "event_id": f"prime-{r.icao24}",
            "recorded_at": _isoformat(r.recorded_at),
            "position": {
                "longitude": float(r.lon),
                "latitude": float(r.lat),
                "altitude_m": float(r.altitude_m) if r.altitude_m is not None else None,
            },
            "payload": {
                "icao24": r.icao24,
                "callsign": r.callsign,
                "origin_country": r.origin_country,
                "velocity_ms": float(r.velocity_ms) if r.velocity_ms is not None else None,
                "heading_deg": float(r.heading_deg) if r.heading_deg is not None else None,
                "vertical_rate_ms": (
                    float(r.vertical_rate_ms) if r.vertical_rate_ms is not None else None
                ),
                "on_ground": bool(r.on_ground),
            },
        }
        await snapshot_store.update("aircraft", r.icao24, envelope)
        primed += 1
    return primed


async def _prime_satellite(lookback_hours: int) -> int:
    since = datetime.now(timezone.utc) - timedelta(hours=lookback_hours)
    sql = text(
        """
        SELECT DISTINCT ON (s.id)
            s.norad_id,
            s.name,
            st.recorded_at,
            st.altitude_km,
            st.velocity_kms,
            ST_X(st.position::geometry) AS lon,
            ST_Y(st.position::geometry) AS lat
        FROM satellite_telemetry st
        JOIN satellites s ON s.id = st.satellite_id
        WHERE st.recorded_at >= :since
          AND st.position IS NOT NULL
        ORDER BY s.id, st.recorded_at DESC
        """
    )
    async with engine.connect() as conn:
        result = await conn.execute(sql, {"since": since})
        rows = result.fetchall()

    primed = 0
    for r in rows:
        envelope = {
            "domain": "satellite",
            "source": "snapshot-prime",
            "event_id": f"prime-{r.norad_id}",
            "recorded_at": _isoformat(r.recorded_at),
            "position": {
                "longitude": float(r.lon),
                "latitude": float(r.lat),
                "altitude_m": (
                    float(r.altitude_km) * 1000.0 if r.altitude_km is not None else None
                ),
            },
            "payload": {
                "norad_id": int(r.norad_id) if r.norad_id is not None else None,
                "name": r.name,
                "altitude_km": float(r.altitude_km) if r.altitude_km is not None else None,
                "velocity_kms": (
                    float(r.velocity_kms) if r.velocity_kms is not None else None
                ),
                # TLE is not persisted; live updates from Kafka will fill it in.
            },
        }
        await snapshot_store.update("satellite", str(r.norad_id), envelope)
        primed += 1
    return primed


async def _prime_weather(lookback_hours: int) -> int:
    since = datetime.now(timezone.utc) - timedelta(hours=lookback_hours)
    sql = text(
        """
        SELECT DISTINCT ON (ws.id)
            ws.station_code,
            ws.name,
            ws.country,
            wo.recorded_at,
            wo.temperature_c,
            wo.humidity_pct,
            wo.pressure_hpa,
            wo.wind_speed_ms,
            wo.wind_direction_deg,
            wo.precipitation_mm,
            ST_X(ws.location::geometry) AS lon,
            ST_Y(ws.location::geometry) AS lat
        FROM weather_observations wo
        JOIN weather_stations ws ON ws.id = wo.station_id
        WHERE wo.recorded_at >= :since
          AND ws.location IS NOT NULL
        ORDER BY ws.id, wo.recorded_at DESC
        """
    )
    async with engine.connect() as conn:
        result = await conn.execute(sql, {"since": since})
        rows = result.fetchall()

    primed = 0
    for r in rows:
        envelope = {
            "domain": "weather",
            "source": "snapshot-prime",
            "event_id": f"prime-{r.station_code}",
            "recorded_at": _isoformat(r.recorded_at),
            "position": {
                "longitude": float(r.lon),
                "latitude": float(r.lat),
                "altitude_m": None,
            },
            "payload": {
                "station_code": r.station_code,
                "station_name": r.name,
                "country": r.country,
                "temperature_c": float(r.temperature_c) if r.temperature_c is not None else None,
                "humidity_pct": float(r.humidity_pct) if r.humidity_pct is not None else None,
                "pressure_hpa": float(r.pressure_hpa) if r.pressure_hpa is not None else None,
                "wind_speed_ms": (
                    float(r.wind_speed_ms) if r.wind_speed_ms is not None else None
                ),
                "wind_direction_deg": (
                    float(r.wind_direction_deg) if r.wind_direction_deg is not None else None
                ),
                "precipitation_mm": (
                    float(r.precipitation_mm) if r.precipitation_mm is not None else None
                ),
            },
        }
        await snapshot_store.update("weather", r.station_code, envelope)
        primed += 1
    return primed


async def prime_all(lookback_hours: int = 2) -> dict[str, int]:
    """Prime the snapshot store from recent PostGIS telemetry. Returns per-domain counts."""
    counts: dict[str, int] = {}
    try:
        counts["aircraft"] = await _prime_aircraft(lookback_hours)
    except Exception as exc:  # noqa: BLE001
        logger.warning("snapshot_prime_aircraft_failed", error=str(exc))
        counts["aircraft"] = 0
    try:
        counts["satellite"] = await _prime_satellite(lookback_hours)
    except Exception as exc:  # noqa: BLE001
        logger.warning("snapshot_prime_satellite_failed", error=str(exc))
        counts["satellite"] = 0
    try:
        counts["weather"] = await _prime_weather(lookback_hours)
    except Exception as exc:  # noqa: BLE001
        logger.warning("snapshot_prime_weather_failed", error=str(exc))
        counts["weather"] = 0

    logger.info(
        "snapshot_primed",
        lookback_hours=lookback_hours,
        satellites=counts["satellite"],
        aircraft=counts["aircraft"],
        weather=counts["weather"],
    )
    return counts
