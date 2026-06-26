"""Read access to the PostGIS telemetry store + ML-owned feature tables.

The ML service NEVER writes to the platform's telemetry tables — it only
reads history for feature engineering / training. It owns its own tables
(``density_snapshot``) which it creates idempotently.
"""
from __future__ import annotations

import logging
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Iterator

import psycopg2
import psycopg2.extras
from tenacity import retry, stop_after_attempt, wait_exponential

from ml.config import ml_config

logger = logging.getLogger("ml.db")


@retry(stop=stop_after_attempt(10), wait=wait_exponential(multiplier=1, min=1, max=15))
def _connect():
    return psycopg2.connect(ml_config.dsn)


@contextmanager
def db_cursor(commit: bool = False) -> Iterator[psycopg2.extras.RealDictCursor]:
    conn = _connect()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        yield cur
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def ensure_ml_schema() -> None:
    """Create ML-owned tables (idempotent)."""
    with db_cursor(commit=True) as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS density_snapshot (
                id            BIGSERIAL PRIMARY KEY,
                domain        TEXT NOT NULL,
                resolution    DOUBLE PRECISION NOT NULL,
                time_bucket   TIMESTAMPTZ NOT NULL,
                grid          JSONB NOT NULL,
                created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
            );
            CREATE INDEX IF NOT EXISTS idx_density_domain_time
                ON density_snapshot (domain, time_bucket DESC);

            CREATE TABLE IF NOT EXISTS prediction_log (
                id            BIGSERIAL PRIMARY KEY,
                domain        TEXT NOT NULL,
                generated_at  TIMESTAMPTZ NOT NULL,
                kind          TEXT NOT NULL,
                payload       JSONB NOT NULL,
                created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
            );
            CREATE INDEX IF NOT EXISTS idx_prediction_domain_time
                ON prediction_log (domain, generated_at DESC);
            """
        )
    logger.info("ml_schema_ready")


def telemetry_table_exists() -> bool:
    with db_cursor() as cur:
        cur.execute(
            "SELECT to_regclass('public.satellite_telemetry') AS t"
        )
        return cur.fetchone()["t"] is not None


def load_satellite_history(lookback_hours: int | None = None) -> list[dict]:
    """Per-observation satellite positions ordered by satellite + time.

    Returns rows: {norad_id, name, recorded_at, lon, lat, altitude_km,
    velocity_kms}. Used for feature engineering + LSTM/STGCN training.
    """
    lookback = lookback_hours or ml_config.feature_lookback_hours
    since = datetime.now(timezone.utc) - timedelta(hours=lookback)
    with db_cursor() as cur:
        cur.execute(
            """
            SELECT s.norad_id,
                   s.name,
                   st.recorded_at,
                   ST_X(st.position::geometry) AS lon,
                   ST_Y(st.position::geometry) AS lat,
                   st.altitude_km,
                   st.velocity_kms
            FROM satellite_telemetry st
            JOIN satellites s ON s.id = st.satellite_id
            WHERE st.recorded_at >= %s
              AND st.position IS NOT NULL
            ORDER BY s.norad_id, st.recorded_at
            """,
            (since,),
        )
        return [dict(r) for r in cur.fetchall()]


def load_aircraft_history(lookback_hours: int | None = None) -> list[dict]:
    lookback = lookback_hours or ml_config.feature_lookback_hours
    since = datetime.now(timezone.utc) - timedelta(hours=lookback)
    with db_cursor() as cur:
        cur.execute(
            """
            SELECT a.icao24,
                   a.callsign,
                   at.recorded_at,
                   ST_X(at.position::geometry) AS lon,
                   ST_Y(at.position::geometry) AS lat,
                   at.altitude_m,
                   at.velocity_ms,
                   at.heading_deg
            FROM aircraft_telemetry at
            JOIN aircraft a ON a.id = at.aircraft_id
            WHERE at.recorded_at >= %s
              AND at.position IS NOT NULL
            ORDER BY a.icao24, at.recorded_at
            """,
            (since,),
        )
        return [dict(r) for r in cur.fetchall()]


def save_density_snapshot(domain: str, resolution: float, grid: dict) -> None:
    with db_cursor(commit=True) as cur:
        cur.execute(
            """
            INSERT INTO density_snapshot (domain, resolution, time_bucket, grid)
            VALUES (%s, %s, now(), %s)
            """,
            (domain, resolution, psycopg2.extras.Json(grid)),
        )


def save_prediction_log(domain: str, kind: str, generated_at: str, payload: dict) -> None:
    with db_cursor(commit=True) as cur:
        cur.execute(
            """
            INSERT INTO prediction_log (domain, kind, generated_at, payload)
            VALUES (%s, %s, %s, %s)
            """,
            (domain, kind, generated_at, psycopg2.extras.Json(payload)),
        )
