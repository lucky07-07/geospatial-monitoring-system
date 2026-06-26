# Phase 4 — Predictive AI Intelligence

Goal: layer an end-to-end predictive ML system onto the Phase-3 platform —
real LSTM / GRU / STGCN / Isolation Forest architectures, with
physics/statistical baselines that work today and trained models that
auto-upgrade tomorrow.

## Delivered

### New top-level module — `ml/`

- `common/` — PostGIS read access, `SpatialGrid` (288-cell graph), file-backed `ModelRegistry`
- `features/` — entity sequences (LSTM training), density series (STGCN training), materialisation pipeline
- `models/`
  - `baselines.py` — SGP4 forecast, analytic conjunction, propagate-and-rebin density, robust-z anomaly, dead-reckoning aircraft forecast, airspace density
  - `lstm_forecaster.py` — real PyTorch `TrajectoryForecaster` (GRU or LSTM)
  - `stgcn.py` — real PyTorch `STGCN` with normalised adjacency
  - `anomaly.py` — sklearn `IsolationForest` wrapper
- `inference/` — `SatellitePredictor`, `AircraftPredictor`, async service
  publishing every ~20 s
- `training/` — `train_lstm.py`, `train_stgcn.py`, `retrain.py` orchestrator
- Owns its own DB tables (`density_snapshot`, `prediction_log`)
- New `geo-ml` container with `ml_registry` shared volume (read-only for
  the backend)

### Backend integration (additive)
- `prediction_store` — latest-doc-per-domain in-memory cache
- Kafka bridge routes `geo.predictions.{satellite,aircraft}` to the store
  and a `predictions` WS channel
- `GET /api/v1/predictions` · `/predictions/satellite` · `/predictions/aircraft`
- `GET /api/v1/predictions/history` — feeds the analytics timeline
- `GET /api/v1/ml/status` — model registry walker for the dashboard
- `/health` extended with `ml.satellite` and `ml.aircraft` components
- **Snapshot priming on startup** from PostGIS — fixed the AIR=0 drops
  during OpenSky 429 windows

### Frontend integration
- `usePredictions(domain)` polls `/predictions/{domain}` every 15 s
- `useMLStatus()` polls `/ml/status` every 30 s
- `usePredictionHistory(domain, minutes)` for the timeline
- **Space mode**: predicted-density Cesium rectangles, dashed forecast
  trajectory + tick points, anomaly halos, ML conjunction lines, AI Risk
  floating panel
- **Air mode**: predicted-congestion MapLibre heatmap, dashed forecast line
  for selected aircraft, purple anomaly halos, AI Risk floating panel,
  Fleet panel extended with AI metric cards
- **Analytics mode (full rewrite)** — see below

### Analytics Mode — AI Operational Intelligence Center
- AI Operational Intelligence row — six task cards (LSTM/GRU/STGCN×2/IF×2)
  showing baseline vs trained, kind, trained_at, pulsing glow when trained
- AI Alert Feed — severity-ranked merge of all anomalies + conjunctions
- Congestion heatmap with **current / predicted** horizon toggle and domain selector
- Conjunction-risk analytics with proportional risk bars
- Anomaly analytics — three counter cards + 30-min sparkline
- Cross-domain Weather × Airspace — per-station weather + nearby-aircraft count
- Timeline / Prediction replay — ▶ Play / ❚❚ Pause scrubber over the last
  30 min of prediction snapshots, with snapshot detail card

### OpenSky OAuth2 authentication
- `scripts/sync_credentials.py` — reads gitignored `credentials.json` and
  upserts `OPENSKY_CLIENT_ID` / `OPENSKY_CLIENT_SECRET` into `.env`
- Aircraft adapter: full OAuth2 client-credentials flow with cached
  Bearer tokens, 30 s refresh buffer, 401 mid-flight retry
- Compose passes credentials via `${OPENSKY_CLIENT_ID:-}` env vars

## Satellite coverage expansion
- `CELESTRAK_GROUP=visual` + `SATELLITE_MAX_COUNT=100` — bumped from 27 to
  ~100 active bright satellites

## Known fixes / design choices that landed during Phase 4

- **"Real arch + baselines" strategy** chosen explicitly: every model has
  its full PyTorch / sklearn implementation, but inference defaults to
  physics/statistical baselines that work today. Trained models
  auto-upgrade inference via the registry — no service restart.
- **Snapshot priming** eliminates the "AIR drops to zero on restart" issue
- **Exponential 429 backoff** + OAuth2 authentication eliminate the
  ingestion-stall failure mode entirely
- **`Rectangle.fromDegrees` for Cesium predicted-density grid** — static
  factory works through vite-plugin-cesium; the `new Cesium.X()` pattern
  does not (gotcha learned in Phase 3.2)

## Validation criteria (all met live)

- ML service publishes both `satellite_prediction_published` (~100 sat /
  cycle) and `aircraft_prediction_published` (~459 aircraft / cycle)
- `/api/v1/predictions/satellite` returns 100 forecasts × 19 path points,
  5 anomalies, 0 conjunctions (50-km threshold is strict)
- `/api/v1/predictions/aircraft` returns 459 forecasts × 7 points, 121
  anomalies, 0 conjunctions, 314 on-ground
- Selection + camera fly-to works on both globe and map
- Forecast math verified geodesically (synthetic test: 235 m/s @ heading
  90° → +1.02° lon every 5 min at lat 51.5° ✓)
- OAuth2 token obtained in one round-trip, immediate `HTTP 200` follow-up
- Analytics dashboard renders 14 panels, AI Ops + Alert Feed + Replay all live
- All four modes mount cleanly, no Phase-4 errors in the console

## Why it matters

Phase 4 turned the platform into a genuine predictive AI system without
ever pretending. The models are real and the baselines are honest. The
operator sees exactly what's running. When real training data accumulates
and the trainers produce weights, the system upgrades itself in-place.

[← Phase 3](phase-3-summary.md) · [Timeline →](timeline.md) · [Roadmap →](../roadmap.md)
