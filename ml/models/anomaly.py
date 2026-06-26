"""Anomaly detection — Isolation Forest over entity-state features.

Trains on the recent population of entity states and flags outliers
(unusual orbital behaviour, abnormal aircraft movement). Uses scikit-learn,
which is in the lean inference runtime, so the trained detector can run
in-process without torch.

Until a model is trained the inference service falls back to the robust
z-score baseline in ``ml.models.baselines``.
"""
from __future__ import annotations

import logging

import numpy as np
from sklearn.ensemble import IsolationForest

logger = logging.getLogger("ml.models.anomaly")


SATELLITE_FEATURES = ("altitude_km", "velocity_kms")
AIRCRAFT_FEATURES = ("altitude_m", "velocity_ms", "vertical_rate_ms")


def _matrix(states: list[dict], fields: tuple[str, ...]) -> np.ndarray:
    return np.array(
        [[float(s.get(f) or 0.0) for f in fields] for s in states],
        dtype=np.float64,
    )


class AnomalyDetector:
    """Thin wrapper around IsolationForest with feature bookkeeping."""

    def __init__(self, fields: tuple[str, ...], contamination: float = 0.05) -> None:
        self.fields = fields
        self.model = IsolationForest(
            n_estimators=128,
            contamination=contamination,
            random_state=42,
        )
        self._fitted = False

    def fit(self, states: list[dict]) -> "AnomalyDetector":
        x = _matrix(states, self.fields)
        if len(x) >= 10:
            self.model.fit(x)
            self._fitted = True
            logger.info("anomaly_detector_fitted samples=%d fields=%s", len(x), self.fields)
        return self

    @property
    def fitted(self) -> bool:
        return self._fitted

    def score(self, states: list[dict]) -> list[dict]:
        """Return anomalies: items with normalised score + reason."""
        if not self._fitted or not states:
            return []
        x = _matrix(states, self.fields)
        raw = -self.model.score_samples(x)        # higher = more anomalous
        flags = self.model.predict(x)             # -1 = outlier
        lo, hi = raw.min(), raw.max()
        span = (hi - lo) or 1.0
        out = []
        for i, s in enumerate(states):
            if flags[i] != -1:
                continue
            norm = float((raw[i] - lo) / span)
            out.append(
                {
                    "key": s.get("norad_id") or s.get("icao24"),
                    "name": s.get("name") or s.get("callsign"),
                    "score": round(norm, 3),
                    "reason": "isolation-forest outlier on " + ", ".join(self.fields),
                    "severity": "high" if norm > 0.66 else "medium",
                }
            )
        out.sort(key=lambda a: a["score"], reverse=True)
        return out


def satellite_detector(contamination: float = 0.05) -> AnomalyDetector:
    return AnomalyDetector(SATELLITE_FEATURES, contamination)


def aircraft_detector(contamination: float = 0.05) -> AnomalyDetector:
    return AnomalyDetector(AIRCRAFT_FEATURES, contamination)
