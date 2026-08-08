"""SQLAlchemy mappings for the YieldGuard manufacturing schema."""

from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, Float, ForeignKey, Integer, String, Text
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

    product: Mapped[Product] = relationship(back_populates="lots")
    process_events: Mapped[list["ProcessEvent"]] = relationship(back_populates="lot")
    defects: Mapped[list["Defect"]] = relationship(back_populates="lot")
    material_usages: Mapped[list["LotMaterialUsage"]] = relationship(back_populates="lot")
    inspection_results: Mapped[list["InspectionResult"]] = relationship(back_populates="lot")


class MaterialLot(Base):
    __tablename__ = "material_lot"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    material_code: Mapped[str] = mapped_column(String(64), index=True)
    supplier_code: Mapped[str] = mapped_column(String(64), index=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    incoming_quality_score: Mapped[float] = mapped_column(Float)
    moisture_pct: Mapped[float] = mapped_column(Float)

    usages: Mapped[list["LotMaterialUsage"]] = relationship(back_populates="material_lot")


class LotMaterialUsage(Base):
    __tablename__ = "lot_material_usage"

    lot_id: Mapped[str] = mapped_column(ForeignKey("lot.id"), primary_key=True)
    material_lot_id: Mapped[str] = mapped_column(ForeignKey("material_lot.id"), primary_key=True)
    usage_role: Mapped[str] = mapped_column(String(64), primary_key=True)

    lot: Mapped[Lot] = relationship(back_populates="material_usages")
    material_lot: Mapped[MaterialLot] = relationship(back_populates="usages")


class Station(Base):
    __tablename__ = "station"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(128))
    sequence: Mapped[int] = mapped_column(Integer, unique=True)

    machines: Mapped[list["Machine"]] = relationship(back_populates="station")
    inspection_results: Mapped[list["InspectionResult"]] = relationship(back_populates="station")


class Machine(Base):
    __tablename__ = "machine"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    station_id: Mapped[int] = mapped_column(ForeignKey("station.id"), index=True)
    model: Mapped[str] = mapped_column(String(128))
    status: Mapped[str] = mapped_column(String(32))

    station: Mapped[Station] = relationship(back_populates="machines")
    inspection_results: Mapped[list["InspectionResult"]] = relationship(back_populates="machine")


class InspectionResult(Base):
    __tablename__ = "inspection_result"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    lot_id: Mapped[str] = mapped_column(ForeignKey("lot.id"), index=True)
    station_id: Mapped[int] = mapped_column(ForeignKey("station.id"), index=True)
    machine_id: Mapped[int] = mapped_column(ForeignKey("machine.id"), index=True)
    inspection_type: Mapped[str] = mapped_column(String(64))
    metric_name: Mapped[str] = mapped_column(String(128), index=True)
    numeric_value: Mapped[float] = mapped_column(Float)
    lower_spec: Mapped[float | None] = mapped_column(Float)
    upper_spec: Mapped[float | None] = mapped_column(Float)
    result: Mapped[str] = mapped_column(String(16), index=True)
    inspected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)

    lot: Mapped[Lot] = relationship(back_populates="inspection_results")
    station: Mapped[Station] = relationship(back_populates="inspection_results")
    machine: Mapped[Machine] = relationship(back_populates="inspection_results")


class ProcessEvent(Base):
    __tablename__ = "process_event"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    lot_id: Mapped[str] = mapped_column(ForeignKey("lot.id"), index=True)
    station_id: Mapped[int] = mapped_column(ForeignKey("station.id"), index=True)
    machine_id: Mapped[int] = mapped_column(ForeignKey("machine.id"), index=True)
    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    event_type: Mapped[str] = mapped_column(String(64))
    parameters: Mapped[dict[str, Any]] = mapped_column(JSONB)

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
