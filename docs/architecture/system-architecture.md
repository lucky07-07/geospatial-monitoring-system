# System Architecture

A multi-service, container-orchestrated, real-time geospatial intelligence
platform. Live telemetry from public APIs flows through Kafka, persists in
PostGIS, is consumed by an ML inference service that publishes predictions
back through Kafka, and is visualized in a mode-switched React dashboard.

## Topology

```mermaid
flowchart LR
    subgraph upstream[Upstream sources]
        CT[CelesTrak<br/>TLE catalog]
        OS[OpenSky Network<br/>OAuth2]
        OM[Open-Meteo]
        RV[RainViewer<br/>radar tiles]
    end

    subgraph stack[Dockerised stack]
        ZK[geo-zookeeper]
        K[geo-kafka<br/>topics: 3 telemetry + 2 predictions]
        PG[(geo-postgres<br/>PostGIS 3.4)]
        ING[geo-ingestion<br/>satellite/aircraft/weather adapters]
        ML[geo-ml<br/>SatellitePredictor + AircraftPredictor]
        BE[geo-backend<br/>FastAPI · WS · snapshot prime]
        FE[geo-frontend<br/>nginx + Vite build]
    end

    USER[Browser]

    CT  -- TLE GET (HTTP)            --> ING
    OS  -- OAuth2 + states/all       --> ING
    OM  -- forecast GET              --> ING
    RV  -- raster tiles direct       --> USER

    ING -- TelemetryEnvelope         --> K
    K   -- consume telemetry         --> BE
    K   -- consume telemetry         --> ML
    BE  -- persist                   --> PG
    BE  -- WebSocket broadcast       --> USER
    ML  -- read history / features   --> PG
    ML  -- prediction document       --> K
    K   -- consume predictions       --> BE
    BE  -- REST / WS predictions     --> USER
    USER -- REST / WS                --> BE

    classDef svc fill:#0e1530,stroke:#22d3ee,color:#e6ecff
    class ZK,K,PG,ING,ML,BE,FE svc
```

## Services (one-line summary)

| Container | Image base | Role |
|---|---|---|
| `geo-zookeeper` | confluentinc/cp-zookeeper:7.7.0 | Kafka coordination |
| `geo-kafka` | confluentinc/cp-kafka:7.7.0 | Broker, KRaft-less single-node |
| `geo-postgres` | postgis/postgis:16-3.4 | Telemetry history + ML feature tables |
| `geo-ingestion` | python:3.11-slim + httpx + sgp4 | CelesTrak/OpenSky/Open-Meteo adapters |
| `geo-ml` | python:3.11-slim + numpy + sgp4 + sklearn | Predictive inference (baselines + lazy-trained) |
| `geo-backend` | python:3.11-slim + fastapi + aiokafka + asyncpg | REST/WS edge, Kafka bridge, snapshot prime |
| `geo-frontend` | nginx:1.27-alpine | Static React build + WS proxy |

## Ports (host-exposed)

| Port | Service | Purpose |
|---|---|---|
| 3000 | frontend | Dashboard (nginx) |
| 8000 | backend | FastAPI REST + WS |
| 5432 | postgres | DB access |
| 9092 | kafka | Internal broker listener |
| 29092 | kafka | External listener (for streaming/ debugging) |
| 2181 | zookeeper | ZK |

## Data planes

**Telemetry plane** (live entity state):

```
Source → ingestion → Kafka (geo.{domain}.telemetry) → backend bridge
                                                    → snapshot store (in-memory)
                                                    → persistence writer → PostGIS
                                                    → WebSocket /api/v1/ws/{domain}
                                                    → ML inference state cache
```

**Prediction plane** (model output):

```
ML inference cycle (~20s) → Kafka (geo.predictions.{domain}) → backend bridge
                                                              → prediction store
                                                              → REST /api/v1/predictions/{domain}
                                                              → WebSocket /api/v1/ws/predictions
                                                              → PostGIS prediction_log (summary)
```

**Feature plane** (ML reads only):

```
ML feature pipeline → PostGIS (telemetry history)
                    → density grids (density_snapshot)
                    → entity sequences (in-memory)
```

## Canonical contract

Every telemetry message — and every prediction document — wraps payloads in
a stable envelope:

```python
class TelemetryEnvelope(BaseModel):
    domain: Literal["satellite", "aircraft", "weather"]
    source: str
    event_id: str
    recorded_at: datetime
    position: GeoPoint | None    # longitude, latitude, altitude_m
    payload: dict                # domain-specific fields
```

Backend, ingestion, ML and frontend all key off `domain` + `payload.{norad_id |
icao24 | station_code}` for stable identity across restarts and reconnects.

## Resilience features

- **Snapshot priming on backend startup** — reads the last 2 h of telemetry
  from PostGIS into the in-memory snapshot store so `/latest` works
  immediately, even when ingestion is stalled. See
  [`backend/app/services/snapshot_priming.py`](../../backend/app/services/snapshot_priming.py).
- **OpenSky OAuth2 with cached tokens** — eliminates the anonymous-tier 429
  storms. Falls back to legacy basic-auth, then anonymous. See
  [`ingestion/aircraft/adapter.py`](../../ingestion/aircraft/adapter.py).
- **Exponential 429 backoff** — 45 s → 90 s → 180 s → … capped at 600 s, resets
  on success.
- **Baseline-or-trained inference** — every ML task ships with a physics or
  statistical baseline that runs by default; trained model weights in the
  shared `ml_registry` volume auto-upgrade inference with no restart.
- **`styleimagemissing` safety net** — frontend re-registers aircraft icons on
  demand if MapLibre ever drops them.
