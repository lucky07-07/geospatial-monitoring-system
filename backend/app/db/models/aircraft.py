from datetime import datetime

from geoalchemy2 import Geography
from sqlalchemy import DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDMixin


class Aircraft(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "aircraft"

    icao24: Mapped[str] = mapped_column(String(16), unique=True, index=True)
    callsign: Mapped[str | None] = mapped_column(String(32), index=True)
    origin_country: Mapped[str | None] = mapped_column(String(64))
    operator: Mapped[str | None] = mapped_column(String(128))
    model: Mapped[str | None] = mapped_column(String(64))

    telemetry: Mapped[list["AircraftTelemetry"]] = relationship(
        back_populates="aircraft", cascade="all, delete-orphan"
    )


class AircraftTelemetry(UUIDMixin, Base):
    __tablename__ = "aircraft_telemetry"

    aircraft_id: Mapped[str] = mapped_column(
        ForeignKey("aircraft.id", ondelete="CASCADE"), index=True
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    altitude_m: Mapped[float | None] = mapped_column(Float)
    velocity_ms: Mapped[float | None] = mapped_column(Float)
    heading_deg: Mapped[float | None] = mapped_column(Float)
    vertical_rate_ms: Mapped[float | None] = mapped_column(Float)
    on_ground: Mapped[int | None] = mapped_column(Integer)
    position: Mapped[str | None] = mapped_column(
        Geography(geometry_type="POINT", srid=4326)
    )

    aircraft: Mapped[Aircraft] = relationship(back_populates="telemetry")
