from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import WeatherStation
from app.db.session import get_db
from app.services.snapshot_store import snapshot_store

router = APIRouter(prefix="/weather", tags=["weather"])


@router.get("/stations")
async def list_stations(
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(select(WeatherStation).limit(limit))
    items = result.scalars().all()
    return {
        "count": len(items),
        "items": [
            {
                "id": item.id,
                "station_code": item.station_code,
                "name": item.name,
                "country": item.country,
            }
            for item in items
        ],
    }


@router.get("/latest")
async def latest_weather(limit: int = Query(default=200, le=2000)) -> dict:
    snapshots = await snapshot_store.list("weather", limit=limit)
    return {"count": len(snapshots), "items": snapshots}
