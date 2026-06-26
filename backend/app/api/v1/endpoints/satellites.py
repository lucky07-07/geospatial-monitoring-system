from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Satellite
from app.db.session import get_db
from app.services.snapshot_store import snapshot_store

router = APIRouter(prefix="/satellites", tags=["satellites"])


@router.get("")
async def list_satellites(
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(select(Satellite).limit(limit))
    items = result.scalars().all()
    return {
        "count": len(items),
        "items": [
            {
                "id": item.id,
                "name": item.name,
                "norad_id": item.norad_id,
                "operator": item.operator,
                "mission": item.mission,
                "status": item.status,
            }
            for item in items
        ],
    }


@router.get("/latest")
async def latest_satellites(limit: int = Query(default=100, le=2000)) -> dict:
    snapshots = await snapshot_store.list("satellite", limit=limit)
    return {"count": len(snapshots), "items": snapshots}
