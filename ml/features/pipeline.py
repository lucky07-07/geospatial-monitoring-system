"""Feature-engineering orchestration / materialisation entrypoint.

Run standalone to materialise the current spatio-temporal feature state into
the ML-owned ``density_snapshot`` table — gives the STGCN training a growing,
queryable history independent of raw telemetry retention:

    python -m ml.features.pipeline
"""
from __future__ import annotations

import logging

from ml.common.db import (
    ensure_ml_schema,
    load_aircraft_history,
    load_satellite_history,
    save_density_snapshot,
    telemetry_table_exists,
)
from ml.common.grid import SpatialGrid
from ml.config import ml_config

logger = logging.getLogger("ml.features.pipeline")


def materialise_density(domain: str, grid: SpatialGrid) -> dict:
    """Aggregate the most recent telemetry into a density grid + persist it."""
    if domain == "satellite":
        rows = load_satellite_history(lookback_hours=1)
    elif domain == "aircraft":
        rows = load_aircraft_history(lookback_hours=1)
    else:
        raise ValueError(domain)

    # keep only the latest position per entity for an instantaneous snapshot
    latest: dict = {}
    key = "norad_id" if domain == "satellite" else "icao24"
    for r in rows:
        latest[r[key]] = r
    points = [
        (r["lon"], r["lat"])
        for r in latest.values()
        if r["lon"] is not None and r["lat"] is not None
    ]
    density_grid = grid.density(points)
    snapshot = {
        "resolution_deg": grid.resolution_deg,
        "n_rows": grid.n_rows,
        "n_cols": grid.n_cols,
        "grid": density_grid,
        "entities": len(points),
    }
    save_density_snapshot(domain, grid.resolution_deg, snapshot)
    logger.info("density_materialised domain=%s entities=%d", domain, len(points))
    return snapshot


def run() -> None:
    logging.basicConfig(
        level=ml_config.log_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    ensure_ml_schema()
    if not telemetry_table_exists():
        logger.warning("telemetry tables not present yet — nothing to materialise")
        return
    grid = SpatialGrid(ml_config.grid_resolution_deg)
    for domain in ("satellite", "aircraft"):
        try:
            materialise_density(domain, grid)
        except Exception as exc:  # noqa: BLE001
            logger.warning("materialise_failed domain=%s err=%s", domain, exc)


if __name__ == "__main__":
    run()
