"""Read-only views over the Spark analytics tables (Phase 5).

These endpoints SELECT from the `analytics.*` tables populated by the
geo-spark service. They are purely additive — the existing telemetry,
prediction and ML endpoints are untouched. If the Spark service has not yet
written any rows, every endpoint returns an empty list with HTTP 200, so the
frontend can degrade gracefully.

All routes are mounted under `/api/v1/analytics`.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import text

from app.core.logging import get_logger
from app.db.session import engine


router = APIRouter(prefix="/analytics", tags=["analytics"])
log = get_logger("api.analytics")

# Read-only mount of the Spark-trained model artifacts (Phase 5b).
_MODEL_DIR = os.environ.get("MODEL_DIR", "/app/analytics/models")


async def _safe_query(sql: str, **params: Any) -> list[dict]:
    """Execute a SELECT against PostGIS, returning [] if the table is absent."""
    try:
        async with engine.connect() as conn:
            result = await conn.execute(text(sql), params)
            return [dict(row._mapping) for row in result]
    except Exception as exc:  # table missing / DB transient — degrade gracefully
        log.warning("analytics_query_failed", error=str(exc)[:200])
        return []


def _isoify(items: list[dict]) -> list[dict]:
    """Make datetimes JSON-serialisable without pulling in a custom encoder."""
    out = []
    for row in items:
        out.append({
            k: (v.isoformat() if hasattr(v, "isoformat") else v)
            for k, v in row.items()
        })
    return out


@router.get("/summary")
async def analytics_summary() -> dict:
    """One-shot overview the Analytics dashboard can render in a single card."""
    since = datetime.now(timezone.utc) - timedelta(minutes=15)
    counts_sql = """
        SELECT
            (SELECT COUNT(*) FROM analytics.stream_aggregates  WHERE window_end  >= :since) AS aggregates,
            (SELECT COUNT(*) FROM analytics.congestion_hotspots WHERE generated_at >= :since) AS hotspots,
            (SELECT COUNT(*) FROM analytics.anomaly_scores      WHERE generated_at >= :since) AS anomalies,
            (SELECT COUNT(*) FROM analytics.risk_predictions    WHERE generated_at >= :since) AS risk_cells
    """
    last_run_sql = """
        SELECT job, status, rows_processed, duration_ms, finished_at
        FROM analytics.spark_job_runs
        ORDER BY finished_at DESC
        LIMIT 8
    """
    counts = await _safe_query(counts_sql, since=since)
    last_runs = await _safe_query(last_run_sql)
    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "window_minutes": 15,
        "counts": counts[0] if counts else {"aggregates": 0, "hotspots": 0, "anomalies": 0, "risk_cells": 0},
        "recent_runs": _isoify(last_runs),
    }


@router.get("/aggregates")
async def list_aggregates(
    domain: str = Query(default="aircraft", pattern="^(satellite|aircraft|weather)$"),
    minutes: int = Query(default=30, ge=1, le=720),
    limit: int = Query(default=120, ge=1, le=2000),
) -> dict:
    since = datetime.now(timezone.utc) - timedelta(minutes=minutes)
    rows = await _safe_query(
        """
        SELECT domain, window_start, window_end, event_count,
               avg_altitude_m, max_altitude_m, avg_velocity, distinct_keys
        FROM analytics.stream_aggregates
        WHERE domain = :domain AND window_end >= :since
        ORDER BY window_end DESC
        LIMIT :limit
        """,
        domain=domain, since=since, limit=limit,
    )
    return {"domain": domain, "count": len(rows), "items": _isoify(rows)}


@router.get("/hotspots")
async def list_hotspots(
    domain: str = Query(default="aircraft", pattern="^(satellite|aircraft)$"),
    limit: int = Query(default=12, ge=1, le=100),
) -> dict:
    rows = await _safe_query(
        """
        WITH latest AS (
            SELECT MAX(generated_at) AS t
            FROM analytics.congestion_hotspots
            WHERE domain = :domain
        )
        SELECT h.domain, h.cluster_id, h.center_lon, h.center_lat,
               h.member_count, h.radius_km, h.intensity, h.generated_at
        FROM analytics.congestion_hotspots h, latest
        WHERE h.domain = :domain
          AND h.generated_at = latest.t
        ORDER BY h.member_count DESC
        LIMIT :limit
        """,
        domain=domain, limit=limit,
    )
    return {"domain": domain, "count": len(rows), "items": _isoify(rows)}


@router.get("/anomalies")
async def list_anomalies(
    domain: str = Query(default="aircraft", pattern="^(satellite|aircraft)$"),
    minutes: int = Query(default=30, ge=1, le=720),
    limit: int = Query(default=40, ge=1, le=200),
) -> dict:
    since = datetime.now(timezone.utc) - timedelta(minutes=minutes)
    rows = await _safe_query(
        """
        SELECT domain, entity_key, score, severity, reason, generated_at
        FROM analytics.anomaly_scores
        WHERE domain = :domain AND generated_at >= :since
        ORDER BY score DESC, generated_at DESC
        LIMIT :limit
        """,
        domain=domain, since=since, limit=limit,
    )
    return {"domain": domain, "count": len(rows), "items": _isoify(rows)}


@router.get("/risk")
async def list_risk(
    domain: str = Query(default="aircraft", pattern="^(satellite|aircraft)$"),
    limit: int = Query(default=24, ge=1, le=200),
) -> dict:
    rows = await _safe_query(
        """
        WITH latest AS (
            SELECT MAX(generated_at) AS t
            FROM analytics.risk_predictions
            WHERE domain = :domain
        )
        SELECT r.domain, r.cell_key, r.center_lon, r.center_lat,
               r.current_density, r.predicted_risk, r.risk_band,
               r.horizon_min, r.model_kind, r.generated_at
        FROM analytics.risk_predictions r, latest
        WHERE r.domain = :domain
          AND r.generated_at = latest.t
        ORDER BY r.predicted_risk DESC
        LIMIT :limit
        """,
        domain=domain, limit=limit,
    )
    return {"domain": domain, "count": len(rows), "items": _isoify(rows)}


@router.get("/risk-model")
async def risk_model_summary() -> dict:
    """Lightweight summary of the Spark MLlib + XGBoost-Spark risk model.

    Reads `model_metadata.json` from the shared `spark_models` volume so the
    frontend can show a compact "model trained · RMSE x · top feature y" line
    without exposing the full pipeline internals.

    Returns ``{"status": "untrained"}`` if `analytics/training/train_xgboost.py`
    has not been run yet.
    """
    meta_path = os.path.join(_MODEL_DIR, "model_metadata.json")
    if not os.path.exists(meta_path):
        return {
            "status": "untrained",
            "model_dir": _MODEL_DIR,
            "hint": "run: docker exec geo-spark python /app/analytics/training/train_xgboost.py",
        }
    try:
        with open(meta_path, "r", encoding="utf-8") as fh:
            meta = json.load(fh)
    except Exception as exc:
        log.warning("risk_model_meta_read_failed", error=str(exc)[:200])
        return {"status": "error", "error": str(exc)[:200]}

    metrics = meta.get("metrics", {}) or {}
    top = meta.get("top_features") or []
    # Keep the API surface small + stable; full meta is on disk for the report.
    return {
        "status": "trained",
        "model_kind": meta.get("model_kind"),
        "trained_at": meta.get("trained_at"),
        "finished_at": meta.get("finished_at"),
        "duration_s": meta.get("duration_s"),
        "metrics": {
            "rmse": metrics.get("rmse"),
            "mae": metrics.get("mae"),
            "r2": metrics.get("r2"),
            "n_train": metrics.get("n_train"),
            "n_test": metrics.get("n_test"),
        },
        "top_features": [
            {"name": f.get("name"),
             "importance": f.get("importance"),
             "importance_norm": f.get("importance_norm")}
            for f in top[:5]
        ],
        "feature_cols": meta.get("feature_cols"),
        "source_table": meta.get("source_table"),
    }


@router.get("/jobs")
async def list_jobs(limit: int = Query(default=40, ge=1, le=500)) -> dict:
    rows = await _safe_query(
        """
        SELECT job, domain, status, rows_processed, duration_ms,
               note, metrics, finished_at
        FROM analytics.spark_job_runs
        ORDER BY finished_at DESC
        LIMIT :limit
        """,
        limit=limit,
    )
    return {"count": len(rows), "items": _isoify(rows)}
