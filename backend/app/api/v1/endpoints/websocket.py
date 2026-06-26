from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.logging import get_logger
from app.websockets.manager import manager

router = APIRouter(tags=["websocket"])
logger = get_logger("ws")


@router.websocket("/ws/{channel}")
async def websocket_endpoint(websocket: WebSocket, channel: str) -> None:
    """Subscribe to a real-time telemetry channel.

    Supported channels: `satellite`, `aircraft`, `weather`, `system`.
    Clients can send `{"type": "ping"}` and will receive `{"type": "pong"}`.
    """
    await manager.connect(websocket, channel)
    try:
        await websocket.send_json(
            {"type": "subscribed", "channel": channel}
        )
        while True:
            message = await websocket.receive_json()
            if message.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
            else:
                # Echo other client messages back to the channel for now.
                await manager.broadcast(
                    channel,
                    {"type": "client_message", "data": message},
                )
    except WebSocketDisconnect:
        await manager.disconnect(websocket, channel)
    except Exception as exc:
        logger.exception("ws_error", channel=channel, error=str(exc))
        await manager.disconnect(websocket, channel)
