"""Spatio-Temporal Graph Convolutional Network for congestion forecasting (PyTorch).

Models the spatial relationships between regions (grid cells = graph nodes)
and their temporal density evolution to forecast future congestion grids.

Architecture: stacked spatio-temporal blocks, each = temporal 1-D conv ->
graph conv (normalised-adjacency propagation) -> temporal 1-D conv, then a
final projection to the forecast horizon.

torch is imported here only — loaded lazily by training / by inference when
trained weights exist.
"""
from __future__ import annotations

import torch
import torch.nn as nn


def normalised_adjacency(n_nodes: int, edges: list[tuple[int, int]]) -> torch.Tensor:
    """Symmetric-normalised adjacency with self-loops: D^-1/2 (A + I) D^-1/2."""
    a = torch.eye(n_nodes)
    for i, j in edges:
        a[i, j] = 1.0
        a[j, i] = 1.0
    deg = a.sum(dim=1)
    d_inv_sqrt = torch.diag(torch.pow(deg.clamp(min=1.0), -0.5))
    return d_inv_sqrt @ a @ d_inv_sqrt


class TemporalConv(nn.Module):
    """Gated 1-D convolution over the time axis (per node, shared weights)."""

    def __init__(self, in_ch: int, out_ch: int, kernel: int = 3) -> None:
        super().__init__()
        pad = kernel // 2
        self.conv = nn.Conv2d(in_ch, out_ch * 2, (1, kernel), padding=(0, pad))
        self.out_ch = out_ch

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x: [B, C, N, T]
        h = self.conv(x)
        p, q = h[:, : self.out_ch], h[:, self.out_ch :]
        return p * torch.sigmoid(q)


class GraphConv(nn.Module):
    """Single graph-convolution layer: aggregate over the normalised adjacency."""

    def __init__(self, in_ch: int, out_ch: int) -> None:
        super().__init__()
        self.lin = nn.Linear(in_ch, out_ch)

    def forward(self, x: torch.Tensor, adj: torch.Tensor) -> torch.Tensor:
        # x: [B, C, N, T] -> aggregate over N using adj
        b, c, n, t = x.shape
        h = x.permute(0, 3, 2, 1).reshape(b * t, n, c)   # [B*T, N, C]
        h = torch.matmul(adj, h)                          # spatial propagation
        h = self.lin(h)
        return h.reshape(b, t, n, -1).permute(0, 3, 2, 1)  # [B, C', N, T]


class STBlock(nn.Module):
    """Temporal -> Spatial -> Temporal sandwich with a residual connection."""

    def __init__(self, in_ch: int, hidden: int) -> None:
        super().__init__()
        self.t1 = TemporalConv(in_ch, hidden)
        self.s = GraphConv(hidden, hidden)
        self.t2 = TemporalConv(hidden, hidden)
        self.res = nn.Conv2d(in_ch, hidden, (1, 1))
        self.norm = nn.BatchNorm2d(hidden)

    def forward(self, x: torch.Tensor, adj: torch.Tensor) -> torch.Tensor:
        h = self.t1(x)
        h = torch.relu(self.s(h, adj))
        h = self.t2(h)
        return self.norm(h + self.res(x))


class STGCN(nn.Module):
    """Spatio-Temporal GCN: density history -> future density grids.

    Input  : [B, T_in,  N]  (graph signal series, 1 feature/node = density)
    Output : [B, T_out, N]  (forecast density grids)
    """

    def __init__(
        self,
        n_nodes: int,
        in_steps: int = 6,
        out_steps: int = 3,
        hidden: int = 32,
    ) -> None:
        super().__init__()
        self.n_nodes = n_nodes
        self.in_steps = in_steps
        self.out_steps = out_steps
        self.block1 = STBlock(1, hidden)
        self.block2 = STBlock(hidden, hidden)
        self.head = nn.Sequential(
            nn.Conv2d(hidden, hidden, (1, in_steps)),
            nn.ReLU(),
            nn.Conv2d(hidden, out_steps, (1, 1)),
        )

    def forward(self, x: torch.Tensor, adj: torch.Tensor) -> torch.Tensor:
        # x: [B, T_in, N] -> [B, 1, N, T_in]
        h = x.unsqueeze(1).permute(0, 1, 3, 2)
        h = self.block1(h, adj)
        h = self.block2(h, adj)
        h = self.head(h)                       # [B, out_steps, N, 1]
        return h.squeeze(-1)                   # [B, out_steps, N]

    @property
    def config(self) -> dict:
        return {
            "n_nodes": self.n_nodes,
            "in_steps": self.in_steps,
            "out_steps": self.out_steps,
        }


def build_from_metadata(meta: dict) -> "STGCN":
    cfg = meta.get("model_config", {})
    return STGCN(
        n_nodes=cfg.get("n_nodes", 288),
        in_steps=cfg.get("in_steps", 6),
        out_steps=cfg.get("out_steps", 3),
        hidden=cfg.get("hidden", 32),
    )
