# ML Pipeline

The ML layer is a self-contained module (`ml/`) that runs as its own Docker
service and never modifies platform telemetry. It produces prediction
documents on dedicated Kafka topics; the backend bridges them to the
frontend exactly like telemetry.

## End-to-end pipeline

```mermaid
flowchart TB
    subgraph KAFKA[Kafka]
        T1[geo.satellite.telemetry]
        T2[geo.aircraft.telemetry]
        P1[geo.predictions.satellite]
        P2[geo.predictions.aircraft]
    end

    subgraph ML[geo-ml service]
        CONS[AIOKafkaConsumer]
        SATSTATE[Satellite state cache<br/>norad_id → TLE + position]
        ACSTATE[Aircraft state cache<br/>icao24 → lon/lat/vel/hdg]
        REG[(Model registry<br/>volume)]
        BL_SAT[SGP4 forecast<br/>analytic conjunction<br/>propagation density<br/>robust z-score]
        BL_AC[Dead-reckon forecast<br/>propagation density<br/>robust z-score]
        SAT[SatellitePredictor]
        AC[AircraftPredictor]
        PROD[AIOKafkaProducer]
    end

    subgraph DB[PostGIS]
        TEL[satellite_telemetry<br/>aircraft_telemetry]
        PL[prediction_log]
        DEN[density_snapshot]
    end

    subgraph TR[Offline training]
        FE[Feature pipeline<br/>entity sequences<br/>density series]
        TLST[train_lstm.py]
        TST[train_stgcn.py]
        TRE[retrain.py<br/>orchestrator]
    end

    T1 --> CONS --> SATSTATE --> SAT
    T2 --> CONS --> ACSTATE --> AC
    REG -.lazy load.-> SAT
    REG -.lazy load.-> AC
    BL_SAT --> SAT
    BL_AC --> AC
    SAT --> PROD --> P1
    AC --> PROD --> P2
    SAT -. compact summary .-> PL
    AC -. compact summary .-> PL
    TEL --> FE --> TLST --> REG
    FE --> TST --> REG
    TRE -.-> TLST
    TRE -.-> TST
    FE --> DEN

    classDef store fill:#0a1128,stroke:#fbbf24,color:#e6ecff
    classDef live fill:#0e1530,stroke:#22d3ee,color:#e6ecff
    class TEL,PL,DEN,REG store
    class SAT,AC,BL_SAT,BL_AC,SATSTATE,ACSTATE,CONS,PROD live
```

## Inference cycle (every `ML_INFERENCE_INTERVAL`, default 20 s)

For each domain in sequence:

1. Snapshot the in-memory state dict (built from continuously consumed Kafka
   telemetry — no DB round-trip on the hot path).
2. **Forecasting**
   - **Satellite**: SGP4 propagation of every TLE forward `90 min` in `5 min`
     steps. Returns `forecasts: [{norad_id, name, path}]`.
   - **Aircraft**: Dead-reckoning from current lon/lat/velocity/heading
     forward `30 min` in `5 min` steps. Skips on-ground / stale / stationary.
3. **Density**
   - Current grid: bin current entity positions into a 15° lat/lon grid.
   - Predicted grid: STGCN if trained, else propagate-and-rebin (satellites
     +30 min via SGP4, aircraft +15 min via dead reckoning).
4. **Conjunctions** (satellite only) — pairwise ECEF distance over the
   propagated tracks; flag pairs within `ML_CONJUNCTION_THRESHOLD_KM`
   (default 50 km). Risk = `0.65 * proximity + 0.35 * imminence`.
5. **Anomalies** — Isolation Forest if trained, else robust z-score on
   altitude / velocity / vertical-rate.
6. Publish a single JSON document per domain to its prediction topic, then
   log a compact summary row to `prediction_log` for the analytics timeline.

## Output schema (per-domain prediction document)

```jsonc
{
  "domain": "satellite",
  "generated_at": "ISO8601",
  "horizon_minutes": 90,
  "step_minutes": 5,
  "model": {
    "forecaster": "sgp4-physics-baseline",
    "density":    "propagation-baseline",
    "anomaly":    "robust-zscore-baseline",
    "conjunction":"analytic-screening"
  },
  "counts": { "satellites": 100, "forecasts": 100, "conjunctions": 0, "anomalies": 5 },
  "forecasts":    [{ "norad_id": 25544, "name": "ISS (ZARYA)", "path": [{t_offset_min, lon, lat, alt_km, velocity_kms}] }],
  "conjunctions": [{ "a":{norad_id,name}, "b":{…}, "tca_minutes", "min_distance_km", "risk", "severity" }],
  "density": { "resolution_deg": 15, "n_rows": 12, "n_cols": 24, "cells": [{row,col,lon,lat,bounds,count,predicted}], "peak_current", "peak_predicted" },
  "anomalies":    [{ "norad_id", "name", "score", "reason", "severity" }]
}
```

Aircraft uses `icao24`/`callsign` and `alt_m`/`velocity_ms` in the path.

## Baseline-or-trained policy

Inference defaults to **physics / statistical baselines** for every task. The
predictor's `_load_*` helpers lazily check the registry on first use:

```python
entry = self.registry.get("aircraft_forecaster")  # walks ml_registry/aircraft_forecaster.{pt,json}
if entry is None: return None                     # → use dead-reckoning baseline
import torch                                       # lazy — only when trained model exists
from ml.models.lstm_forecaster import build_from_metadata
model = build_from_metadata(entry.metadata)
model.load_state_dict(torch.load(entry.weights_path, map_location="cpu"))
```

When a trainer drops a new `.pt` and `.json` into `/app/ml/registry/`, the
next inference cycle picks it up and the `model` block in the published
document flips from `baseline` to the trained label. **No service restart
required.**

## Why baselines, not training-from-empty

This platform was designed for a "real architecture + baselines" delivery —
a deliberate scoping choice (Phase 4 scoping). The complete PyTorch
implementations of GRU/LSTM, STGCN and Isolation Forest are real and
training scripts exist; they simply don't auto-train at boot because:

1. The training data accumulates over time (PostGIS retains telemetry).
2. Training inside the inference container would block the hot path.
3. Physics baselines (SGP4, dead-reckoning) are correct, deterministic, and
   already operationally useful — they are not stub code.

See [training guide](../ml/training.md) for the offline workflow.
