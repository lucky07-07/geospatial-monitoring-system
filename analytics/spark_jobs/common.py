"""Shared helpers for the Phase 5 Spark analytics layer.

These helpers are intentionally tiny and side-effect free so the individual
streaming jobs stay readable. The Spark service is kept fully isolated from
the rest of the platform — it only:

    - reads Kafka telemetry topics
    - writes results to PostGIS (`analytics.*` tables) via JDBC
    - emits optional summary rows into `analytics.spark_job_runs`

It does NOT touch the existing telemetry tables, the ML registry, or the
prediction store. The geo-ml PyTorch inference service remains the
authoritative LSTM/GRU/STGCN/Isolation-Forest path; Spark is a parallel
scalable analytics layer that augments it.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import (
    DoubleType,
    StringType,
    StructField,
    StructType,
    TimestampType,
)


# -----------------------------------------------------------------------------
# Environment
# -----------------------------------------------------------------------------
KAFKA_BOOTSTRAP = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
KAFKA_TOPIC_SATELLITE = os.environ.get("KAFKA_TOPIC_SATELLITE", "geo.satellite.telemetry")
KAFKA_TOPIC_AIRCRAFT = os.environ.get("KAFKA_TOPIC_AIRCRAFT", "geo.aircraft.telemetry")
KAFKA_TOPIC_WEATHER = os.environ.get("KAFKA_TOPIC_WEATHER", "geo.weather.observations")

POSTGRES_HOST = os.environ.get("POSTGRES_HOST", "postgres")
POSTGRES_PORT = os.environ.get("POSTGRES_PORT", "5432")
POSTGRES_DB = os.environ.get("POSTGRES_DB", "geospatial")
POSTGRES_USER = os.environ.get("POSTGRES_USER", "geo_admin")
POSTGRES_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "geo_secret")

# `stringtype=unspecified` tells the PostgreSQL JDBC driver to send strings
# as untyped values, which lets PostgreSQL apply its normal implicit casts.
# Without this, Spark writes of `StringType` into `TIMESTAMPTZ` / `JSONB` /
# `BIGINT` columns fail with `ERROR: column ... is of type X but expression
# is of type character varying`. This was the trailing root cause of the
# auxiliary `hotspots` / `anomaly` / `risk` foreachBatch failures (Py4J
# bubbled the JDBC exception up as `Received empty command`).
JDBC_URL = (
    f"jdbc:postgresql://{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"
    "?stringtype=unspecified"
)
JDBC_PROPERTIES = {
    "user": POSTGRES_USER,
    "password": POSTGRES_PASSWORD,
    "driver": "org.postgresql.Driver",
    "stringtype": "unspecified",
}

CHECKPOINT_DIR = os.environ.get("SPARK_CHECKPOINT_DIR", "/tmp/spark-checkpoints")

# Job intervals (seconds) — modest defaults to keep load light on a laptop.
SPARK_WINDOW_SECONDS = int(os.environ.get("SPARK_WINDOW_SECONDS", "60"))
SPARK_BATCH_INTERVAL = os.environ.get("SPARK_BATCH_INTERVAL", "30 seconds")
SPARK_LOG_LEVEL = os.environ.get("SPARK_LOG_LEVEL", "WARN")


# -----------------------------------------------------------------------------
# Spark session
# -----------------------------------------------------------------------------
def get_spark(app_name: str, extra_packages: Iterable[str] | None = None) -> SparkSession:
    """Return a SparkSession with the Kafka + PostgreSQL JDBC drivers preloaded.

    Spark packages are pulled at first invocation by `spark-submit`. We keep the
    list short and version-pinned so resolution is deterministic.
    """
    packages = [
        "org.postgresql:postgresql:42.7.3",
    ]
    if extra_packages:
        packages.extend(extra_packages)

    spark = (
        SparkSession.builder.appName(app_name)
        .config("spark.jars.packages", ",".join(packages))
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.streaming.schemaInference", "true")
        .config("spark.sql.shuffle.partitions", os.environ.get("SPARK_SHUFFLE_PARTITIONS", "4"))
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel(SPARK_LOG_LEVEL)
    return spark


# -----------------------------------------------------------------------------
# Envelope schema (matches ingestion/common/envelope.py TelemetryEnvelope)
# -----------------------------------------------------------------------------
def envelope_schema() -> StructType:
    return StructType(
        [
            StructField("domain", StringType(), False),
            StructField("source", StringType(), True),
            StructField("event_id", StringType(), False),
            StructField("recorded_at", TimestampType(), True),
            StructField(
                "position",
                StructType(
                    [
                        StructField("longitude", DoubleType(), True),
                        StructField("latitude", DoubleType(), True),
                        StructField("altitude_m", DoubleType(), True),
                    ]
                ),
                True,
            ),
            # `payload` is a free-form JSON object. We keep it as a string and
            # let each job parse the fields it actually needs.
            StructField("payload_json", StringType(), True),
        ]
    )


# Default Kafka offset position for streaming jobs. `earliest` is safer on
# cold-start: it replays whatever is already in the topic so aggregates start
# producing rows immediately. With Spark structured-streaming checkpoints
# the offset is then driven by the checkpoint, not by this default.
DEFAULT_STARTING_OFFSETS = os.environ.get("SPARK_KAFKA_STARTING_OFFSETS", "earliest")


# Outer-envelope schema for `from_json`. **Critical**: declaring
# `recorded_at` as `TimestampType` lets Spark's JSON parser handle the
# full ISO 8601 form that the ingestion adapters emit (e.g.
# `2026-05-15T21:00:00.123456+00:00`). Doing the parse via
# `to_timestamp(get_json_object(...))` instead silently returns NULL for
# anything with a `T` separator or timezone offset, which then makes the
# downstream `withWatermark` drop **every** row — the symptom being an
# always-empty `analytics.stream_aggregates` table even though ingestion
# is publishing thousands of events.
_OUTER_SCHEMA = StructType(
    [
        StructField("domain", StringType(), True),
        StructField("source", StringType(), True),
        StructField("event_id", StringType(), True),
        StructField("recorded_at", TimestampType(), True),
        StructField(
            "position",
            StructType(
                [
                    StructField("longitude", DoubleType(), True),
                    StructField("latitude", DoubleType(), True),
                    StructField("altitude_m", DoubleType(), True),
                ]
            ),
            True,
        ),
    ]
)


def read_kafka_envelopes(
    spark: SparkSession,
    topic: str,
    starting_offsets: str | None = None,
) -> DataFrame:
    """Read a Kafka topic of TelemetryEnvelope JSON and return a typed DataFrame.

    Robust ISO 8601 timestamp parsing — see `_OUTER_SCHEMA` docstring above
    for why this matters.
    """
    starting_offsets = starting_offsets or DEFAULT_STARTING_OFFSETS

    raw = (
        spark.readStream.format("kafka")
        .option("kafka.bootstrap.servers", KAFKA_BOOTSTRAP)
        .option("subscribe", topic)
        .option("startingOffsets", starting_offsets)
        .option("failOnDataLoss", "false")
        # Bound per-trigger throughput so a cold-start replay doesn't OOM
        # the driver. 2 000 events / partition / trigger is comfortable.
        .option("maxOffsetsPerTrigger", os.environ.get("SPARK_MAX_OFFSETS_PER_TRIGGER", "2000"))
        .load()
    )

    str_value = raw.selectExpr("CAST(value AS STRING) AS json")

    # Use a single typed `from_json` for the outer envelope so the timestamp
    # parser is the schema-aware JSON one, not Spark's default
    # `yyyy-MM-dd HH:mm:ss` text parser. Keep `payload` as raw JSON for the
    # downstream domain-specific `from_json` in `parse_payload`.
    parsed = str_value.select(
        F.from_json("json", _OUTER_SCHEMA).alias("env"),
        F.get_json_object("json", "$.payload").alias("payload_json"),
    ).select(
        F.col("env.domain").alias("domain"),
        F.col("env.source").alias("source"),
        F.col("env.event_id").alias("event_id"),
        # Final safety net: if recorded_at is still null (malformed envelope),
        # fall back to processing time so the row still lands in a window
        # instead of being silently dropped by withWatermark.
        F.coalesce(F.col("env.recorded_at"), F.current_timestamp()).alias("recorded_at"),
        F.col("env.position.longitude").alias("longitude"),
        F.col("env.position.latitude").alias("latitude"),
        F.col("env.position.altitude_m").alias("altitude_m"),
        F.col("payload_json"),
    )
    return parsed


def parse_payload(df: DataFrame, schema: StructType) -> DataFrame:
    """Parse the nested `payload_json` column against a domain-specific schema."""
    return df.withColumn("payload", F.from_json("payload_json", schema)).drop("payload_json")


# -----------------------------------------------------------------------------
# PostGIS JDBC writer
# -----------------------------------------------------------------------------
import logging  # noqa: E402

_log = logging.getLogger("geo-spark.sink")
if not _log.handlers:
    # Make sure micro-batch diagnostics actually surface in `docker logs`.
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    _log.addHandler(_h)
    _log.setLevel(os.environ.get("SPARK_SINK_LOG_LEVEL", "INFO").upper())


def write_jdbc(df: DataFrame, table: str, mode: str = "append") -> int:
    """Write a (micro-batch) DataFrame into PostGIS via JDBC.

    Returns the number of rows written. `table` should be schema-qualified
    e.g. `analytics.stream_aggregates`.

    Replaces the previous `df.rdd.isEmpty()` short-circuit, which:
      1. forced a full RDD materialisation on every batch (expensive),
      2. could mis-report emptiness under lazy planning,
      3. and crucially provided **no log line** when a batch was skipped —
         which made it impossible to tell whether the stream was idle vs
         silently failing during the empty-stream-aggregates outage.
    We now ALWAYS log batch count and write outcome.
    """
    rows = df.count()
    if rows == 0:
        _log.debug("write_jdbc(%s) empty batch — skipped", table)
        return 0
    try:
        (
            df.write.format("jdbc")
            .option("url", JDBC_URL)
            .option("dbtable", table)
            .option("user", POSTGRES_USER)
            .option("password", POSTGRES_PASSWORD)
            .option("driver", "org.postgresql.Driver")
            .mode(mode)
            .save()
        )
        _log.info("write_jdbc(%s) wrote %d rows", table, rows)
    except Exception as exc:
        _log.error("write_jdbc(%s) FAILED rows=%d err=%s", table, rows, exc)
        raise
    return rows


def jdbc_foreach_batch(table: str, mode: str = "append"):
    """Return a `foreachBatch` sink that writes each micro-batch to PostGIS.

    Every invocation logs `batch=N table=… rows=…` so operators can confirm
    in `docker logs geo-spark` whether Spark is actually flushing rows.
    """

    def _sink(batch_df: DataFrame, batch_id: int) -> None:  # noqa: D401
        try:
            rows = write_jdbc(batch_df, table=table, mode=mode)
            _log.info("foreachBatch table=%s batch=%d rows=%d", table, batch_id, rows)
        except Exception as exc:  # surfaced + re-raised by write_jdbc
            _log.error("foreachBatch table=%s batch=%d ERROR=%s", table, batch_id, exc)
            raise

    return _sink


# -----------------------------------------------------------------------------
# Job-run logging (lightweight observability)
# -----------------------------------------------------------------------------
@dataclass
class JobRun:
    job: str
    domain: str | None = None
    status: str = "ok"
    rows: int = 0
    duration_ms: int = 0
    note: str | None = None
    metrics: dict | None = None

    @property
    def started_at(self) -> datetime:
        return self._started_at

    def __post_init__(self) -> None:
        self._started_at = datetime.now(timezone.utc)
        self._t0 = time.monotonic()

    def finish(self, status: str = "ok", rows: int = 0, note: str | None = None,
               metrics: dict | None = None) -> None:
        self.status = status
        self.rows = rows
        self.note = note
        self.metrics = metrics
        self.duration_ms = int((time.monotonic() - self._t0) * 1000)

    def to_row(self) -> dict:
        return {
            "job": self.job,
            "domain": self.domain,
            "status": self.status,
            "rows_processed": int(self.rows),
            "duration_ms": int(self.duration_ms),
            "note": self.note,
            "metrics": json.dumps(self.metrics or {}),
            "started_at": self._started_at,
        }

_JOB_RUN_SCHEMA = StructType([
    StructField("job", StringType(), False),
    StructField("domain", StringType(), True),
    StructField("status", StringType(), True),
    # All-string columns — relies on JDBC `stringtype=unspecified` so
    # PostgreSQL can implicit-cast into BIGINT / INTEGER / JSONB / TIMESTAMPTZ.
    # This was the failing piece on hotspots/anomaly/risk job-run inserts.
    StructField("rows_processed", StringType(), True),
    StructField("duration_ms", StringType(), True),
    StructField("note", StringType(), True),
    StructField("metrics", StringType(), True),
    StructField("started_at", TimestampType(), True),
])


def write_job_run(spark: SparkSession, run: JobRun) -> None:
    """Append one row to `analytics.spark_job_runs` for operational tracing.

    Defensive: any exception is logged but never re-raised — a failed
    bookkeeping write must NEVER take down the parent streaming job.
    """
    try:
        row = run.to_row()
        # Normalise None → safe defaults so the explicit schema never trips
        # on missing fields (the schema is nullable, but `from_dict` schema
        # inference inside Spark can still get confused on None-only cols).
        row["domain"] = row.get("domain") or ""
        row["note"] = row.get("note") or ""
        row["rows_processed"] = str(row.get("rows_processed", 0))
        row["duration_ms"] = str(row.get("duration_ms", 0))
        # `metrics` is already a JSON string from JobRun.to_row(); re-emit
        # canonically so malformed input never reaches the DB.
        try:
            row["metrics"] = json.dumps(json.loads(row.get("metrics") or "{}"))
        except (TypeError, ValueError):
            row["metrics"] = "{}"

        row_df = spark.createDataFrame([row], schema=_JOB_RUN_SCHEMA)
        write_jdbc(row_df, "analytics.spark_job_runs", mode="append")
    except Exception as exc:  # pragma: no cover — log but never propagate
        _log.exception("write_job_run failed (non-fatal): %s", exc)

def safe_foreach_batch(name: str, fn):
    """Wrap a `foreachBatch` callback so a Python exception logs a traceback
    instead of taking down the JVM<->Python bridge with `Py4JNetworkException`
    / `Received empty command`. All downstream auxiliary jobs (hotspots,
    anomaly, risk) should route through this wrapper.
    """

    def _wrapped(batch_df, batch_id):  # noqa: ANN001
        try:
            fn(batch_df, batch_id)
        except Exception as exc:
            _log.exception("foreachBatch[%s] batch=%s FAILED: %s", name, batch_id, exc)
            # Do NOT re-raise: Spark's foreachBatch contract says raising kills
            # the streaming query. For auxiliary observability jobs we prefer
            # to keep the stream alive and surface the error in the logs.

    return _wrapped


# -----------------------------------------------------------------------------
# Misc shared helpers
# -----------------------------------------------------------------------------
def checkpoint_path(name: str) -> str:
    return os.path.join(CHECKPOINT_DIR, name)


def now_utc() -> datetime:
    return datetime.now(timezone.utc)
