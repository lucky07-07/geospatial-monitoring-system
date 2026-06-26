from datetime import datetime

from pydantic import BaseModel, Field


class ComponentHealth(BaseModel):
    name: str
    status: str = Field(description="'up' or 'down'")
    detail: str | None = None


class HealthResponse(BaseModel):
    status: str = Field(description="'healthy' or 'degraded'")
    version: str
    environment: str
    timestamp: datetime
    components: list[ComponentHealth]
