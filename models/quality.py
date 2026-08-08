"""Structured inputs and outputs for lot quality analysis."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

RootCauseCategory = Literal[
    "machine_drift",
    "material_issue",
    "process_parameter_shift",
    "no_abnormality",
    "undetermined",
]
ActionCategory = Literal[
    "equipment_calibration_and_containment",
    "material_quarantine_and_inspection",
    "process_recipe_control",
    "standard_monitoring",
    "engineering_investigation",
]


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
    parameters: dict[str, Any]
    parameter_findings: list["ParameterFinding"]


class ParameterFinding(BaseModel):
    parameter: str
    observed_value: float
    expected_range: str
    status: Literal["within_limit", "out_of_limit"]


class LotAnalysis(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    lot_id: str
    product_sku: str
    material_batch: str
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
    predicted_root_cause: RootCauseCategory = Field(serialization_alias="Predicted Root Cause")
    action_category: ActionCategory = Field(serialization_alias="Action Category")
