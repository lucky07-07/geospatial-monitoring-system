"""LSTM/GRU trajectory forecaster (PyTorch).

A sequence-to-sequence recurrent forecaster: encodes a window of past entity
states and predicts the next ``horizon`` (lon, lat) positions. Used for
aircraft trajectory forecasting and as a learned alternative to SGP4 for
satellites once enough history accumulates.

torch is imported here only — the inference service imports this module
lazily and only when trained weights exist in the registry.
"""
from __future__ import annotations

import torch
import torch.nn as nn


class TrajectoryForecaster(nn.Module):
    """Recurrent encoder + linear decoder over a fixed prediction horizon.

    Args:
        n_features: input feature dimension per timestep.
        horizon:    number of future steps to predict (each: lon, lat).
        hidden:     recurrent hidden size.
        layers:     stacked recurrent layers.
        cell:       "lstm" or "gru".
    """

    def __init__(
        self,
        n_features: int,
        horizon: int = 3,
        hidden: int = 64,
        layers: int = 2,
        cell: str = "gru",
        dropout: float = 0.1,
    ) -> None:
        super().__init__()
        self.n_features = n_features
        self.horizon = horizon
        self.cell = cell.lower()
        rnn_cls = nn.LSTM if self.cell == "lstm" else nn.GRU
        self.rnn = rnn_cls(
            input_size=n_features,
            hidden_size=hidden,
            num_layers=layers,
            batch_first=True,
            dropout=dropout if layers > 1 else 0.0,
        )
        self.head = nn.Sequential(
            nn.Linear(hidden, hidden),
            nn.ReLU(),
            nn.Linear(hidden, horizon * 2),  # (lon, lat) per horizon step
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x: [B, T, F]
        out, _ = self.rnn(x)
        last = out[:, -1, :]                # [B, hidden]
        pred = self.head(last)             # [B, horizon*2]
        return pred.view(-1, self.horizon, 2)

    @property
    def config(self) -> dict:
        return {
            "n_features": self.n_features,
            "horizon": self.horizon,
            "cell": self.cell,
        }


def build_from_metadata(meta: dict) -> "TrajectoryForecaster":
    """Reconstruct an architecture from registry metadata for weight loading."""
    cfg = meta.get("model_config", {})
    return TrajectoryForecaster(
        n_features=cfg.get("n_features", 4),
        horizon=cfg.get("horizon", 3),
        hidden=cfg.get("hidden", 64),
        layers=cfg.get("layers", 2),
        cell=cfg.get("cell", "gru"),
    )
