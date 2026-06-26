"""Spark MLlib KMeans congestion-hotspot analysis (aircraft + satellite).

This streaming job:

    1. Reads a window of telemetry from Kafka.
    2. Per micro-batch, runs a small KMeans (`pyspark.ml.clustering.KMeans`)
       over lon/lat features prepared via `VectorAssembler`.
    3. Computes per-cluster member count + a crude radius (max distance from
       center) and an intensity score (members / total).
    4. Writes results to `analytics.congestion_hotspots` and emits a
       `spark_job_runs` summary row.

The geo-ml STGCN / density-baseline path is independent and untouched — this
adds a scalable parallel hotspot view sourced from Spark MLlib.
"""
from __future__ import annotations

import math
from typing import Iterable

from pyspark.ml.clustering import KMeans
from pyspark.ml.feature import VectorAssembler
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType, IntegerType, StringType, StructField, StructType

from analytics.spark_jobs.common import (
    KAFKA_TOPIC_AIRCRAFT,
    KAFKA_TOPIC_SATELLITE,
    SPARK_BATCH_INTERVAL,
    checkpoint_path,
    get_spark,
    jdbc_foreach_batch,
    now_utc,
    read_kafka_envelopes,
    safe_foreach_batch,
    write_job_run,
    JobRun,
)


# Tunables — kept tight to keep micro-batches under a few seconds.
K_AIRCRAFT = 6
K_SATELLITE = 5
MIN_BATCH_ROWS = 12  # below this we skip clustering for the batch


def _haversine_km(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    r = 6371.0
    dlon = math.radians(lon2 - lon1)
    dlat = math.radians(lat2 - lat1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    )
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def _cluster_batch(spark: SparkSession, batch_df: DataFrame, domain: str, k: int) -> DataFrame:
    """Fit KMeans on the current micro-batch and return one row per cluster."""
    positions = (
        batch_df.filter(F.col("longitude").isNotNull() & F.col("latitude").isNotNull())
        .select("longitude", "latitude")
    )
    n = positions.count()
    if n < MIN_BATCH_ROWS:
        # Return empty frame with the destination schema so foreachBatch is happy.
        empty_schema = StructType(
            [
                StructField("domain", StringType()),
                StructField("cluster_id", IntegerType()),
                StructField("center_lon", DoubleType()),
                StructField("center_lat", DoubleType()),
                StructField("member_count", IntegerType()),
                StructField("radius_km", DoubleType()),
                StructField("intensity", DoubleType()),
                StructField("generated_at", StringType()),
            ]
        )
        return spark.createDataFrame([], empty_schema)

    assembler = VectorAssembler(inputCols=["longitude", "latitude"], outputCol="features")
    feats = assembler.transform(positions)
    effective_k = max(2, min(k, max(2, n // 6)))
    model = KMeans(k=effective_k, seed=42, maxIter=20).fit(feats)

    preds = model.transform(feats).select("longitude", "latitude", "prediction")
    centers = model.clusterCenters()

    # Collect to driver — KMeans output is tiny (k <= 6).
    pred_rows = preds.collect()
    by_cluster: dict[int, list[tuple[float, float]]] = {}
    for r in pred_rows:
        by_cluster.setdefault(int(r["prediction"]), []).append((r["longitude"], r["latitude"]))

    out_rows = []
    total = max(1, n)
    gen = now_utc()
    for cid, pts in by_cluster.items():
        clon, clat = centers[cid][0], centers[cid][1]
        radius = max((_haversine_km(clon, clat, p[0], p[1]) for p in pts), default=0.0)
        out_rows.append(
            {
                "domain": domain,
                "cluster_id": int(cid),
                "center_lon": float(clon),
                "center_lat": float(clat),
                "member_count": int(len(pts)),
                "radius_km": float(radius),
                "intensity": float(len(pts)) / total,
                "generated_at": gen,
            }
        )

    out_schema = StructType(
        [
            StructField("domain", StringType()),
            StructField("cluster_id", IntegerType()),
            StructField("center_lon", DoubleType()),
            StructField("center_lat", DoubleType()),
            StructField("member_count", IntegerType()),
            StructField("radius_km", DoubleType()),
            StructField("intensity", DoubleType()),
            StructField("generated_at", StringType()),
        ]
    )
    return spark.createDataFrame(out_rows, out_schema)


def start_stream(spark: SparkSession, topic: str, domain: str, k: int):
    raw = read_kafka_envelopes(spark, topic)

    sink = jdbc_foreach_batch("analytics.congestion_hotspots")

    def _sink(batch_df: DataFrame, batch_id: int) -> None:
        run = JobRun(job="congestion_hotspots", domain=domain)
        try:
            clustered = _cluster_batch(spark, batch_df, domain=domain, k=k)
            rows = clustered.count()
            if rows:
                sink(clustered, batch_id)
            run.finish(status="ok", rows=rows, metrics={"k": k})
        except Exception as exc:  # pragma: no cover
            run.finish(status="error", note=str(exc)[:240])
        write_job_run(spark, run)

    # `safe_foreach_batch` keeps the streaming query alive even when the
    # callback throws — it just logs a full traceback. Critical for the
    # auxiliary jobs because a single bad batch must not kill the stream.
    return (
        raw.writeStream.outputMode("append")
        .foreachBatch(safe_foreach_batch(f"hotspots-{domain}", _sink))
        .option("checkpointLocation", checkpoint_path(f"hotspots-{domain}"))
        .queryName(f"hotspots-{domain}")
        .trigger(processingTime=SPARK_BATCH_INTERVAL)
        .start()
    )


def main() -> None:
    spark = get_spark("geo-spark-congestion-hotspots")
    start_stream(spark, KAFKA_TOPIC_AIRCRAFT, "aircraft", K_AIRCRAFT)
    start_stream(spark, KAFKA_TOPIC_SATELLITE, "satellite", K_SATELLITE)
    spark.streams.awaitAnyTermination()


if __name__ == "__main__":
    main()
