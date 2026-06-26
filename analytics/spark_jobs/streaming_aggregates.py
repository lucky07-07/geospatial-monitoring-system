"""Streaming aggregations across all three telemetry domains.

Reads Kafka topics for satellite, aircraft and weather telemetry and computes
windowed counts, distinct entity keys, and altitude / velocity moments. Results
land in `analytics.stream_aggregates`.

Spark SQL is used for the windowing; PostGIS is the sink. The existing
ingestion → backend → PostGIS path is not touched.

NOTE on Kafka offsets: this job intentionally starts from `earliest`
(`DEFAULT_STARTING_OFFSETS` in `common.py`) so that on first start (with
no checkpoint) it picks up whatever is already buffered in the topic.
On subsequent restarts Spark's structured-streaming checkpoint drives
the offset; the `startingOffsets` value is ignored. To force a full
replay, wipe the matching subdirectory under `/tmp/spark-checkpoints/`
— see `analytics/scripts/reset_checkpoints.sh`.
"""
from __future__ import annotations

import logging

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType, StringType, StructField, StructType

_log = logging.getLogger("geo-spark.streaming_aggregates")

from analytics.spark_jobs.common import (
    KAFKA_TOPIC_AIRCRAFT,
    KAFKA_TOPIC_SATELLITE,
    KAFKA_TOPIC_WEATHER,
    SPARK_BATCH_INTERVAL,
    SPARK_WINDOW_SECONDS,
    checkpoint_path,
    get_spark,
    jdbc_foreach_batch,
    parse_payload,
    read_kafka_envelopes,
)


SAT_PAYLOAD_SCHEMA = StructType(
    [
        StructField("norad_id", StringType(), True),
        StructField("name", StringType(), True),
        StructField("altitude_km", DoubleType(), True),
        StructField("velocity_kms", DoubleType(), True),
    ]
)

AC_PAYLOAD_SCHEMA = StructType(
    [
        StructField("icao24", StringType(), True),
        StructField("callsign", StringType(), True),
        StructField("origin_country", StringType(), True),
        StructField("velocity_ms", DoubleType(), True),
    ]
)

WX_PAYLOAD_SCHEMA = StructType(
    [
        StructField("station_code", StringType(), True),
        StructField("station_name", StringType(), True),
        StructField("temperature_c", DoubleType(), True),
        StructField("wind_speed_ms", DoubleType(), True),
        StructField("humidity_pct", DoubleType(), True),
    ]
)


def aggregate(df: DataFrame, domain: str, key_col: str, vel_col: str | None) -> DataFrame:
    base = df.withWatermark("recorded_at", "5 minutes")
    grouped = base.groupBy(F.window("recorded_at", f"{SPARK_WINDOW_SECONDS} seconds"))

    agg = grouped.agg(
        F.count("*").alias("event_count"),
        F.avg("altitude_m").alias("avg_altitude_m"),
        F.max("altitude_m").alias("max_altitude_m"),
        F.approx_count_distinct(F.col(key_col)).alias("distinct_keys"),
        (F.avg(F.col(vel_col)) if vel_col else F.lit(None).cast(DoubleType())).alias("avg_velocity"),
    )

    return agg.select(
        F.lit(domain).alias("domain"),
        F.col("window.start").alias("window_start"),
        F.col("window.end").alias("window_end"),
        F.col("event_count").cast("long"),
        F.col("avg_altitude_m"),
        F.col("max_altitude_m"),
        F.col("avg_velocity"),
        F.col("distinct_keys").cast("long"),
        F.lit(None).cast(StringType()).alias("extra"),
    )


def start_stream(spark: SparkSession, topic: str, domain: str, payload_schema: StructType,
                 key_field: str, vel_field: str | None):
    # Explicit start banner so operators can see in `docker logs geo-spark`
    # which streams launched, against which topics, with which checkpoints.
    cp = checkpoint_path(f"agg-{domain}")
    _log.info(
        "starting stream domain=%s topic=%s checkpoint=%s batch_interval=%s",
        domain, topic, cp, SPARK_BATCH_INTERVAL,
    )

    raw = read_kafka_envelopes(spark, topic)
    typed = parse_payload(raw, payload_schema)
    enriched = typed.select(
        "recorded_at",
        "altitude_m",
        F.col(f"payload.{key_field}").alias(key_field),
        (F.col(f"payload.{vel_field}") if vel_field else F.lit(None).cast(DoubleType())).alias(vel_field or "velocity"),
    )
    vel_col = vel_field or None
    agg = aggregate(enriched, domain=domain, key_col=key_field, vel_col=vel_col)

    query = (
        agg.writeStream.outputMode("update")
        .foreachBatch(jdbc_foreach_batch("analytics.stream_aggregates"))
        .option("checkpointLocation", cp)
        .queryName(f"stream-agg-{domain}")
        .trigger(processingTime=SPARK_BATCH_INTERVAL)
        .start()
    )
    _log.info("started query id=%s name=%s", query.id, query.name)
    return query


def main() -> None:
    spark = get_spark("geo-spark-streaming-aggregates")
    queries = [
        start_stream(spark, KAFKA_TOPIC_SATELLITE, "satellite", SAT_PAYLOAD_SCHEMA, "norad_id", "velocity_kms"),
        start_stream(spark, KAFKA_TOPIC_AIRCRAFT, "aircraft", AC_PAYLOAD_SCHEMA, "icao24", "velocity_ms"),
        start_stream(spark, KAFKA_TOPIC_WEATHER, "weather", WX_PAYLOAD_SCHEMA, "station_code", "wind_speed_ms"),
    ]
    spark.streams.awaitAnyTermination()


if __name__ == "__main__":
    main()
