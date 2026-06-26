"""Unified entrypoint for the geo-spark service.

Starts every Spark Structured Streaming job in one driver JVM so we only
spin up one Spark session per container — much lighter than one spark-submit
per job.

Job set:
    - streaming_aggregates    (Spark SQL windowed aggregations)
    - congestion_hotspots     (Spark MLlib · KMeans)
    - anomaly_scoring         (Spark MLlib · robust z-score)
    - risk_xgboost            (XGBoost-Spark or Spark GBT fallback)

Each job writes to its dedicated `analytics.*` PostGIS table. None of them
read or modify the operational telemetry tables, the ML registry or the
prediction store — Spark is a strictly additive analytics layer.
"""
from __future__ import annotations

import logging
import os
import signal
import sys
import time

from analytics.spark_jobs.common import get_spark
from analytics.spark_jobs import (
    anomaly_scoring,
    congestion_hotspots,
    risk_xgboost,
    streaming_aggregates,
)


LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
logging.basicConfig(
    level=LOG_LEVEL,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
log = logging.getLogger("geo-spark.runner")


ENABLE_STREAM_AGG = os.environ.get("SPARK_ENABLE_STREAM_AGG", "true").lower() == "true"
ENABLE_HOTSPOTS = os.environ.get("SPARK_ENABLE_HOTSPOTS", "true").lower() == "true"
ENABLE_ANOMALY = os.environ.get("SPARK_ENABLE_ANOMALY", "true").lower() == "true"
ENABLE_RISK = os.environ.get("SPARK_ENABLE_RISK", "true").lower() == "true"

# Optional staggered start so the JVM is not slammed during cold boot.
STARTUP_DELAY_S = float(os.environ.get("SPARK_STARTUP_STAGGER_S", "5"))


def main() -> None:
    log.info(
        "geo-spark starting (stream_agg=%s hotspots=%s anomaly=%s risk=%s)",
        ENABLE_STREAM_AGG, ENABLE_HOTSPOTS, ENABLE_ANOMALY, ENABLE_RISK,
    )

    spark = get_spark("geo-spark-runner")

    started = []
    try:
        if ENABLE_STREAM_AGG:
            from analytics.spark_jobs.streaming_aggregates import (
                SAT_PAYLOAD_SCHEMA, AC_PAYLOAD_SCHEMA, WX_PAYLOAD_SCHEMA, start_stream as agg_start,
            )
            from analytics.spark_jobs.common import (
                KAFKA_TOPIC_SATELLITE, KAFKA_TOPIC_AIRCRAFT, KAFKA_TOPIC_WEATHER,
            )
            started.append(agg_start(spark, KAFKA_TOPIC_SATELLITE, "satellite", SAT_PAYLOAD_SCHEMA, "norad_id", "velocity_kms"))
            started.append(agg_start(spark, KAFKA_TOPIC_AIRCRAFT, "aircraft", AC_PAYLOAD_SCHEMA, "icao24", "velocity_ms"))
            started.append(agg_start(spark, KAFKA_TOPIC_WEATHER, "weather", WX_PAYLOAD_SCHEMA, "station_code", "wind_speed_ms"))
            log.info("streaming_aggregates: started 3 streams")
            time.sleep(STARTUP_DELAY_S)

        if ENABLE_HOTSPOTS:
            from analytics.spark_jobs.common import KAFKA_TOPIC_AIRCRAFT, KAFKA_TOPIC_SATELLITE
            started.append(congestion_hotspots.start_stream(spark, KAFKA_TOPIC_AIRCRAFT, "aircraft", k=6))
            started.append(congestion_hotspots.start_stream(spark, KAFKA_TOPIC_SATELLITE, "satellite", k=5))
            log.info("congestion_hotspots: started 2 streams")
            time.sleep(STARTUP_DELAY_S)

        if ENABLE_ANOMALY:
            from analytics.spark_jobs.common import KAFKA_TOPIC_AIRCRAFT
            from analytics.spark_jobs.anomaly_scoring import _score_batch
            from analytics.spark_jobs.common import (
                checkpoint_path, jdbc_foreach_batch, read_kafka_envelopes,
                safe_foreach_batch, write_job_run, JobRun,
                SPARK_BATCH_INTERVAL,
            )
            raw = read_kafka_envelopes(spark, KAFKA_TOPIC_AIRCRAFT)
            sink = jdbc_foreach_batch("analytics.anomaly_scores")

            def _sink_anom(batch_df, batch_id):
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

            started.append(
                raw.writeStream.outputMode("append")
                .foreachBatch(safe_foreach_batch("anomaly-aircraft", _sink_anom))
                .option("checkpointLocation", checkpoint_path("anomaly-aircraft"))
                .queryName("anomaly-aircraft")
                .trigger(processingTime=SPARK_BATCH_INTERVAL)
                .start()
            )
            log.info("anomaly_scoring: started")
            time.sleep(STARTUP_DELAY_S)

        if ENABLE_RISK:
            from analytics.spark_jobs.common import KAFKA_TOPIC_AIRCRAFT, KAFKA_TOPIC_SATELLITE
            started.append(risk_xgboost.start_stream(spark, KAFKA_TOPIC_AIRCRAFT, "aircraft"))
            started.append(risk_xgboost.start_stream(spark, KAFKA_TOPIC_SATELLITE, "satellite"))
            log.info("risk_xgboost: started 2 streams")

        log.info("geo-spark: %d total streaming queries active", len(started))

        def _shutdown(*_):
            log.info("shutdown signal received — stopping queries")
            for q in started:
                try:
                    q.stop()
                except Exception:  # pragma: no cover
                    pass
            spark.stop()
            sys.exit(0)

        signal.signal(signal.SIGTERM, _shutdown)
        signal.signal(signal.SIGINT, _shutdown)

        spark.streams.awaitAnyTermination()

    except Exception as exc:
        log.exception("geo-spark: fatal error %s", exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
