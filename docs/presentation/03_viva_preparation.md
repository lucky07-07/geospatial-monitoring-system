# Viva Preparation — Q&A Bank
## AI-Powered Real-Time Multi-Domain Geospatial Intelligence Platform

---

> Format: **Q —** question an examiner would ask.  **A —** model answer.

---

## SECTION 1 — Problem & Motivation

**Q1. Why did you choose geospatial intelligence as your project domain?**

A: Geospatial intelligence is a high-value domain where the gap between what is operationally needed and what existing open systems provide is very large. Commercial flight tracking, orbital conjunction risk, and weather routing are safety-critical but current solutions are either siloed (one domain only), batch-oriented (minutes to hours old), or proprietary. The convergence of open public APIs (CelesTrak, OpenSky Network, Open-Meteo), mature streaming infrastructure (Kafka), and spatial-temporal deep learning (STGCN, LSTM/GRU) made it the right moment to build an open, unified, real-time system.

---

**Q2. What is the difference between GIS and GEOINT?**

A: GIS (Geographic Information System) refers broadly to systems for capturing, storing, querying, and visualising geospatial data — typically static or slowly changing maps. GEOINT (Geospatial Intelligence) is the *analysis* and *prediction* layer built on top of that data to produce actionable intelligence — trajectory forecasts, anomaly alerts, conjunction warnings, congestion predictions. Our system is GEOINT: it ingests live data, runs ML inference, and surfaces operational insights in real time, not just a map of where things are.

---

**Q3. What is the key research contribution of this project?**

A: Three contributions:
1. **Unified tri-domain streaming architecture** — first open-architecture system to fuse satellite, aircraft, and weather telemetry through a single Kafka pipeline and PostGIS store.
2. **Baseline-or-trained inference policy** — a novel deployment approach where physics/statistical baselines run immediately, and trained PyTorch models auto-upgrade inference from a shared volume with no service restart.
3. **AI Operational Intelligence Center** — a mode-switched, cinematic dashboard that surfaces model status, severity-ranked alerts, congestion forecasts, anomaly sparklines, and cross-domain analytics in a single view.

---

## SECTION 2 — Architecture & Infrastructure

**Q4. Why Kafka? Why not a direct REST push from ingestion to the backend?**

A: Kafka provides four properties not available with direct REST:
1. **Decoupling** — ingestion can restart independently of the backend; messages are retained on the broker.
2. **Replay** — the backend can re-consume from `earliest` offset after a crash (configured with `auto_offset_reset=earliest`).
3. **Fan-out** — both the backend *and* the ML service consume the same telemetry topic independently, with separate consumer groups, without any coordination.
4. **Backpressure** — Kafka absorbs bursts (e.g., 1,500 aircraft in a single ingestion cycle) and lets consumers process at their own pace.
A direct REST push would couple producers to consumers, lose messages on crash, and force the ML service to implement its own API endpoint.

---

**Q5. Explain the TelemetryEnvelope contract and why it matters.**

A: The `TelemetryEnvelope` is a Pydantic model that wraps every message regardless of domain:
```
domain | source | event_id | recorded_at | position{lon,lat,alt_m} | payload{}
```
It matters because all three adapters, the backend consumer, the ML consumer, and the frontend data model key off the same fields for routing and identity. When the aircraft adapter changes its internal format, only `payload` changes — the envelope structure is stable, so nothing downstream breaks. It is the contract that lets seven independently-developed services talk to each other.

---

**Q6. How does the snapshot priming mechanism work, and why was it necessary?**

A: On backend startup, `snapshot_priming.py` queries PostGIS for the last 2 hours of telemetry per domain and loads it into the in-memory snapshot store before the REST API begins serving. Without this, the `/latest` endpoints would return zero entities immediately after a restart — even if thousands of records were in the database — because the snapshot store is built from live Kafka consumption, which takes time to catch up. The fix was discovered when OpenSky 429 windows were causing ingestion restarts; the backend would restart, the snapshot would be empty, and the frontend would show 0 aircraft. Priming from PostGIS solved this cold-start problem entirely.

