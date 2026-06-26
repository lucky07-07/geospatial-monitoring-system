# Thesis Report Structure
## AI-Powered Real-Time Multi-Domain Geospatial Intelligence and Predictive Analytics Platform

**Target length:** 60–80 pages (excluding appendices)  
**Format:** IEEE/Springer double-column or single-column A4, 11pt, 1-inch margins

---

## Front Matter

- Title page
- Certificate of originality
- Acknowledgements
- Abstract (250–300 words — problem, approach, results, significance)
- Table of contents
- List of figures
- List of tables
- List of abbreviations

---

## Chapter 1 — Introduction (6–8 pages)

### 1.1 Background and Context
- Growth of low-Earth-orbit satellites and commercial aviation density
- The role of weather intelligence in aviation and emergency management
- Emergence of real-time streaming infrastructure and spatial-temporal AI

### 1.2 Problem Statement
- Domain silos in existing geospatial monitoring
- Batch-processing latency mismatch with operational requirements
- Absence of predictive intelligence in open-architecture systems
- The research gap: unified, streaming, predictive, open GEOINT

### 1.3 Objectives
1. Design and implement a unified tri-domain live geospatial tracking platform
2. Integrate Apache Kafka for decoupled, fault-tolerant telemetry streaming
3. Implement real-time ML predictions: trajectory forecasting, density prediction, anomaly detection, and conjunction screening
4. Build a mode-switched AI operational intelligence dashboard
5. Validate the full stack against a live production deployment

### 1.4 Scope
- In scope: satellite (orbital), aircraft (ADS-B), and weather intelligence; Docker microservice deployment; real-time ML inference with physics baselines; React dashboard
- Out of scope: proprietary data licensing; edge deployment; military/classified assets

### 1.5 Contributions
- Enumerated list matching the 3 contributions in the viva Q&A (Q3)

### 1.6 Report Organisation
- One-paragraph outline of subsequent chapters

---

## Chapter 2 — Literature Survey (10–12 pages)

### 2.1 Spatial-Temporal Deep Learning
- Road traffic forecasting as the foundational domain
- STGCN [1], T-GCN [2], DCRNN [4], ASTGCN [5]
- Gap: fixed sensor graphs vs mobile entity graphs

### 2.2 Recurrent Neural Networks for Trajectory Forecasting
- LSTM architecture and gating mechanism [6]
- GRU simplification [7]
- Application to aviation trajectory prediction [8][9]
- Gap: batch-only inference vs streaming publication

### 2.3 Anomaly Detection in Geospatial Streams
- Isolation Forest theory and complexity [10]
- LOF and density-based methods [11]
- Deep autoencoding approaches [12]
- Gap: temporal context in anomaly detection

### 2.4 Streaming Data Infrastructure
- Kafka commit-log architecture [13]
- Spark Structured Streaming [14] and Apache Flink [15]
- Gap: ML feedback loop integration with streaming brokers

### 2.5 Geospatial Data Platforms and Real-Time GIS
- PostGIS spatial extensions and indexing
- Real-time GIS for IoT and smart cities [16]
- Maritime anomaly and route prediction [17] — analogous AIS domain
- Gap: no unified open GEOINT platform

### 2.6 Summary of Research Gaps
- Table: surveyed work × gap dimension (reproduce from `02_literature_survey.md` Section 7)

---

## Chapter 3 — System Design and Architecture (12–15 pages)

### 3.1 Architecture Overview
- 7-container Docker Compose topology diagram (reproduce ASCII from slide 8 + Mermaid from `docs/architecture/system-architecture.md`)
- Service responsibilities table

### 3.2 Data Sources and Ingestion Layer
- CelesTrak TLE catalog: update interval, SGP4 propagation, NORAD catalog groups
- OpenSky Network: ADS-B protocol, OAuth2 client-credentials, entity count and refresh rate
- Open-Meteo: weather forecast API, 6-station coverage
- RainViewer: raster radar tiles, direct-to-browser pattern

### 3.3 TelemetryEnvelope Contract
- Schema definition (reproduce from slide 9)
- Why a canonical envelope matters for fan-out consumers

### 3.4 Kafka Streaming Pipeline
- 5-topic topology and their producers/consumers (table from slide 9)
- Consumer group design: backend vs ML independent consumption
- Offset management (`auto_offset_reset=earliest`)
- Resilience: 429 exponential backoff, OAuth2 token caching, snapshot priming

### 3.5 PostGIS Data Model
- `satellite_telemetry`, `aircraft_telemetry`, `weather_observations` tables
- `density_snapshot` and `prediction_log` ML-owned tables
- GiST spatial index usage for range queries
- Snapshot priming mechanism

