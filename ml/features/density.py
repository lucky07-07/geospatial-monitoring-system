"""Telemetry → spatio-temporal density grids for the STGCN congestion models.

A density series is a sequence of grid snapshots (graph signals over time):
shape ``[T, n_cells]``. The STGCN consumes this plus the grid adjacency.
"""
from __future__ import annotations

import logging
from collections import defaultdict
from datetime import datetime

import numpy as np

from ml.common.db import load_aircraft_history, load_satellite_history
from ml.common.grid import SpatialGrid

logger = logging.getLogger("ml.features.density")


def density_from_points(grid: SpatialGrid, points: list[tuple[float, float]]) -> np.ndarray:
    """Flatten a single density grid to a [n_cells] graph signal."""
    g = grid.density(points)
    return np.asarray(g, dtype=np.float32).reshape(-1)


def _bucket(ts, bucket_seconds: int) -> int:
    if isinstance(ts, datetime):
        ts = ts.timestamp()
    return int(ts // bucket_seconds)


def build_density_series(
    domain: str,
    grid: SpatialGrid,
    bucket_seconds: int = 300,
    lookback_hours: int | None = None,
) -> tuple[np.ndarray, list[int]]:
    """Temporal sequence of density grids.

    Returns (series[T, n_cells], bucket_ids[T]). Each timestep is the count of
    distinct entities observed in each cell during that time bucket.
    """
    if domain == "satellite":
        rows = load_satellite_history(lookback_hours)
    elif domain == "aircraft":
        rows = load_aircraft_history(lookback_hours)
    else:
        raise ValueError(f"unsupported domain: {domain}")

    # bucket -> cell_index -> set(entity positions) ; count points per cell
    buckets: dict[int, list[tuple[float, float]]] = defaultdict(list)
    for r in rows:
        if r["lon"] is None or r["lat"] is None:
            continue
        buckets[_bucket(r["recorded_at"], bucket_seconds)].append((r["lon"], r["lat"]))

    bucket_ids = sorted(buckets.keys())
    series = np.zeros((len(bucket_ids), grid.n_cells), dtype=np.float32)
    for i, bid in enumerate(bucket_ids):
        series[i] = density_from_points(grid, buckets[bid])

    logger.info(
        "density_series domain=%s timesteps=%d cells=%d",
        domain, len(bucket_ids), grid.n_cells,
    )
    return series, bucket_ids


def make_density_windows(
    series: np.ndarray, input_len: int, horizon: int
) -> tuple[np.ndarray, np.ndarray]:
    """Sliding (X, y) windows over the density series for STGCN training."""
    xs, ys = [], []
    total = input_len + horizon
    for start in range(0, len(series) - total + 1):
        xs.append(series[start : start + input_len])
        ys.append(series[start + input_len : start + total])
    if not xs:
        n_cells = series.shape[1] if series.ndim == 2 else 0
        return (
            np.empty((0, input_len, n_cells), dtype=np.float32),
            np.empty((0, horizon, n_cells), dtype=np.float32),
        )
    return np.asarray(xs, dtype=np.float32), np.asarray(ys, dtype=np.float32)
