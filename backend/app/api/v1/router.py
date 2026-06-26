from fastapi import APIRouter

from app.api.v1.endpoints import (
    aircraft,
    analytics,
    health,
    ml,
    predictions,
    satellites,
    streams,
    weather,
    websocket,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(satellites.router)
api_router.include_router(aircraft.router)
api_router.include_router(weather.router)
api_router.include_router(streams.router)
api_router.include_router(predictions.router)
api_router.include_router(ml.router)
api_router.include_router(analytics.router)
api_router.include_router(websocket.router)
