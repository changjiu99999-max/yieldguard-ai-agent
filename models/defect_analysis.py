"""Structured contracts for observable lot defect statistics."""

from pydantic import BaseModel, Field


class DefectParetoItem(BaseModel):
    defect_type: str
    quantity: int = Field(ge=0)
    percentage: float = Field(ge=0, le=100)
    cumulative_percentage: float = Field(ge=0, le=100)


class StationDefectDistribution(BaseModel):
    station: str
    quantity: int = Field(ge=0)
    percentage: float = Field(ge=0, le=100)


class MachineDefectDistribution(BaseModel):
    machine: str
    station: str
    quantity: int = Field(ge=0)
    percentage: float = Field(ge=0, le=100)


class DefectAnalysis(BaseModel):
    lot_id: str
    total_defect_quantity: int = Field(ge=0)
    defect_pareto: list[DefectParetoItem]
    station_distribution: list[StationDefectDistribution]
    machine_distribution: list[MachineDefectDistribution]
    top_defect: DefectParetoItem | None
    top_station: StationDefectDistribution | None
    top_machine: MachineDefectDistribution | None