---

**Q7. Why is there a single-viewport rule in the frontend?**

A: Both CesiumJS (3D globe) and MapLibre GL (2D map) use WebGL — the GPU's rendering context. Most browsers allow only a limited number of simultaneous WebGL contexts, and mounting both at the same time risks context loss, visual glitches, or browser crashes. The single-viewport rule ensures only the active mode's visualisation library holds a WebGL context at any time. When the user switches modes, the previous mode's component unmounts, releasing its context before the new one initialises.

---

**Q8. Describe the Docker Compose service topology.**

A: Seven containers:
1. `geo-zookeeper` — Kafka coordination (health checked via `srvr | nc localhost 2181`)
2. `geo-kafka` — single-broker, single-node Kafka (Confluent 7.7); 5 topics
3. `geo-postgres` — PostgreSQL 16 + PostGIS 3.4; telemetry history + ML feature tables
4. `geo-ingestion` — satellite (CelesTrak + SGP4), aircraft (OpenSky OAuth2), weather (Open-Meteo) adapters
5. `geo-ml` — SatellitePredictor + AircraftPredictor; publishes prediction documents every 20 s
6. `geo-backend` — FastAPI: REST + WebSocket, Kafka bridge, snapshot priming; reads `ml_registry` volume (read-only)
7. `geo-frontend` — nginx serving the Vite React production build; proxies `/api/` and `/ws/` to backend

The `ml_registry` Docker named volume is shared between `geo-ml` (read-write) and `geo-backend` (read-only), enabling hot model swapping.

---

## SECTION 3 — Machine Learning

**Q9. Explain the STGCN architecture. How does it apply to geospatial density forecasting?**

A: Spatio-Temporal Graph Convolutional Networks (STGCN, Yu et al. 2018) stack blocks of:
- **Spatial layer** — graph convolution using ChebNet or symmetric-normalised adjacency `D^(-½)(A+I)D^(-½)` to propagate density information between neighbouring grid cells
- **Temporal layer** — gated 1D convolution (not RNN) for efficient sequential processing

In our application, the 15° lat/lon grid forms a 288-node graph (12 rows × 24 columns). Each node's feature is the count of satellites or aircraft in that cell. The adjacency connects each cell to its four cardinal neighbours. The STGCN learns how density flows between cells over time — for example, a westbound aircraft congestion pattern that propagates west-to-east. When trained weights are not available, the propagation-baseline (SGP4 forward-propagate all satellites 30 min, rebin into grid) provides a physics-grounded fallback.

---

**Q10. Why did you choose GRU over LSTM for trajectory forecasting?**

A: GRU (Cho et al. 2014) has two gates (reset, update) versus LSTM's three (input, forget, output). In practice on trajectory data:
- GRU trains faster with fewer parameters
- On 5–30 minute horizons with 5-minute step sequences (6–18 steps), GRU achieves comparable accuracy to LSTM
- The simpler gate structure is less prone to overfitting on the relatively short sequences produced by the rolling ingestion window

The `lstm_forecaster.py` model is configurable (`cell_type ∈ {gru, lstm}`) so the choice can be revisited once real training data accumulates. For the physics baseline (dead-reckoning, SGP4), no recurrent model is needed at all — accuracy is analytically guaranteed by orbital mechanics.

---

**Q11. How does the Isolation Forest detect anomalies?**

A: Isolation Forest (Liu et al. 2008) works by randomly partitioning the feature space using isolation trees. An anomaly is a point that can be isolated (separated from the rest) with fewer partitions — it has a shorter average path length across the ensemble of trees. The anomaly score is `2^(-E[h(x)] / c(n))` where `E[h(x)]` is the average path length and `c(n)` is the expected path length for a sample of size `n`.

