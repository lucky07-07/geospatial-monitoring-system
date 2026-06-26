from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import text

from app.db.session import engine
from app.services.prediction_store import prediction_store

router = APIRouter(prefix="/predictions", tags=["predictions"])


@router.get("")
async def list_predictions() -> dict:
    """Per-domain prediction-store summary (model, counts, freshness)."""
    return {"domains": await prediction_store.stats()}


@router.get("/satellite")
async def satellite_prediction() -> dict:
    """Latest satellite predictive intelligence document.

    Shape::
        {
          domain, generated_at, horizon_minutes, step_minutes,
          model: {forecaster, density, anomaly, conjunction},
          counts: {satellites, forecasts, conjunctions, anomalies},
          forecasts:    [{norad_id, name, path: [{t_offset_min, lon, lat, alt_km}]}],
          conjunctions: [{a, b, tca_minutes, min_distance_km, risk, severity}],
          density:      {resolution_deg, n_rows, n_cols, cells, peak_current, peak_predicted},
          anomalies:    [{norad_id, name, score, reason, severity}],
        }
    """
    doc = await prediction_store.get("satellite")
    if doc is None:
        raise HTTPException(
            status_code=503,
            detail="Satellite predictions not yet available — ML service is warming up.",
        )
    return doc


@router.get("/aircraft")
async def aircraft_prediction() -> dict:
    """Latest aircraft predictive intelligence document.

    Shape::
        {
          domain, generated_at, horizon_minutes, step_minutes,
          model: {forecaster, density, anomaly},
          counts: {aircraft, forecasts, anomalies, on_ground},
          forecasts: [{icao24, callsign, origin_country, path: [{t_offset_min, lon, lat, alt_m, velocity_ms}]}],
          density:   {resolution_deg, n_rows, n_cols, cells, peak_current, peak_predicted},
          anomalies: [{icao24, name, score, reason, severity}],
        }
    """
    doc = await prediction_store.get("aircraft")
    if doc is None:
        raise HTTPException(
            status_code=503,
            detail="Aircraft predictions not yet available — ML service is warming up.",
        )
    return doc


@router.get("/history")
async def prediction_history(
    domain: str = Query(default="satellite", pattern="^(satellite|aircraft)$"),
    minutes: int = Query(default=30, ge=1, le=720),
    limit: int = Query(default=120, ge=1, le=2000),
) -> dict:
    """Compact prediction history from the ``prediction_log`` table.

    The ML service writes one summary row per inference cycle. The analytics
    timeline + replay UI reads back the last `minutes` of those rows for the
    requested domain — counts, anomalies, conjunctions, density peaks, etc.
    """
    since = datetime.now(timezone.utc) - timedelta(minutes=minutes)
    sql = text(
        """
        SELECT generated_at, payload
        FROM prediction_log
        WHERE domain = :domain AND generated_at >= :since
        ORDER BY generated_at DESC
        LIMIT :limit
        """
    )
    async with engine.connect() as conn:
        result = await conn.execute(
            sql, {"domain": domain, "since": since, "limit": limit}
        )
        rows = result.fetchall()
    # Return oldest -> newest so the frontend can render a timeline left-to-right.
    items = list(reversed([
        {
            "generated_at": r.generated_at.isoformat() if hasattr(r.generated_at, "isoformat") else str(r.generated_at),
            **(r.payload or {}),
        }
        for r in rows
    ]))
    return {"domain": domain, "count": len(items), "items": items}
