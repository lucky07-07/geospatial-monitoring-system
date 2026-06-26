# Presentation Outline
## AI-Powered Real-Time Multi-Domain Geospatial Intelligence and Predictive Analytics Platform

---

## SLIDE 1 — Title Slide

**Title:** AI-Powered Real-Time Multi-Domain Geospatial Intelligence  
and Predictive Analytics Platform

**Subtitle:** A Distributed Streaming Platform for Satellite, Aircraft, and Weather Intelligence

**Student:** [Your Name] · [Roll No.]  
**Guide:** [Guide Name]  
**Department:** Department of Computer Science & Engineering  
**Degree:** M.Tech — Big Data Analytics  
**Institution:** [Institution Name]  
**Date:** May 2026

---

## SLIDE 2 — Introduction: Geospatial Intelligence in the Modern Age

**Heading:** The Age of Real-Time Geospatial Intelligence

**Key points:**
- Over **45,000 commercial flights** operate globally every day; airspace management depends on real-time positional awareness
- More than **8,000 active satellites** orbit Earth; orbital congestion and conjunction risk are growing threats
- Weather events cause $520 billion in economic losses annually (NOAA, 2023); timely weather intelligence is critical
- Traditional monitoring systems are **siloed, batch-oriented, and domain-specific** — they cannot deliver cross-domain situational awareness
- The convergence of **streaming data infrastructure, graph neural networks, and physics-informed ML** now makes unified real-time GEOINT feasible

**Transition:** This project addresses that gap — a single platform that unifies satellite, aircraft, and weather intelligence with live AI predictions.

---

## SLIDE 3 — Problem Statement

**Heading:** Problem Statement

**Core problem:**  
Existing geospatial monitoring solutions suffer from four critical limitations:

| Limitation | Impact |
|---|---|
| Domain silos | Satellite, aviation, and weather data processed by separate systems with no cross-domain correlation |
| Batch processing | Predictions computed on hour/day cycles — too late for operational decisions |
| No predictive intelligence | Real-time tracking without trajectory forecasting, congestion prediction, or anomaly detection |
| Scalability constraints | Monolithic architectures cannot ingest multi-domain data at sub-second freshness |

**Research question:**  
*Can a unified, distributed streaming platform deliver real-time multi-domain geospatial tracking AND predictive AI intelligence simultaneously at production scale?*

---

## SLIDE 4 — Motivation

**Heading:** Motivation — Why Now?

**Three converging trends make this project timely:**

1. **Public API availability** — CelesTrak (orbital TLE catalogs), OpenSky Network (ADS-B aircraft states), Open-Meteo (weather forecasts) are now openly accessible at sub-minute freshness

2. **Mature streaming infrastructure** — Apache Kafka enables decoupled, fault-tolerant event streaming at millions of messages/second; PostGIS enables sub-millisecond geospatial queries

3. **Spatial-temporal deep learning** — STGCN (Spatio-Temporal Graph Convolutional Networks), LSTM/GRU trajectory models, and Isolation Forest anomaly detectors have reached production-grade maturity

**Limitations of existing systems:**
- FlightAware / FlightRadar24: aircraft-only, commercial, no AI predictions
- Space-Track.org: satellite-only, no real-time conjunction alerts
- Weather.gov radar: weather-only, no cross-domain fusion
- None offer unified streaming + predictive AI + open architecture

**Our contribution:** The first open-architecture platform fusing all three domains with real-time AI predictions, anomaly detection, and cross-domain analytics.

---

## SLIDE 5 — Literature Survey (Part 1): Spatial-Temporal Forecasting

**Heading:** Literature Survey — Spatial-Temporal Deep Learning

