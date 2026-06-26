# ML Inference Service

The `geo-ml` container runs a single async process that:
1. Consumes telemetry from `geo.{satellite,aircraft}.telemetry`
2. Maintains in-memory state caches keyed by entity id
3. Every `ML_INFERENCE_INTERVAL` seconds runs predictors per domain
4. Publishes prediction documents to `geo.predictions.{domain}`
5. Logs compact summary rows to `prediction_log` for analytics replay

Entry point: [`ml/inference/service.py`](../../ml/inference/service.py)
Predictors: [`ml/inference/satellite.py`](../../ml/inference/satellite.py),
[`ml/inference/aircraft.py`](../../ml/inference/aircraft.py)

## Configuration (environment)

| Variable | Default | Purpose |
|---|---|---|
| `ML_INFERENCE_INTERVAL` | `20` | Seconds between inference cycles |
| `ML_FORECAST_HORIZON_MIN` | `90` | Satellite forecast horizon |
| `ML_FORECAST_STEP_MIN` | `5` | Forecast step |
| `ML_GRID_RESOLUTION_DEG` | `15` | Density grid cell size |
| `ML_CONJUNCTION_THRESHOLD_KM` | `50` | Pair-distance threshold |
| `ML_REGISTRY_DIR` | `/app/ml/registry` | Path to mounted weights volume |

## Lazy model loading

Each predictor's `_load_*` helpers check the registry on first need:

```python
def _load_stgcn(self):
    if self._stgcn is not None: return self._stgcn
    entry = self.registry.get("satellite_density_stgcn")
    if entry is None: return None
    import torch                                            # <- lazy
    from ml.models.stgcn import build_from_metadata, normalised_adjacency
    model = build_from_metadata(entry.metadata)
    model.load_state_dict(torch.load(entry.weights_path, map_location="cpu"))
    model.eval()
    self._stgcn_adj = normalised_adjacency(self.grid.n_cells, self.grid.adjacency())
    self._stgcn = model
    return model
```

This is why the inference image has **no `torch` dependency**: torch is
only imported on the first cycle where a trained model is found.

## Model registry

File: [`ml/common/registry.py`](../../ml/common/registry.py)

A file-backed store mounted at `/app/ml/registry` (Docker volume
`ml_registry`). Per task:

| Path | Content |
|---|---|
| `{key}.pt` or `{key}.pkl` | Weights (torch state-dict or pickled sklearn) |
| `{key}.json` | Metadata: `kind`, `trained_at`, `metrics`, `model_config`, `normalisation` |

Keys:

| Key | Trainer | Inference loader |
|---|---|---|
| `satellite_forecaster`    | `train_lstm.py --domain satellite` | not currently invoked by satellite inference (SGP4 is the operational forecaster) |
| `satellite_density_stgcn` | `train_stgcn.py --domain satellite` | `SatellitePredictor._load_stgcn` |
| `satellite_anomaly`       | `retrain.fit_anomaly_detectors()` | `SatellitePredictor._load_anomaly` |
| `aircraft_forecaster`     | `train_lstm.py --domain aircraft` | `AircraftPredictor._load_gru` |
| `aircraft_density_stgcn`  | `train_stgcn.py --domain aircraft` | `AircraftPredictor._load_stgcn` |
| `aircraft_anomaly`        | `retrain.fit_anomaly_detectors()` | `AircraftPredictor._load_anomaly` |

The mount is read-write for the ML service and read-only for the backend
(which only needs the metadata for `/ml/status`).

## Backpressure & batching

- Each Kafka consume tick is O(1) — just a dict assignment into the state
  cache. There is no queue between consume and inference.
- Inference itself runs in an executor (`run_in_executor`) so CPU work
  doesn't starve the consumer loop.
- Density grids are emitted only for non-empty cells (sparse `to_cell_list`)
  to keep the published document under ~100 KB even at 1500-aircraft scale.

## Prediction-log retention

`prediction_log` is unbounded; production deployments should add a
retention job (e.g. weekly `DELETE WHERE created_at < now() - interval '30
days'`). The analytics timeline queries the last `minutes` of rows via
`/api/v1/predictions/history`.

## When inference upgrades happen

```
1. Trainer writes weights + metadata into /app/ml/registry/
        │
        ▼
2. Next ML inference cycle (≤ 20 s later) calls predictor._load_*
        │
        ▼
3. Predictor instance caches the loaded model for subsequent cycles
        │
        ▼
4. Published document's `model` block flips from "baseline" -> "trained-kind"
        │
        ▼
5. Frontend's usePredictions hook picks it up in ≤ 15 s (its poll interval)
        │
        ▼
6. /api/v1/ml/status reports `trained: true` (30 s poll for the dashboard)
```

No service restart is required at any step.