### 3.6 FastAPI Backend Service
- Async architecture (Python 3.11, asyncpg, aiokafka)
- WebSocket channels and 100 ms coalescing
- Prediction store (in-memory latest-doc-per-domain cache)
- REST endpoint inventory (`/health`, `/latest`, `/predictions/*`, `/ml/status`, `/streams`)

### 3.7 Frontend Architecture
- Mode-router pattern (`App.jsx`)
- Single-viewport rule and WebGL context management
- Custom hooks inventory (table from `docs/architecture/frontend-architecture.md`)
- Predictive overlay design per mode

---

## Chapter 4 — ML Pipeline and Predictive Intelligence (14–16 pages)

### 4.1 ML Module Architecture
- Module layout: `ml/{common,features,models,inference,training}`
- ModelRegistry and file-backed weight management
- Baseline-or-trained policy (reproduce rationale from slide 10 + viva Q12)

### 4.2 Feature Engineering
#### 4.2.1 Entity Sequences (LSTM/GRU)
- Rolling window design, feature vectors per domain, robust normalisation

#### 4.2.2 Density Grid (STGCN)
- 15° lat/lon grid → 288 cells (12 × 24)
- Symmetric-normalised adjacency `D^(-½)(A+I)D^(-½)`
- Density series materialisation into `density_snapshot`

#### 4.2.3 Anomaly Features
- Satellite: altitude deviation, velocity anomaly
- Aircraft: vertical rate, altitude inconsistency, velocity deviation

### 4.3 Model Architectures
#### 4.3.1 Trajectory Forecaster (LSTM / GRU)
- `TrajectoryForecaster` architecture: input projection → stacked GRU/LSTM → output projection
- Hyperparameters: hidden size, layers, dropout, sequence length, horizon steps

#### 4.3.2 Spatial-Temporal Graph Convolutional Network (STGCN)
- Layer design: spatial GCN + temporal gated convolution
- Graph adjacency construction for the lat/lon grid
- Why this architecture for satellite/aircraft density

#### 4.3.3 Isolation Forest Anomaly Detector
- sklearn wrapper in `ml/models/anomaly.py`
- Contamination parameter, feature scaling
- Robust z-score baseline description

### 4.4 Physics and Statistical Baselines
- SGP4 propagation: TLE → ECEF → lat/lon/alt (satellite forecasting)
- Dead-reckoning: velocity + heading → great-circle forward (aircraft forecasting)
- Propagate-and-rebin: baseline for density prediction
- Robust z-score: baseline for anomaly detection
- Analytic conjunction screening: pairwise ECEF distance, risk formula (reproduce from viva Q23)

### 4.5 Inference Service
- 20-second cycle breakdown (reproduce 6-step table from slide 10)
- Prediction document output schema (reproduce JSON from `docs/architecture/ml-pipeline.md`)
- Lazy torch import and zero-downtime model upgrade

### 4.6 Training Workflow
- Offline training via `python -m ml.training.retrain`
- LSTM training: sequence windowing, loss (MSE), optimiser (Adam)
- STGCN training: density series, adjacency generation, loss
- Registry write path and hot-swap mechanism

---

## Chapter 5 — Frontend Intelligence Dashboard (8–10 pages)

### 5.1 Design Philosophy
- Cinematic glassmorphism dark theme
- Mode-switched single-viewport architecture
- Live-data pattern: prime from `/latest` → update via WebSocket

### 5.2 Space Intelligence Mode (CesiumJS 3D Globe)
- Live satellite rendering with CesiumJS Entities API
- Predicted density grid: `Rectangle.fromDegrees` per 288 cells, alpha-scaled
- Forecast trajectory: `PolylineGraphics` + `PointGraphics` tick markers
- Anomaly halos and conjunction risk lines
- AI Risk floating panel

### 5.3 Air Intelligence Mode (MapLibre GL)
- 1,500+ aircraft at 20–24 fps: imperative rAF update pattern (detail from viva Q15)
- Predicted congestion heatmap layer
- Forecast trajectory: dashed cyan line for selected aircraft
- Purple anomaly halos
- Performance benchmarks

### 5.4 Weather Intelligence Mode
- RainViewer animated radar tile sequence (8 frames)
- Temperature heatmap from station observations
- 280-particle wind field: IDW interpolation + imperative rAF animation

### 5.5 AI Analytics Mode (14-Panel Intelligence Center)
- Full 12-column grid layout description
- AI Operational Intelligence row: 6 model-task cards
- AI Alert Feed: severity-ranked anomaly + conjunction merge
- Congestion heatmap: current/predicted toggle
- Anomaly sparkline and 30-minute timeline
- Cross-domain Weather × Airspace panel
- Prediction replay scrubber