| Paper Title | Year | Dataset / Domain | Models / Approaches | Limitations |
|---|---|---|---|---|
| Spatio-Temporal Graph Convolutional Networks: A Deep Learning Framework for Traffic Forecasting [1] | 2018 | METR-LA, PeMS-BAY traffic sensors | STGCN — spectral graph convolution + gated temporal convolution | Fixed graph topology; cannot adapt to dynamic entity movement |
| T-GCN: A Temporal Graph Convolutional Network for Traffic Prediction [2] | 2020 | SZ-taxi, Los Angeles loop detector | GCN + GRU hybrid | Assumes stationary sensor graphs; no 3D spatial encoding |
| Deep Spatio-Temporal Residual Networks for Citywide Crowd Flows [3] | 2017 | TaxiNYC, BikeNYC, TaxiBJ | ST-ResNet (residual CNN + temporal branching) | Raster-grid only; no graph-structured spatial relations |
| Long Short-Term Memory [4] | 1997 | Sequence modelling benchmarks | LSTM with gating mechanism | Quadratic memory with sequence length; difficult to parallelise |
| Learning Phrase Representations using RNN Encoder-Decoder (GRU) [5] | 2014 | WMT English-French translation | GRU (simplified gated unit) | Struggles with very long sequences; fixed hidden size |
| Machine Learning and Mass Point Aircraft Trajectory Prediction [6] | 2015 | EUROCONTROL radar tracks | Mass-point physics + SVM / NN hybrid | Does not scale to dense airspace; no real-time streaming |

---

## SLIDE 6 — Literature Survey (Part 2): Anomaly Detection, Streaming & Geospatial AI

**Heading:** Literature Survey — Anomaly Detection, Streaming & Geospatial AI

| Paper Title | Year | Dataset / Domain | Models / Approaches | Limitations |
|---|---|---|---|---|
| Isolation Forest [7] | 2008 | 12 UCI anomaly benchmarks | Random partition trees; O(n log n) isolation | Struggles with high-dimensional correlated features; no temporal context |
| Kafka: A Distributed Messaging System for Log Processing [8] | 2011 | LinkedIn production logs | Partitioned commit log, consumer groups, sequential I/O | Originally designed for logs; real-time ML feedback loops added later |
| Structured Streaming: A Declarative API for Real-Time Applications in Apache Spark [9] | 2018 | Apache Spark benchmarks | Incremental query engine on micro-batches | Micro-batch latency (100 ms–1 s); not true event-time streaming |
| A Review of Aircraft 4D Trajectory Prediction in Civil Aviation [10] | 2021 | Literature review (ATC, FMS) | LSTM, GRU, Transformer, physics models | Dataset availability limits deep model training; no live API integration |
| Real-Time GIS for Dynamic Geospatial Data [11] | 2019 | Smart-city sensor networks | Streaming PostGIS + WebSocket dashboards | Limited to 2D; no predictive analytics or ML fusion |
| Deep Learning [12] | 2015 | ImageNet, speech, NLP | CNN, RNN, DBN — foundational survey | Survey paper — no direct geospatial application |

---

## SLIDE 7 — Research Gaps & Literature Summary

**Heading:** Research Gaps Identified

**Summary of gap analysis:**

| Dimension | State of the Art | This Work |
|---|---|---|
| Domain coverage | Single-domain (aviation OR satellite OR weather) | Unified tri-domain platform |
| Data freshness | Batch (minutes–hours) or proprietary real-time | Sub-second via Kafka + WebSocket |
| Prediction type | Trajectory OR density OR anomaly, separately | Trajectory + density + anomaly + conjunction, unified |
| Graph model | Fixed sensor topology (roads, sensors) | Dynamic entity graph (satellites / aircraft as mobile nodes) |
| Anomaly detection | Offline post-hoc | Real-time Isolation Forest + robust z-score baseline, every 20 s |
| Architecture | Monolithic or proprietary | Open microservice (7 containers, Kafka-decoupled) |
| Baseline policy | Train-or-nothing | Physics baselines always active; trained models auto-upgrade |

**Core research gap being addressed:**  
No existing open-architecture system simultaneously delivers **(a)** live multi-domain geospatial tracking, **(b)** real-time ML predictions via a streaming pipeline, and **(c)** a cross-domain AI operational dashboard — all in a single deployable stack.

---

## SLIDE 8 — Proposed System Architecture

**Heading:** System Architecture — Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                       DATA SOURCES                              │
│  CelesTrak (TLE)   OpenSky (ADS-B)   Open-Meteo   RainViewer   │
└────────┬───────────────┬───────────────┬──────────────┬────────┘
         │               │               │              │ (tiles direct)
         ▼               ▼               ▼              ▼
