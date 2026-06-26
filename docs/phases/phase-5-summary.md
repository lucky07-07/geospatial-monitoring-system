# Phase 5 Summary — Spark Analytics Layer

## Objective

Bring a real **PySpark Structured Streaming + Spark SQL + Spark MLlib +
XGBoost-Spark** analytics layer into the platform while preserving every
operational system delivered in Phases 1 – 4.

## Headline outcome

A new isolated `geo-spark` service consumes the existing Kafka telemetry
topics, runs four streaming jobs (windowed aggregations, KMeans congestion
hotspots, robust-z anomaly scoring, XGBoost-Spark / GBT risk regression),
writes results to a new `analytics.*` schema in PostGIS, and surfaces them
through new read-only `/api/v1/analytics/*` endpoints. The Analytics
dashboard gains one additive "Spark analytics · streaming" card; every
existing panel, mode, hook and overlay is unchanged.

The geo-ml PyTorch inference service (LSTM / GRU / STGCN / Isolation
Forest) is **not** modified. Spark is the scalable analytics + feature
engineering layer; deep-learning inference stays where it belongs.

## What changed

### New components

- `analytics/runner.py` — unified entrypoint that starts all Spark jobs in
  a single driver JVM.
- `analytics/spark_jobs/common.py` — shared Spark session, Kafka envelope
  schema, PostGIS JDBC sink, and lightweight job-run logger.
- `analytics/spark_jobs/streaming_aggregates.py` — Spark SQL windowed
  counts / averages / distinct-keys per domain.
- `analytics/spark_jobs/congestion_hotspots.py` — `VectorAssembler` +
  `KMeans` clustering for aircraft and satellite domains.
- `analytics/spark_jobs/anomaly_scoring.py` — MAD-based robust-z scoring
  on aircraft altitude + velocity.
- `analytics/spark_jobs/risk_xgboost.py` — `xgboost.spark.SparkXGBRegressor`
  with automatic `GBTRegressor` fallback.
- `database/init/03-analytics.sql` — bootstrap of five `analytics.*`
  PostGIS tables and indexes.
- `docker/spark.Dockerfile` + new `spark` service block in
  `docker-compose.yml` (`geo-spark`).
- `backend/app/api/v1/endpoints/analytics.py` — six read-only endpoints
  under `/api/v1/analytics/*`, each defensive against a missing
  `analytics` schema.
- `frontend/src/hooks/useAnalytics.js` — three polling hooks
  (`useAnalyticsSummary`, `useAnalyticsHotspots`, `useAnalyticsRisk`).
- `docs/architecture/spark-analytics.md` — full architectural write-up.

### Frontend integration

`AnalyticsMode.jsx` gets one additional grid row at the very bottom:
**Spark analytics · streaming**. Three KPI cards (hotspot count, XGB risk
cell count, recent job runs) plus two ranked lists (KMeans top hotspots
and XGBoost risk cells with severity bars). The card uses the existing
`GlassPanel`, `ai-glow`, `risk-list`, `entity-list` styles — there is no
new visual language.

### UI layout / spacing refinements

CSS-only, no redesign:

- Floating panels now respect a `clamp(220px, 22vw, 320px)` width and a
  48 px viewport-edge gutter so they never overlap globe/map content,
  including on 1280 / 1080 px laptop screens.
- Analytics grid gap widened (`14px → 18px`) and a graceful 12-col → 6-col
  → 2-col responsive collapse so panels never clip on narrow viewports.
- Glass headers and bodies get a couple of extra px of padding, headers
  accept wrapping right-hand content, and `tl-controls` (timeline) is now
  flex-wrap so play / scrub / time-stamp never collide.
- MapLibre + Cesium toolbar `z-index` pinned below floating panels so AI
  Risk panel never gets obscured by a map widget.

### Backend additions

The router now mounts the new `analytics` endpoints. No existing endpoint
is touched. The persistence path, ML status endpoint, prediction store,
WebSocket fan-out, ingestion and ML inference services are untouched.

