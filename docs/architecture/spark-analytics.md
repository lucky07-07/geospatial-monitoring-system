# Spark Analytics Layer (Phase 5)

A modular **PySpark Structured Streaming + Spark SQL + Spark MLlib +
XGBoost-Spark** analytics layer that runs as its own service (`geo-spark`)
alongside the existing platform. It complements — never replaces — the
PyTorch-based geo-ml inference path.

## Position in the architecture

```mermaid
flowchart LR
    subgraph K[Kafka]
        T1[geo.satellite.telemetry]
        T2[geo.aircraft.telemetry]
        T3[geo.weather.observations]
    end

    subgraph S[geo-spark]
        SS[Spark Structured Streaming]
        SQL[Spark SQL · windowed aggregations]
        ML[Spark MLlib<br/>KMeans · robust-z]
        XGB[XGBoost-Spark / Spark GBT<br/>risk regression]
    end

    subgraph PG[(PostGIS · analytics schema)]
        A1[analytics.stream_aggregates]
        A2[analytics.congestion_hotspots]
        A3[analytics.anomaly_scores]
        A4[analytics.risk_predictions]
        A5[analytics.spark_job_runs]
    end

    BE[geo-backend<br/>/api/v1/analytics/*]
    FE[geo-frontend<br/>Analytics dashboard<br/>'Spark analytics' card]
    MLSVC[geo-ml<br/>LSTM/GRU/STGCN/IsoForest]

    T1 --> SS
    T2 --> SS
    T3 --> SS
    SS --> SQL --> A1
    SS --> ML
    ML --> A2
    ML --> A3
    SS --> XGB --> A4
    SS -.run summaries.-> A5

    A1 --> BE
    A2 --> BE
    A3 --> BE
    A4 --> BE
    A5 --> BE
    BE --> FE

    T1 -.unchanged.-> MLSVC
    T2 -.unchanged.-> MLSVC

    classDef store fill:#0a1128,stroke:#fbbf24,color:#e6ecff
    classDef svc fill:#0e1530,stroke:#22d3ee,color:#e6ecff
    class A1,A2,A3,A4,A5 store
    class SS,SQL,ML,XGB svc
```

Key boundaries:

- **Spark is additive.** It uses its own Kafka consumer group, writes to its
  own PostGIS schema (`analytics.*`), and never mutates operational
  telemetry, ML registry or prediction store state.
- **Deep learning stays in geo-ml.** The LSTM / GRU / STGCN / Isolation
  Forest path continues to publish `geo.predictions.{satellite,aircraft}`.
  Spark does **not** import torch.
- **Spark is feature engineering + scalable analytics**, not a model
  inference replacement.

## Jobs

| Job | Engine | Topic(s) | Sink table |
|---|---|---|---|
| `streaming_aggregates` | Spark SQL windowed aggregations | sat / air / wx | `analytics.stream_aggregates` |
| `congestion_hotspots`  | Spark MLlib `VectorAssembler` + `KMeans` | sat / air | `analytics.congestion_hotspots` |
| `anomaly_scoring`      | Spark MLlib robust z-score (MAD-based) | air | `analytics.anomaly_scores` |
| `risk_xgboost`         | `xgboost.spark.SparkXGBRegressor` (auto-falls back to `GBTRegressor`) | sat / air | `analytics.risk_predictions` |

Every batch also writes a row into `analytics.spark_job_runs` for
observability — status, rows processed, duration, and arbitrary `metrics`
JSON (e.g. `{ "model_kind": "xgboost-spark", "horizon_min": 15 }`).

## Source code

```
analytics/
├── runner.py                          # one entrypoint — starts all jobs
└── spark_jobs/
    ├── common.py                      # Spark session, Kafka schema, JDBC sink
    ├── streaming_aggregates.py        # Spark SQL windowed aggregations
    ├── congestion_hotspots.py         # Spark MLlib · KMeans clustering
    ├── anomaly_scoring.py             # Spark MLlib · robust z-score
    └── risk_xgboost.py                # XGBoost-Spark / Spark GBT
```

## REST surface

The backend exposes a thin read-only view under `/api/v1/analytics`:

| Path | Returns |
|---|---|
| `GET /analytics/summary` | counts + last 8 Spark job runs (15 min window) |
| `GET /analytics/aggregates?domain={sat|air|wx}` | windowed counts/altitude/velocity |
| `GET /analytics/hotspots?domain={sat|air}` | latest KMeans cluster centers + members |
| `GET /analytics/anomalies?domain={sat|air}` | recent flagged entities + score + reason |
| `GET /analytics/risk?domain={sat|air}` | latest XGBoost/GBT risk per grid cell |
| `GET /analytics/jobs` | recent run log entries (debug / observability) |

Every endpoint is wrapped in a fault-tolerant query — if the `analytics`
tables don't exist yet (fresh DB), the API returns an empty list rather
than 500.

## Frontend integration

`AnalyticsMode.jsx` gains one additional row at the bottom of the existing
`analytics-grid`:

> **Spark analytics · streaming** — three KPIs (hotspot count, XGB risk
> cell count, recent job runs) and two ranked lists (top KMeans hotspots,
> XGBoost risk cells with severity bars).

No existing panel changes shape or order; layers in Space/Air/Weather mode
are untouched.

## Service config (docker-compose)

```yaml
spark:
  build:
    context: .
    dockerfile: docker/spark.Dockerfile
  environment:
    KAFKA_BOOTSTRAP_SERVERS: kafka:9092
    POSTGRES_*: ...
    SPARK_ENABLE_STREAM_AGG: "true"
    SPARK_ENABLE_HOTSPOTS:   "true"
    SPARK_ENABLE_ANOMALY:    "true"
    SPARK_ENABLE_RISK:       "true"
    SPARK_WINDOW_SECONDS: "60"
    SPARK_BATCH_INTERVAL: "30 seconds"
```

The image is built on `bitnami/spark:3.5.2` and runs `python -m
analytics.runner` under `spark-submit` with the Kafka + PostgreSQL JDBC
packages preloaded.

## Performance notes

- Single Spark session shared across all jobs (driver JVM amortised).
- 30-second trigger interval and 60-second tumbling window keep Kafka
  consumer lag bounded under typical OpenSky throughput (~1500 ev/min).
- KMeans / robust-z / GBT all use small `k` and `maxIter` so each batch
  finishes in well under the trigger interval on a laptop.
- JDBC writes are append-only and the indexes are time-bounded, so query
  cost stays flat as the analytics tables grow.

## Why not migrate the deep learning into Spark?

Three reasons:

1. **Latency.** geo-ml publishes every 20 s with sub-second model passes.
   Spark's JVM cycle + Python serialisation would make it slower.
2. **Footprint.** geo-ml is a ~250 MB Python+sklearn image. Adding Spark
   to that would bloat it ~4×.
3. **Separation of concerns.** Spark is the scalable analytics layer.
   The PyTorch service is the predictive intelligence layer. Keeping
   them separate makes both easier to evolve.
