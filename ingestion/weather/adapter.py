"""Open-Meteo weather ingestion adapter.

Polls the free Open-Meteo current-weather endpoint for a configurable list
of stations and publishes canonical TelemetryEnvelope events to the
weather Kafka topic.
"""
from __future__ import annotations

import asyncio
import logging
import os
from dataclasses import dataclass
from datetime import datetime, timezone

import httpx

from ingestion.common.config import ingestion_config
from ingestion.common.envelope import envelope
from ingestion.common.producer import IngestionProducer

logger = logging.getLogger("ingestion.weather")

_TOPIC = os.environ.get("KAFKA_TOPIC_WEATHER", "geo.weather.observations")
_OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


@dataclass(frozen=True)
class Station:
    name: str
    latitude: float
    longitude: float

    @property
    def code(self) -> str:
        return self.name.lower().replace(" ", "-")


def _parse_stations(value: str) -> list[Station]:
    stations: list[Station] = []
    for entry in value.split(","):
        entry = entry.strip()
        if not entry:
            continue
        parts = entry.split(":")
        if len(parts) != 3:
            logger.warning("invalid_station_definition entry=%s", entry)
            continue
        name, lat, lon = parts
        try:
            stations.append(Station(name=name.strip(), latitude=float(lat), longitude=float(lon)))
        except ValueError:
            logger.warning("invalid_station_coords entry=%s", entry)
    return stations


async def fetch_current_weather(client: httpx.AsyncClient, station: Station) -> dict | None:
    params = {
        "latitude": station.latitude,
        "longitude": station.longitude,
        "current": ",".join(
            [
                "temperature_2m",
                "relative_humidity_2m",
                "apparent_temperature",
                "precipitation",
                "rain",
                "weather_code",
                "cloud_cover",
                "pressure_msl",
                "wind_speed_10m",
                "wind_direction_10m",
            ]
        ),
        "timezone": "UTC",
    }
    resp = await client.get(_OPEN_METEO_URL, params=params)
    resp.raise_for_status()
    body = resp.json()
    return body.get("current")


async def run(producer: IngestionProducer, *, once: bool = False) -> None:
    interval = ingestion_config.weather_interval
    stations = _parse_stations(ingestion_config.weather_stations)
    logger.info("weather_adapter_starting stations=%d interval=%ss", len(stations), interval)

    while True:
        try:
            async with httpx.AsyncClient(timeout=ingestion_config.http_timeout_seconds) as client:
                ts = datetime.now(timezone.utc)
                published = 0
                for station in stations:
                    current = await fetch_current_weather(client, station)
                    if not current:
                        continue
                    ev = envelope(
                        "weather",
                        "open-meteo",
                        {
                            "station_code": station.code,
                            "station_name": station.name,
                            "temperature_c": current.get("temperature_2m"),
                            "apparent_temperature_c": current.get("apparent_temperature"),
                            "humidity_pct": current.get("relative_humidity_2m"),
                            "pressure_hpa": current.get("pressure_msl"),
                            "wind_speed_ms": current.get("wind_speed_10m"),
                            "wind_direction_deg": current.get("wind_direction_10m"),
                            "precipitation_mm": current.get("precipitation"),
                            "cloud_cover_pct": current.get("cloud_cover"),
                            "weather_code": current.get("weather_code"),
                        },
                        longitude=station.longitude,
                        latitude=station.latitude,
                        recorded_at=ts,
                    )
                    await producer.send(_TOPIC, value=ev, key=station.code)
                    published += 1
                logger.info("weather_batch_published count=%d", published)
        except httpx.HTTPError as exc:
            logger.warning("open_meteo_http_error %s", exc)
        except Exception as exc:  # noqa: BLE001
            logger.exception("weather_adapter_error %s", exc)

        if once:
            return
        await asyncio.sleep(interval)


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    bootstrap = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
    producer = IngestionProducer(bootstrap_servers=bootstrap, client_id="ingest-weather")
    await producer.start()
    try:
        await run(producer)
    finally:
        await producer.stop()


if __name__ == "__main__":
    asyncio.run(main())
