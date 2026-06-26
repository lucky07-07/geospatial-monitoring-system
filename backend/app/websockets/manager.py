import asyncio
from collections import defaultdict
from typing import DefaultDict, Iterable

from fastapi import WebSocket

from app.core.logging import get_logger

logger = get_logger("ws.manager")


class ConnectionManager:
    """In-memory pub/sub manager for WebSocket clients grouped by channel."""

    def __init__(self) -> None:
        self._channels: DefaultDict[str, set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, channel: str) -> None:
        await websocket.accept()
        async with self._lock:
            self._channels[channel].add(websocket)
        logger.info(
            "ws_connected",
            channel=channel,
            total=len(self._channels[channel]),
        )

    async def disconnect(self, websocket: WebSocket, channel: str) -> None:
        async with self._lock:
            self._channels[channel].discard(websocket)
            if not self._channels[channel]:
                self._channels.pop(channel, None)
        logger.info("ws_disconnected", channel=channel)

    async def broadcast(self, channel: str, message: dict) -> None:
        async with self._lock:
            connections = list(self._channels.get(channel, ()))

        if not connections:
            return

        results = await asyncio.gather(
            *(ws.send_json(message) for ws in connections),
            return_exceptions=True,
        )

        stale = [
            ws for ws, result in zip(connections, results) if isinstance(result, Exception)
        ]
        if stale:
            async with self._lock:
                for ws in stale:
                    self._channels[channel].discard(ws)

    def channels(self) -> Iterable[str]:
        return self._channels.keys()

    def stats(self) -> dict[str, int]:
        return {channel: len(conns) for channel, conns in self._channels.items()}


manager = ConnectionManager()