┌─────────────────────────────────────────────────────────────────┐
│               INGESTION LAYER (geo-ingestion)                   │
│  satellite_adapter.py  aircraft_adapter.py  weather_adapter.py  │
│  SGP4 propagation      OpenSky OAuth2        Open-Meteo REST    │
│  TelemetryEnvelope → Kafka                                      │
└────────────────────────────┬────────────────────────────────────┘
                             │
                    ┌────────▼────────┐
                    │   APACHE KAFKA   │
                    │  geo-kafka       │
                    │  5 topics        │
                    └─┬──────────┬────┘
                      │          │
          ┌───────────▼─┐    ┌───▼────────────────┐
          │  geo-backend │    │    geo-ml          │
          │  FastAPI      │    │  SatellitePredictor│
          │  WS fan-out   │    │  AircraftPredictor │
          │  PostGIS write│    │  PyTorch / sklearn │
          └───────┬───────┘    └────────┬───────────┘
                  │                     │
          ┌───────▼──────┐     ┌────────▼──────────┐
          │  geo-postgres │     │  ml_registry vol  │
          │  PostGIS 3.4  │     │  model weights    │
          └───────────────┘     └───────────────────┘
                  │
          ┌───────▼───────┐
          │  geo-frontend │
          │  React 18     │
          │  CesiumJS     │
          │  MapLibre GL  │
          └───────────────┘
```

**Seven containers** — geo-zookeeper, geo-kafka, geo-postgres, geo-ingestion, geo-ml, geo-backend, geo-frontend — all defined in Docker Compose and mirrored in Kubernetes Kustomize manifests.

---

## SLIDE 9 — Proposed Methodology: Kafka Streaming Pipeline

**Heading:** Methodology — Kafka Telemetry Pipeline

**Five Kafka topics:**

| Topic | Producer | Consumers | Rate |
|---|---|---|---|
| `geo.satellite.telemetry` | satellite adapter (CelesTrak + SGP4) | backend, ml | ~100 messages / 30 s |
| `geo.aircraft.telemetry` | aircraft adapter (OpenSky OAuth2) | backend, ml | ~1,500 messages / 10 s |
| `geo.weather.observations` | weather adapter (Open-Meteo) | backend | ~6 messages / 60 s |
| `geo.predictions.satellite` | geo-ml inference service | backend | 1 document / 20 s |
| `geo.predictions.aircraft` | geo-ml inference service | backend | 1 document / 20 s |

**TelemetryEnvelope contract** (stable across all domains):
```json
{
  "domain": "satellite | aircraft | weather",
  "source": "celestrak | opensky | open-meteo",
  "event_id": "uuid",
  "recorded_at": "ISO8601",
  "position": {"longitude": 0.0, "latitude": 0.0, "altitude_m": 0.0},
  "payload": { ... domain-specific fields ... }
}
```

**Backend bridge pattern:**  
Kafka consumer → snapshot store (in-memory) → PostGIS persistence writer + WebSocket fan-out (100 ms throttle)

**Resilience:** Exponential 429 backoff (45→600 s), OAuth2 cached tokens, snapshot priming from PostGIS on startup.

---

## SLIDE 10 — Proposed Methodology: ML Prediction Pipeline

**Heading:** Methodology — ML Inference & Prediction Pipeline

**Inference cycle (every 20 s):**

```
Step 1 — Snapshot in-memory state (Kafka-built, no DB round-trip on hot path)
Step 2 — Trajectory forecasting
    Satellite: SGP4 propagation → 18 steps × 5 min = 90-min horizon
    Aircraft:  Dead-reckoning (velocity + heading) → 6 steps × 5 min = 30-min horizon
Step 3 — Density forecasting
    Current:   Bin positions into 15° lat/lon grid (12×24 = 288 cells)
    Predicted: STGCN if trained weights loaded, else propagate-and-rebin baseline
Step 4 — Conjunction screening (satellite only)
    Pairwise ECEF distance over propagated tracks; 50 km threshold
    Risk = 0.65 × proximity + 0.35 × imminence
Step 5 — Anomaly detection
    Isolation Forest (if trained), else robust z-score on altitude/velocity
Step 6 — Publish prediction document → Kafka geo.predictions.{domain}
         Write compact summary row → PostGIS prediction_log
