"""Spark MLlib statistical anomaly scoring for aircraft telemetry.

Approach (intentionally lightweight, complements — not replaces — the geo-ml
Isolation Forest):

    1. Read aircraft telemetry windowed at 5 minutes.
    2. Per micro-batch, compute robust z-scores over altitude_m + velocity_ms
       using Spark SQL (median absolute deviation surrogate via approx_percentile).
    3. Flag rows whose combined z-score exceeds a band:
        z < 2.5 -> low
        z < 4.0 -> medium
        else    -> high
    4. Persist into `analytics.anomaly_scores`.

The geo-ml Isolation Forest output (published to `geo.predictions.aircraft`)
remains the canonical anomaly source used by the dashboard; this is a parallel
scalable view useful when traffic is heavy.
"""
from __future__ import annotations

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType, StringType, StructField, StructType

from analytics.spark_jobs.common import (
    KAFKA_TOPIC_AIRCRAFT,
    SPARK_BATCH_INTERVAL,
    checkpoint_path,
    get_spark,
    jdbc_foreach_batch,
    now_utc,
    parse_payload,
    read_kafka_envelopes,
    safe_foreach_batch,
    write_job_run,
    JobRun,
)


AC_PAYLOAD_SCHEMA = StructType(
    [
        StructField("icao24", StringType(), True),
        StructField("callsign", StringType(), True),
        StructField("velocity_ms", DoubleType(), True),
    ]
)


def _score_batch(spark: SparkSession, batch_df: DataFrame) -> DataFrame:
    df = parse_payload(batch_df, AC_PAYLOAD_SCHEMA).select(
        F.col("payload.icao24").alias("entity_key"),
        F.col("payload.callsign").alias("callsign"),
        F.col("altitude_m"),
        F.col("payload.velocity_ms").alias("velocity_ms"),
    ).filter(F.col("entity_key").isNotNull())

    n = df.count()
    if n < 20:
        empty = StructType(
            [
                StructField("domain", StringType()),
                StructField("entity_key", StringType()),
                StructField("score", DoubleType()),
                StructField("severity", StringType()),
                StructField("reason", StringType()),
                StructField("features", StringType()),
                StructField("generated_at", StringType()),
            ]
        )
        return spark.createDataFrame([], empty)

    stats = df.select(
        F.expr("percentile_approx(altitude_m, 0.5)").alias("alt_med"),
        F.expr("percentile_approx(velocity_ms, 0.5)").alias("vel_med"),
        F.expr("percentile_approx(abs(altitude_m - (select percentile_approx(altitude_m, 0.5) from __THIS__)), 0.5)").alias("alt_mad_dummy"),
    )

    # MAD computation done via two-pass approach to keep SQL portable.
    alt_med = df.approxQuantile("altitude_m", [0.5], 0.05)[0] or 0.0
    vel_med = df.approxQuantile("velocity_ms", [0.5], 0.05)[0] or 0.0

    mad_df = df.withColumn("d_alt", F.abs(F.col("altitude_m") - F.lit(alt_med))) \
               .withColumn("d_vel", F.abs(F.col("velocity_ms") - F.lit(vel_med)))
    alt_mad = mad_df.approxQuantile("d_alt", [0.5], 0.05)[0] or 1.0
    vel_mad = mad_df.approxQuantile("d_vel", [0.5], 0.05)[0] or 1.0

    # Robust z = |x - median| / (1.4826 * MAD); clamp MAD>0 so we don't divide by 0.
    scored = df.withColumn("z_alt", F.abs(F.col("altitude_m") - F.lit(alt_med)) /
                                     F.greatest(F.lit(1e-6), F.lit(1.4826 * (alt_mad or 1.0)))) \
               .withColumn("z_vel", F.abs(F.col("velocity_ms") - F.lit(vel_med)) /
                                     F.greatest(F.lit(1e-6), F.lit(1.4826 * (vel_mad or 1.0)))) \
               .withColumn("score", F.sqrt(F.col("z_alt") * F.col("z_alt") +
                                            F.col("z_vel") * F.col("z_vel")))

    flagged = scored.filter(F.col("score") > 2.5).select(
        F.lit("aircraft").alias("domain"),
        F.col("entity_key"),
        F.col("score").cast(DoubleType()),
        F.when(F.col("score") > 4.0, "high")
         .when(F.col("score") > 3.0, "medium")
         .otherwise("low").alias("severity"),
        F.concat(F.lit("robust-z altitude+velocity (alt z="),
                 F.round(F.col("z_alt"), 2),
                 F.lit(", vel z="),
                 F.round(F.col("z_vel"), 2),
                 F.lit(")")).alias("reason"),
        F.to_json(F.struct("altitude_m", "velocity_ms", "z_alt", "z_vel")).alias("features"),
        F.lit(now_utc().isoformat()).alias("generated_at"),
    )
    return flagged


def main() -> None:
    spark = get_spark("geo-spark-anomaly-scoring")
    raw = read_kafka_envelopes(spark, KAFKA_TOPIC_AIRCRAFT)
    sink = jdbc_foreach_batch("analytics.anomaly_scores")

    def _sink(batch_df: DataFrame, batch_id: int) -> None:
        run = JobRun(job="anomaly_scoring", domain="aircraft")
        try:
            out = _score_batch(spark, batch_df)
            rows = out.count()
            if rows:
                sink(out, batch_id)
            run.finish(status="ok", rows=rows)
        except Exception as exc:  # pragma: no cover
            run.finish(status="error", note=str(exc)[:240])
        write_job_run(spark, run)

    query = (
        raw.writeStream.outputMode("append")
        .foreachBatch(safe_foreach_batch("anomaly-aircraft", _sink))
        .option("checkpointLocation", checkpoint_path("anomaly-aircraft"))
        .queryName("anomaly-aircraft")
        .trigger(processingTime=SPARK_BATCH_INTERVAL)
        .start()
    )
    query.awaitTermination()


if __name__ == "__main__":
    main()
