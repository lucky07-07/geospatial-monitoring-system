"""Model registry — file-backed store of trained weights + metadata.

The inference service consults the registry on every cycle: if a trained
model for a given key exists it is used, otherwise inference falls back to
the physics/statistical baseline. Dropping a freshly trained ``.pt`` + its
``.json`` metadata into the registry directory auto-upgrades inference with
no service restart.
"""
from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass
from datetime import datetime, timezone

from ml.config import ml_config

logger = logging.getLogger("ml.registry")


@dataclass
class ModelEntry:
    key: str
    weights_path: str
    metadata: dict

    @property
    def kind(self) -> str:
        return self.metadata.get("kind", "unknown")

    @property
    def trained_at(self) -> str | None:
        return self.metadata.get("trained_at")

    @property
    def metrics(self) -> dict:
        return self.metadata.get("metrics", {})


class ModelRegistry:
    def __init__(self, directory: str | None = None) -> None:
        self.directory = directory or ml_config.registry_dir
        os.makedirs(self.directory, exist_ok=True)

    def _paths(self, key: str) -> tuple[str, str]:
        return (
            os.path.join(self.directory, f"{key}.pt"),
            os.path.join(self.directory, f"{key}.json"),
        )

    def has(self, key: str) -> bool:
        weights, meta = self._paths(key)
        return os.path.exists(weights) and os.path.exists(meta)

    def get(self, key: str) -> ModelEntry | None:
        if not self.has(key):
            return None
        weights, meta = self._paths(key)
        try:
            with open(meta, "r", encoding="utf-8") as fh:
                metadata = json.load(fh)
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("registry_metadata_unreadable key=%s err=%s", key, exc)
            return None
        return ModelEntry(key=key, weights_path=weights, metadata=metadata)

    def save_metadata(self, key: str, kind: str, metrics: dict, extra: dict | None = None) -> None:
        _, meta_path = self._paths(key)
        metadata = {
            "key": key,
            "kind": kind,
            "trained_at": datetime.now(timezone.utc).isoformat(),
            "metrics": metrics,
            **(extra or {}),
        }
        with open(meta_path, "w", encoding="utf-8") as fh:
            json.dump(metadata, fh, indent=2)
        logger.info("registry_metadata_saved key=%s kind=%s", key, kind)

    def weights_path(self, key: str) -> str:
        return self._paths(key)[0]

    def status(self) -> dict:
        """Summary of every registered model — surfaced as a UI confidence cue."""
        out = {}
        for fname in os.listdir(self.directory):
            if fname.endswith(".json"):
                key = fname[:-5]
                entry = self.get(key)
                if entry:
                    out[key] = {
                        "kind": entry.kind,
                        "trained_at": entry.trained_at,
                        "metrics": entry.metrics,
                    }
        return out


model_registry = ModelRegistry()
