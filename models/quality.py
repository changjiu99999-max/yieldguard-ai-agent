"""Structured inputs and outputs for lot quality analysis."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class DefectSummary(BaseModel):
    defect_type: str
    quantity: int
    severity: str
    station: str
    machine: str | None


class ProcessEvidence(BaseModel):
    station: str
    machine: str
    event_type: str
    is_anomaly: bool
    parameters: dict[str, Any]


class LotAnalysis(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    lot_id: str
    product_sku: str
    anomaly_type: str | None
    yield_percent: float = Field(serialization_alias="yield")
    defects: list[DefectSummary] = Field(serialization_alias="defect")
    stations: list[str] = Field(serialization_alias="station")
    machines: list[str] = Field(serialization_alias="machine")
    process_evidence: list[ProcessEvidence] = Field(serialization_alias="process evidence")


class AnalysisRequest(BaseModel):
    query: str = Field(min_length=1, max_length=500)


class AgentReport(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    facts: list[str] = Field(serialization_alias="Facts")
    evidence: list[str] = Field(serialization_alias="Evidence")
    possible_root_cause: list[str] = Field(serialization_alias="Possible Root Cause")
    recommended_action: list[str] = Field(serialization_alias="Recommended Action")
