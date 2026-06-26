"""Create ORM tables on first startup if they don't exist.

Phase 2 ships without curated Alembic revisions; instead we let SQLAlchemy
materialize the schema from the model metadata. Production deployments
should swap this for `alembic upgrade head`.
"""
from __future__ import annotations

from sqlalchemy import text

from app.core.logging import get_logger
from app.db import models  # noqa: F401 - register models
from app.db.base import Base
from app.db.session import engine

logger = get_logger("db.bootstrap")


async def ensure_schema() -> None:
    async with engine.begin() as conn:
        # PostGIS may already be installed via the docker init script; ensure
        # it exists for non-docker environments as well.
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\""))
        await conn.run_sync(Base.metadata.create_all)
    logger.info("db_schema_ready")