## What did **not** change

- Kafka topology (topics + consumer groups + cadence).
- TelemetryEnvelope contract.
- PostGIS operational schema (`satellite_telemetry`, `aircraft_telemetry`,
  `prediction_log`, `density_snapshot`).
- ML registry `/app/ml/registry`, the inference cycle, and the trained-or-
  baseline policy in geo-ml.
- Frontend mode router, WebSocket hooks, predictive overlays in Space /
  Air / Weather modes, and the existing Analytics rows 1-8.

## Validation checklist

1. `docker compose up -d` — all seven `geo-*` containers (postgres, kafka,
   zookeeper, backend, frontend, ingestion, ml) + the new `geo-spark`
   container come up healthy.
2. `docker logs geo-spark` shows the four streaming queries starting and
   no JDBC errors on first write.
3. `psql … -c "SELECT job, status, rows_processed FROM
   analytics.spark_job_runs ORDER BY finished_at DESC LIMIT 8;"` returns
   rows.
4. `curl http://localhost:8000/api/v1/analytics/summary` returns counts and
   the most recent job runs.
5. `curl …/analytics/hotspots?domain=aircraft` returns KMeans clusters.
6. `curl …/analytics/risk?domain=aircraft` returns predicted-risk cells
   with `model_kind` in `{xgboost-spark, spark-gbt}`.
7. Open the dashboard → Analytics mode — the new "Spark analytics ·
   streaming" card appears at the bottom and updates on a 30 s cadence.
8. Resize the viewport down to 1280 px → confirm no panel collisions in
   Space / Air / Weather modes and no clipping in Analytics.
9. Existing Phase 4 predictive overlays still render in Space and Air
   modes and the Analytics dashboard rows 1–8 remain unchanged.

## Phase 5b — Spark MLlib + XGBoost-Spark training/validation

A lightweight, modular training & validation workflow runs **inside the
geo-spark container** consuming `analytics.stream_aggregates`:

- `analytics/training/risk_target.py` — synthetic continuous risk score.
- `analytics/training/train_xgboost.py` — full Spark MLlib pipeline →
  `xgboost.spark.SparkXGBRegressor` (or `GBTRegressor` fallback).
- `analytics/training/validate_xgboost.py` — reload + re-evaluate.
- `analytics/training/plots.py` — publication-quality PNGs (matplotlib
  Agg, tactical-dark palette).
- New shared `spark_models` docker volume (RW on `geo-spark`, RO on
  `geo-backend`). Holds the saved `PipelineModel`, JSON metrics,
  validation report, feature importance CSV, sample predictions CSV
  and four PNG plots under `analytics/models/`.
- New backend endpoint `GET /api/v1/analytics/risk-model` returning a
  lightweight summary (kind / RMSE / MAE / R² / top features).
- Frontend integration is strictly additive and uses existing UI areas:
  one inline summary band inside the existing **Spark analytics ·
  streaming** card, plus one extra `spark-risk: …` line inside the
  existing **AI Risk · Predictive Intelligence** panel in Space + Air
  modes.

See [`docs/ml/spark-xgboost-training.md`](../ml/spark-xgboost-training.md)
for the full write-up, run commands, and tunable env knobs.

## Operational notes

- The Spark service is the only addition to the platform footprint and is
  fully optional — if disabled, the new `analytics/*` endpoints simply
  return empty lists and the UI card shows "warming up…".
- The Kafka consumer group used by Spark is internal to Spark's
  checkpoint directory (`/tmp/spark-checkpoints` volume) — it cannot
  shift the offsets used by `geo-backend-consumers-ws` or `geo-ml-
  consumers`.
- XGBoost-Spark resolves the JVM/Python bridge automatically; if the
  Python `xgboost.spark` import fails for any reason the job falls back
  to `pyspark.ml.regression.GBTRegressor` without changing the public API.
