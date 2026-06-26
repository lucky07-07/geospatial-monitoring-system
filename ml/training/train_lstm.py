"""Train the LSTM/GRU trajectory forecaster on accumulated telemetry history.

Usage (needs the training deps — see ml/requirements-train.txt):
    python -m ml.training.train_lstm --domain aircraft --cell gru --epochs 30

Writes ``{domain}_forecaster.pt`` + metadata to the model registry. The
inference service picks it up on its next cycle — no restart needed. If there
is not yet enough history the script logs and exits without writing a model,
so inference safely stays on the physics/statistical baseline.
"""
from __future__ import annotations

import argparse
import logging

import numpy as np

from ml.common.registry import model_registry
from ml.config import ml_config
from ml.features.telemetry import build_training_windows

logger = logging.getLogger("ml.training.lstm")

MIN_SAMPLES = 64


def train(
    domain: str = "aircraft",
    cell: str = "gru",
    input_len: int = 6,
    horizon: int = 3,
    epochs: int = 30,
    hidden: int = 64,
    lr: float = 1e-3,
) -> bool:
    import torch
    from torch.utils.data import DataLoader, TensorDataset

    from ml.models.lstm_forecaster import TrajectoryForecaster

    x, y = build_training_windows(domain, input_len, horizon, ml_config.feature_lookback_hours)
    if len(x) < MIN_SAMPLES:
        logger.warning(
            "insufficient_history domain=%s windows=%d (need >=%d) — "
            "keeping physics/statistical baseline",
            domain, len(x), MIN_SAMPLES,
        )
        return False

    n_features = x.shape[2]
    # normalise lon/lat columns (cols 0,1) for stable training
    mean = x.reshape(-1, n_features).mean(axis=0)
    std = x.reshape(-1, n_features).std(axis=0) + 1e-6
    xn = (x - mean) / std
    yn = (y - mean[:2]) / std[:2]

    split = int(len(xn) * 0.85)
    ds_tr = TensorDataset(torch.tensor(xn[:split]), torch.tensor(yn[:split]))
    ds_va = TensorDataset(torch.tensor(xn[split:]), torch.tensor(yn[split:]))
    dl_tr = DataLoader(ds_tr, batch_size=32, shuffle=True)

    model = TrajectoryForecaster(n_features, horizon=horizon, hidden=hidden, cell=cell)
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    loss_fn = torch.nn.MSELoss()

    for epoch in range(epochs):
        model.train()
        total = 0.0
        for xb, yb in dl_tr:
            opt.zero_grad()
            loss = loss_fn(model(xb), yb)
            loss.backward()
            opt.step()
            total += loss.item() * len(xb)
        if (epoch + 1) % 10 == 0:
            logger.info("epoch=%d train_mse=%.5f", epoch + 1, total / len(ds_tr))

    # validation
    model.eval()
    with torch.no_grad():
        if len(ds_va):
            xv, yv = ds_va.tensors
            val_mse = float(loss_fn(model(xv), yv))
        else:
            val_mse = float("nan")

    key = f"{domain}_forecaster"
    torch.save(model.state_dict(), model_registry.weights_path(key))
    model_registry.save_metadata(
        key,
        kind=f"{cell}-trajectory-forecaster",
        metrics={"val_mse": val_mse, "train_windows": int(len(x))},
        extra={
            "model_config": {
                "n_features": n_features,
                "horizon": horizon,
                "hidden": hidden,
                "layers": 2,
                "cell": cell,
            },
            "normalisation": {"mean": mean.tolist(), "std": std.tolist()},
        },
    )
    logger.info("trained domain=%s cell=%s val_mse=%.5f", domain, cell, val_mse)
    return True


def main() -> None:
    logging.basicConfig(level="INFO", format="%(asctime)s %(levelname)s %(name)s %(message)s")
    ap = argparse.ArgumentParser()
    ap.add_argument("--domain", default="aircraft", choices=["aircraft", "satellite"])
    ap.add_argument("--cell", default="gru", choices=["gru", "lstm"])
    ap.add_argument("--epochs", type=int, default=30)
    args = ap.parse_args()
    train(domain=args.domain, cell=args.cell, epochs=args.epochs)


if __name__ == "__main__":
    main()
