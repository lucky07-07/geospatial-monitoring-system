"""In-memory cache of the most recent telemetry per entity key.

Used to serve `/latest` REST endpoints without round-tripping to the database
on every request. Keyed by `(domain, entity_key)`.
"""
from __future__ import annotations

import asyncio
from collections import OrderedDict
from typing import Iterable


class SnapshotStore:
    def __init__(self, max_entries_per_domain: int = 5000) -> None:
        self._snapshots: dict[str, "OrderedDict[str, dict]"] = {
            "satellite": OrderedDict(),
            "aircraft": OrderedDict(),
            "weather": OrderedDict(),
        }
        self._lock = asyncio.Lock()
        self._max = max_entries_per_domain

    async def update(self, domain: str, key: str, envelope: dict) -> None:
        if domain not in self._snapshots:
            return
        async with self._lock:
            bucket = self._snapshots[domain]
            bucket[key] = envelope
            bucket.move_to_end(key)
            while len(bucket) > self._max:
                bucket.popitem(last=False)

    async def list(self, domain: str, limit: int | None = None) -> list[dict]:
        async with self._lock:
            bucket = self._snapshots.get(domain, {})
            items: Iterable[dict] = reversed(list(bucket.values()))
            if limit is not None:
                items = list(items)[:limit]
            return list(items)

    async def stats(self) -> dict[str, int]:
        async with self._lock:
            return {d: len(b) for d, b in self._snapshots.items()}


snapshot_store = SnapshotStore()