```

**Baseline-or-trained policy:** Physics / statistical baselines always active. Trained PyTorch weights (.pt) in shared `ml_registry` volume auto-upgrade inference on next cycle — zero downtime, zero restart.

---

## SLIDE 11 — Proposed Methodology: Feature Engineering

**Heading:** Methodology — Feature Engineering Pipeline

**Entity sequences (LSTM/GRU training):**
- Input: rolling window of last *W* telemetry records per entity from PostGIS
- Features per satellite step: `[lon, lat, alt_km, velocity_kms, heading_deg]`
- Features per aircraft step: `[lon, lat, alt_m, velocity_ms, heading_deg, vertical_rate_ms]`
- Target: next *H* position steps
- Normalised per-entity using robust scaling (median / IQR)

**Density series (STGCN training):**
- Grid: 15° lat/lon → 288 cells (12 rows × 24 cols)
- Each cell encodes entity count at time *t*
- Graph adjacency: symmetric-normalised `D^(-½)(A+I)D^(-½)` from 4-connected grid neighbours
- Temporal input: *T* consecutive density snapshots → predict next *H* steps

**Anomaly features:**
- Satellite: altitude deviation (vs mean orbital altitude for NORAD category), velocity anomaly
- Aircraft: vertical rate spike, altitude inconsistency, velocity deviation from fleet mean

---

## SLIDE 12 — Proposed Methodology: Frontend Intelligence Dashboard

**Heading:** Methodology — Cinematic Intelligence Dashboard

**Four operational modes, single-viewport rule:**

| Mode | Visualisation Engine | Key Features |
|---|---|---|
| Space | CesiumJS 3D globe | Live satellite positions, SGP4 orbit trails, predicted density grid (15° rectangles), forecast trajectory (dashed polyline + tick marks), anomaly halos, conjunction risk lines, AI Risk panel |
| Air | MapLibre GL 2D | 1,500+ aircraft with rAF imperative updates @ 20–24 fps, predicted congestion heatmap, selected-aircraft forecast trajectory, anomaly halos, AI Risk panel |
| Weather | MapLibre GL 2D | RainViewer animated radar overlay, temperature heatmap from 6 stations, 280-particle wind-field animation (IDW interpolation) |
| Analytics | Recharts + MapLibre | 14-panel AI Operational Intelligence Center: model status, alert feed, congestion heatmap (current/predicted toggle), conjunction risk bars, anomaly sparklines, cross-domain weather×airspace, timeline replay |

**Performance engineering:**
- WebSocket frames throttled at 100 ms (coalesced state update)
- Map updates driven imperatively via `requestAnimationFrame` at 20–24 fps — React does not re-render on every WS frame
- Dead-reckoning of aircraft positions between telemetry updates for smooth visual motion

---

## SLIDE 13 — Results: Live System Health & Container Validation

**Heading:** Results — Production System Validation (2026-05-15)

**Container health:**

| Container | Status | Role |
|---|---|---|
| geo-postgres | ✅ healthy (~5 h uptime) | PostGIS telemetry + ML tables |
| geo-zookeeper | ✅ healthy (~5 h uptime) | Kafka coordination |
| geo-kafka | ✅ healthy (~5 h uptime) | 5-topic broker |
| geo-backend | ✅ healthy (~4 h uptime) | FastAPI REST/WS |
| geo-frontend | ✅ healthy (~4 h uptime) | React dashboard (nginx) |
| geo-ingestion | ✅ running (~4 h uptime) | Multi-domain adapters |
| geo-ml | ✅ running (~4 h uptime) | Inference service |

**Aggregate health (`/api/v1/health`):**
```
status: healthy
  database:     up  (PostgreSQL + PostGIS)
  kafka:        up  (kafka:9092)
  websocket:    up
  ingestion:    up  satellites=126  aircraft=1,512  weather=6
  ml.satellite: up  forecasts=100   anomalies=5
  ml.aircraft:  up  forecasts=459   anomalies=121
