-- =============================================================================
-- Phase 5 — Spark analytics output tables.
--
-- These tables are written by the geo-spark service (PySpark Structured
-- Streaming + Spark MLlib + XGBoost-Spark) and read read-only by the FastAPI
-- backend through /api/v1/analytics/*.
--
-- They are isolated under the `analytics` schema so they cannot collide with
-- the operational telemetry tables created by SQLAlchemy.
-- =============================================================================

CREATE SCHEMA IF NOT EXISTS analytics;

-- -----------------------------------------------------------------------------
-- 1. Streaming aggregations (windowed counts / avg / max per domain)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS analytics.stream_aggregates (
    id              BIGSERIAL PRIMARY KEY,
    domain          TEXT NOT NULL,
    window_start    TIMESTAMPTZ NOT NULL,
    window_end      TIMESTAMPTZ NOT NULL,
    event_count     BIGINT NOT NULL DEFAULT 0,
    avg_altitude_m  DOUBLE PRECISION,
    max_altitude_m  DOUBLE PRECISION,
    avg_velocity    DOUBLE PRECISION,
    distinct_keys   BIGINT,
    extra           JSONB,
    inserted_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_stream_agg_domain_time
    ON analytics.stream_aggregates (domain, window_end DESC);

-- -----------------------------------------------------------------------------
-- 2. Congestion hotspots (KMeans cluster centers + member counts)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS analytics.congestion_hotspots (
    id              BIGSERIAL PRIMARY KEY,
    domain          TEXT NOT NULL,
    cluster_id      INTEGER NOT NULL,
    center_lon      DOUBLE PRECISION NOT NULL,
    center_lat      DOUBLE PRECISION NOT NULL,
    member_count    INTEGER NOT NULL,
    radius_km       DOUBLE PRECISION,
    intensity       DOUBLE PRECISION,
    generated_at    TIMESTAMPTZ NOT NULL,
    inserted_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_hotspots_domain_time
    ON analytics.congestion_hotspots (domain, generated_at DESC);

-- -----------------------------------------------------------------------------
-- 3. Anomaly analytics (statistical / MLlib-derived scores per entity)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS analytics.anomaly_scores (
    id              BIGSERIAL PRIMARY KEY,
    domain          TEXT NOT NULL,
    entity_key      TEXT NOT NULL,
    score           DOUBLE PRECISION NOT NULL,
    severity        TEXT NOT NULL,
    reason          TEXT,
    features        JSONB,
    generated_at    TIMESTAMPTZ NOT NULL,
    inserted_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_anomaly_domain_time
    ON analytics.anomaly_scores (domain, generated_at DESC);

-- -----------------------------------------------------------------------------
-- 4. XGBoost-Spark predictions (congestion / risk forecasts)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS analytics.risk_predictions (
    id              BIGSERIAL PRIMARY KEY,
    domain          TEXT NOT NULL,
    cell_key        TEXT NOT NULL,        -- e.g. "lon_bin:lat_bin"
    center_lon      DOUBLE PRECISION,
    center_lat      DOUBLE PRECISION,
    current_density INTEGER,
    predicted_risk  DOUBLE PRECISION NOT NULL,
    risk_band       TEXT NOT NULL,        -- low | medium | high
    horizon_min     INTEGER,
    model_kind      TEXT,                 -- "xgboost-spark" | "spark-gbt" | "mllib-ridge"
    generated_at    TIMESTAMPTZ NOT NULL,
    inserted_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_risk_domain_time
    ON analytics.risk_predictions (domain, generated_at DESC);

-- -----------------------------------------------------------------------------
-- 5. Spark job run summary (lightweight observability)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS analytics.spark_job_runs (
    id              BIGSERIAL PRIMARY KEY,
    job             TEXT NOT NULL,
    domain          TEXT,
    status          TEXT NOT NULL,
    rows_processed  BIGINT,
    duration_ms     INTEGER,
    note            TEXT,
    metrics         JSONB,
    started_at      TIMESTAMPTZ NOT NULL,
    finished_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_spark_runs_time
    ON analytics.spark_job_runs (finished_at DESC);

-- -----------------------------------------------------------------------------
-- Permissions — keep the app user able to read+write the analytics schema.
-- Postgres init runs as the bootstrap superuser, so grants apply to the
-- application role (POSTGRES_USER) used by both backend and Spark.
-- -----------------------------------------------------------------------------
DO $$
DECLARE
    app_role TEXT := current_user;
BEGIN
    EXECUTE format('GRANT USAGE ON SCHEMA analytics TO %I', app_role);
    EXECUTE format('GRANT ALL ON ALL TABLES IN SCHEMA analytics TO %I', app_role);
    EXECUTE format('GRANT ALL ON ALL SEQUENCES IN SCHEMA analytics TO %I', app_role);
END $$;
