# Phase 2 — Live Ingestion

Goal: replace the synthetic-feed scaffolding with real, keyless public
data sources flowing through the full pipeline.

## Delivered

| Adapter | Source | Cadence | Output |
|---|---|---|---|
| Satellite | CelesTrak TLE catalog + SGP4 propagation | 10 s × 100 sats | `geo.satellite.telemetry` |
| Aircraft  | OpenSky Network `/api/states/all` (anonymous) | 60 s polling | `geo.aircraft.telemetry` |
| Weather   | Open-Meteo `/v1/forecast` for 6 cities | 300 s polling | `geo.weather.observations` |

Async adapters all share `ingestion/common/producer.py` (AIOKafkaProducer
with idempotent acks="all"). The runner orchestrates the three concurrently.

## Backend integration

- Persistence consumer: drains Kafka into a `PersistenceWriter` queue that
  batch-upserts entity rows and appends telemetry rows to PostGIS
- In-memory `snapshot_store` serves the new `/api/v1/{domain}/latest`
  endpoints
- WebSocket bridge fans every consumed envelope out to the right channel
  (`/api/v1/ws/{domain}`)

## Frontend integration

- `useLiveTelemetry` hook with throttled state updates (~100 ms coalesce)
- `useInitialSnapshot` primes from `/latest` on mount
- Imperative MapLibre updates via `requestAnimationFrame + setData` (the
  pattern that later proved essential for 1,500+-aircraft rendering)

## Known fixes that landed during Phase 2

- **Backend consumer `auto_offset_reset=earliest`** (was `latest`) so that
  slow-cadence topics (e.g. weather every 5 min) replay on restart instead
  of being missed.
- **Exponential backoff in aircraft adapter on HTTP 429** — anonymous
  OpenSky tier returns 429s in bursts; the first version backed off at the
  normal interval and never recovered. Replaced with `45 → 90 → 180 → 360 →
  600 s` capped, resets on success.

## Validation criteria (all met)

- All three Kafka topics receive live data within ~2 min of startup
- PostGIS rows accumulate for each domain (`SELECT count(*)` is positive)
- `/api/v1/satellites/latest` returns real CelesTrak-derived positions
- WebSocket channels deliver `telemetry` frames at the expected rates
- Cesium globe shows ISS, PROGRESS, CYGNUS, etc. moving in real-time

## Why it matters

Phase 2 proved the platform was a **streaming system**, not a static demo.
The persistence + snapshot + WS-bridge pattern from this phase becomes the
template for every subsequent feature, including Phase 4's prediction
fan-out.

[← Phase 1](phase-1-summary.md) · [Phase 3 →](phase-3-summary.md)