In our system, features are altitude deviation from fleet mean, velocity deviation, and vertical rate. Anomalous aircraft are those with unusual altitude climbs, velocity spikes, or erratic vertical rates that would be difficult to isolate with a normal z-score alone. The robust z-score baseline (median ± 2.5 × MAD) runs when no trained model is present.

---

**Q12. What is the "baseline-or-trained policy" and why is it architecturally significant?**

A: Most production ML systems require a trained model to be present before inference can begin — the system doesn't work at all without weights. Our policy inverts this:

1. **Always-on baselines** — physics (SGP4 propagation, dead-reckoning) and statistical (robust z-score) baselines run immediately from day one. They are correct, deterministic, and operationally useful.
2. **Lazy weight loading** — on each inference cycle, the predictor checks the `ml_registry` volume for a `.pt` weights file. If found, it imports `torch` (lazy import — not at startup) and loads the trained model.
3. **Zero-downtime upgrade** — a trainer writing new weights to the registry causes the next inference cycle to auto-upgrade. The `model` block in the published prediction document flips from e.g. `sgp4-physics-baseline` to `gru-lstm-v1`. No service restart, no deployment pipeline.

This design is significant because it separates the operational concern (keep predictions flowing) from the research concern (improve model quality over time).

---

**Q13. How many satellites and aircraft does your system track? Are these live numbers?**

A: Yes — all numbers are from the live system validated on 2026-05-15:
- **126 satellites** from CelesTrak's visual catalog (bright, easily-trackable satellites including ISS)
- **1,512 aircraft** from OpenSky Network's ADS-B global feed
- **6 weather stations** from Open-Meteo's open forecast API

These numbers are live during the captured validation window. Aircraft counts vary by time of day (aviation traffic peaks). Satellite counts depend on the CelesTrak group selected — we use `SATELLITE_MAX_COUNT=100` for the inference cycle but ingest up to 126 from the catalog.

---

**Q14. What is SGP4 and why use it for satellite trajectory forecasting?**

A: SGP4 (Simplified General Perturbations model 4) is the standard analytic propagator for Earth-orbiting satellites published by NORAD. It takes a TLE (Two-Line Element set) — a compact representation of an orbital state — and propagates the satellite's position/velocity forward in time using a simplified model of Earth's gravity, atmospheric drag, and solar radiation pressure.

We use it because:
1. It is analytically exact for the purposes of trajectory forecasting at 5–90 minute horizons
2. It requires no training data — orbital mechanics are deterministic
3. CelesTrak publishes fresh TLEs every few hours, so our SGP4 baseline uses the current orbital state
4. The `sgp4` Python library implements it directly; no GPU or training pipeline needed

A neural network would only outperform SGP4 if it could model perturbations SGP4 doesn't capture (e.g., atmospheric drag anomalies) — which requires months of telemetry to train on.

---

## SECTION 4 — Frontend & Visualisation

**Q15. How do you render 1,500 aircraft at smooth frame rates in the browser?**

A: Three techniques:
1. **WebSocket throttling** — the `useLiveTelemetry` hook coalesces WS frames to a single React state update every 100 ms. This prevents 1,500 × (say) 5 WS messages/second = 7,500 re-renders/second.
2. **Imperative map updates** — React state updates write to a `truthRef` (a `useRef`). A dedicated `requestAnimationFrame` loop runs at ~20–24 fps, reads the ref, dead-reckons each aircraft position forward using its latest velocity/heading, and calls `map.getSource('aircraft').setData(featureCollection)` directly on MapLibre's source. React does not re-render the map component.
3. **Stable `<Source data>` prop** — passing a stable `EMPTY_FC` constant as the React-managed `data` prop prevents `react-map-gl` from overwriting the imperative updates when React does re-render for other reasons.

This architecture is why Air Mode renders 1,500+ aircraft at smooth FPS on a typical laptop.

