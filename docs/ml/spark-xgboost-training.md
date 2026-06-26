# Spark MLlib + XGBoost-Spark Training (Phase 5b)

A modular, file-local Spark MLlib + XGBoost-Spark training/validation
workflow that runs **inside the `geo-spark` container**, consumes the
already-populated `analytics.stream_aggregates` PostGIS table, and produces
a saved pipeline + publication-quality validation artifacts.

The geo-ml PyTorch path (LSTM / GRU / STGCN / Isolation Forest) is
**not** modified. This is a parallel, scalable analytics layer.

## Position in the architecture

```mermaid
flowchart LR
    subgraph SPARK[geo-spark]
        STREAM[Streaming jobs<br/>analytics.stream_aggregates]
        TRAIN[train_xgboost.py<br/>Spark MLlib + XGBoost-Spark]
        VAL[validate_xgboost.py]
    end

    subgraph PG[(PostGIS)]
        AGG[analytics.stream_aggregates]
    end

    subgraph VOL[(spark_models volume)]
        MODEL[xgb_risk_model/]
        METRICS[metrics.json<br/>model_metadata.json<br/>validation_report.json]
        PLOTS[plots/*.png]
        CSV[feature_importance.csv<br/>sample_predictions.csv]
    end

    BE[geo-backend<br/>/api/v1/analytics/risk-model]
    FE[geo-frontend<br/>Spark analytics card<br/>+ AI Risk panel]

    STREAM --> AGG
    AGG --> TRAIN
    AGG --> VAL
    TRAIN --> MODEL
    TRAIN --> METRICS
    TRAIN --> PLOTS
    TRAIN --> CSV
    VAL --> METRICS
    VAL --> PLOTS

    MODEL -.read-only.-> BE
    METRICS -.read-only.-> BE
    BE --> FE

    classDef vol fill:#0a1128,stroke:#fbbf24,color:#e6ecff
    classDef svc fill:#0e1530,stroke:#22d3ee,color:#e6ecff
    class MODEL,METRICS,PLOTS,CSV vol
    class TRAIN,VAL,STREAM svc
```

## Pipeline

1. **Load** all rows from `analytics.stream_aggregates` via Spark JDBC.
2. **Impute** null feature values → 0.
3. **Generate a continuous target** (`risk_score ∈ [0, 1]`) — a weighted
   z-score blend modulated by a domain prior; see
   [`analytics/training/risk_target.py`](../../analytics/training/risk_target.py).
4. **Feature pipeline** (Spark MLlib):
   ```
   StringIndexer(domain) → VectorAssembler(features + domain_idx) → StandardScaler
   ```
5. **Regressor**:
   - **Preferred**: `xgboost.spark.SparkXGBRegressor`
     (`max_depth=5`, `n_estimators=120`, `lr=0.10`, `subsample=0.85`).
   - **Fallback** (auto-detected): `pyspark.ml.regression.GBTRegressor`
     with matching hyperparameters.
6. **Evaluate** on a 20 % held-out split — RMSE, MAE, R².
7. **Persist** model + JSON metrics + 4 plots + CSV exports.

## Synthetic risk target

Ground-truth incidents are not yet logged on the platform, so a
realistic continuous target is generated from the streaming features
themselves:

```
z_ec  = z-score(event_count)
z_dk  = z-score(distinct_keys)
z_av  = z-score(avg_velocity)
raw   = 0.55*z_ec + 0.25*z_dk + 0.20*z_av
risk  = raw * domain_weight[domain]      # aircraft 1.20 · sat 1.00 · wx 0.70
risk  ← min-max normalised → [0, 1]
```

This makes the academic proof-of-concept honest — the regressor learns
the mixing weights and the domain bias, which is exactly what the
feature-importance plot reveals at validation time.

## How to run

Inside the running `geo-spark` container:

```bash
# Training (uses sane defaults; tunable via env, see below).
docker exec geo-spark python /app/analytics/training/train_xgboost.py

# Or as a spark-submit (no functional difference for local[*] mode):
docker exec geo-spark spark-submit --master local[*] \
    /app/analytics/training/train_xgboost.py

# Revalidate the already-trained model on the latest aggregates:
docker exec geo-spark python /app/analytics/training/validate_xgboost.py
```

### Environment knobs

| Var | Default | Effect |
|---|---|---|
| `XGB_MAX_DEPTH`    | `5`   | tree depth |
| `XGB_N_ESTIMATORS` | `120` | boosting rounds |
| `XGB_LR`           | `0.1` | learning rate / step size |
| `XGB_SUBSAMPLE`    | `0.85`| XGB row subsampling |
| `XGB_NUM_WORKERS`  | `1`   | SparkXGB workers (keep 1 on a laptop) |
| `MIN_TRAIN_ROWS`   | `20`  | abort cleanly below this row count |
| `MODEL_DIR`        | `/app/analytics/models` | where to save artifacts |
| `XGB_SOURCE_TABLE` | `analytics.stream_aggregates` | source table |

## Persisted artifacts

```
analytics/models/                        (← spark_models docker volume)
├── xgb_risk_model/                       Spark PipelineModel (reloadable)
├── metrics.json                          RMSE / MAE / R² / split sizes / model_kind
├── model_metadata.json                   trained_at, duration_s, top_features, hyperparameters
├── validation_report.json                samples, metrics, plots, generated_at
├── feature_importance.csv                ranked importance list
├── sample_predictions.csv                first 50 rows of predicted/actual
└── plots/
    ├── predicted_vs_actual.png           PNG · 180 dpi · tactical-dark palette
    ├── residual_distribution.png
    ├── feature_importance.png
    └── risk_distribution.png
```

The volume is mounted **read-write** in `geo-spark` and **read-only** in
`geo-backend` (`/app/analytics/models`), so the backend can serve a
lightweight summary without ever loading the model into memory.

## Backend exposure

A single read-only endpoint:

```
GET /api/v1/analytics/risk-model
```

Returns a compact `{status, model_kind, metrics, top_features, …}` from
`model_metadata.json`. If training has not run yet, the response is
`{"status": "untrained", "hint": "run: docker exec geo-spark python /app/analytics/training/train_xgboost.py"}`
— the frontend then shows the corresponding short message.

## Frontend integration (no redesign)

Three small additions, all inside **existing** UI areas:

1. **Spark analytics card** in the Analytics tab gains an inline summary
   band above the two ranked lists: `kind · RMSE · MAE · R² · n_train/n_test · top feature`.
2. **Space mode `AI Risk · Predictive intelligence` panel** picks up a
   single extra line: `spark-risk: <kind> · R² <value> · top <feature>`.
3. **Air mode `AI Risk · Aircraft intelligence` panel** gets the same
   single-line indicator.

No new panels, no new cards, no layout changes. The polling cadence is
60 s (model state changes on the order of minutes).

## Why this design

- **Scalable analytics + feature engineering** belongs in Spark; deep
  learning inference stays in geo-ml.
- **Synthetic target** lets us produce a real validated regressor today
  on the cold-start corpus, while leaving the path open to swap in a
  ground-truth target column later without touching the pipeline.
- **Pipeline-only artifact** means future retraining works exactly the
  same way: `PipelineModel.load(...)` is the only contract.
