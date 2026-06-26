from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Aircraft
from app.db.session import get_db
from app.services.snapshot_store import snapshot_store

router = APIRouter(prefix="/aircraft", tags=["aircraft"])


@router.get("")
async def list_aircraft(
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(select(Aircraft).limit(limit))
    items = result.scalars().all()
    return {
        "count": len(items),
        "items": [
            {
                "id": item.id,
                "icao24": item.icao24,
                "callsign": item.callsign,
                "operator": item.operator,
                "model": item.model,
                "origin_country": item.origin_country,
            }
            for item in items
        ],
    }


@router.get("/latest")
async def latest_aircraft(limit: int = Query(default=500, le=5000)) -> dict:
    snapshots = await snapshot_store.list("aircraft", limit=limit)
    return {"count": len(snapshots), "items": snapshots}
