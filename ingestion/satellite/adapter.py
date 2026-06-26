"""CelesTrak satellite ingestion adapter.

Fetches a TLE catalog from CelesTrak, propagates orbits with SGP4, and
publishes canonical TelemetryEnvelope events to the satellite Kafka topic
on a fixed cadence.
"""
from __future__ import annotations

import asyncio
import logging
import math
import os
import time
from dataclasses import dataclass
from datetime import datetime, timezone

import httpx
from sgp4.api import Satrec, jday

from ingestion.common.config import ingestion_config
from ingestion.common.envelope import envelope
from ingestion.common.producer import IngestionProducer

logger = logging.getLogger("ingestion.satellite")

_TOPIC = os.environ.get("KAFKA_TOPIC_SATELLITE", "geo.satellite.telemetry")
_GROUP_URL_TEMPLATE = (
    "https://celestrak.org/NORAD/elements/gp.php?GROUP={group}&FORMAT=tle"
)
_EARTH_RADIUS_KM = 6378.137


@dataclass
class TLERecord:
    name: str
    line1: str
    line2: str
    satrec: Satrec

    @property
    def norad_id(self) -> int:
        return self.satrec.satnum


def _parse_tle_block(text: str) -> list[TLERecord]:
    lines = [l.rstrip() for l in text.splitlines() if l.strip()]
    records: list[TLERecord] = []
    i = 0
    while i + 2 < len(lines) + 0 and i < len(lines):
        if i + 2 >= len(lines):
            break
        name, line1, line2 = lines[i], lines[i + 1], lines[i + 2]
        if not (line1.startswith("1 ") and line2.startswith("2 ")):
            i += 1
            continue
        try:
            satrec = Satrec.twoline2rv(line1, line2)
        except Exception as exc:  # noqa: BLE001
            logger.debug("tle_parse_failed name=%s err=%s", name, exc)
            i += 3
            continue
        records.append(TLERecord(name=name.strip(), line1=line1, line2=line2, satrec=satrec))
        i += 3
    return records


def _eci_to_geodetic(x: float, y: float, z: float, t: datetime) -> tuple[float, float, float]:
    """Convert TEME/ECI (km) to (lat_deg, lon_deg, alt_km).

    Uses GMST-based rotation; accurate enough for visualization.
    """
    # GMST from epoch (radians)
    jd = (
        367 * t.year
        - int((7 * (t.year + int((t.month + 9) / 12))) / 4)
        + int((275 * t.month) / 9)
        + t.day
        + 1721013.5
        + ((t.second + t.minute * 60 + t.hour * 3600) / 86400.0)
    )
    T = (jd - 2451545.0) / 36525.0
    gmst = (
        280.46061837
        + 360.98564736629 * (jd - 2451545.0)
        + 0.000387933 * T * T
        - T * T * T / 38710000.0
    )
    gmst_rad = math.radians(gmst % 360.0)

    # Rotate ECI -> ECEF
    x_ecef = x * math.cos(gmst_rad) + y * math.sin(gmst_rad)
    y_ecef = -x * math.sin(gmst_rad) + y * math.cos(gmst_rad)
    z_ecef = z

    lon = math.degrees(math.atan2(y_ecef, x_ecef))
    if lon > 180:
        lon -= 360
    if lon < -180:
        lon += 360
    hyp = math.sqrt(x_ecef * x_ecef + y_ecef * y_ecef)
    lat = math.degrees(math.atan2(z_ecef, hyp))
    alt = math.sqrt(x_ecef * x_ecef + y_ecef * y_ecef + z_ecef * z_ecef) - _EARTH_RADIUS_KM
    return lat, lon, alt


async def fetch_tle_catalog(group: str) -> list[TLERecord]:
    url = _GROUP_URL_TEMPLATE.format(group=group)
    async with httpx.AsyncClient(timeout=ingestion_config.http_timeout_seconds) as client:
        resp = await client.get(url, headers={"Accept": "text/plain"})
        resp.raise_for_status()
        return _parse_tle_block(resp.text)


def propagate(record: TLERecord, when: datetime) -> tuple[float, float, float, float] | None:
    jd, fr = jday(when.year, when.month, when.day, when.hour, when.minute, when.second + when.microsecond * 1e-6)
    err, r, v = record.satrec.sgp4(jd, fr)
    if err != 0:
        return None
    lat, lon, alt = _eci_to_geodetic(r[0], r[1], r[2], when)
    speed = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2)
    return lat, lon, alt, speed


async def run(producer: IngestionProducer, *, once: bool = False) -> None:
    group = ingestion_config.celestrak_group
    interval = ingestion_config.satellite_interval
    max_count = ingestion_config.satellite_max_count

    logger.info("satellite_adapter_starting group=%s interval=%ss", group, interval)

    last_fetch = 0.0
    catalog: list[TLERecord] = []

    while True:
        try:
            now = time.time()
            # Refresh TLE catalog every 6 hours
            if not catalog or now - last_fetch > 6 * 3600:
                catalog = await fetch_tle_catalog(group)
                catalog = catalog[:max_count]
                last_fetch = now
                logger.info("tle_catalog_refreshed size=%d", len(catalog))

            ts = datetime.now(timezone.utc)
            published = 0
            for rec in catalog:
                state = propagate(rec, ts)
                if state is None:
                    continue
                lat, lon, alt_km, speed_kms = state
                ev = envelope(
                    "satellite",
                    "celestrak",
                    {
                        "name": rec.name,
                        "norad_id": rec.norad_id,
                        "velocity_kms": speed_kms,
                        "altitude_km": alt_km,
                        "tle": {"line1": rec.line1, "line2": rec.line2},
                    },
                    longitude=lon,
                    latitude=lat,
                    altitude_m=alt_km * 1000.0,
                    recorded_at=ts,
                )
                await producer.send(_TOPIC, value=ev, key=str(rec.norad_id))
                published += 1
            logger.info("satellite_batch_published count=%d", published)
        except httpx.HTTPError as exc:
            logger.warning("celestrak_http_error %s", exc)
        except Exception as exc:  # noqa: BLE001
            logger.exception("satellite_adapter_error %s", exc)

        if once:
            return
        await asyncio.sleep(interval)


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    bootstrap = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
    producer = IngestionProducer(bootstrap_servers=bootstrap, client_id="ingest-satellite")
    await producer.start()
    try:
        await run(producer)
    finally:
        await producer.stop()


if __name__ == "__main__":
    asyncio.run(main())