---

**Q16. What is the `Map as MapGL` import alias, and why is it required?**

A: `react-map-gl` exports a component called `Map`. JavaScript's built-in `Map` (used extensively in React hooks like `useMemo` and `useCallback`) has the same name. When Vite minifies the build, the ambiguity causes runtime failures where the `Map` constructor is called on the React component instead of the built-in. The alias `import { Map as MapGL } from 'react-map-gl'` resolves the naming conflict. This was a bug discovered during Phase 3.2 that broke the entire Air Mode and is now a documented constraint in CLAUDE.md.

---

**Q17. Why does the Weather mode have no ML predictions when Space and Air do?**

A: This is an explicit scoping decision from Phase 4. Weather forecasting using deep learning is a rich and well-studied field (e.g., MetNet, Pangu-Weather), but it requires:
1. Multi-resolution NWP (Numerical Weather Prediction) input data beyond what Open-Meteo's free API provides
2. A convolutional architecture suited to gridded atmospheric fields, not the STGCN / LSTM designs already implemented

The Weather mode delivers observed atmospheric state (RainViewer radar, temperature heatmap, animated wind field) — which is itself operationally valuable. Weather predictive intelligence is explicitly flagged in the roadmap as the next ML addition (weather_forecaster LSTM + weather_anomaly Isolation Forest).

---

## SECTION 5 — Data Engineering & PostGIS

**Q18. Why PostGIS instead of a standard relational database?**

A: Standard PostgreSQL stores geometry as raw floats. PostGIS adds:
1. **Native geometry types** — `GEOGRAPHY(POINT, 4326)` stores lon/lat/alt correctly with geodetic calculations
2. **Spatial indexing** — GiST indexes on geometry columns enable sub-millisecond bounding-box queries (e.g., "all aircraft within 50 km of a point")
3. **Spatial functions** — `ST_Distance`, `ST_DWithin`, `ST_AsGeoJSON`, `ST_MakeLine` are used throughout the backend and ML feature pipeline without any custom code
4. **ML feature materialisation** — `density_snapshot` and `prediction_log` tables use geometry columns so spatial aggregation queries for STGCN feature generation run inside the database engine

A NoSQL alternative (MongoDB, InfluxDB) would require re-implementing spatial join logic in application code.

---

**Q19. How does OpenSky OAuth2 authentication work in your system?**

A: OpenSky Network's authenticated tier allows higher-rate API access. The flow:
1. `ingestion/aircraft/adapter.py` reads `OPENSKY_CLIENT_ID` and `OPENSKY_CLIENT_SECRET` environment variables (injected by Docker Compose from `.env`; credentials are gitignored)
2. On first request (and when the cached token expires), the adapter POSTs to OpenSky's token endpoint with `grant_type=client_credentials`
3. The returned `Bearer` token is cached with a 30-second refresh buffer (expires before the server rejects it)
4. All subsequent ADS-B state requests include `Authorization: Bearer <token>`
5. On 401 (token rejected mid-flight), the adapter immediately re-fetches a new token and retries once
6. On 429 (rate limit despite OAuth2), exponential backoff: 45 → 90 → 180 → … → 600 s, resets on success

`scripts/sync_credentials.py` manages the credentials file → `.env` pipeline without printing values.

---

## SECTION 6 — Scalability & Production

**Q20. How would you scale this system to handle 10x more entities?**

A: The architecture is already designed for horizontal scaling:
1. **Kafka** — increase partitions on telemetry topics; add consumer group members (more backend/ML instances consume in parallel)
2. **Backend** — FastAPI is async; add more backend replicas behind nginx load balancing (Kubernetes HPA already scaffolded)
3. **ML inference** — partition by domain; deploy separate `geo-ml-satellite` and `geo-ml-aircraft` pods
4. **PostGIS** — read replicas for the ML feature pipeline; the hot path (snapshot store) is in-memory and doesn't touch the DB
5. **Frontend** — entity cap per mode (already enforced); MapLibre viewport culling handles dense layers

