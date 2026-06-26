# REST API Reference

Base URL: `http://localhost:8000/api/v1`
OpenAPI / Swagger UI: `http://localhost:8000/docs`

All endpoints return `application/json`. Successful responses use `200 OK`;
predictions return `503 Service Unavailable` until the ML service warms up.

## Health & meta

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Aggregate health report (DB, Kafka, WS, ingestion, ml.*) |
| GET | `/healthz` | Lightweight liveness probe |
| GET | `/readyz` | Readiness probe (DB only) |
| GET | `/` (root) | API metadata |

### Example `/health` body

```json
{
  "status": "healthy",
  "version": "0.1.0",
  "environment": "development",
  "timestamp": "2026-05-15T10:06:06Z",
  "components": [
    {"name": "database",     "status": "up", "detail": "PostgreSQL + PostGIS"},
    {"name": "kafka",        "status": "up", "detail": "kafka:9092"},
    {"name": "websocket",    "status": "up", "detail": "channels: 0"},
    {"name": "ingestion",    "status": "up", "detail": "satellites=126 aircraft=1512 weather=6"},
    {"name": "ml.satellite", "status": "up", "detail": "forecasts=100 conjunctions=0 anomalies=5 forecaster=sgp4-physics-baseline"},
    {"name": "ml.aircraft",  "status": "up", "detail": "forecasts=459 conjunctions=0 anomalies=121 forecaster=dead-reckoning-baseline"}
  ]
}
```

## Telemetry — current state

| Method | Path | Notes |
|---|---|---|
| GET | `/satellites` | Persisted satellite registry (DB-backed, no live state) |
| GET | `/satellites/latest?limit=N` | In-memory snapshot — latest envelope per satellite |
| GET | `/aircraft` | Persisted aircraft registry |
| GET | `/aircraft/latest?limit=N` | Latest envelope per aircraft |
| GET | `/weather/stations` | Persisted station registry |
| GET | `/weather/latest?limit=N` | Latest observation per station |

`/latest` is the primary endpoint the frontend hits to **prime** before
opening the WS — it is also primed on backend startup from the last 2 h of
PostGIS history (Phase 4 stale-recovery fix).

## Streams (publishing utility)

| Method | Path | Description |
|---|---|---|
| GET | `/streams` | List configured Kafka topics by domain |
| POST | `/streams/publish` | Publish a `TelemetryEnvelope` to its Kafka topic (used by tests + the synthetic-data path) |

### `POST /streams/publish` body

```json
{
  "domain": "aircraft",
  "source": "synthetic-test",
  "event_id": "TEST-AA01",
  "recorded_at": "2026-05-15T10:00:00Z",
  "position": {"longitude": -0.5, "latitude": 51.5, "altitude_m": 11000},
  "payload": {
    "icao24": "TEST-AA01", "callsign": "TEST-AA01",
    "origin_country": "Test", "velocity_ms": 235,
    "heading_deg": 90, "on_ground": false
  }
}
```

## Predictions

| Method | Path | Description |
|---|---|---|
| GET | `/predictions` | Per-domain summary (model labels + counts + freshness) |
| GET | `/predictions/satellite` | Full satellite prediction document |
| GET | `/predictions/aircraft` | Full aircraft prediction document |
| GET | `/predictions/history?domain=&minutes=&limit=` | Compact prediction summaries for the analytics timeline (oldest → newest) |

### Document shape — satellite

```jsonc
{
  "domain": "satellite",
  "generated_at": "2026-05-15T10:05:53Z",
  "horizon_minutes": 90,
  "step_minutes": 5,
  "model": {
    "forecaster":  "sgp4-physics-baseline",
    "density":     "propagation-baseline",
    "anomaly":     "robust-zscore-baseline",
    "conjunction": "analytic-screening"
  },
  "counts":       { "satellites": 100, "forecasts": 100, "conjunctions": 0, "anomalies": 5 },
  "forecasts":    [ /* 100 entries, each with 19-step path */ ],
  "conjunctions": [ /* sorted by risk, up to 30 */ ],
  "density":      { "resolution_deg": 15, "n_rows": 12, "n_cols": 24,
                    "cells": [ /* non-empty cells */ ],
                    "peak_current": 3, "peak_predicted": 3 },
  "anomalies":    [ /* sorted by score, up to 20 */ ]
}
```

Aircraft has the same shape with `icao24`/`callsign` keys, `alt_m` /
`velocity_ms` in the path, no `conjunctions`, and a `counts.on_ground`
field.

## ML status

| Method | Path | Description |
|---|---|---|
| GET | `/ml/status` | Per-task model state — see below |

### Response shape

```jsonc
{
  "registry_dir": "/app/ml/registry",
  "registry_dir_exists": true,
  "checked_at": "2026-05-15T10:06:06Z",
  "trained_models": 0,
  "total_tasks": 6,
  "tasks": [
    {
      "key": "satellite_forecaster",
      "task": "Satellite trajectory forecasting",
      "domain": "satellite",
      "kind": "lstm-trajectory-forecaster",   // architecture
      "active_model": "sgp4-physics-baseline", // what's running
      "baseline": "sgp4-physics-baseline",
      "trained": false,
      "trained_at": null,
      "metrics": {}
    },
    /* 5 more tasks: satellite_density_stgcn, satellite_anomaly,
       aircraft_forecaster, aircraft_density_stgcn, aircraft_anomaly */
  ],
  "live": {
    "satellite": { "generated_at": …, "received_at": …, "counts": {…}, "model": {…} },
    "aircraft":  { … }
  }
}
```

When `python -m ml.training.retrain` writes weights to the shared registry
volume, `trained: true` flips on the next 30 s poll without any restart.

## CORS

`CORS_ORIGINS` is a JSON-array string in the backend env, e.g.:

```
CORS_ORIGINS=["http://localhost:3000","http://localhost:5173","http://localhost"]
```

(This shape is mandatory; the legacy comma-string format is parsed but
deprecated — see CLAUDE.md "Known fixes".)
