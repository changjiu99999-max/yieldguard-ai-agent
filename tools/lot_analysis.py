"""Lot-level manufacturing quality analysis tool."""

from collections.abc import Callable

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from database.session import session_scope
from models.database import Defect, Lot, Machine, ProcessEvent, Product, Station
from models.quality import DefectSummary, LotAnalysis, ProcessEvidence
from tools.process_rules import evaluate_process_parameters


class LotNotFoundError(LookupError):
    """Raised when a requested manufacturing lot does not exist."""


class LotAnalysisInput(BaseModel):
    lot_id: str = Field(pattern=r"^LOT-\d{6}$", description="Manufacturing lot identifier")


def _query_lot_analysis(session: Session, lot_id: str) -> LotAnalysis:
    lot_row = session.execute(
        select(
            Lot.id,
            Product.sku.label("product_sku"),
            Lot.material_batch,
            Lot.total_units,
            Lot.good_units,
        )
        .join(Product, Product.id == Lot.product_id)
        .where(Lot.id == lot_id)
    ).one_or_none()
    if lot_row is None:
        raise LotNotFoundError(f"未找到生产批次 {lot_id}，请检查批次编号是否正确。")

    defect_rows = session.execute(
        select(
            Defect.defect_type,
            Defect.quantity,
            Defect.severity,
            Station.code.label("station_code"),
            Machine.code.label("machine_code"),
        )
        .join(Station, Station.id == Defect.station_id)
        .outerjoin(Machine, Machine.id == Defect.machine_id)
        .where(Defect.lot_id == lot_id)
        .order_by(Defect.quantity.desc(), Defect.id)
    ).all()
    event_rows = session.execute(
        select(
            ProcessEvent.event_type,
            ProcessEvent.parameters,
            ProcessEvent.event_time,
            Station.code.label("station_code"),
            Machine.code.label("machine_code"),
        )
        .join(Station, Station.id == ProcessEvent.station_id)
        .join(Machine, Machine.id == ProcessEvent.machine_id)
        .where(ProcessEvent.lot_id == lot_id)
        .order_by(ProcessEvent.event_time)
    ).all()

    defects = [
        DefectSummary(
            defect_type=row.defect_type,
            quantity=row.quantity,
            severity=row.severity,
            station=row.station_code,
            machine=row.machine_code,
        )
        for row in defect_rows
    ]
    evidence = [
        ProcessEvidence(
            station=row.station_code,
            machine=row.machine_code,
            event_type=row.event_type,
            parameters=row.parameters,
            parameter_findings=evaluate_process_parameters(row.station_code, row.parameters),
        )
        for row in event_rows
    ]

    return LotAnalysis(
        lot_id=lot_row.id,
        product_sku=lot_row.product_sku,
        material_batch=lot_row.material_batch,
        yield_percent=round(lot_row.good_units / lot_row.total_units * 100, 2),
        defects=defects,
        stations=list(dict.fromkeys(item.station for item in evidence)),
        machines=list(dict.fromkeys(item.machine for item in evidence)),
        process_evidence=evidence,
    )


def get_lot_analysis(lot_id: str, *, session: Session | None = None) -> LotAnalysis:
    """Return structured yield, defect, equipment, and process evidence for a lot."""

    normalized_lot_id = lot_id.strip().upper()
    if session is not None:
        return _query_lot_analysis(session, normalized_lot_id)

    with session_scope() as managed_session:
        return _query_lot_analysis(managed_session, normalized_lot_id)


def create_lot_analysis_tool(
    function: Callable[[str], LotAnalysis] = get_lot_analysis,
) -> StructuredTool:
    """Create the LangChain-compatible form of the business tool."""

    def invoke(lot_id: str) -> dict[str, object]:
        return function(lot_id).model_dump(by_alias=True)

    return StructuredTool.from_function(
        func=invoke,
        name="get_lot_analysis",
        description=(
            "Get lot yield, defects, stations, machines, and process evidence for a "
            "manufacturing lot identifier."
        ),
        args_schema=LotAnalysisInput,
    )


get_lot_analysis_tool = create_lot_analysis_tool()