The current single-node Kafka broker is the only genuine bottleneck at 10x — it would need a multi-broker cluster. At 15,000 aircraft (10x), the rAF loop would need entity-count capping and clustering, which is already partially in place.

---

**Q21. What happens when OpenSky returns HTTP 429?**

A: The aircraft adapter applies exponential backoff:
- First 429: wait 45 s
- Second consecutive: wait 90 s
- Third: 180 s … capped at 600 s
- On next successful response: reset interval to 45 s

During the backoff window, the backend's snapshot store retains the last-known aircraft positions (primed from PostGIS on startup). The frontend continues to show the last state — entities show as stale (flagged after 180 s) but the dashboard doesn't crash or show zero aircraft. This was a critical resilience fix that eliminated the "AIR=0 drops" failure mode.

---

**Q22. What monitoring / observability does the platform have?**

A: Currently:
- `/api/v1/health` — structured health document with component-level up/down and ML metrics
- `/api/v1/ml/status` — model registry state (trained vs baseline, last trained timestamp)
- `/api/v1/streams` — Kafka topic → domain mapping
- Backend Python logging to stdout (captured by Docker)
- Container health checks: Zookeeper (`srvr | nc`), Postgres (`pg_isready`), Frontend (`curl 127.0.0.1`)

Planned (roadmap):
- Prometheus exporters for ingestion rates, prediction publish latency, anomaly counts
- Grafana dashboards wired to those metrics
- Sentry for frontend error tracking
- OpenTelemetry distributed tracing across backend + ML service

---

## SECTION 7 — Deep/Technical Questions

**Q23. Explain the conjunction risk formula.**

A: For a satellite pair (A, B) with propagated ECEF tracks, we compute:
- `min_distance_km` — minimum approach distance over the 90-minute forecast horizon
- `proximity` = `max(0, 1 - min_distance_km / threshold_km)` where threshold = 50 km by default
- `tca_minutes` — time to closest approach (minutes from now)
- `imminence` = `max(0, 1 - tca_minutes / horizon_minutes)` — 1.0 if conjunction is immediate, 0 at the horizon boundary
- `risk` = `0.65 × proximity + 0.35 × imminence`
- Severity: HIGH if risk > 0.7, MEDIUM if > 0.4, LOW otherwise

The 0.65/0.35 weighting prioritises spatial proximity (the physically meaningful quantity) over time-to-closest-approach (which is uncertain for elliptical orbits). The 50 km threshold is conservative; operational conjunction screening uses 5 km.

---

**Q24. What is dead-reckoning in the aircraft forecasting context?**

A: Dead-reckoning is a kinematic position estimation technique: given a known position `(lon₀, lat₀)`, heading `θ`, and speed `v`, the position at time `t` ahead is:
```
distance = v × t
Δlat = distance × cos(θ) / Earth_radius
Δlon = distance × sin(θ) / (Earth_radius × cos(lat₀))
```
This is a great-circle approximation valid for short time horizons. In our system:
- Horizon: 30 minutes, 5-minute steps → 6 path points per aircraft
- Aircraft with no velocity/heading data, on-ground flag, or last telemetry older than 180 s are excluded from forecasting (314 on-ground, 739 stale excluded in the validated snapshot)
- The forecast accuracy degrades with flight manoeuvres (turns, climbs) — a trained LSTM/GRU model would capture these patterns after sufficient training data accumulates

---

**Q25. Why does the frontend poll predictions at 15 s but the ML service publishes at 20 s?**

