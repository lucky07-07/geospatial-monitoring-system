# Spark Streaming Troubleshooting Runbook

The Phase 5 streaming pipeline (Kafka → Spark Structured Streaming → PostGIS
`analytics.*`) is the most failure-prone subsystem in the platform. This
runbook documents the known failure modes and the exact recovery steps.

## TL;DR

```bash
# 1. Streams launched?
docker logs geo-spark | grep -E "starting stream|started query|foreachBatch"

# 2. Kafka actually emitting?
docker exec geo-spark python /app/analytics/scripts/check_kafka.py

# 3. Postgres receiving writes?
docker exec geo-spark python /app/analytics/scripts/check_postgres.py

# 4. Training prerequisites met?
docker exec geo-spark python /app/analytics/scripts/check_training_prereqs.py

# Recovery dial — apply in this order, stop when symptom clears:
#   a) docker compose restart spark
#   b) docker exec geo-spark sh /app/analytics/scripts/reset_checkpoints.sh && docker compose restart spark
#   c) docker compose build spark && docker compose up -d spark
```

---

## Root cause history — `analytics.stream_aggregates` always empty

**Symptoms**
- Ingestion logs `aircraft_batch_published count=500` continuously.
- `docker logs geo-spark` shows `streaming_aggregates: started 3 streams`.
- `SELECT COUNT(*) FROM analytics.stream_aggregates` returns `0`.
- Training aborts with `loaded 0 rows from analytics.stream_aggregates`.

**Cause**

`recorded_at` was being parsed with `F.to_timestamp(F.get_json_object(json, "$.recorded_at"))`. Spark's default `to_timestamp` (no format argument) accepts only `yyyy-MM-dd HH:mm:ss[.SSSSSS]` — a *space* separator, *no timezone*.

But the ingestion adapters emit ISO 8601 via `datetime.isoformat()`, e.g.
`2026-05-15T21:00:00.123456+00:00`. That string has a `T` separator and a
timezone offset, so `to_timestamp` returns **NULL** for every event.

`withWatermark("recorded_at", "5 minutes")` then drops every row (Spark
discards rows whose event-time column is null), the windowed `groupBy`
sees an empty stream, and `foreachBatch` writes nothing. The "started 3
streams" log is correct — the streams *are* running, but they have no
event-time and therefore no output.

**Fix (already applied)**

In `analytics/spark_jobs/common.py`:

```python
_OUTER_SCHEMA = StructType([
    StructField("recorded_at", TimestampType(), True),
    ...
])

# Use Spark's JSON parser — it handles ISO 8601 correctly.
F.from_json("json", _OUTER_SCHEMA).alias("env")

# Final safety net: if recorded_at is still null (malformed envelope),
# fall back to processing time so the row still lands in a window.
F.coalesce(F.col("env.recorded_at"), F.current_timestamp()).alias("recorded_at"),
```

After rebuilding the spark image, every micro-batch logs:

```
foreachBatch table=analytics.stream_aggregates batch=0 rows=3
write_jdbc(analytics.stream_aggregates) wrote 3 rows
```

## Operational dials

### `SPARK_KAFKA_STARTING_OFFSETS`

- `earliest` (default) — first run replays existing topic content.
- `latest` — only consume new messages.

Once a checkpoint exists, this setting is **ignored** (offsets come from the
checkpoint). To force a full replay, reset the checkpoint:

```bash
docker exec geo-spark sh /app/analytics/scripts/reset_checkpoints.sh
docker compose restart spark
```

### `SPARK_MAX_OFFSETS_PER_TRIGGER` (default `2000`)

Bounds per-batch throughput so a cold-start replay doesn't OOM the driver.

### `SPARK_BATCH_INTERVAL` (default `30 seconds`)

Trigger cadence for every streaming job.

### `SPARK_WINDOW_SECONDS` (default `60`)

Windowed aggregation size for `streaming_aggregates`. Note: with `outputMode("update")` the first row appears within one trigger, **not** one window — Spark emits intermediate updates.

### `SPARK_SINK_LOG_LEVEL` (default `INFO`)

Set to `DEBUG` to surface every empty-batch skip; `INFO` only logs non-empty
writes. Set to `WARN` to silence almost everything in production.

## Cold-start (no checkpoint, empty PostGIS)

1. `docker compose up -d kafka postgres ingestion` — start the producers.
2. Watch ingestion: `docker logs -f geo-ingestion | grep batch_published`.
3. After ~30 s start spark: `docker compose up -d spark`.
4. Within one trigger (`SPARK_BATCH_INTERVAL`, default 30 s) you should
   see `foreachBatch table=analytics.stream_aggregates batch=0 rows=N` in
   `docker logs -f geo-spark`.
5. Verify the table: `docker exec geo-spark python /app/analytics/scripts/check_postgres.py`.

## Maven / package resolution failures

These no longer occur — the Kafka connector + Postgres JDBC jars are
pre-bundled in `/opt/spark/jars/` at image build time (see
`docker/spark.Dockerfile`). The docker-compose `command:` block also no
longer passes `--packages`, so spark-submit launches offline-safe.

If you ever need to add another connector, drop it in the Dockerfile
alongside the others or pass `--jars /opt/spark/jars/extra.jar` — do **not**
re-introduce `--packages` (re-opens this whole failure mode).

## Health-checks at a glance

