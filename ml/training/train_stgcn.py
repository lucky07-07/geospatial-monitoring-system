"""Train the STGCN congestion forecaster on accumulated density history.

Usage (needs ml/requirements-train.txt):
    python -m ml.training.train_stgcn --domain satellite --epochs 40

Builds a spatio-temporal density series from telemetry history, trains the
STGCN, and writes ``{domain}_density_stgcn.pt`` + metadata to the registry.
Falls back silently (no model written) if history is too short, so inference
stays on the propagation baseline.
"""
from __future__ import annotations

import argparse
import logging

from ml.common.grid import SpatialGrid
from ml.common.registry import model_registry
from ml.config import ml_config
from ml.features.density import build_density_series, make_density_windows

logger = logging.getLogger("ml.training.stgcn")

MIN_WINDOWS = 24


def train(
    domain: str = "satellite",
    in_steps: int = 6,
    out_steps: int = 3,
    epochs: int = 40,
    hidden: int = 32,
    lr: float = 5e-3,
) -> bool:
    import torch
    from torch.utils.data import DataLoader, TensorDataset

    from ml.models.stgcn import STGCN, normalised_adjacency

    grid = SpatialGrid(ml_config.grid_resolution_deg)
    series, _ = build_density_series(domain, grid, bucket_seconds=300)
    x, y = make_density_windows(series, in_steps, out_steps)
    if len(x) < MIN_WINDOWS:
        logger.warning(
            "insufficient_history domain=%s windows=%d (need >=%d) — "
            "keeping propagation baseline",
            domain, len(x), MIN_WINDOWS,
        )
        return False

    edges = grid.adjacency()
    adj = normalised_adjacency(grid.n_cells, edges)

    split = int(len(x) * 0.85)
    dl_tr = DataLoader(
        TensorDataset(torch.tensor(x[:split]), torch.tensor(y[:split])),
        batch_size=8, shuffle=True,
    )

    model = STGCN(grid.n_cells, in_steps=in_steps, out_steps=out_steps, hidden=hidden)
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    loss_fn = torch.nn.MSELoss()

    for epoch in range(epochs):
        model.train()
        total = 0.0
        for xb, yb in dl_tr:
            opt.zero_grad()
            loss = loss_fn(model(xb, adj), yb)
            loss.backward()
            opt.step()
            total += loss.item() * len(xb)
        if (epoch + 1) % 10 == 0:
            logger.info("epoch=%d train_mse=%.5f", epoch + 1, total / split)

    model.eval()
    with torch.no_grad():
        if len(x) > split:
            xv = torch.tensor(x[split:])
            yv = torch.tensor(y[split:])
            val_mse = float(loss_fn(model(xv, adj), yv))
        else:
            val_mse = float("nan")

    key = f"{domain}_density_stgcn"
    torch.save(model.state_dict(), model_registry.weights_path(key))
    model_registry.save_metadata(
        key,
        kind="stgcn-congestion-forecaster",
        metrics={"val_mse": val_mse, "train_windows": int(len(x))},
        extra={
            "model_config": {
                "n_nodes": grid.n_cells,
                "in_steps": in_steps,
                "out_steps": out_steps,
                "hidden": hidden,
            },
            "grid_resolution_deg": grid.resolution_deg,
        },
    )
    logger.info("trained domain=%s val_mse=%.5f nodes=%d", domain, val_mse, grid.n_cells)
    return True


def main() -> None:
    logging.basicConfig(level="INFO", format="%(asctime)s %(levelname)s %(name)s %(message)s")
    ap = argparse.ArgumentParser()
    ap.add_argument("--domain", default="satellite", choices=["satellite", "aircraft"])
    ap.add_argument("--epochs", type=int, default=40)
    args = ap.parse_args()
    train(domain=args.domain, epochs=args.epochs)


if __name__ == "__main__":
    main()