A: The 15 s poll interval ensures the frontend never waits more than one publish cycle without checking for a new document. If the frontend polled at 20 s and the timers were misaligned, the latency between a new prediction being published and the frontend displaying it could be up to 40 s. At 15 s polling with 20 s publication, the worst-case display latency is 15 s. This is a deliberate design choice: predictions are low-frequency (trajectory forecasts don't change faster than every 20 s in a meaningful way), so this is not a bandwidth concern.

---

**Q26. How does the ML service know what model to run without a restart?**

A: The `ModelRegistry` class (in `ml/common/registry.py`) wraps the `ml_registry` volume directory. On each inference cycle, when `_load_forecaster()` is called:
1. It checks `os.path.getmtime()` on the registry directory
2. If the mtime has changed since last checked, it re-scans for `.pt` + `.json` file pairs
3. If a trained model is found, `torch` is imported lazily (not at service startup), the model is instantiated from metadata, and weights are loaded with `torch.load(weights_path, map_location='cpu')`
4. The `model` block in the published document flips from `baseline` to the trained model label

This means: `python -m ml.training.retrain` (run offline on the host) → writes weights to the shared volume → next 20-s inference cycle picks them up. The dashboard's `/api/v1/ml/status` endpoint reflects the change at the next 30-s poll.

---

## SECTION 8 — Presentation-Specific Questions

**Q27. What would you do differently if starting this project again?**

A: Three things:
1. **STGCN training data collection earlier** — the STGCN needs 30+ days of `density_snapshot` data. Starting ingestion 30 days before the project deadline would have enabled the first real trained STGCN to be validated in the live demo.
2. **Prometheus from Phase 1** — adding metrics instrumentation early is much easier than retrofitting it. Operational confidence in the system would be higher with quantified ingestion rates and prediction latency distributions.
3. **More aggressive entity capping earlier** — the decision to track 1,500 aircraft exposed the 429 rate-limit problem. Earlier OAuth2 integration would have prevented multiple debugging sessions.

---

**Q28. What is the most technically challenging part of the project?**

A: The most challenging part was the **interplay between WebSocket fan-out, React state management, and imperative MapLibre updates in the Air Mode**. The initial implementation rendered one React state update per WebSocket message — at 1,500 aircraft with 5 updates/second each, this was 7,500 re-renders/second and the map was unusable. The solution required three simultaneous changes: throttling WS state updates to 100 ms, decoupling the map rendering from React state entirely using a `useRef` + rAF loop, and passing a stable constant `data` prop to `<Source>` so `react-map-gl`'s `useEffect` didn't clobber the imperative `setData` calls. All three had to be correct simultaneously; getting two of three right produced different but equally broken rendering.

---

**Q29. How does your system differ from commercial tools like FlightAware or Space-Track?**

A: Three key differences:
1. **Domain unification** — FlightAware is aviation-only; Space-Track is satellite-only; no commercial product spans all three domains in a single streaming pipeline.
2. **Predictive AI with explainable baselines** — commercial tools show where things are; our system shows where things will be (trajectory forecasts), what is unusual (anomaly detection), and what model is running. The `model` block in every prediction document makes the inference chain transparent.
3. **Open architecture** — the entire stack is open-source, deployable via `docker compose up`, with documented APIs. Commercial products are proprietary black boxes.

What commercial tools have that ours does not (yet): production SLAs, global ingestion networks, historical data licensing, and Prometheus-grade observability.

---

**Q30. If you had 6 more months, what would you build first?**

A: Nightly automated retraining, starting with `aircraft_anomaly` Isolation Forest. Reasons:
1. Aircraft telemetry is the densest data stream (1,500+ entities, 10-second refresh) — Isolation Forest training data accumulates fastest
2. Isolation Forest training is fast (minutes, not hours like LSTM/STGCN)
3. A trained anomaly detector would immediately improve the quality of the AI Alert Feed — the robust z-score baseline generates many false positives on normal altitude variations
4. The training pipeline (`ml.training.retrain`), registry write path, and frontend model-status display are already built — only the cron schedule and CI/CD trigger are missing

After that: weather forecaster LSTM and Prometheus/Grafana observability.
