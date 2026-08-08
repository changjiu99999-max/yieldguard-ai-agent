"""Read-only API contracts for the Quality Data Explorer."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class LotContextSummary(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    lot_id: str
    product: str
    yield_percent: float = Field(serialization_alias="yield")
    started_at: datetime
    completed_at: datetime | None
    legacy_material_batch: str


class MaterialUsageContext(BaseModel):
    usage_role: str
    material_lot_id: str
    material_code: str
    supplier_code: str
    received_at: datetime
    incoming_quality_score: float
    moisture_pct: float


class InspectionContext(BaseModel):
    station: str
    machine: str
    inspection_type: str
    metric_name: str
    numeric_value: float
    lower_spec: float | None
    upper_spec: float | None
    result: str
    inspected_at: datetime


class QualityContextResponse(BaseModel):
    lot: LotContextSummary
    materials: list[MaterialUsageContext]
    inspections: list[InspectionContext]


class DataSummaryResponse(BaseModel):
    lot_count: int
    material_lot_count: int
    material_usage_count: int
    inspection_result_count: int
    failed_inspection_count: int
