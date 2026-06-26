from datetime import datetime, timezone

from fastapi import APIRouter

from app.core.config import settings
from app.db.session import check_database
from app.schemas.health import ComponentHealth, HealthResponse
from app.services.kafka_client import kafka_producer
from app.services.prediction_store import prediction_store
from app.services.snapshot_store import snapshot_store
from app.websockets.manager import manager

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Aggregate readiness check across critical infrastructure components."""

    db_up = await check_database()
    kafka_up = await kafka_producer.healthy()

    stats = await snapshot_store.stats()
    components = [
        ComponentHealth(
            name="database",
            status="up" if db_up else "down",
            detail="PostgreSQL + PostGIS" if db_up else "unreachable",
        ),
        ComponentHealth(
            name="kafka",
            status="up" if kafka_up else "down",
            detail=settings.kafka_bootstrap_servers,
        ),
        ComponentHealth(
            name="websocket",
            status="up",
            detail=f"channels: {len(list(manager.channels()))}",
        ),
        ComponentHealth(
            name="ingestion",
            status="up" if any(stats.values()) else "down",
            detail=(
                f"satellites={stats.get('satellite', 0)} "
                f"aircraft={stats.get('aircraft', 0)} "
                f"weather={stats.get('weather', 0)}"
            ),
        ),
    ]

    # ML — informational; reports per-domain prediction freshness + model
    pred_stats = await prediction_store.stats()
    if pred_stats:
        for domain, info in pred_stats.items():
            counts = info.get("counts", {})
            model = info.get("model", {})
            components.append(
                ComponentHealth(
                    name=f"ml.{domain}",
                    status="up",
                    detail=(
                        f"forecasts={counts.get('forecasts', 0)} "
                        f"conjunctions={counts.get('conjunctions', 0)} "
                        f"anomalies={counts.get('anomalies', 0)} "
                        f"forecaster={model.get('forecaster', '?')}"
                    ),
                )
            )
    else:
        components.append(
            ComponentHealth(name="ml", status="down", detail="no predictions yet")
        )

    # Ingestion is informational only — treat as soft signal
    critical = [c for c in components if c.name in {"database", "kafka", "websocket"}]
    overall = "healthy" if all(c.status == "up" for c in critical) else "degraded"

    return HealthResponse(
        status=overall,
        version=settings.app_version,
        environment=settings.app_env,
        timestamp=datetime.now(timezone.utc),
        components=components,
    )


@router.get("/healthz")
async def liveness() -> dict:
    """Lightweight liveness probe for Kubernetes."""
    return {"status": "ok"}


@router.get("/readyz")
async def readiness() -> dict:
    db_up = await check_database()
    return {"status": "ready" if db_up else "not_ready", "database": db_up}
