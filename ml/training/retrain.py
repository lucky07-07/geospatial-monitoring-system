"""Periodic retraining workflow.

Runs every trainer in sequence + fits the Isolation Forest anomaly detectors,
then reports the resulting registry state. Designed to be invoked on a
schedule (cron / scheduled job) — each trainer no-ops safely when history is
still too thin, so this is safe to run from day one.

Usage (needs ml/requirements-train.txt):
    python -m ml.training.retrain
"""
from __future__ import annotations

import logging
import pickle

from ml.common.db import load_aircraft_history, load_satellite_history
from ml.common.registry import model_registry
from ml.models.anomaly import aircraft_detector, satellite_detector
from ml.training import train_lstm, train_stgcn

logger = logging.getLogger("ml.training.retrain")


def _latest_states(rows: list[dict], key: str) -> list[dict]:
    latest: dict = {}
    for r in rows:
        latest[r[key]] = r
    return list(latest.values())


def fit_anomaly_detectors() -> dict:
    """Fit + persist Isolation Forest detectors over the recent population."""
    results = {}

    sat_states = _latest_states(load_satellite_history(lookback_hours=6), "norad_id")
    sat_det = satellite_detector()
    sat_det.fit(sat_states)
    if sat_det.fitted:
        path = f"{model_registry.directory}/satellite_anomaly.pkl"
        with open(path, "wb") as fh:
            pickle.dump(sat_det, fh)
        model_registry.save_metadata(
            "satellite_anomaly",
            kind="isolation-forest",
            metrics={"train_samples": len(sat_states)},
        )
        results["satellite_anomaly"] = f"fitted ({len(sat_states)} samples)"
    else:
        results["satellite_anomaly"] = "insufficient data — z-score baseline retained"

    ac_states = _latest_states(load_aircraft_history(lookback_hours=2), "icao24")
    ac_det = aircraft_detector()
    ac_det.fit(ac_states)
    if ac_det.fitted:
        path = f"{model_registry.directory}/aircraft_anomaly.pkl"
        with open(path, "wb") as fh:
            pickle.dump(ac_det, fh)
        model_registry.save_metadata(
            "aircraft_anomaly",
            kind="isolation-forest",
            metrics={"train_samples": len(ac_states)},
        )
        results["aircraft_anomaly"] = f"fitted ({len(ac_states)} samples)"
    else:
        results["aircraft_anomaly"] = "insufficient data — z-score baseline retained"

    return results


def run() -> None:
    logging.basicConfig(
        level="INFO", format="%(asctime)s %(levelname)s %(name)s %(message)s"
    )
    logger.info("retrain_started")
    report = {}

    try:
        report["satellite_density_stgcn"] = (
            "trained" if train_stgcn.train(domain="satellite") else "skipped (thin data)"
        )
    except Exception as exc:  # noqa: BLE001
        report["satellite_density_stgcn"] = f"error: {exc}"

    try:
        report["aircraft_forecaster"] = (
            "trained" if train_lstm.train(domain="aircraft", cell="gru") else "skipped (thin data)"
        )
    except Exception as exc:  # noqa: BLE001
        report["aircraft_forecaster"] = f"error: {exc}"

    try:
        report.update(fit_anomaly_detectors())
    except Exception as exc:  # noqa: BLE001
        report["anomaly_detectors"] = f"error: {exc}"

    logger.info("retrain_complete report=%s", report)
    logger.info("registry_state=%s", model_registry.status() or "baselines-only")


if __name__ == "__main__":
    run()
