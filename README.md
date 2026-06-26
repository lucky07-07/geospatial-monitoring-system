# Scalable Multi-Domain Geospatial Monitoring System

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-async-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=white)
![Kafka](https://img.shields.io/badge/Apache%20Kafka-streaming-231F20?logo=apachekafka&logoColor=white)
![PostGIS](https://img.shields.io/badge/PostgreSQL%2016-PostGIS%203.4-336791?logo=postgresql&logoColor=white)
![Spark](https://img.shields.io/badge/PySpark-Structured%20Streaming-E25A1C?logo=apachespark&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

A real-time geospatial intelligence platform that tracks **satellites, aircraft,
and weather** from live public data sources, streams them through Kafka, persists
them to PostGIS, visualizes them in a mode-switched dashboard, and layers a
predictive ML service and a Spark analytics layer on top.

---

## Demo

![Demo](docs/demo.gif)

> Full walkthrough of the live dashboard, shown at 10× speed.

---

## Project Overview

Live data is ingested from keyless / OAuth2 public APIs, mapped to a canonical
telemetry envelope, and published onto Kafka. A FastAPI backend consumes those
topics, persists them to PostgreSQL/PostGIS, keeps an in-memory snapshot, and
fans them out over WebSocket to a React dashboard. A separate ML service consumes
the same telemetry and publishes forecasts, congestion grids, anomalies, and
conjunction screening, while a PySpark layer performs scalable streaming
aggregation, clustering, anomaly scoring, and risk forecasting into a dedicated
`analytics` schema.

The system was built across five phases:

1. **Core infrastructure** — FastAPI (REST + WebSocket) · Kafka · PostgreSQL/PostGIS · Docker Compose · Kubernetes manifests · health checks.
2. **Live ingestion** — CelesTrak · OpenSky · Open-Meteo → Kafka → backend persistence consumer → PostGIS + in-memory snapshot store + WebSocket fan-out.
3. **Cinematic intelligence dashboard** — mode-switched UI (Space 3D · Air 2D · Weather · Analytics), glassmorphism dark theme, live telemetry.
4. **Predictive AI** — modular ML service publishing forecasts, congestion grids, anomalies, and conjunctions; Analytics rebuilt as an AI Operational Intelligence Center.
5. **Spark analytics layer** — PySpark Structured Streaming + Spark SQL + Spark MLlib + XGBoost-Spark/GBT writing into a new PostGIS `analytics.*` schema, exposed via read-only `/api/v1/analytics/*` endpoints.

---

## System Architecture

### Data flow

```
  External sources              Streaming            Persistence & serving        Clients
  ----------------              ---------            ---------------------        -------
  CelesTrak (TLE + SGP4) ┐
  OpenSky (OAuth2 ADS-B) ┼─► ingestion adapters ─►  Kafka  ─►  backend consumer ─► PostgreSQL/PostGIS
  Open-Meteo (weather)   ┘   (TelemetryEnvelope)   (topics)    (FastAPI)         ├─ in-memory snapshot
  RainViewer (radar tiles) ─────────────────────────────────────────────────────┤
                                                                                 └─ WebSocket fan-out ─► React dashboard
                                  │                                                          (Space · Air · Weather · Analytics)
                                  ├─► ML service ─► geo.predictions.{satellite,aircraft} ─► /api/v1/predictions/*
                                  │   (forecasts, density, anomalies, conjunctions)
                                  │
                                  └─► Spark jobs ─► analytics.* (PostGIS) ─► /api/v1/analytics/*
                                      (aggregates, hotspots, anomaly, risk)
```

### Kafka topics

| Topic | Domain |
|---|---|
| `geo.satellite.telemetry` | satellite telemetry |
| `geo.aircraft.telemetry` | aircraft telemetry |
| `geo.weather.observations` | weather observations |
| `geo.predictions.satellite` | satellite predictions |
| `geo.predictions.aircraft` | aircraft predictions |

### Services (`docker-compose.yml`)

| Container | Image / build | Port(s) |
|---|---|---|
| `geo-postgres` | `postgis/postgis:16-3.4` | 5432 |
| `geo-zookeeper` | `confluentinc/cp-zookeeper:7.7.0` | 2181 |
| `geo-kafka` | `confluentinc/cp-kafka:7.7.0` | 9092, 29092 |
| `geo-backend` | `docker/backend.Dockerfile` | 8000 |
| `geo-frontend` | `docker/frontend.Dockerfile` | 3000 → 80 |
| `geo-ingestion` | `docker/ingestion.Dockerfile` | — |
| `geo-spark` | `docker/spark.Dockerfile` | — |
| `geo-ml` | `docker/ml.Dockerfile` | — |

---

## Features

- **Multi-domain tracking** — satellites, aircraft, and weather in one platform.
- **Live ingestion** from keyless / OAuth2 public sources via self-contained async adapters.
- **Canonical telemetry envelope** mapped from every upstream source onto Kafka.
- **PostGIS persistence** with valid geometry plus an in-memory snapshot store primed from PostGIS on startup.
- **WebSocket fan-out** for live, throttled updates to the frontend.
- **Mode-switched dashboard** — Space (CesiumJS 3D), Air (MapLibre 2D, FlightRadar-style), Weather (RainViewer radar + temperature heatmap + animated wind-field particles), Analytics (Recharts).
- **Predictive overlays** per mode — predicted density grid, forecast trajectory, anomaly halos.
- **Predictive ML service** publishing forecasts, congestion grids, anomalies, and conjunction screening every inference cycle.
- **Baseline-or-trained policy** — every task ships with an always-active physics/statistical baseline; trained weights in the registry auto-upgrade inference with no restart.
- **Spark analytics layer** — streaming aggregation, KMeans hotspots, robust-z anomaly scoring, and XGBoost/GBT risk forecasting into the `analytics` schema.
- **OpenSky OAuth2** client-credentials flow with cached Bearer tokens and exponential 429 backoff.

---

## Tech Stack

| Layer | Technologies |
|---|---|
| **Backend** | Python 3.11 · FastAPI · Uvicorn · SQLAlchemy 2.0 (async) · GeoAlchemy2 · Alembic · aiokafka · Pydantic · httpx · Shapely |
| **Frontend** | React 18 · Vite 5 · CesiumJS / Resium · MapLibre GL · react-map-gl · Recharts · supercluster |
| **Streaming** | Apache Kafka + Zookeeper (Confluent 7.7.0) |
| **Database** | PostgreSQL 16 + PostGIS 3.4 |
| **Ingestion** | Async adapters · SGP4 · OpenSky OAuth2 |
| **ML** | PyTorch (GRU / LSTM / STGCN) · scikit-learn (Isolation Forest) · SGP4 physics & statistical baselines · NumPy · SciPy |
| **Analytics** | PySpark Structured Streaming · Spark SQL · Spark MLlib (KMeans, robust-z) · XGBoost-Spark / GBT |
| **Infrastructure** | Docker Compose · Kustomize Kubernetes manifests · nginx |

---

## Repository Structure

```
backend/      FastAPI service: REST + WebSocket, Kafka bridge, snapshot priming, persistence
frontend/     React + Vite + CesiumJS + MapLibre + Recharts dashboard
ingestion/    Async adapters → Kafka (satellite / aircraft / weather)
streaming/    Reusable Kafka producer/consumer helpers and serializers
ml/           Predictive intelligence: features, models, inference, training, registry
analytics/    PySpark structured-streaming jobs (aggregates, hotspots, anomaly, risk)
database/     PostGIS bootstrap SQL + Alembic migrations
docker/       Per-service Dockerfiles + nginx config
kubernetes/   Kustomize base + overlays
scripts/      Operator helpers (sync_credentials, capture_screenshots)
infrastructure/ nginx + prometheus config
docs/         Architecture, API, operations, ML, phases, validation documentation
docker-compose.yml
```

---

## Data Sources

| Source | Domain | Access |
|---|---|---|
| **CelesTrak** | Satellite TLEs (propagated with SGP4) | keyless |
| **OpenSky Network** | Aircraft ADS-B | OAuth2 client credentials (Bearer token) |
| **Open-Meteo** | Weather observations | keyless |
| **RainViewer** | Weather radar tiles | keyless |

No API keys are hardcoded or requested at runtime — the platform prefers keyless
sources, with OpenSky OAuth2 credentials supplied (when present) via a gitignored
`credentials.json`.

---

## Installation

### Prerequisites

- Docker + Docker Compose
- (For host-side ML training only) Python 3.11

### Setup

```bash
# 1. clone + base env
git clone https://github.com/lucky07-07/geospatial-monitoring-system.git
cd geospatial-monitoring-system
cp .env.example .env

# 2. (recommended) OpenSky OAuth2 — drop your client credentials into
#    credentials.json:  {"clientId":"…","clientSecret":"…"}
python scripts/sync_credentials.py

# 3. bring up the full stack
docker compose up -d --build
```

---

## Running the Services

The full stack starts with a single command:

```bash
docker compose up -d --build
```

Individual services can be controlled by name, e.g.:

```bash
docker compose up -d spark      # start only the Spark analytics container
docker logs -f geo-spark        # follow its job logs
docker compose ps               # container health/status
```

### What's running

| URL | Description |
|---|---|
| `http://localhost:3000` | Mode-switched intelligence dashboard |
| `http://localhost:8000/docs` | Swagger / OpenAPI |
| `http://localhost:8000/api/v1/health` | Aggregate health |
| `http://localhost:8000/api/v1/ml/status` | Per-task model state |
| `ws://localhost:8000/api/v1/ws/{satellite,aircraft,weather,predictions}` | Live WebSocket channels |

### Host-side ML utilities

```bash
python -m ml.training.retrain      # run every trainer + fit Isolation Forest detectors
python -m ml.features.pipeline     # materialise a density snapshot into PostGIS
```

---

## Machine Learning & Analytics

The ML service runs six prediction tasks. Every task ships with a torch-free
physics or statistical **baseline that is always active**; trained model weights
placed in the shared registry volume auto-upgrade inference on the next cycle
without a service restart.

| Task | Architecture present | Active baseline estimator |
|---|---|---|
| Satellite trajectory forecasting | LSTM / GRU | `sgp4-physics-baseline` |
| Orbital congestion forecasting | STGCN | `propagation-baseline` |
| Orbital anomaly detection | Isolation Forest | `robust-zscore-baseline` |
| Aircraft trajectory forecasting | LSTM / GRU | `dead-reckoning-baseline` |
| Airspace congestion forecasting | STGCN | `propagation-baseline` |
| Aircraft anomaly detection | Isolation Forest | `robust-zscore-baseline` |

- **Forecast horizons:** satellite 90-min / 5-min step; aircraft 30-min / 5-min step.
- **Density grids:** 15° lat/lon grid → 288 cells (12 × 24); STGCN uses the symmetric-normalised adjacency `D^-½ (A+I) D^-½`.
- **Stale-telemetry handling:** aircraft whose last fix is older than 180 s are skipped from forecasting.

### Spark jobs

| Job | Engine | Source | Sink |
|---|---|---|---|
| `streaming_aggregates` | Spark SQL | sat / air / wx topics | `analytics.stream_aggregates` |
| `congestion_hotspots` | Spark MLlib · KMeans | sat / air topics | `analytics.congestion_hotspots` |
| `anomaly_scoring` | Spark MLlib · robust-z | aircraft topic | `analytics.anomaly_scores` |
| `risk_xgboost` | XGBoost-Spark / GBT | sat / air topics | `analytics.risk_predictions` |

Each batch also emits a row into `analytics.spark_job_runs` for observability.

---

## Results — Live Validation Snapshot

Captured **2026-05-15 ~10:06 UTC** against the running stack (see
[`docs/validation/live-metrics.md`](docs/validation/live-metrics.md)).

### Aggregate health

```
status: healthy

  database     up   PostgreSQL + PostGIS
  kafka        up   kafka:9092
  websocket    up
  ingestion    up   satellites=126 aircraft=1512 weather=6
  ml.satellite up   forecasts=100  conjunctions=0  anomalies=5    forecaster=sgp4-physics-baseline
  ml.aircraft  up   forecasts=459  conjunctions=0  anomalies=121  forecaster=dead-reckoning-baseline
```

### Prediction documents (latest cycle)

| Domain | Counts | Forecaster |
|---|---|---|
| Satellite (90-min horizon) | satellites 100 · forecasts 100 · conjunctions 0 · anomalies 5 | `sgp4-physics-baseline` |
| Aircraft (30-min horizon) | aircraft 1512 · forecasts 459 · anomalies 121 · on_ground 314 | `dead-reckoning-baseline` |

### ML registry state

```
registry_dir_exists: true
trained_models: 0 / 6
```

All six tasks were running on baselines at snapshot time (as designed) — the deep
architectures are present in code, with weights to be trained against accumulated
history.

---

## Documentation

Comprehensive documentation lives in [`docs/`](docs/README.md):

- [`docs/architecture/`](docs/architecture/) — system topology, Kafka, ML pipeline, frontend, Spark analytics
- [`docs/api/`](docs/api/) — REST endpoints + WebSocket channels
- [`docs/operations/`](docs/operations/) — deployment, troubleshooting, health checks, observability
- [`docs/ml/`](docs/ml/) — models, baselines, features, inference, training, anomaly detection
- [`docs/phases/`](docs/phases/) — what each phase delivered
- [`docs/validation/live-metrics.md`](docs/validation/live-metrics.md) — last operational snapshot

A full IEEE-format project report is included at
[`docs/IEEE_Project_Report.docx`](docs/IEEE_Project_Report.docx).

---

## Verifying a Fresh Stack

```bash
# 1. containers healthy/running
docker compose ps

# 2. aggregate health reports `healthy`
curl http://localhost:8000/api/v1/health | jq .status

# 3. ML cycles publishing predictions
curl http://localhost:8000/api/v1/predictions/satellite | jq '{model, counts}'
curl http://localhost:8000/api/v1/predictions/aircraft  | jq '{model, counts}'

# 4. (optional) capture dashboard screenshots
python scripts/capture_screenshots.py
```

---

## License

Released under the [MIT License](LICENSE).
