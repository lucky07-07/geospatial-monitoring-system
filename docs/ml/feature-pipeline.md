# Feature Pipeline

Turns PostGIS telemetry history into ML-ready spatio-temporal datasets.
Lives entirely in [`ml/features/`](../../ml/features/) and is read-only
against the platform's telemetry tables.

## Two primary feature families

| Family | Source | Output shape | Consumers |
|---|---|---|---|
| Entity sequences | per-entity ordered states | `Map<entity_key, ndarray[T, F]>` | LSTM / GRU training |
| Density series | binned positions over time buckets | `ndarray[T, n_cells]` | STGCN training |

## Entity sequences

File: [`ml/features/telemetry.py`](../../ml/features/telemetry.py)

```python
seqs = build_entity_sequences(domain="aircraft", min_length=8, lookback_hours=24)
# {icao24: ndarray[T, 5]}  with feature order [lon, lat, alt_m, velocity_ms, heading_deg]
```

The function queries `aircraft_telemetry` / `satellite_telemetry` joined to
their entity registry, groups by entity, sorts by `recorded_at`, and emits
only entities with at least `min_length` observations.

For supervised training:

```python
x, y = build_training_windows("aircraft", input_len=6, horizon=3, lookback_hours=24)
# x: [N, 6, 5]   y: [N, 3, 2]   — predict (lon, lat) at the next 3 steps
```

Sliding windows are emitted per entity, then concatenated. The trainer
normalises x and y with a per-feature mean/std computed on the training
split and persists the scaler in the model metadata so inference can
re-apply it.

## Density series

File: [`ml/features/density.py`](../../ml/features/density.py)

```python
grid = SpatialGrid(resolution_deg=15)         # 288 cells
series, bucket_ids = build_density_series(
    domain="aircraft", grid=grid, bucket_seconds=300, lookback_hours=24,
)
# series: ndarray[T_steps, 288]
```

Each timestep is the count of distinct positions observed in each cell
during that 5-minute bucket. Sliding windows of input_len → horizon are
produced by `make_density_windows`.

## Materialisation pipeline

File: [`ml/features/pipeline.py`](../../ml/features/pipeline.py)

Run as a one-shot or scheduled job:

```bash
docker compose exec ml python -m ml.features.pipeline
```

For each domain, it aggregates the last hour of telemetry into an
instantaneous density snapshot and persists it to the ML-owned
`density_snapshot` table:

```sql
CREATE TABLE density_snapshot (
    id          BIGSERIAL PRIMARY KEY,
    domain      TEXT NOT NULL,
    resolution  DOUBLE PRECISION NOT NULL,
    time_bucket TIMESTAMPTZ NOT NULL,
    grid        JSONB NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

This gives the STGCN training a growing, queryable history independent of
the platform's telemetry retention policy.

## Spatial grid

File: [`ml/common/grid.py`](../../ml/common/grid.py)

```python
class SpatialGrid:
    resolution_deg: float = 15.0           # → 12 rows × 24 cols = 288 cells

    def cell_of(lon, lat)        -> (row, col)
    def cell_index(row, col)     -> int                # 0 .. n_cells-1
    def cell_center(row, col)    -> (lon, lat)
    def cell_bounds(row, col)    -> (w, s, e, n)
    def density(points)          -> [[int; n_cols]; n_rows]
    def to_cell_list(grid, predicted_grid=None) -> [{row, col, lon, lat, bounds, count, predicted}]
    def adjacency()              -> [(i, j), …]        # STGCN spatial graph edges
```

The same grid is shared by:
- live inference (`SatellitePredictor`, `AircraftPredictor`)
- feature materialisation (`density_snapshot` table)
- STGCN training (`train_stgcn.py`)
- frontend rendering (cells flow through the prediction document)

Same `resolution_deg` everywhere is enforced by `ML_GRID_RESOLUTION_DEG` in
the ML service env.

## Read-only access pattern

`ml/common/db.py` uses `psycopg2` for synchronous reads from the
training/feature path. It **never writes to platform telemetry tables** —
only to its own `density_snapshot` and `prediction_log` (created
idempotently in `ensure_ml_schema`). This contract is what keeps the ML
service architecturally separable from the rest of the stack.
