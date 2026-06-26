"""Telemetry → per-entity position sequences for trajectory models.

Turns the flat PostGIS telemetry history into ordered, resampled sequences
suitable for LSTM/GRU training and evaluation.
"""
from __future__ import annotations

import logging
from collections import defaultdict
from datetime import datetime

import numpy as np

from ml.common.db import load_aircraft_history, load_satellite_history

logger = logging.getLogger("ml.features.telemetry")


def _as_ts(value) -> float:
    if isinstance(value, datetime):
        return value.timestamp()
    return float(value)


def build_entity_sequences(
    domain: str,
    min_length: int = 8,
    lookback_hours: int | None = None,
) -> dict[str, np.ndarray]:
    """Per-entity ordered feature sequences.

    Returns {entity_key: ndarray[T, F]} where F is:
      - satellite: [lon, lat, altitude_km, velocity_kms]
      - aircraft:  [lon, lat, altitude_m, velocity_ms, heading_deg]
    Only entities with >= ``min_length`` observations are kept.
    """
    if domain == "satellite":
        rows = load_satellite_history(lookback_hours)
        key_field = "norad_id"
        feat_fields = ("lon", "lat", "altitude_km", "velocity_kms")
    elif domain == "aircraft":
        rows = load_aircraft_history(lookback_hours)
        key_field = "icao24"
        feat_fields = ("lon", "lat", "altitude_m", "velocity_ms", "heading_deg")
    else:
        raise ValueError(f"unsupported domain: {domain}")

    by_entity: dict[str, list] = defaultdict(list)
    for r in rows:
        key = str(r[key_field])
        feats = [float(r[f]) if r[f] is not None else 0.0 for f in feat_fields]
        by_entity[key].append((_as_ts(r["recorded_at"]), feats))

    sequences: dict[str, np.ndarray] = {}
    for key, samples in by_entity.items():
        if len(samples) < min_length:
            continue
        samples.sort(key=lambda s: s[0])
        sequences[key] = np.asarray([s[1] for s in samples], dtype=np.float32)

    logger.info(
        "entity_sequences domain=%s entities=%d (>=%d obs)",
        domain, len(sequences), min_length,
    )
    return sequences


def make_windows(
    sequence: np.ndarray, input_len: int, horizon: int
) -> tuple[np.ndarray, np.ndarray]:
    """Sliding (X, y) windows from one entity sequence for supervised training."""
    xs, ys = [], []
    total = input_len + horizon
    for start in range(0, len(sequence) - total + 1):
        xs.append(sequence[start : start + input_len])
        ys.append(sequence[start + input_len : start + total, :2])  # predict lon/lat
    if not xs:
        return np.empty((0, input_len, sequence.shape[1])), np.empty((0, horizon, 2))
    return np.asarray(xs, dtype=np.float32), np.asarray(ys, dtype=np.float32)


def build_training_windows(
    domain: str, input_len: int = 6, horizon: int = 3, lookback_hours: int | None = None
) -> tuple[np.ndarray, np.ndarray]:
    """Aggregate supervised windows across all entities."""
    seqs = build_entity_sequences(domain, min_length=input_len + horizon, lookback_hours=lookback_hours)
    all_x, all_y = [], []
    for seq in seqs.values():
        x, y = make_windows(seq, input_len, horizon)
        if len(x):
            all_x.append(x)
            all_y.append(y)
    if not all_x:
        return (
            np.empty((0, input_len, 0), dtype=np.float32),
            np.empty((0, horizon, 2), dtype=np.float32),
        )
    return np.concatenate(all_x), np.concatenate(all_y)