---

## Chapter 6 — Results and Evaluation (10–12 pages)

### 6.1 Experimental Setup
- Host environment (specs, OS)
- Docker Compose deployment procedure
- Data sources and observation window

### 6.2 System Health Validation
- Container health table (reproduce from slide 13)
- `/health` response (reproduce from live-metrics.md)

### 6.3 Ingestion and Telemetry Validation
- Satellite count: 126 (with catalog group justification)
- Aircraft count: 1,512 (time-of-day note)
- Weather stations: 6
- Kafka topic throughput table (reproduce from slide 17)

### 6.4 ML Prediction Validation
- Satellite prediction document: 100 forecasts × 19 path points, 5 anomalies
- Aircraft prediction document: 459 forecasts × 7 points, 121 anomalies, 314 on-ground
- Forecast math geodesic verification: synthetic test result (+1.02° lon / 5 min at 51.5° lat)
- Model registry state: 6/6 tasks on baselines (by design)

### 6.5 Frontend Performance Validation
- Air Mode fps measurement at 1,500+ aircraft
- Mode switch latency (no WebGL crash)
- WebSocket coalescing verification
- Screenshot evidence: 4 modes × 4 screens (include from `docs/assets/screenshots/`)

### 6.6 Resilience Validation
- OpenSky 429 scenario: no events since ingestion start with OAuth2
- Snapshot priming: backend startup log evidence
- Zookeeper / Kafka restart recovery

### 6.7 Validation Summary Table
- Reproduce full checklist from `docs/validation/live-metrics.md`

---

## Chapter 7 — Conclusion and Future Work (4–5 pages)

### 7.1 Summary of Achievements
- Enumerating the 5 bullet contributions (reproduce from slide 19)
- Emphasise: validated against a live production stack, not just code generation

### 7.2 Limitations
- All ML tasks on physics/statistical baselines — no trained deep-model evaluation yet
- Single-node Kafka broker limits horizontal scale
- Weather predictions not yet integrated
- No Prometheus/Grafana observability layer

### 7.3 Future Work
- Near-term: nightly retraining, weather_forecaster LSTM, Prometheus observability
- Medium-term: dynamic entity graph STGCN, aircraft route inference, extended replay
- Long-term: RL for airspace management, edge intelligence, federated learning, real STGCN training after 30-day data accumulation

### 7.4 Closing Remarks
- Platform represents a production-grade, honest, open-architecture GEOINT system
- Designed to evolve: baselines work today, deep models upgrade automatically tomorrow
- Roadmap at `docs/roadmap.md` for continuation

---

## References

IEEE numbered citation list — reproduce from `02_literature_survey.md` Section 8, plus any additional citations added in the body.

---

## Appendices

### Appendix A — API Reference
Summarise REST endpoints from `docs/api/rest-endpoints.md`

### Appendix B — WebSocket Channel Reference
From `docs/api/websocket-channels.md`

### Appendix C — Docker Compose Service Configuration
Abbreviated service definitions (volumes, environment, health checks)

### Appendix D — ML Model Hyperparameters
Table of all configurable parameters in `ml/models/`

### Appendix E — Screenshot Gallery
Full-resolution screenshots of all 4 modes + analytics sub-panels

### Appendix F — Kafka Topic Schemas
TelemetryEnvelope + prediction document JSON schemas

---

## Writing Guidance

| Chapter | Tone | Emphasis |
|---|---|---|
| 1 — Introduction | Broad, motivational | Why the problem matters operationally |
| 2 — Literature | Critical, analytical | What is missing from each surveyed work |
| 3 — Architecture | Technical, precise | Justify every design decision |
| 4 — ML Pipeline | Mathematical, detailed | Be explicit about all model formulae |
| 5 — Frontend | Implementation-focused | Justify the performance engineering choices |
| 6 — Results | Evidence-based, objective | Live numbers, screenshots, test outputs |
| 7 — Conclusion | Honest, forward-looking | Distinguish what works now vs what is in the roadmap |

**Figures to include:** system topology (Mermaid), Kafka data flow, ML inference cycle, STGCN grid diagram, screenshot for each mode, prediction document schema, Kafka throughput chart, anomaly score distribution, container health dashboard.

**Style notes:**
- Cite every factual claim about STGCN/LSTM/Isolation Forest with the corresponding IEEE reference
- When stating live operational metrics, note the capture timestamp (2026-05-15 ~10:06 UTC)
- Distinguish baselines from trained models clearly — never imply trained PyTorch weights were evaluated in this submission
- For the Abstract, the phrase "validated against a live production stack" is the most important single sentence
