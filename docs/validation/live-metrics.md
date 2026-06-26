# Live Validation Snapshot

Captured on **2026-05-15 ~10:06 UTC** against the running stack — the same
state these documentation screenshots were taken from.

The raw snapshot is in [`_snapshot.txt`](_snapshot.txt) (raw JSON dumps of
`/health`, `/ml/status`, `/predictions/*` and `/streams`).

## Container state

| Container | Status | Uptime |
|---|---|---|
| `geo-postgres` | healthy | ~5 h |
| `geo-zookeeper` | healthy | ~5 h |
| `geo-kafka` | healthy | ~5 h |
| `geo-backend` | healthy | ~4 h |
| `geo-frontend` | healthy | ~4 h |
| `geo-ingestion` | running | ~4 h |
| `geo-ml` | running | ~4 h |

All seven services healthy / running.

## Aggregate health

```
status: healthy

  database     up   PostgreSQL + PostGIS
  kafka        up   kafka:9092
  websocket    up   (channel count varies)
  ingestion    up   satellites=126 aircraft=1512 weather=6
  ml.satellite up   forecasts=100  conjunctions=0  anomalies=5
                    forecaster=sgp4-physics-baseline
  ml.aircraft  up   forecasts=459  conjunctions=0  anomalies=121
                    forecaster=dead-reckoning-baseline
```

## ML registry state

```
registry_dir_exists: true
trained_models: 0 / 6
```

All six tasks running on baselines (as designed — see Phase 4 summary).
Architectures present in code; weights not yet trained against accumulated
history.

| Task | Active estimator |
|---|---|
| Satellite trajectory forecasting | sgp4-physics-baseline |
| Orbital congestion forecasting | propagation-baseline |
| Orbital anomaly detection | robust-zscore-baseline |
| Aircraft trajectory forecasting | dead-reckoning-baseline |
| Airspace congestion forecasting | propagation-baseline |
| Aircraft anomaly detection | robust-zscore-baseline |

## Prediction documents (latest cycle)

### Satellite (90-min horizon, 5-min step)

```
counts: { satellites: 100, forecasts: 100, conjunctions: 0, anomalies: 5 }
models: { forecaster: sgp4-physics-baseline,
          density:    propagation-baseline,
          anomaly:    robust-zscore-baseline,
          conjunction:analytic-screening }
```

### Aircraft (30-min horizon, 5-min step)

```
counts: { aircraft: 1512, forecasts: 459, anomalies: 121, on_ground: 314 }
models: { forecaster: dead-reckoning-baseline,
          density:    propagation-baseline,
          anomaly:    robust-zscore-baseline }
```

The `forecasts: 459` (vs 1,198 airborne after subtracting on_ground from
total) reflects the staleness filter — aircraft whose last telemetry is
older than 180 s are correctly skipped from forecasting.

## Kafka topology in use

```json
[
  {"domain":"satellite","topic":"geo.satellite.telemetry"},
  {"domain":"aircraft", "topic":"geo.aircraft.telemetry"},
  {"domain":"weather",  "topic":"geo.weather.observations"}
]
```

Plus the prediction topics:
- `geo.predictions.satellite`
- `geo.predictions.aircraft`

## Validation criteria

| Item | Result |
|---|---|
| All 7 containers healthy/running | ✅ |
| `/health` overall == healthy | ✅ |
| `/health` lists ml.satellite + ml.aircraft components | ✅ |
| Ingestion accumulating aircraft (>500) | ✅ 1,512 |
| Ingestion accumulating satellites (~100) | ✅ 126 |
| Weather observations present (6 stations) | ✅ |
| Satellite predictions published | ✅ 100 forecasts / cycle |
| Aircraft predictions published | ✅ 459 forecasts / cycle |
| ML registry mounted (read-only on backend) | ✅ `registry_dir_exists: true` |
| OAuth2 OpenSky auth active | ✅ no `opensky_rate_limited` since ingestion start |
| Snapshot priming logged at backend startup | ✅ (see backend logs) |
| All four dashboard modes screenshot correctly | ✅ see [assets/screenshots/](../assets/screenshots/) |

## Screenshots (this state)

| Mode | File | Notes |
|---|---|---|
| Space | `space-mode.png` | 126 sats, predicted density grid + 4 anomalies (INTERCOSMOS 24/25, SL-14 R/B) |
| Air | `air-mode.png` | 1,500 aircraft, congestion heatmap, anomaly halos |
| Weather | `weather-mode.png` | 6 stations, radar tiles, animated wind field |
| Analytics top | `analytics-top.png` | KPIs + AI Ops Intelligence + Alert Feed |
| Analytics heatmap | `analytics-heatmap.png` | Current/predicted toggle + heatmap |
| Analytics anomaly | `analytics-anomaly.png` | 30-min anomaly sparkline + counters |
| Analytics timeline | `analytics-timeline.png` | Cross-domain panel + replay slider |

To refresh against the current live state: `python scripts/capture_screenshots.py`.
