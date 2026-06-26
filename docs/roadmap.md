# Future Roadmap

Phase 4 closed out the **predictive AI foundation + satellite/aircraft slices
+ operational intelligence dashboard**. Everything below builds on top of
that foundation — most items don't require touching the platform architecture.

## Near term (1–2 phase increments)

### Train the deep models
- Schedule `ml.training.retrain` nightly once 24 h of telemetry has
  accumulated
- First trained model expected: `aircraft_anomaly` (Isolation Forest)
  — smallest data requirement, biggest UX impact
- Validate auto-upgrade end-to-end (registry → inference label flip → UI
  pulsing-green indicator)

### Weather predictive intelligence
Phase 4 explicitly scoped weather predictions out. Add:
- `weather_forecaster` LSTM trained on per-station Open-Meteo history
- `weather_anomaly` (extreme-temperature / wind-shear flagging)
- Cross-domain feature: weather impact on regional airspace congestion

### Production hardening
- Prometheus `/metrics` on backend + ML + ingestion
- OpenTelemetry tracing through Kafka spans
- Grafana dashboards for stream rates, prediction latency, DB throughput
- Sentry / Bugsnag for frontend error reporting
- PgBouncer in front of PostgreSQL for connection pooling

### Retention & lifecycle
- Partition-by-day on `aircraft_telemetry` (highest write rate)
- Scheduled retention DELETEs for `prediction_log` and `density_snapshot`
- Automated archive to object storage for long-term offline analysis

## Medium term (significant features)

### Aircraft-route inference
Given a callsign + heading + altitude, predict the airline + destination.
Hybrid:
- Lookup table for known callsign prefixes (BAW, AAL, RYR …)
- ML classifier on callsign + origin_country + altitude_band

### Conjunction alerting (operational)
Today's conjunction screening is informational. Wire:
- Persistent alert records in PostGIS (`conjunction_alerts` table)
- Alert deduplication (same pair + similar TCA shouldn't re-fire)
- Optional webhook / email / Slack notification per alert

### Replay over arbitrary windows
The Analytics timeline currently scrubs the last 30 min of
`prediction_log` summaries. Extend to:
- Replay full telemetry from PostGIS over a user-chosen window
- Time slider on every mode (not just analytics)
- "What was the state at 14:32 UTC last Tuesday?"

### Cesium-Ion tokenisation
Optional `VITE_CESIUM_TOKEN` for high-res imagery + 3D buildings; current
default-token banner removed when configured.

### Mobile / responsive layout
The current grid is desktop-first. Phase 3's analytics grid would need a
narrow-viewport collapse + a hamburger mode switcher.

## Long term (research-grade)

### Real STGCN training on historical density grids
Once 30+ days of `density_snapshot` have accumulated, run the full STGCN
training loop with proper train/val/test splits and report quality
metrics in the model registry metadata. The architecture is already in
place — only data is missing.

### Trajectory-LSTM beating dead-reckoning
Hard problem: aircraft turn, climb, and divert. A GRU trained on a few
million track segments could outperform dead-reckoning at ≥ 10 min
horizons. Build the evaluation harness (predict-and-replay against
held-out ground truth) before claiming improvement.

### Multi-broker Kafka + KRaft
Move off Zookeeper, add 3 brokers + 3 replicas on the high-volume topics
(`geo.aircraft.telemetry`). Affects compose layout, K8s manifests, and the
producer's `acks=all` semantics.

### Operator workflows
- Saved searches ("alert me when any Russian-registered aircraft enters
  this polygon")
- Trip-replay export to KML / CSV
- Per-user dashboards with persisted layout

## What we deliberately are NOT building

- A general-purpose map editing tool (not the goal)
- Closed-source satellite data feeds (the platform stays keyless-by-default)
- A trading-grade conjunction service (this is informational, not
  certified — see [anomaly-detection notes](ml/anomaly-detection.md#operational-caveats))

## How to propose a new phase

1. Open `docs/phases/phase-N-summary.md` from a template (use Phase 3 or 4
   as the model)
2. Define the **scope** + **non-goals** at the top
3. Pick one **load-bearing architectural decision** for the phase — every
   prior phase has had one
4. End with **manual live validation** captured in
   `docs/validation/` — that's the bar the project has held to so far
