"""SQLAlchemy mappings for the Sprint 0 manufacturing schema."""

from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Declarative SQLAlchemy base."""


class Product(Base):
    __tablename__ = "product"

    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    lots: Mapped[list["Lot"]] = relationship(back_populates="product")


class Lot(Base):
    __tablename__ = "lot"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"), index=True)
    material_batch: Mapped[str] = mapped_column(String(64))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    total_units: Mapped[int] = mapped_column(Integer)
    good_units: Mapped[int] = mapped_column(Integer)
    anomaly_type: Mapped[str | None] = mapped_column(String(64), index=True)

    product: Mapped[Product] = relationship(back_populates="lots")
    process_events: Mapped[list["ProcessEvent"]] = relationship(back_populates="lot")
    defects: Mapped[list["Defect"]] = relationship(back_populates="lot")


class Station(Base):
    __tablename__ = "station"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(128))
    sequence: Mapped[int] = mapped_column(Integer, unique=True)

    machines: Mapped[list["Machine"]] = relationship(back_populates="station")


class Machine(Base):
    __tablename__ = "machine"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    station_id: Mapped[int] = mapped_column(ForeignKey("station.id"), index=True)
    model: Mapped[str] = mapped_column(String(128))
    status: Mapped[str] = mapped_column(String(32))

    station: Mapped[Station] = relationship(back_populates="machines")


class ProcessEvent(Base):
    __tablename__ = "process_event"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    lot_id: Mapped[str] = mapped_column(ForeignKey("lot.id"), index=True)
    station_id: Mapped[int] = mapped_column(ForeignKey("station.id"), index=True)
    machine_id: Mapped[int] = mapped_column(ForeignKey("machine.id"), index=True)
    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    event_type: Mapped[str] = mapped_column(String(64))
    parameters: Mapped[dict[str, Any]] = mapped_column(JSONB)
    is_anomaly: Mapped[bool] = mapped_column(Boolean, default=False, index=True)

    lot: Mapped[Lot] = relationship(back_populates="process_events")
    station: Mapped[Station] = relationship()
    machine: Mapped[Machine] = relationship()


class Defect(Base):
    __tablename__ = "defect"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    lot_id: Mapped[str] = mapped_column(ForeignKey("lot.id"), index=True)
    station_id: Mapped[int] = mapped_column(ForeignKey("station.id"), index=True)
    machine_id: Mapped[int | None] = mapped_column(ForeignKey("machine.id"), index=True)
    defect_type: Mapped[str] = mapped_column(String(64), index=True)
    quantity: Mapped[int] = mapped_column(Integer)
    severity: Mapped[str] = mapped_column(String(32))
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    defect_metadata: Mapped[dict[str, Any]] = mapped_column("metadata", JSONB)
    confidence: Mapped[float] = mapped_column(Float)

    lot: Mapped[Lot] = relationship(back_populates="defects")
    station: Mapped[Station] = relationship()
    machine: Mapped[Machine | None] = relationship()