| Check | Command | Healthy signal |
|---|---|---|
| Streams launched | `docker logs geo-spark \| grep "started query"` | one line per stream |
| Kafka emitting | `python /app/analytics/scripts/check_kafka.py` | `msgs=3 iso_t_separator=True` per topic |
| Spark writing | `python /app/analytics/scripts/check_postgres.py` | `rows>0` for stream_aggregates |
| Training-ready | `python /app/analytics/scripts/check_training_prereqs.py` | `READY` |
| Per-batch trace | `docker logs -f geo-spark \| grep foreachBatch` | `rows=N` continuously |

## Recovery runbook (in escalating order)

```bash
# 1. Soft restart — drops in-memory state, keeps checkpoint.
docker compose restart spark

# 2. Reset checkpoint — full Kafka replay, keeps the image + volume.
docker exec geo-spark sh /app/analytics/scripts/reset_checkpoints.sh
docker compose restart spark

# 3. Rebuild image — re-bundles jars, picks up new common.py code.
docker compose build spark
docker compose up -d spark

# 4. Wipe analytics rows (rare — only if schema migration needed):
docker exec geo-postgres psql -U geo_admin -d geospatial -c \
    "TRUNCATE analytics.stream_aggregates RESTART IDENTITY;"
```

All four steps are non-destructive to the rest of the stack — backend,
geo-ml, ingestion, frontend keep running.

## Auxiliary jobs — `Py4JNetworkException` / `Received empty command` / `CANNOT_DETERMINE_TYPE`

**Symptoms** (after the timestamp fix landed):
- `analytics.stream_aggregates` filling correctly.
- `hotspots` / `anomaly` / `risk` streams emit `Py4JNetworkException`,
  `Received empty command`, or `PySparkValueError: [CANNOT_DETERMINE_TYPE]`.
- `analytics.spark_job_runs` table either empty or only has rows for
  `streaming_aggregates`.

**Root cause**: `spark.createDataFrame([row])` with implicit schema
inference on rows containing `None` / dicts / optional fields. Spark's
type inference fails on None-only or mixed-type columns. Combined with
`JSONB` / `TIMESTAMPTZ` PostgreSQL columns being fed `StringType` data
without `stringtype=unspecified` in the JDBC URL — PostgreSQL refuses the
`varchar → timestamptz` cast, the JDBC write throws, the foreachBatch
callback propagates up, and Py4J reports the broken Python channel as
`Received empty command`.

**Fix (already applied)**

1. `JDBC_URL` now includes `?stringtype=unspecified` — PostgreSQL handles
   implicit casts for every `StringType` → typed column write
   (`spark_job_runs.rows_processed → BIGINT`, `generated_at → TIMESTAMPTZ`,
   `metrics → JSONB`).
2. `write_job_run` uses an explicit `_JOB_RUN_SCHEMA`, normalises `None` →
   `""` for `domain`/`note`, and re-canonicalises `metrics` JSON; any
   exception is **logged with full traceback** but never re-raised
   (bookkeeping must never kill a stream).
3. New `safe_foreach_batch(name, fn)` helper in `common.py` wraps every
   auxiliary callback — if the user callback throws, the helper logs
   `foreachBatch[name] batch=N FAILED: ...` with traceback and lets the
   query keep running.
4. Every auxiliary stream now also gets a `queryName(...)` for clean
   correlation in the Spark UI / structured-streaming metrics.

### Re-enabling auxiliary jobs ONE BY ONE

The compose file ships with `HOTSPOTS / ANOMALY / RISK = false` so the
streaming pipeline restabilises on aggregation only. To bring each back:

```bash
# 0. Confirm baseline is healthy.
docker logs -f geo-spark | grep "write_jdbc(analytics.stream_aggregates) wrote"
docker exec geo-spark python /app/analytics/scripts/check_postgres.py
# Expect: analytics.stream_aggregates rows > 0

# 1. Enable hotspots only.
SPARK_ENABLE_HOTSPOTS=true docker compose up -d spark
docker logs -f geo-spark | grep -E "hotspots-|foreachBatch\[hotspots-"
# Expect: per-batch lines, NO Py4JNetworkException.
docker exec geo-spark python /app/analytics/scripts/check_postgres.py
# Expect: analytics.congestion_hotspots rows > 0 (after enough traffic).

# 2. Enable anomaly.
SPARK_ENABLE_HOTSPOTS=true SPARK_ENABLE_ANOMALY=true docker compose up -d spark
docker exec geo-spark python /app/analytics/scripts/check_postgres.py
# Expect: analytics.anomaly_scores rows > 0 once enough aircraft data flows.

# 3. Enable risk.
SPARK_ENABLE_HOTSPOTS=true SPARK_ENABLE_ANOMALY=true SPARK_ENABLE_RISK=true \
    docker compose up -d spark
docker exec geo-spark python /app/analytics/scripts/check_postgres.py
# Expect: analytics.risk_predictions rows > 0.

# 4. Persist the choices in your env or compose file.
```

If any step regresses, `docker logs geo-spark | grep -E "FAILED|exception"`
shows the full Python traceback (no longer hidden behind Py4J).

## What to NEVER do

- **Don't `--no-cache` rebuild the whole stack** to fix this; the jars are
  already cached in the spark image layer.
- **Don't downgrade Spark below 3.5** — the structured streaming JSON
  timestamp parser behaviour we rely on landed in 3.x.
- **Don't share a checkpoint directory between two different jobs** —
  Spark uses the directory as the stream's unique key.
- **Don't add `--packages` back** to docker-compose — it re-introduces the
  Maven dependency that we deliberately eliminated.
