"""ML model registry status — read-only view for the analytics dashboard.

The ML inference service writes trained-weight metadata into a shared volume
(``/app/ml/registry``). This endpoint walks that directory and reports each
registered model so the UI can light up "model active / baseline" indicators
without reaching into the ML container.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone

from fastapi import APIRouter

from app.services.prediction_store import prediction_store

router = APIRouter(prefix="/ml", tags=["ml"])

_REGISTRY_DIR = os.environ.get("ML_REGISTRY_DIR", "/app/ml/registry")

# Canonical task descriptors — what each registry key represents.
_TASKS = [
    {
        "key": "satellite_forecaster", "kind_default": "lstm-trajectory-forecaster",
        "task": "Satellite trajectory forecasting",
        "domain": "satellite", "baseline": "sgp4-physics-baseline",
    },
    {
        "key": "satellite_density_stgcn", "kind_default": "stgcn-congestion-forecaster",
        "task": "Orbital congestion forecasting",
        "domain": "satellite", "baseline": "propagation-baseline",
    },
    {
        "key": "satellite_anomaly", "kind_default": "isolation-forest",
        "task": "Orbital anomaly detection",
        "domain": "satellite", "baseline": "robust-zscore-baseline",
    },
    {
        "key": "aircraft_forecaster", "kind_default": "gru-trajectory-forecaster",
        "task": "Aircraft trajectory forecasting",
        "domain": "aircraft", "baseline": "dead-reckoning-baseline",
    },
    {
        "key": "aircraft_density_stgcn", "kind_default": "stgcn-congestion-forecaster",
        "task": "Airspace congestion forecasting",
        "domain": "aircraft", "baseline": "propagation-baseline",
    },
    {
        "key": "aircraft_anomaly", "kind_default": "isolation-forest",
        "task": "Aircraft anomaly detection",
        "domain": "aircraft", "baseline": "robust-zscore-baseline",
    },
]


def _read_metadata(key: str) -> dict | None:
    path = os.path.join(_REGISTRY_DIR, f"{key}.json")
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError):
        return None


def _weights_present(key: str) -> bool:
    for ext in (".pt", ".pkl"):
        if os.path.exists(os.path.join(_REGISTRY_DIR, f"{key}{ext}")):
            return True
    return False


@router.get("/status")
async def ml_status() -> dict:
    """Per-task ML status: baseline vs trained, last train time, metrics, and live counts."""
    pred_stats = await prediction_store.stats()
    tasks = []
    trained_count = 0
    for t in _TASKS:
        meta = _read_metadata(t["key"])
        has_weights = _weights_present(t["key"])
        active = bool(meta and has_weights)
        if active:
            trained_count += 1
        tasks.append(
            {
                "key": t["key"],
                "task": t["task"],
                "domain": t["domain"],
                "kind": (meta or {}).get("kind", t["kind_default"]),
                "active_model": (meta or {}).get("kind") if active else t["baseline"],
                "baseline": t["baseline"],
                "trained": active,
                "trained_at": (meta or {}).get("trained_at"),
                "metrics": (meta or {}).get("metrics", {}),
            }
        )

    return {
        "registry_dir": _REGISTRY_DIR,
        "registry_dir_exists": os.path.isdir(_REGISTRY_DIR),
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "trained_models": trained_count,
        "total_tasks": len(_TASKS),
        "tasks": tasks,
        "live": {
            domain: {
                "generated_at": info.get("generated_at"),
                "received_at": info.get("received_at"),
                "counts": info.get("counts", {}),
                "model": info.get("model", {}),
            }
            for domain, info in pred_stats.items()
        },
    }
