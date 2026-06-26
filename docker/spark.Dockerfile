# =============================================================================
# geo-spark — PySpark Structured Streaming + Spark MLlib + XGBoost-Spark
#
# This image is fully isolated from the existing backend / ml / ingestion
# services. It only consumes Kafka telemetry and writes to the PostGIS
# `analytics.*` tables.
# =============================================================================
FROM apache/spark:3.5.1

USER root

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYSPARK_PYTHON=python3 \
    SPARK_CHECKPOINT_DIR=/tmp/spark-checkpoints

WORKDIR /app

# -----------------------------------------------------------------------------
# Pre-bundle the Spark Kafka connector + Postgres JDBC into /opt/spark/jars/
# so spark-submit never has to hit Maven Central at runtime. Removes the
# `--packages` arg from docker-compose entirely, makes cold-start offline-
# safe, and eliminates a class of "Spark won't consume Kafka because the
# package failed to resolve" silent failures.
#
# Versions pinned to match the apache/spark:3.5.1 base image. The transitive
# closure for spark-sql-kafka-0-10 needs three companion jars; we fetch them
# explicitly rather than relying on Ivy resolution.
# -----------------------------------------------------------------------------
ARG MAVEN_CENTRAL=https://repo1.maven.org/maven2
RUN set -eux \
    && mkdir -p /tmp/spark-checkpoints && chmod -R 1777 /tmp/spark-checkpoints \
    && cd /opt/spark/jars \
    && curl -fsSL -o spark-sql-kafka-0-10_2.12-3.5.1.jar \
        ${MAVEN_CENTRAL}/org/apache/spark/spark-sql-kafka-0-10_2.12/3.5.1/spark-sql-kafka-0-10_2.12-3.5.1.jar \
    && curl -fsSL -o spark-token-provider-kafka-0-10_2.12-3.5.1.jar \
        ${MAVEN_CENTRAL}/org/apache/spark/spark-token-provider-kafka-0-10_2.12/3.5.1/spark-token-provider-kafka-0-10_2.12-3.5.1.jar \
    && curl -fsSL -o kafka-clients-3.4.1.jar \
        ${MAVEN_CENTRAL}/org/apache/kafka/kafka-clients/3.4.1/kafka-clients-3.4.1.jar \
    && curl -fsSL -o commons-pool2-2.11.1.jar \
        ${MAVEN_CENTRAL}/org/apache/commons/commons-pool2/2.11.1/commons-pool2-2.11.1.jar \
    && curl -fsSL -o postgresql-42.7.3.jar \
        ${MAVEN_CENTRAL}/org/postgresql/postgresql/42.7.3/postgresql-42.7.3.jar

COPY analytics/requirements.txt /app/analytics/requirements.txt
RUN pip install --no-cache-dir -r /app/analytics/requirements.txt

COPY analytics /app/analytics

# Make `python -m analytics.runner` discoverable.
ENV PYTHONPATH=/app

# A friendly default; docker-compose passes the explicit command.
# Note: no `--packages` — Kafka + JDBC jars are pre-bundled above.
CMD ["spark-submit", \
     "--master", "local[*]", \
     "--conf", "spark.driver.bindAddress=0.0.0.0", \
     "/app/analytics/runner.py"]
