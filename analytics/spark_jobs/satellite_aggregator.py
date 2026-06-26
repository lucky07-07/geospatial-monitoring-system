"""Sample Spark Structured Streaming job (Phase 2 ready).

Consumes satellite telemetry from Kafka and produces per-minute aggregates
keyed by satellite id. In Phase 1 this serves as the integration template
for the analytics layer.
"""
import os

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import (
    DoubleType,
    StringType,
    StructField,
    StructType,
    TimestampType,
)


KAFKA_BOOTSTRAP = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
TOPIC = os.environ.get("KAFKA_TOPIC_SATELLITE", "geo.satellite.telemetry")


def build_schema() -> StructType:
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
        ]
    )


def main() -> None:
    spark = (
        SparkSession.builder.appName("satellite-aggregator")
        .config(
            "spark.jars.packages",
            "org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.2",
        )
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")

    schema = build_schema()
    raw = (
        spark.readStream.format("kafka")
        .option("kafka.bootstrap.servers", KAFKA_BOOTSTRAP)
        .option("subscribe", TOPIC)
        .option("startingOffsets", "latest")
        .load()
    )

    parsed = (
        raw.selectExpr("CAST(value AS STRING) AS json")
        .select(F.from_json("json", schema).alias("evt"))
        .select("evt.*")
    )

    agg = (
        parsed.withWatermark("recorded_at", "5 minutes")
        .groupBy(F.window("recorded_at", "1 minute"), F.col("source"))
        .agg(
            F.count("*").alias("events"),
            F.avg("position.altitude_m").alias("avg_altitude_m"),
        )
    )

    query = (
        agg.writeStream.outputMode("update")
        .format("console")
        .option("truncate", False)
        .start()
    )
    query.awaitTermination()


if __name__ == "__main__":
    main()
