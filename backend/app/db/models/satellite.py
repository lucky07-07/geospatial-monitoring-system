from datetime import datetime

from geoalchemy2 import Geography
from sqlalchemy import DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDMixin


class Satellite(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "satellites"

    norad_id: Mapped[int | None] = mapped_column(Integer, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    operator: Mapped[str | None] = mapped_column(String(128))
    mission: Mapped[str | None] = mapped_column(String(128))
    status: Mapped[str] = mapped_column(String(32), default="active")

    telemetry: Mapped[list["SatelliteTelemetry"]] = relationship(
        back_populates="satellite", cascade="all, delete-orphan"
    )


class SatelliteTelemetry(UUIDMixin, Base):
    __tablename__ = "satellite_telemetry"

    satellite_id: Mapped[str] = mapped_column(
        ForeignKey("satellites.id", ondelete="CASCADE"), index=True
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    altitude_km: Mapped[float | None] = mapped_column(Float)
    velocity_kms: Mapped[float | None] = mapped_column(Float)
    position: Mapped[str | None] = mapped_column(
        Geography(geometry_type="POINT", srid=4326)
    )

    satellite: Mapped[Satellite] = relationship(back_populates="telemetry")
