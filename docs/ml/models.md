# ML Models — architectures & roles

Every predictive task in the platform has **two estimators**: a torch-free
physics/statistical baseline (always active) and a deep / sklearn model
whose architecture is present in code but only loads if trained weights
exist in the shared registry. The inference service reports which
estimator served each task in the `model` block of every published
prediction.

| Domain | Task | Baseline (active by default) | Trained alternative (in `ml/models/`) |
|---|---|---|---|
| Satellite | Trajectory forecasting | **SGP4 physics** (orbital mechanics, deterministic) | `lstm_forecaster.TrajectoryForecaster` (GRU/LSTM seq2seq) |
| Satellite | Orbital congestion | **Propagate-and-rebin** (SGP4 forward → density grid) | `stgcn.STGCN` |
| Satellite | Anomaly detection | **Robust z-score** (altitude + velocity) | `anomaly.AnomalyDetector` (Isolation Forest) |
| Satellite | Conjunction screening | **Analytic pairwise-distance** (no learned alternative) | — |
| Aircraft | Trajectory forecasting | **Dead-reckoning** (great-circle from lon/lat/heading/velocity) | `lstm_forecaster.TrajectoryForecaster` (GRU/LSTM) |
| Aircraft | Airspace congestion | **Dead-reckon-and-rebin** | `stgcn.STGCN` |
| Aircraft | Anomaly detection | **Robust z-score** (altitude + velocity + vertical-rate) | `anomaly.AnomalyDetector` (Isolation Forest) |

## TrajectoryForecaster (LSTM / GRU)

File: [`ml/models/lstm_forecaster.py`](../../ml/models/lstm_forecaster.py)

Sequence-to-sequence recurrent forecaster — encodes a window of past entity
states and predicts the next `horizon` `(lon, lat)` positions.

```python
class TrajectoryForecaster(nn.Module):
    def __init__(self, n_features, horizon=3, hidden=64, layers=2, cell="gru"):
        rnn_cls = nn.LSTM if cell == "lstm" else nn.GRU
        self.rnn = rnn_cls(n_features, hidden, num_layers=layers, batch_first=True, dropout=0.1)
        self.head = nn.Sequential(
            nn.Linear(hidden, hidden), nn.ReLU(),
            nn.Linear(hidden, horizon * 2),         # (lon, lat) per step
        )
    def forward(self, x):                            # x: [B, T, F]
        out, _ = self.rnn(x)
        return self.head(out[:, -1, :]).view(-1, self.horizon, 2)
```

**Feature dimension**:
- Aircraft (F = 5): `[lon, lat, altitude_m, velocity_ms, heading_deg]`
- Satellite (F = 4): `[lon, lat, altitude_km, velocity_kms]`

The trained variant runs **only at inference if** `aircraft_forecaster.pt`
exists in the registry. Until then the dead-reckoning baseline is the
operational forecaster (and is what produces the 459+ forecasts every cycle
that you see in the AI Risk panel).

## STGCN — Spatio-Temporal Graph Convolutional Network

File: [`ml/models/stgcn.py`](../../ml/models/stgcn.py)

Treats the regular `15°` lat/lon grid as a graph: nodes = cells
(288 total), edges = 4-neighbour adjacency (longitude wraps, latitude does
not). Forecasts future density grids from the history series.

```
Input  : [B, T_in,  N]     graph signal series — 1 density feature per node
Output : [B, T_out, N]     forecast density grids
```

Architecture — stacked spatio-temporal blocks, each:

```
Temporal Conv (gated 1-D, glu)
        │
        ▼
Graph Conv (D^-½ (A+I) D^-½ @ X · W)
        │
        ▼
Temporal Conv (gated 1-D)
        │
        ▼  + residual + BatchNorm
```

