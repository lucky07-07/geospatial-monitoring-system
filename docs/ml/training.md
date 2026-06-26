# Training Workflow

Training is **decoupled** from inference. The ML service runs torch-free
baselines by default; trained models are produced offline (or on a
schedule) and dropped into the shared registry volume, which the inference
service then picks up on its next cycle without any restart.

## When to train

Each trainer **no-ops safely** if it doesn't have enough history yet — so
training is safe to run from day one. Recommended cadence:

| Trainer | Cadence | Reason |
|---|---|---|
| `train_stgcn.py --domain satellite` | weekly | Slow drift (orbital populations change slowly) |
| `train_stgcn.py --domain aircraft`  | daily | Air traffic patterns shift by time of day |
| `train_lstm.py --domain aircraft`   | daily | Aircraft trajectory patterns benefit from recent flights |
| `retrain.fit_anomaly_detectors()`   | hourly | Catches recently-emerging anomalous patterns |
| `retrain.run()`                     | daily | Orchestrates all of the above |

## Dependencies

Training needs PyTorch + pandas in addition to the inference runtime:

```
pip install -r ml/requirements.txt -r ml/requirements-train.txt
```

The CPU wheel is fine for the model sizes shipped here:

```
pip install -r ml/requirements-train.txt --index-url https://download.pytorch.org/whl/cpu
```

## Running individual trainers

```bash
# Aircraft GRU trajectory forecaster (default cell)
docker compose exec ml python -m ml.training.train_lstm --domain aircraft --cell gru --epochs 30

# Satellite STGCN density forecaster
docker compose exec ml python -m ml.training.train_stgcn --domain satellite --epochs 40

# All-trainers orchestrator + Isolation Forest fits
docker compose exec ml python -m ml.training.retrain
```

> **Note**: the default `geo-ml` image is lean (no torch). To run training
> inside the container you either need to extend the image with
> `ml/requirements-train.txt`, or run the trainer from a host venv that has
> those deps and points at PostGIS + the shared registry volume.

### Host-side training (recommended)

```bash
python -m venv .venv-train
source .venv-train/bin/activate              # Windows: .venv-train\Scripts\activate
pip install -r ml/requirements.txt -r ml/requirements-train.txt
export POSTGRES_HOST=localhost POSTGRES_PORT=5432 \
       POSTGRES_USER=geo_admin POSTGRES_PASSWORD=geo_secret POSTGRES_DB=geospatial \
       ML_REGISTRY_DIR=./ml/registry
python -m ml.training.retrain
```

The host needs to be able to write into `ml/registry/`. Inside the running
Docker stack that path is the `ml_registry` volume; to share weights with
the running ML service, copy the produced files into the volume:

```bash
docker cp ml/registry/aircraft_forecaster.pt   geo-ml:/app/ml/registry/
docker cp ml/registry/aircraft_forecaster.json geo-ml:/app/ml/registry/
```

## Trainer outputs

Each trainer writes two files into the registry:

```
ml/registry/aircraft_forecaster.pt        # torch.save(state_dict)
ml/registry/aircraft_forecaster.json      # metadata
```

Metadata shape (example):

```json
{
  "key": "aircraft_forecaster",
  "kind": "gru-trajectory-forecaster",
  "trained_at": "2026-05-15T12:30:00Z",
  "metrics": { "val_mse": 0.00041, "train_windows": 24180 },
  "model_config": { "n_features": 5, "horizon": 3, "hidden": 64, "layers": 2, "cell": "gru" },
  "normalisation": { "mean": [...], "std": [...] }
}
```

The inference service uses `build_from_metadata(...)` to reconstruct the
exact architecture before `load_state_dict`.

## Insufficient-data behaviour

Each trainer's first action is to check the size of its supervised window
set:

| Trainer | Minimum windows | Behaviour below threshold |
|---|---|---|
| `train_lstm` | 64 | logs warning + exits 0, no file written |
| `train_stgcn` | 24 | same |
| `fit_anomaly_detectors` | 10 samples | logs that the baseline is retained |

This is the safety property that lets `retrain.run()` execute from a cold
DB without ever producing a bad model.

## Retraining orchestrator

File: [`ml/training/retrain.py`](../../ml/training/retrain.py)

`retrain.run()` calls each trainer in order, summarises the registry, and
prints a report:

```
INFO retrain_started
INFO satellite_density_stgcn skipped (thin data)
INFO aircraft_forecaster     trained (val_mse=0.00041)
INFO satellite_anomaly       fitted (samples=87)
INFO aircraft_anomaly        fitted (samples=1287)
INFO registry_state={'aircraft_forecaster': {…}, …}
```

Schedule this from cron / Task Scheduler / Kubernetes CronJob — see
[deployment](../operations/deployment.md#scheduled-retraining).
