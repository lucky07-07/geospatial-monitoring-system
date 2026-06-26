# Phase 1 — Core Infrastructure

Goal: stand up a production-style foundation onto which the rest of the
platform would be built. No live data yet, but the skeleton in place.

## Delivered

| Layer | Component |
|---|---|
| Backend | FastAPI 0.115 with `/api/v1` routing, REST + WebSocket support, structured logging, exception handlers |
| Streaming | Kafka + Zookeeper containers; reusable producer/consumer utilities in `streaming/` |
| Database | PostgreSQL 16 + PostGIS 3.4 with init script enabling extensions; SQLAlchemy 2.0 async models for satellites, aircraft, weather and a generic `TelemetryStream` registry |
| Ingestion | Stub adapters for satellite, aircraft, weather domains — synthetic-feed shape |
| Frontend | React 18 + Vite 5 with a minimal Cesium globe + health-pill telemetry feed |
| Infra | `docker-compose.yml` wiring all six services together with healthchecks; per-service Dockerfiles; Kustomize K8s manifests |

## Canonical contracts established

- **TelemetryEnvelope** (the shape every event has flowed through ever
  since): `domain, source, event_id, recorded_at, position?, payload`
- **Topic naming**: `geo.{domain}.{kind}` (`geo.satellite.telemetry`,
  `geo.aircraft.telemetry`, `geo.weather.observations`)
- **API versioning**: `/api/v1` prefix
- **Health probes**: `/healthz`, `/readyz`, aggregate `/health`

## Known fixes that landed during Phase 1

- Zookeeper healthcheck uses `srvr | nc localhost 2181` (the older `ruok`
  protocol is disabled by default in cp-zookeeper)
- `CORS_ORIGINS` env passed as JSON-array string (Pydantic settings parsing)
- Frontend container healthcheck uses `127.0.0.1` not `localhost` (alpine
  resolves `localhost` to `::1` which nginx doesn't bind on)

## Validation criteria (all met)

- `docker compose up` brings all containers up healthy in <60 s
- `/health` returns `healthy` with DB + Kafka + WS components up
- `/streams` lists the three telemetry topics
- Frontend at `:3000` renders the Cesium globe + health pill

## Why it matters

Phase 1's foundation is what enabled Phase 2's live ingestion to come up in
hours rather than days — the envelope shape, topic topology, persistence
contract and container wiring are all stable from this point.

[Phase 2 →](phase-2-summary.md)
