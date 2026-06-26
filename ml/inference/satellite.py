"""Satellite predictive intelligence inference.

Produces the satellite prediction document:
- per-satellite orbital trajectory forecasts
- conjunction-risk events
- current + predicted orbital density grids (STGCN spatial graph)
- orbital-behaviour anomalies

Each task runs a physics/statistical baseline by default and auto-upgrades
to a trained model if its weights are present in the registry. The output's
``model`` block reports which estimator served each task — a confidence cue
for the UI.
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

logger = logging.getLogger("ml.inference.satellite")


class SatellitePredictor:
    def __init__(self, grid: SpatialGrid | None = None) -> None:
        self.grid = grid or SpatialGrid(ml_config.grid_resolution_deg)
        self.registry = model_registry
        # rolling density history feeds the STGCN when it is trained
        self._density_history: deque = deque(maxlen=12)
        self._stgcn = None
        self._stgcn_adj = None
        self._anomaly_model = None
        self._anomaly_checked = False

    # ----- trained-model loaders (lazy, optional) -------------------------
    def _load_stgcn(self):
        if self._stgcn is not None:
            return self._stgcn
        entry = self.registry.get("satellite_density_stgcn")
        if entry is None:
            return None
        try:
            import torch  # lazy — only if a trained model exists
            from ml.models.stgcn import build_from_metadata, normalised_adjacency

            model = build_from_metadata(entry.metadata)
            model.load_state_dict(torch.load(entry.weights_path, map_location="cpu"))
            model.eval()
            edges = self.grid.adjacency()
            self._stgcn = model
            self._stgcn_adj = normalised_adjacency(self.grid.n_cells, edges)
            logger.info("stgcn_loaded trained_at=%s", entry.trained_at)
        except Exception as exc:  # noqa: BLE001
            logger.warning("stgcn_load_failed err=%s — using density baseline", exc)
            self._stgcn = None
        return self._stgcn

    def _load_anomaly(self):
        if self._anomaly_checked:
            return self._anomaly_model
        self._anomaly_checked = True
        path = os.path.join(self.registry.directory, "satellite_anomaly.pkl")
        if os.path.exists(path):
            try:
                with open(path, "rb") as fh:
                    self._anomaly_model = pickle.load(fh)
                logger.info("anomaly_model_loaded path=%s", path)
            except Exception as exc:  # noqa: BLE001
                logger.warning("anomaly_load_failed err=%s — using z-score baseline", exc)
        return self._anomaly_model

    # ----- main inference -------------------------------------------------
    def predict(self, states: list[dict]) -> dict:
        """states: current satellite snapshots with norad_id, name, tle, position,
        altitude_km, velocity_kms."""
        now = datetime.now(timezone.utc)
        horizon = ml_config.forecast_horizon_min
        step = ml_config.forecast_step_min

        model_block = {
            "forecaster": "sgp4-physics-baseline",
            "density": "propagation-baseline",
            "anomaly": "robust-zscore-baseline",
            "conjunction": "analytic-screening",
        }

        # --- orbital trajectory forecasting (SGP4 physics) ----------------
        forecasts: dict[str, dict] = {}
        for s in states:
            tle = s.get("tle") or {}
            l1, l2 = tle.get("line1"), tle.get("line2")
            if not l1 or not l2:
                continue
            path = baselines.forecast_orbit(l1, l2, horizon, step, start=now)
            if path:
                forecasts[str(s["norad_id"])] = {"name": s.get("name"), "path": path}

        forecast_list = [
            {"norad_id": int(k), "name": v["name"], "path": v["path"]}
            for k, v in forecasts.items()
        ]

        # --- conjunction-risk screening -----------------------------------
        conjunctions = baselines.screen_conjunctions(
            forecasts, ml_config.conjunction_threshold_km
        )

        # --- orbital density: current + predicted -------------------------
        current_points = [
            (s["position"]["longitude"], s["position"]["latitude"])
            for s in states
            if s.get("position")
        ]
        current_grid = self.grid.density(current_points)
        self._density_history.append(
            np.asarray(current_grid, dtype=np.float32).reshape(-1)
        )

        predicted_grid = self._predict_density(forecasts, model_block)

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

        # --- orbital anomaly detection ------------------------------------
        anomaly_model = self._load_anomaly()
        if anomaly_model is not None and getattr(anomaly_model, "fitted", False):
            anomalies = anomaly_model.score(states)
            model_block["anomaly"] = "isolation-forest"
        else:
            anomalies = baselines.score_orbital_anomalies(states)

        return {
            "domain": "satellite",
            "generated_at": now.isoformat(),
            "horizon_minutes": horizon,
            "step_minutes": step,
            "model": model_block,
            "counts": {
                "satellites": len(states),
                "forecasts": len(forecast_list),
                "conjunctions": len(conjunctions),
                "anomalies": len(anomalies),
            },
            "forecasts": forecast_list,
            "conjunctions": conjunctions[:30],
            "density": density,
            "anomalies": anomalies[:20],
        }

    def _predict_density(self, forecasts: dict, model_block: dict):
        """Future density grid — STGCN if trained, else propagate-and-rebin."""
        stgcn = self._load_stgcn()
        if stgcn is not None and len(self._density_history) >= stgcn.in_steps:
            try:
                import torch

                hist = np.stack(list(self._density_history)[-stgcn.in_steps :])
                x = torch.from_numpy(hist).float().unsqueeze(0)  # [1, T, N]
                with torch.no_grad():
                    out = stgcn(x, self._stgcn_adj)              # [1, T_out, N]
                grid_flat = out[0, 0].clamp(min=0).round().numpy()
                model_block["density"] = "stgcn"
                return grid_flat.reshape(self.grid.n_rows, self.grid.n_cols).tolist()
            except Exception as exc:  # noqa: BLE001
                logger.warning("stgcn_inference_failed err=%s — using baseline", exc)
        # baseline: propagate every satellite ~30 min ahead and re-bin
        return baselines.forecast_density(self.grid, forecasts, at_offset_min=30)
