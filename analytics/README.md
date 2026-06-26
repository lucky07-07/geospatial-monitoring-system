# Analytics Module (Phase 5 — Spark)

A modular **PySpark Structured Streaming + Spark MLlib + XGBoost-Spark**
analytics layer that runs alongside the existing platform. It reads the
same Kafka telemetry topics the backend + ML services consume, performs
streaming aggregations / clustering / anomaly scoring / risk forecasting,
and writes results into PostGIS under the `analytics` schema.

## Design intent

- **Strictly additive.** The existing geo-backend, geo-ingestion and
  geo-ml services are not modified. Spark consumes Kafka with its own
  consumer group and writes to its own tables.
- **PyTorch deep learning stays in geo-ml.** Spark is the scalable
  analytics + feature-engineering layer. LSTM / GRU / STGCN / Isolation
  Forest inference continues to be served by the existing geo-ml service.
- **Read-only consumption from FastAPI.** The backend gets new
  `/api/v1/analytics/*` endpoints that simply SELECT from the
  `analytics.*` tables.

## Layout

```
analytics/
├── runner.py                       Unified entrypoint — starts all jobs
├── requirements.txt
└── spark_jobs/
    ├── common.py                   Spark session, Kafka schema, JDBC sink
    ├── streaming_aggregates.py     Spark SQL windowed aggregations
    ├── congestion_hotspots.py      Spark MLlib KMeans clustering
    ├── anomaly_scoring.py          Spark MLlib robust-z anomaly scoring
    └── risk_xgboost.py             XGBoost-Spark / GBT congestion risk
```

## Jobs

| Job | Engine | Source | Sink |
|---|---|---|---|
| `streaming_aggregates` | Spark SQL | sat / air / wx topics | `analytics.stream_aggregates` |
| `congestion_hotspots`  | Spark MLlib · KMeans | sat / air topics | `analytics.congestion_hotspots` |
| `anomaly_scoring`      | Spark MLlib · robust z | aircraft topic | `analytics.anomaly_scores` |
| `risk_xgboost`         | XGBoost-Spark / GBT | sat / air topics | `analytics.risk_predictions` |

Each batch also emits a row into `analytics.spark_job_runs` for observability.

## Run inside the stack

The `geo-spark` container is wired into `docker-compose.yml` and starts
automatically:

```bash
docker compose up -d spark
docker logs -f geo-spark
```

The container runs `python -m analytics.runner`, which spins up a single
Spark session and starts every enabled streaming query.

## Run a single job locally (host-side)

```bash
pip install -r requirements.txt
spark-submit \
    --packages org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.2,org.postgresql:postgresql:42.7.3 \
    -m analytics.spark_jobs.streaming_aggregates
```

## Toggles (env)

| Var | Default | Effect |
|---|---|---|
| `SPARK_ENABLE_STREAM_AGG` | `true` | streaming_aggregates job |
| `SPARK_ENABLE_HOTSPOTS`   | `true` | congestion_hotspots KMeans job |
| `SPARK_ENABLE_ANOMALY`    | `true` | anomaly_scoring job |
| `SPARK_ENABLE_RISK`       | `true` | risk_xgboost job |
| `SPARK_WINDOW_SECONDS`    | `60`   | windowed aggregation size |
| `SPARK_BATCH_INTERVAL`    | `30 seconds` | trigger cadence |
| `SPARK_LOG_LEVEL`         | `WARN` | Spark JVM log level |

See `docs/architecture/spark-analytics.md` for the full architecture write-up.
