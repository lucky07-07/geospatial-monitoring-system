"""Matplotlib helpers for validation plots.

Headless `Agg` backend so this runs cleanly inside the Spark container.
Palette intentionally tracks the dashboard's dark-navy tactical theme
(#03060f background, #22d3ee accent, #f87171 alert, #fbbf24 warn) so
the saved PNGs look right next to dashboard screenshots in the report.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

_BG_OUTER = "#03060f"
_BG_AXES = "#0a132d"
_FG = "#e6ecff"
_ACCENT = "#22d3ee"
_ACCENT2 = "#5eead4"
_WARN = "#fbbf24"


def _setup_ax(ax, title: str, xlabel: str, ylabel: str) -> None:
    ax.set_facecolor(_BG_AXES)
    ax.set_title(title, color=_FG, fontsize=13, pad=12, fontweight="bold")
    ax.set_xlabel(xlabel, color=_FG)
    ax.set_ylabel(ylabel, color=_FG)
    ax.tick_params(colors=_FG)
    for s in ax.spines.values():
        s.set_color("#22d3ee55")
    ax.grid(True, color="#22d3ee22", linewidth=0.7)


def _save(fig, path: Path, dpi: int = 180) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.patch.set_facecolor(_BG_OUTER)
    fig.tight_layout()
    fig.savefig(path, facecolor=fig.get_facecolor(), dpi=dpi, bbox_inches="tight")
    plt.close(fig)


def plot_predicted_vs_actual(df, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(8, 6))
    _setup_ax(ax, "Predicted vs Actual Risk", "Actual risk", "Predicted risk")
    ax.scatter(
        df["risk_score"], df["prediction"],
        s=30, alpha=0.75, color=_ACCENT, edgecolor=_ACCENT2, linewidth=0.5,
    )
    lo = float(min(df["risk_score"].min(), df["prediction"].min()))
    hi = float(max(df["risk_score"].max(), df["prediction"].max()))
    ax.plot([lo, hi], [lo, hi], color=_WARN, linewidth=1.4, linestyle="--", label="y = x")
    ax.legend(facecolor=_BG_AXES, edgecolor="#22d3ee55", labelcolor=_FG)
    _save(fig, path)


def plot_residuals(df, path: Path) -> None:
    residuals = df["prediction"] - df["risk_score"]
    fig, ax = plt.subplots(figsize=(8, 5))
    _setup_ax(ax, "Residual distribution", "prediction − actual", "Count")
    ax.hist(residuals, bins=30, color=_ACCENT, edgecolor=_BG_OUTER, linewidth=0.6, alpha=0.9)
    ax.axvline(0, color=_WARN, linewidth=1.4, linestyle="--")
    _save(fig, path)


def plot_feature_importance(items: Iterable[dict], path: Path) -> None:
    items = sorted(items, key=lambda x: x["importance"])
    names = [i["name"] for i in items]
    vals = [i["importance"] for i in items]
    fig, ax = plt.subplots(figsize=(8, max(4.0, 0.55 * len(items) + 1.2)))
    _setup_ax(ax, "Feature importance · risk model", "Importance", "Feature")
    ax.barh(names, vals, color=_ACCENT, edgecolor=_BG_OUTER, height=0.6)
    _save(fig, path)


def plot_risk_distribution(df, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(8, 5))
    _setup_ax(ax, "Predicted risk distribution", "Predicted risk score", "Count")
    ax.hist(df["prediction"], bins=30, color=_ACCENT2, edgecolor=_BG_OUTER,
            linewidth=0.6, alpha=0.9)
    _save(fig, path)