Two blocks then a final `Conv2d → out_steps × N` head. See
[STGCN/LSTM/GRU design notes](#design-notes-stgcn--lstm--gru) below for the
adjacency derivation.

Baseline replacement: propagate every entity forward (SGP4 for satellites,
dead-reckoning for aircraft) and re-bin into the same grid — a physics
alternative that doesn't need history.

## Isolation Forest

File: [`ml/models/anomaly.py`](../../ml/models/anomaly.py)

`sklearn.ensemble.IsolationForest` wrapped in an `AnomalyDetector` that
remembers its feature fields and produces normalised anomaly scores:

```python
class AnomalyDetector:
    def __init__(self, fields, contamination=0.05):
        self.fields = fields
        self.model = IsolationForest(n_estimators=128, contamination=0.05, random_state=42)

    def fit(self, states):
        x = np.array([[s.get(f, 0.0) for f in self.fields] for s in states])
        if len(x) >= 10:
            self.model.fit(x); self._fitted = True

    def score(self, states):
        raw = -self.model.score_samples(_matrix(states, self.fields))
        flags = self.model.predict(...)
        # normalise raw scores into [0, 1] for UI bars
```

Pre-fitted detectors are serialised with `pickle` to
`ml/registry/{domain}_anomaly.pkl`. The inference service lazy-loads them on
the first cycle that needs them.

**Baseline replacement**: robust z-score on each feature (`0.6745 * (x −
median(x)) / MAD`). Same output schema, no training required.

## Baselines (always-on, torch-free)

File: [`ml/models/baselines.py`](../../ml/models/baselines.py)

| Function | Replaces | Computation |
|---|---|---|
| `forecast_orbit(line1, line2, horizon, step)` | Satellite GRU/LSTM | SGP4 propagation + GMST ECI→geodetic conversion |
| `screen_conjunctions(forecasts, threshold_km)` | (no learned alt) | Pairwise ECEF distance over propagated tracks, risk = `0.65·proximity + 0.35·imminence` |
| `forecast_density(grid, forecasts, t_offset)` | Satellite STGCN | Propagate-and-rebin |
| `score_orbital_anomalies(states)` | Satellite IsolationForest | Robust z-score on altitude + velocity |
| `dead_reckon_aircraft(state, horizon, step, stale_after_s)` | Aircraft GRU/LSTM | Great-circle propagation; skip on-ground / stale / stationary |
| `forecast_airspace_density(grid, states, t_offset)` | Aircraft STGCN | Dead-reckon-and-rebin |
| `score_aircraft_anomalies(states)` | Aircraft IsolationForest | Robust z-score on altitude + velocity + vertical-rate |

## Design notes — STGCN / LSTM / GRU

### Spatial graph derivation

```mermaid
flowchart LR
    G[Lat/Lon grid<br/>180/res × 360/res cells]
    G --> A[Adjacency<br/>4-neighbour, lon wraps]
    A --> N[Normalised adjacency<br/>D^-½ (A+I) D^-½]
    N --> STG[STGCN block]
```

For `res = 15°`, `n_rows = 12`, `n_cols = 24`, `n_cells = 288`. Symmetric
normalisation with self-loops (`A + I`) is standard for GCNs — it keeps the
spectral radius bounded for stable training.

### Sequence shape (LSTM/GRU)

Aircraft windows of 6 input timesteps → 3 output timesteps is the default
in `train_lstm.py`. The feature scaler is computed per-training run and
stored in the model's metadata JSON so inference can apply the same
normalisation (without leaking training statistics).

### Why GRU as the default cell

Aircraft trajectories are smooth and short-horizon — the GRU's fewer
parameters tend to generalise better with limited data than LSTM. Either
can be selected with `--cell {lstm,gru}` to `train_lstm.py`.

### Loss & metrics

- Trajectory: MSE on (lon, lat) — straight-line displacement loss is
  acceptable at the 5-min step but should switch to a great-circle loss
  for longer horizons. Tracked in metadata as `val_mse`.
- Density (STGCN): MSE on grid cell counts.
- Anomaly: not directly comparable across runs; we log `train_samples` for
  posterity.

## Where the models actually run

| Component | Default | If trained |
|---|---|---|
| `geo-ml` inference loop | torch-free path (numpy + sgp4 + sklearn) | torch loaded **lazily** by predictor's `_load_*` helpers, **only** when registry has weights |
| `geo-ml` training | `ml/training/*.py` — runs ad hoc | Writes weights + metadata to mounted `ml_registry` volume |
| `geo-backend` | does not import torch | reads only the metadata via `/ml/status` |

This separation keeps the inference container lean (~250 MB) and the
training image larger (with torch) — and makes the live system robust to
"too thin data to train" scenarios because the baselines are correct.
