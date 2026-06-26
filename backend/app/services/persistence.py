"""Batched writer that persists telemetry envelopes into PostGIS.

Acts as a sink for the Kafka -> WS bridge. Drains an asyncio.Queue every
`flush_interval` seconds (or when `flush_threshold` envelopes are buffered)
and upserts entity rows + appends telemetry rows.
"""
from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.core.logging import get_logger
from app.db.models import (
    Aircraft,
    AircraftTelemetry,
    Satellite,
    SatelliteTelemetry,
    WeatherObservation,
    WeatherStation,
)
from app.db.session import session_scope

logger = get_logger("persistence")


def _geo_point(envelope: dict) -> str | None:
    pos = envelope.get("position") or {}
    lon = pos.get("longitude")
    lat = pos.get("latitude")
    if lon is None or lat is None:
        return None
    return f"SRID=4326;POINT({lon} {lat})"


def _parse_ts(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        # `fromisoformat` handles 2024-01-01T00:00:00+00:00 from now()/isoformat
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    return datetime.utcnow()


async def _persist_satellite(session, envelope: dict) -> None:
    payload = envelope.get("payload") or {}
    norad_id = payload.get("norad_id")
    name = payload.get("name") or f"NORAD-{norad_id}"
    if norad_id is None:
        return

    stmt = (
        pg_insert(Satellite)
        .values(
            norad_id=norad_id,
            name=name,
            operator=payload.get("operator"),
            mission=payload.get("mission"),
            status="active",
        )
        .on_conflict_do_update(
            index_elements=[Satellite.norad_id],
            set_={"name": name, "status": "active"},
        )
        .returning(Satellite.id)
    )
    result = await session.execute(stmt)
    satellite_id = result.scalar_one()

    session.add(
        SatelliteTelemetry(
            satellite_id=satellite_id,
            recorded_at=_parse_ts(envelope.get("recorded_at")),
            altitude_km=payload.get("altitude_km"),
            velocity_kms=payload.get("velocity_kms"),
            position=_geo_point(envelope),
        )
    )


async def _persist_aircraft(session, envelope: dict) -> None:
    payload = envelope.get("payload") or {}
    icao24 = payload.get("icao24")
    if not icao24:
        return

    stmt = (
        pg_insert(Aircraft)
        .values(
            icao24=icao24,
            callsign=payload.get("callsign"),
            origin_country=payload.get("origin_country"),
        )
        .on_conflict_do_update(
            index_elements=[Aircraft.icao24],
            set_={
                "callsign": payload.get("callsign"),
                "origin_country": payload.get("origin_country"),
            },
        )
        .returning(Aircraft.id)
    )
    result = await session.execute(stmt)
    aircraft_id = result.scalar_one()

    pos = envelope.get("position") or {}
    session.add(
        AircraftTelemetry(
            aircraft_id=aircraft_id,
            recorded_at=_parse_ts(envelope.get("recorded_at")),
            altitude_m=pos.get("altitude_m"),
            velocity_ms=payload.get("velocity_ms"),
            heading_deg=payload.get("heading_deg"),
            vertical_rate_ms=payload.get("vertical_rate_ms"),
            on_ground=1 if payload.get("on_ground") else 0,
            position=_geo_point(envelope),
        )
    )


async def _persist_weather(session, envelope: dict) -> None:
    payload = envelope.get("payload") or {}
    code = payload.get("station_code")
    if not code:
        return

    stmt = (
        pg_insert(WeatherStation)
        .values(
            station_code=code,
            name=payload.get("station_name") or code,
            country=payload.get("country"),
            location=_geo_point(envelope),
        )
        .on_conflict_do_update(
            index_elements=[WeatherStation.station_code],
            set_={
                "name": payload.get("station_name") or code,
                "location": _geo_point(envelope),
            },
        )
        .returning(WeatherStation.id)
    )
    result = await session.execute(stmt)
    station_id = result.scalar_one()

    session.add(
        WeatherObservation(
            station_id=station_id,
            recorded_at=_parse_ts(envelope.get("recorded_at")),
            temperature_c=payload.get("temperature_c"),
            humidity_pct=payload.get("humidity_pct"),
            pressure_hpa=payload.get("pressure_hpa"),
            wind_speed_ms=payload.get("wind_speed_ms"),
            wind_direction_deg=payload.get("wind_direction_deg"),
            precipitation_mm=payload.get("precipitation_mm"),
        )
    )


_HANDLERS = {
    "satellite": _persist_satellite,
    "aircraft": _persist_aircraft,
    "weather": _persist_weather,
}


class PersistenceWriter:
    def __init__(
        self,
        flush_interval: float = 2.0,
        flush_threshold: int = 200,
        max_queue: int = 10_000,
    ) -> None:
        self.flush_interval = flush_interval
        self.flush_threshold = flush_threshold
        self._queue: asyncio.Queue[dict] = asyncio.Queue(maxsize=max_queue)
        self._task: asyncio.Task | None = None
        self._stopping = asyncio.Event()

    def enqueue(self, envelope: dict) -> None:
        try:
            self._queue.put_nowait(envelope)
        except asyncio.QueueFull:
            logger.warning("persistence_queue_full dropping_envelope")

    async def start(self) -> None:
        if self._task is None:
            self._stopping.clear()
            self._task = asyncio.create_task(self._loop(), name="persistence-loop")

    async def stop(self) -> None:
        self._stopping.set()
        if self._task is not None:
            await self._task
            self._task = None

    async def _loop(self) -> None:
        buffer: list[dict] = []
        while not self._stopping.is_set():
            try:
                env = await asyncio.wait_for(self._queue.get(), timeout=self.flush_interval)
                buffer.append(env)
            except asyncio.TimeoutError:
                pass

            if buffer and (len(buffer) >= self.flush_threshold or self._queue.empty()):
                await self._flush(buffer)
                buffer = []

        if buffer:
            await self._flush(buffer)

    async def _flush(self, batch: list[dict]) -> None:
        try:
            async with session_scope() as session:
                for env in batch:
                    handler = _HANDLERS.get(env.get("domain"))
                    if handler is None:
                        continue
                    try:
                        await handler(session, env)
                    except Exception as exc:  # noqa: BLE001
                        logger.warning(
                            "persistence_handler_error",
                            domain=env.get("domain"),
                            error=str(exc),
                        )
            logger.debug("persistence_flushed batch=%d", len(batch))
        except Exception as exc:
            logger.exception("persistence_flush_failed batch=%d error=%s", len(batch), str(exc))


persistence_writer = PersistenceWriter()
