"""In-memory store of the latest prediction document per domain.

Fed by the Kafka bridge from the ``geo.predictions.*`` topics; served to the
frontend via REST. Predictions are low-frequency (one document every
~20 seconds), so a single latest-value slot per domain is sufficient.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone


class PredictionStore:
    def __init__(self) -> None:
        self._latest: dict[str, dict] = {}
        self._received_at: dict[str, str] = {}
        self._lock = asyncio.Lock()

    async def update(self, domain: str, document: dict) -> None:
        async with self._lock:
            self._latest[domain] = document
            self._received_at[domain] = datetime.now(timezone.utc).isoformat()

    async def get(self, domain: str) -> dict | None:
        async with self._lock:
            doc = self._latest.get(domain)
            if doc is None:
                return None
            return {"received_at": self._received_at.get(domain), **doc}

    async def stats(self) -> dict[str, dict]:
        async with self._lock:
            return {
                domain: {
                    "received_at": self._received_at.get(domain),
                    "generated_at": doc.get("generated_at"),
                    "counts": doc.get("counts", {}),
                    "model": doc.get("model", {}),
                }
                for domain, doc in self._latest.items()
            }


prediction_store = PredictionStore()
