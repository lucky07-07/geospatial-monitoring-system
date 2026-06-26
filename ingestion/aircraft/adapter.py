"""OpenSky Network aircraft ingestion adapter.

Polls ``/api/states/all`` and publishes canonical TelemetryEnvelope events.

Authentication strategy (best → fallback):
1. OpenSky OAuth2 client-credentials flow when ``OPENSKY_CLIENT_ID`` and
   ``OPENSKY_CLIENT_SECRET`` are set — much higher rate limits.
2. Legacy basic-auth when ``OPENSKY_USERNAME`` / ``OPENSKY_PASSWORD`` are set.
3. Anonymous (heavily 429-throttled).
"""
from __future__ import annotations

import asyncio
import logging
import os
import time
from datetime import datetime, timezone

import httpx

from ingestion.common.config import ingestion_config
from ingestion.common.envelope import envelope
from ingestion.common.producer import IngestionProducer

logger = logging.getLogger("ingestion.aircraft")

_TOPIC = os.environ.get("KAFKA_TOPIC_AIRCRAFT", "geo.aircraft.telemetry")

# OAuth2 access-token cache (refreshes 30 s before stated expiry).
_token_cache: dict = {"token": None, "exp": 0.0}


async def _fetch_oauth_token() -> str | None:
    """Exchange client credentials for an OpenSky OAuth2 access token (cached)."""
    cid = ingestion_config.opensky_client_id
    csec = ingestion_config.opensky_client_secret
    if not cid or not csec:
        return None
    now = time.time()
    if _token_cache["token"] and _token_cache["exp"] - 30 > now:
        return _token_cache["token"]
    try:
        async with httpx.AsyncClient(timeout=ingestion_config.http_timeout_seconds) as client:
            resp = await client.post(
                ingestion_config.opensky_token_url,
                data={
                    "grant_type": "client_credentials",
                    "client_id": cid,
                    "client_secret": csec,
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
            resp.raise_for_status()
            body = resp.json()
    except httpx.HTTPError as exc:
        logger.warning("opensky_oauth_token_failed err=%s", exc)
        return None
    token = body.get("access_token")
    expires_in = int(body.get("expires_in") or 1800)
    if token:
        _token_cache["token"] = token
        _token_cache["exp"] = now + expires_in
        logger.info("opensky_oauth_token_obtained expires_in=%ss", expires_in)
    return token

# OpenSky state vector index reference:
#   https://openskynetwork.github.io/opensky-api/rest.html#response
_FIELDS = (
    "icao24", "callsign", "origin_country", "time_position", "last_contact",
    "longitude", "latitude", "baro_altitude", "on_ground", "velocity",
    "true_track", "vertical_rate", "sensors", "geo_altitude", "squawk",
    "spi", "position_source",
)


def _parse_state(state: list) -> dict | None:
    if state is None or len(state) < 17:
        return None
    record = dict(zip(_FIELDS, state))
    if record["longitude"] is None or record["latitude"] is None:
        return None
    return record


async def fetch_states() -> list[dict]:
    headers: dict[str, str] = {}
    auth = None

    token = await _fetch_oauth_token()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    elif ingestion_config.opensky_username and ingestion_config.opensky_password:
        auth = (ingestion_config.opensky_username, ingestion_config.opensky_password)

    params: dict[str, str] = {}
    if ingestion_config.opensky_bbox:
        try:
            lamin, lomin, lamax, lomax = ingestion_config.opensky_bbox.split(",")
            params.update({"lamin": lamin, "lomin": lomin, "lamax": lamax, "lomax": lomax})
        except ValueError:
            logger.warning("invalid_opensky_bbox bbox=%s", ingestion_config.opensky_bbox)

    async with httpx.AsyncClient(timeout=ingestion_config.http_timeout_seconds) as client:
        resp = await client.get(
            ingestion_config.opensky_url, params=params, headers=headers, auth=auth,
        )
        if resp.status_code == 401 and token:
            # Token expired mid-flight — invalidate and retry once.
            _token_cache["token"] = None
            _token_cache["exp"] = 0.0
            new_token = await _fetch_oauth_token()
            if new_token:
                headers["Authorization"] = f"Bearer {new_token}"
                resp = await client.get(
                    ingestion_config.opensky_url, params=params, headers=headers,
                )
        resp.raise_for_status()
        body = resp.json()
        return body.get("states") or []


# OpenSky's anonymous tier rate-limits aggressively (HTTP 429). The limit
# often clears within 60-90 seconds, so jumping straight to a 10-min backoff
# leaves us blind during recoverable bursts. Instead: short initial backoff
# that doubles on each consecutive 429 (capped), and resets on success.
_RATE_LIMIT_BACKOFF_MIN_S = int(os.environ.get("OPENSKY_RATE_LIMIT_MIN_S", "45"))
_RATE_LIMIT_BACKOFF_MAX_S = int(os.environ.get("OPENSKY_RATE_LIMIT_MAX_S", "600"))


async def run(producer: IngestionProducer, *, once: bool = False) -> None:
    interval = ingestion_config.aircraft_interval
    limit = ingestion_config.aircraft_max_count
    consecutive_429 = 0
    logger.info("aircraft_adapter_starting interval=%ss limit=%d", interval, limit)

    while True:
        sleep_for = interval
        try:
            raw_states = await fetch_states()
            ts = datetime.now(timezone.utc)
            published = 0
            for state in raw_states[:limit]:
                record = _parse_state(state)
                if record is None:
                    continue
                callsign = (record.get("callsign") or "").strip() or None
                ev = envelope(
                    "aircraft",
                    "opensky",
                    {
                        "icao24": record["icao24"],
                        "callsign": callsign,
                        "origin_country": record.get("origin_country"),
                        "velocity_ms": record.get("velocity"),
                        "heading_deg": record.get("true_track"),
                        "vertical_rate_ms": record.get("vertical_rate"),
                        "on_ground": bool(record.get("on_ground")),
                    },
                    longitude=record["longitude"],
                    latitude=record["latitude"],
                    altitude_m=record.get("baro_altitude") or record.get("geo_altitude"),
                    recorded_at=ts,
                )
                await producer.send(_TOPIC, value=ev, key=record["icao24"])
                published += 1
            if consecutive_429:
                logger.info("opensky_recovered after_429_streak=%d", consecutive_429)
            consecutive_429 = 0
            logger.info("aircraft_batch_published count=%d", published)
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if status == 429:
                consecutive_429 += 1
                backoff = min(
                    _RATE_LIMIT_BACKOFF_MIN_S * (2 ** (consecutive_429 - 1)),
                    _RATE_LIMIT_BACKOFF_MAX_S,
                )
                sleep_for = backoff
                logger.warning(
                    "opensky_rate_limited streak=%d backing_off=%ss "
                    "(set OPENSKY_USERNAME/OPENSKY_PASSWORD for higher limits)",
                    consecutive_429, sleep_for,
                )
            else:
                logger.warning(
                    "opensky_http_status status=%s detail=%s",
                    status,
                    exc.response.text[:200],
                )
        except httpx.HTTPError as exc:
            logger.warning("opensky_http_error %s", exc)
        except Exception as exc:  # noqa: BLE001
            logger.exception("aircraft_adapter_error %s", exc)

        if once:
            return
        await asyncio.sleep(sleep_for)


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    bootstrap = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
    producer = IngestionProducer(bootstrap_servers=bootstrap, client_id="ingest-aircraft")
    await producer.start()
    try:
        await run(producer)
    finally:
        await producer.stop()


if __name__ == "__main__":
    asyncio.run(main())
