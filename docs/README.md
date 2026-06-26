# GEO-INTEL — Documentation Index

A real-time geospatial intelligence platform tracking satellites, aircraft and
weather, with predictive ML (LSTM / GRU / STGCN / Isolation Forest) layered on
top. This `docs/` tree is the canonical written record of the system.

## Quick links

- **[Architecture](architecture/system-architecture.md)** — topology, services, data flow
- **[ML pipeline](architecture/ml-pipeline.md)** — predictive intelligence end-to-end
- **[Kafka topology](architecture/kafka-topology.md)** — topics, producers, consumers
- **[Frontend architecture](architecture/frontend-architecture.md)** — mode router, hooks, predictive overlays
- **[REST API reference](api/rest-endpoints.md)**
- **[WebSocket channels](api/websocket-channels.md)**
- **[ML models & baselines](ml/models.md)** · [feature pipeline](ml/feature-pipeline.md) · [inference](ml/inference.md) · [training](ml/training.md) · [anomaly detection](ml/anomaly-detection.md)
- **[Deployment](operations/deployment.md)** · [troubleshooting](operations/troubleshooting.md) · [health checks](operations/health-checks.md) · [observability](operations/observability.md)
- **Phase summaries** — [1](phases/phase-1-summary.md) · [2](phases/phase-2-summary.md) · [3](phases/phase-3-summary.md) · [4](phases/phase-4-summary.md) · [5](phases/phase-5-summary.md) · [timeline](phases/timeline.md)
- **[Spark analytics architecture](architecture/spark-analytics.md)** — PySpark + MLlib + XGBoost-Spark layer
- **[Spark XGBoost training](ml/spark-xgboost-training.md)** — train/validate workflow, persisted artifacts, frontend exposure
- **[Roadmap](roadmap.md)** — what's next
- **[Live validation summary](validation/live-metrics.md)** — last-captured operational state

## Screenshots

Captured by `scripts/capture_screenshots.py` against the live stack.
Re-run any time to refresh.

| Mode | Image |
| --- | --- |
| Space — 3D globe + predictive overlays | ![space](assets/screenshots/space-mode.png) |
| Air — FlightRadar-style live tracking + AI overlays | ![air](assets/screenshots/air-mode.png) |
| Weather — Animated radar + heatmap + wind field | ![weather](assets/screenshots/weather-mode.png) |
| Analytics — top KPIs + AI Ops Intelligence + Alert feed | ![analytics-top](assets/screenshots/analytics-top.png) |
| Analytics — heatmap (current vs predicted) | ![analytics-heatmap](assets/screenshots/analytics-heatmap.png) |
| Analytics — anomaly analytics + cross-domain | ![analytics-anomaly](assets/screenshots/analytics-anomaly.png) |
| Analytics — timeline / prediction replay | ![analytics-timeline](assets/screenshots/analytics-timeline.png) |

## Project layout

```
backend/    FastAPI service: REST + WebSocket, Kafka bridge, snapshot priming
frontend/   React + Vite + CesiumJS + MapLibre + Recharts
ingestion/  Async adapters → Kafka (CelesTrak, OpenSky OAuth2, Open-Meteo)
streaming/  Reusable Kafka producer/consumer helpers
ml/         Predictive intelligence: features, models, inference, training
analytics/  PySpark structured-streaming jobs (scaffolded)
database/   PostGIS bootstrap SQL + Alembic migrations
docker/     Per-service Dockerfiles + nginx config
kubernetes/ Kustomize manifests
scripts/    Operator helpers (sync_credentials, capture_screenshots, …)
docs/       Everything you are reading
```

## How to read this documentation

If you are **new to the project**, read in this order:

1. [Phase 1 summary](phases/phase-1-summary.md) — infra foundation
2. [System architecture](architecture/system-architecture.md)
3. [Deployment guide](operations/deployment.md)
4. [Phase 4 summary](phases/phase-4-summary.md) — the predictive ML layer

If you are **operating the platform**, jump to:

- [Deployment](operations/deployment.md) · [troubleshooting](operations/troubleshooting.md)
- [Live validation snapshot](validation/live-metrics.md)

If you are **extending the ML layer**, read:

- [ML pipeline overview](architecture/ml-pipeline.md)
- [Models & baselines](ml/models.md)
- [Training workflow](ml/training.md)
