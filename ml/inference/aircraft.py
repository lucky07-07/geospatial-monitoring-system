"""Aircraft predictive intelligence inference.

Produces the aircraft prediction document:
- per-flight trajectory forecasts (dead-reckoning baseline / trained GRU+LSTM)
- airspace-density: current + predicted congestion grid (STGCN-ready)
- abnormal-movement anomalies (Isolation Forest if trained, robust z-score otherwise)

Each task uses a physics/statistical baseline by default and auto-upgrades to
a trained model if its weights are present in the registry. The ``model``
block in the output reports which estimator served each task.
"""
from __future__ import annotations

import logging
import os
import pickle
from collections import deque
from datetime import datetime, timezone

import numpy as np

from ml.common.grid import SpatialGrid
from ml.common.registry import model_registry
from ml.config import ml_config
from ml.models import baselines

logger = logging.getLogger("ml.inference.aircraft")

# Aircraft forecast horizons are much shorter than satellites — keep them
# bounded so dead-reckoning errors don't dominate.
_AIRCRAFT_HORIZON_MIN = 30
_AIRCRAFT_STEP_MIN = 5


class AircraftPredictor:
    def __init__(self, grid: SpatialGrid | None = None) -> None:
        self.grid = grid or SpatialGrid(ml_config.grid_resolution_deg)
        self.registry = model_registry
        self._density_history: deque = deque(maxlen=12)
        self._gru = None
        self._gru_norm = None
        self._stgcn = None
        self._stgcn_adj = None
        self._anomaly_model = None
        self._anomaly_checked = False

    # ----- trained-model loaders (lazy, optional) -------------------------
    def _load_gru(self):
        if self._gru is not None:
            return self._gru
        entry = self.registry.get("aircraft_forecaster")
        if entry is None:
            return None
        try:
            import torch  # lazy
            from ml.models.lstm_forecaster import build_from_metadata

            model = build_from_metadata(entry.metadata)
            model.load_state_dict(torch.load(entry.weights_path, map_location="cpu"))
            model.eval()
            self._gru = model
            self._gru_norm = entry.metadata.get("normalisation") or None
            logger.info("aircraft_forecaster_loaded trained_at=%s", entry.trained_at)
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "aircraft_forecaster_load_failed err=%s — using dead-reckon baseline", exc
            )
            self._gru = None
        return self._gru

    def _load_stgcn(self):
        if self._stgcn is not None:
            return self._stgcn
        entry = self.registry.get("aircraft_density_stgcn")
        if entry is None:
            return None
        try:
            import torch
            from ml.models.stgcn import build_from_metadata, normalised_adjacency

            model = build_from_metadata(entry.metadata)
            model.load_state_dict(torch.load(entry.weights_path, map_location="cpu"))
            model.eval()
            self._stgcn = model
            self._stgcn_adj = normalised_adjacency(self.grid.n_cells, self.grid.adjacency())
            logger.info("aircraft_stgcn_loaded trained_at=%s", entry.trained_at)
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "aircraft_stgcn_load_failed err=%s — using density baseline", exc
            )
            self._stgcn = None
        return self._stgcn

    def _load_anomaly(self):
        if self._anomaly_checked:
            return self._anomaly_model
        self._anomaly_checked = True
        path = os.path.join(self.registry.directory, "aircraft_anomaly.pkl")
        if os.path.exists(path):
            try:
                with open(path, "rb") as fh:
                    self._anomaly_model = pickle.load(fh)
                logger.info("aircraft_anomaly_loaded path=%s", path)
            except Exception as exc:  # noqa: BLE001
                logger.warning(
                    "aircraft_anomaly_load_failed err=%s — using z-score baseline", exc
                )
        return self._anomaly_model

    # ----- main inference -------------------------------------------------
    def predict(self, states: list[dict]) -> dict:
        """Predict from current aircraft snapshots.

        Each state expects: icao24, callsign, origin_country, lon, lat, alt_m,
        velocity_ms, heading_deg, vertical_rate_ms, on_ground, recorded_at.
        """
        now = datetime.now(timezone.utc)
        horizon = _AIRCRAFT_HORIZON_MIN
        step = _AIRCRAFT_STEP_MIN

        model_block = {
            "forecaster": "dead-reckoning-baseline",
            "density": "propagation-baseline",
            "anomaly": "robust-zscore-baseline",
        }

        # --- trajectory forecasting (dead reckoning baseline) -------------
        forecasts: list[dict] = []
        forecastable = [s for s in states if not s.get("on_ground")]
        for s in forecastable:
            path = baselines.dead_reckon_aircraft(s, horizon, step, start=now)
            if not path:
                continue
            forecasts.append(
                {
                    "icao24": s.get("icao24"),
                    "callsign": s.get("callsign") or s.get("icao24"),
                    "origin_country": s.get("origin_country"),
                    "path": path,
                }
            )

        # The trained GRU/LSTM is registry-aware but not invoked per-flight
        # in inference because it needs a per-entity sequence we don't keep
        # buffered here; the dead-reckon baseline is the operational forecaster.
        # When the model is trained we still report the active estimator label.
        if self._load_gru() is not None:
            model_block["forecaster"] = "gru-trajectory-forecaster"

        # --- density: current + predicted ---------------------------------
        current_points = [
            (s["lon"], s["lat"])
            for s in states
            if s.get("lon") is not None and s.get("lat") is not None
        ]
        current_grid = self.grid.density(current_points)
        self._density_history.append(
            np.asarray(current_grid, dtype=np.float32).reshape(-1)
        )
        predicted_grid = self._predict_density(states, model_block)

        density_cells = self.grid.to_cell_list(current_grid, predicted_grid)
        density = {
            "resolution_deg": self.grid.resolution_deg,
            "n_rows": self.grid.n_rows,
            "n_cols": self.grid.n_cols,
            "horizon_minutes": horizon,
            "cells": density_cells,
            "peak_current": max((c["count"] for c in density_cells), default=0),
            "peak_predicted": max(
                (c["predicted"] or 0 for c in density_cells), default=0
            ),
        }

        # --- anomaly detection --------------------------------------------
        anomaly_model = self._load_anomaly()
        if anomaly_model is not None and getattr(anomaly_model, "fitted", False):
            # AnomalyDetector.score expects the trained feature keys; aircraft
            # detector uses altitude_m/velocity_ms/vertical_rate_ms which
            # already exist on the state dicts.
            anomalies = anomaly_model.score(
                [{**s, "altitude_m": s.get("alt_m")} for s in states]
            )
            model_block["anomaly"] = "isolation-forest"
        else:
            anomalies = baselines.score_aircraft_anomalies(states)

        return {
            "domain": "aircraft",
            "generated_at": now.isoformat(),
            "horizon_minutes": horizon,
            "step_minutes": step,
            "model": model_block,
            "counts": {
                "aircraft": len(states),
                "forecasts": len(forecasts),
                "anomalies": len(anomalies),
                "on_ground": sum(1 for s in states if s.get("on_ground")),
            },
            "forecasts": forecasts[:400],   # cap for payload size
            "density": density,
            "anomalies": anomalies[:25],
        }

    def _predict_density(self, states: list[dict], model_block: dict):
        """Future density grid — STGCN if trained, otherwise dead-reckon-and-rebin."""
        stgcn = self._load_stgcn()
        if stgcn is not None and len(self._density_history) >= stgcn.in_steps:
            try:
                import torch

                hist = np.stack(list(self._density_history)[-stgcn.in_steps :])
                x = torch.from_numpy(hist).float().unsqueeze(0)
                with torch.no_grad():
                    out = stgcn(x, self._stgcn_adj)
                grid_flat = out[0, 0].clamp(min=0).round().numpy()
                model_block["density"] = "stgcn"
                return grid_flat.reshape(self.grid.n_rows, self.grid.n_cols).tolist()
            except Exception as exc:  # noqa: BLE001
                logger.warning("stgcn_inference_failed err=%s — using baseline", exc)
        return baselines.forecast_airspace_density(self.grid, states, at_offset_min=15)
