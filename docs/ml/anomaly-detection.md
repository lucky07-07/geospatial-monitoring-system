# Anomaly Detection Workflow

Per-domain anomaly detection runs every inference cycle and is surfaced in:
- the per-mode AI Risk panels (Space, Air)
- the Analytics dashboard's severity-ranked Alert Feed
- the Analytics dashboard's Anomaly Analytics sparkline
- the `/api/v1/predictions/{domain}` REST payload's `anomalies` array

## Detection chain

```mermaid
flowchart LR
    KAFKA[Telemetry topic]
    KAFKA --> STATE[Per-entity state cache]
    STATE -->|cycle| EXTRACT[Extract anomaly features]
    EXTRACT --> CHECK{registry has<br/>{domain}_anomaly.pkl?}
    CHECK -- yes --> IF[Isolation Forest score]
    CHECK -- no  --> Z[Robust z-score baseline]
    IF --> SORT[Sort by score desc · top N]
    Z  --> SORT
    SORT --> DOC[Prediction document<br/>anomalies[]]
    DOC --> WS[/WS broadcast + REST/]
    DOC --> LOG[prediction_log<br/>(compact summary)]
```

## Features used

| Domain | Features |
|---|---|
| Satellite | `altitude_km`, `velocity_kms` |
| Aircraft  | `altitude_m`, `velocity_ms`, `vertical_rate_ms` |

## Baseline (always-on)

Robust z-score: `z = 0.6745 · (x − median(x)) / MAD(x)`. Anything ≥ 3.5 in
absolute value on any feature is flagged. This is genuinely useful — it
catches things like satellites at unusual altitudes (e.g. ISIS 1 at 3,400 km
in a population whose median is ~600 km) or aircraft with vertical-rate
spikes outside the airborne distribution.

Output per anomaly:

```jsonc
{
  "icao24":  "AXB1256",                                          // or "norad_id"
  "name":    "AXB1256",
  "score":   0.97,                                               // normalised to [0,1]
  "reason":  "vertical rate -20.8 m/s unusual",                  // human-readable
  "severity": "high"                                             // high | medium
}
```

## Trained alternative — Isolation Forest

When `{domain}_anomaly.pkl` exists in the registry, the predictor loads it
and uses `AnomalyDetector.score(states)` instead of the baseline. Scores
are derived from `−score_samples`, normalised to `[0, 1]` and only emitted
for entities where `predict == -1` (sklearn's outlier flag).

Fit via the retraining orchestrator:

```bash
docker compose exec ml python -m ml.training.retrain
```

`retrain.fit_anomaly_detectors()` reads the latest entity states from
PostGIS, fits one detector per domain, and pickles them into the registry.
Future inference cycles automatically pick them up and the per-prediction
`model.anomaly` label flips from `robust-zscore-baseline` to
`isolation-forest`.

## Severity tiers

| Tier | When | UI colour |
|---|---|---|
| high   | score > 0.66 (baseline) or robust-z > 6 | crimson `#f43f5e` |
| medium | otherwise flagged | orange `#fb923c` |
| low    | (used only for conjunctions) | amber `#fbbf24` |

## Cross-domain alert feed

The Analytics mode merges:
- satellite anomalies (`prediction.anomalies` from `/predictions/satellite`)
- satellite conjunctions (`prediction.conjunctions`, sorted as a separate alert type)
- aircraft anomalies

Into one severity-sorted feed, then secondary-sorts by score. See
[`frontend/src/modes/AnalyticsMode.jsx`](../../frontend/src/modes/AnalyticsMode.jsx)
`alertFeed` useMemo.

## Operational caveats

- The aircraft anomaly count is **highly correlated with track count**: a
  larger airborne population produces more outliers in absolute terms. The
  Anomaly Analytics sparkline visibly captured this when OpenSky auth was
  fixed (the count jumped from 0 to ~220 as 1,500+ aircraft started
  flowing).
- The robust-z baseline is **statistical**, not operational — it flags
  outliers, not necessarily safety events. Use it as a filtering hint, not
  a ground-truth alert.
- Severity thresholds are tuned for the current population sizes. With a
  much smaller or larger population (e.g. region-specific deployments)
  the thresholds should be re-tuned.