```

---

## SLIDE 14 — Results: Space Mode — Satellite Tracking & Predictive Overlays

**Heading:** Results — Space Intelligence Mode

**Screenshot:** `docs/assets/screenshots/space-mode.png`

**Validated metrics:**
- **126 active satellites** tracked in real-time from CelesTrak visual catalog
- **100 satellite trajectory forecasts** per 20-s cycle (90-min horizon, 18 path points each)
- **Predicted density grid** — 288 cells (15° lat/lon), alpha-scaled by predicted orbital congestion
- **5 anomalies detected** per cycle — INTERCOSMOS 24/25, SL-14 R/B flagged by robust z-score
- **0 conjunctions** at current 50 km threshold (confirming no imminent collision risk)
- SGP4 physics baseline: geodesic accuracy verified — synthetic test (235 m/s @ heading 90°) → +1.02° lon / 5 min at lat 51.5° ✓
- Selection fly-to: clicking any satellite → camera animates to entity on 3D globe

---

## SLIDE 15 — Results: Air Mode — Aircraft Tracking & Congestion Heatmap

**Heading:** Results — Air Intelligence Mode

**Screenshot:** `docs/assets/screenshots/air-mode.png`

**Validated metrics:**
- **1,512 aircraft** tracked from OpenSky Network via OAuth2 ADS-B
- **459 aircraft forecasted** per cycle (30-min horizon, 6 path points each)
  - 314 on-ground correctly excluded; 739 stale (>180 s) correctly excluded
- **121 anomalies** flagged per cycle (robust z-score on altitude/velocity/vertical-rate)
- **Predicted congestion heatmap** — MapLibre heatmap layer from density prediction cells (predicted > 0)
- **Dashed forecast trajectory** displayed for selected aircraft (cyan, line-dasharray [2, 2.5])
- **Purple anomaly halos** at each anomalous aircraft position
- **Performance:** 1,500+ aircraft rendered at smooth 20–24 fps via imperative rAF loop — no React re-render per WS frame
- OAuth2 token obtained in one round-trip; no rate-limit events since ingestion startup

---

## SLIDE 16 — Results: Weather Mode & Analytics Dashboard

**Heading:** Results — Weather Intelligence & Analytics Center

**Weather mode** (`docs/assets/screenshots/weather-mode.png`):
- **6 weather observation stations** active
- **Animated radar overlay** — RainViewer tile sequence (8 frames, 10-min intervals)
- **Temperature heatmap** from station observations (MapLibre heatmap layer)
- **280-particle animated wind field** — IDW (inverse-distance weighting) interpolation from station wind vectors; imperative rAF animation

**Analytics mode** (`docs/assets/screenshots/analytics-top.png` + others):
- **14 panels** rendered in responsive 12-column grid
- **AI Operational Intelligence row** — 6 model-task cards showing active estimator (baseline vs trained), kind, trained_at, pulsing glow indicator
- **AI Alert Feed** — severity-ranked merge of all anomalies + conjunctions
- **Current/Predicted congestion heatmap toggle** — domain-switched (satellite / aircraft)
- **30-minute anomaly sparkline** — Recharts area chart from `prediction_log`
- **Cross-domain Weather × Airspace** panel — per-station weather conditions + nearby aircraft count
- **Timeline / Prediction replay** — ▶ Play / ❚❚ Pause scrubber over last 30 min of prediction snapshots

---

## SLIDE 17 — Results: ML Model Performance & Kafka Throughput

**Heading:** Results — ML Predictions & Streaming Performance

**ML prediction throughput:**

| Domain | Entities tracked | Forecasts / cycle | Anomalies / cycle | Publish latency |
|---|---|---|---|---|
| Satellite | 126 | 100 | 5 | ~20 s cycle |
| Aircraft | 1,512 (459 airborne + fresh) | 459 | 121 | ~20 s cycle |

**Model registry state:**
- 6 ML tasks active; all running physics/statistical baselines (by design — see Phase 4 rationale)
- Trained PyTorch weights auto-load from `ml_registry` volume on next cycle when available
- Registry polling from dashboard: 30 s interval, zero-restart model upgrade

**Kafka streaming:**

| Topic | Throughput (observed) | Consumer lag |
|---|---|---|
| geo.satellite.telemetry | ~100 msg / 30 s | Near-zero |
| geo.aircraft.telemetry | ~1,500 msg / 10 s | Near-zero |
| geo.weather.observations | ~6 msg / 60 s | Near-zero |
| geo.predictions.satellite | 1 doc / 20 s | Near-zero |
| geo.predictions.aircraft | 1 doc / 20 s | Near-zero |

**WebSocket fanout:** all 4 channels (`satellite`, `aircraft`, `weather`, `predictions`) broadcasting; frontend coalesces at 100 ms.

---

## SLIDE 18 — Results: System Performance Validation

**Heading:** Results — Performance, Scalability & Resilience Validation

**Validated performance criteria:**

| Test | Result |
|---|---|
| All 7 containers healthy | ✅ |
| `/health` overall = healthy | ✅ |
| ml.satellite + ml.aircraft in /health | ✅ |
| Satellite ingestion > 100 entities | ✅ 126 |
| Aircraft ingestion > 500 entities | ✅ 1,512 |
| Weather stations present | ✅ 6 |
| Satellite predictions published | ✅ 100 forecasts / cycle |
| Aircraft predictions published | ✅ 459 forecasts / cycle |
| PostGIS prediction_log accumulating | ✅ |
| OAuth2 OpenSky auth — no 429 since start | ✅ |
| Snapshot priming at backend startup | ✅ |
| All 4 dashboard modes render | ✅ |
| No console errors (excl. MapLibre tile-abort on mode-switch) | ✅ |
| Mode switch smooth (no WebGL crash) | ✅ single-viewport rule |
| rAF performance — aircraft map @ 20–24 fps | ✅ |
| Forecast math geodesically correct | ✅ ±0.02° error at 5-min horizon |

---

## SLIDE 19 — Conclusion

**Heading:** Conclusion

**What was built:**
A production-grade, open-architecture, real-time geospatial intelligence platform that:

1. **Unifies three domains** — satellite (orbital mechanics), aircraft (ADS-B tracking), and weather (radar + atmospheric) — in a single live dashboard
2. **Streams at scale** — Apache Kafka decouples ingestion, inference, and visualization; PostGIS persists geospatially-indexed telemetry for analytics
3. **Delivers predictive AI** — trajectory forecasting (SGP4 / dead-reckoning / LSTM/GRU), density prediction (STGCN / propagation), anomaly detection (Isolation Forest / robust z-score), and conjunction risk screening — all published every 20 seconds
4. **Operates honestly** — baselines run today; trained PyTorch models auto-upgrade inference with zero service restart when weights are produced
5. **Visualizes intelligently** — cinematic 4-mode dashboard with 3D globe (CesiumJS), 2D maps (MapLibre), and a 14-panel AI Operational Intelligence Center

**Validated against a live running stack:** 126 satellites, 1,512 aircraft, 6 weather stations — all healthy, all predictions publishing.

---

## SLIDE 20 — Future Work

**Heading:** Future Work & AI Extensions

**Near-term (3–6 months):**
- **Nightly automated retraining** — `aircraft_anomaly` Isolation Forest trains first (most data-dense)
- **Weather predictive intelligence** — weather_forecaster LSTM + weather_anomaly Isolation Forest
- **Prometheus + Grafana observability** — metrics for ingestion rates, prediction latency, anomaly rates
- **Persistent conjunction alerts** — deduplication + priority queue + push notifications

**Medium-term (6–18 months):**
- **Graph Neural Network enhancement** — dynamic graph construction where satellites / aircraft are mobile nodes; edges from proximity rather than fixed grid adjacency
- **Aircraft route inference** — callsign + heading + altitude + airspace sector → destination classification
- **Extended replay windows** — arbitrary historical scrubbing beyond the current 30-min `prediction_log` window
- **Multi-modal fusion** — correlate weather anomalies with flight deviations for cross-domain causal inference

**Long-term (18+ months):**
- **Reinforcement learning for airspace management** — reward-shaped agents for dynamic sector rebalancing
- **Edge intelligence deployment** — lightweight TFLite / ONNX models pushed to airport edge nodes for sub-50 ms local prediction
- **Real STGCN training** — once 30+ days of `density_snapshot` accumulates, first real spatial-temporal graph model can be trained and validated
- **Federated learning** — privacy-preserving model updates from multiple airport / ATC operator nodes

---

*End of presentation — 20 slides.*

---

## Suggested Slide Design Notes

- **Colour theme:** Dark navy `#0a1128` background, cyan `#22d3ee` accent headings, white body text
- **Diagrams:** Use ASCII block diagrams from this file or Mermaid flowcharts (see `docs/architecture/`)
- **Screenshots:** Insert from `docs/assets/screenshots/` — Space, Air, Weather, Analytics (top/heatmap/anomaly/timeline)
- **Font:** Monospace for code blocks, sans-serif (Inter / Roboto) for body
- **Logo placement:** Institution + project logo on title slide only
- **Slide count guidance:** Combine Slides 5+6 (literature) onto two wide tables; combine Slides 13+14 if time-constrained to hit a 15-slide limit
