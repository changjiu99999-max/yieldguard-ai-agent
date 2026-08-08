"""Lot-level manufacturing quality analysis tool."""

from collections.abc import Callable

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from database.session import session_scope
from models.database import Defect, Lot, Machine, ProcessEvent, Product, Station
from models.quality import DefectSummary, LotAnalysis, ProcessEvidence


class LotNotFoundError(LookupError):
    """Raised when a requested manufacturing lot does not exist."""


class LotAnalysisInput(BaseModel):
    lot_id: str = Field(pattern=r"^LOT-\d{6}$", description="Manufacturing lot identifier")


def _query_lot_analysis(session: Session, lot_id: str) -> LotAnalysis:
    lot_row = session.execute(
        select(Lot, Product.sku).join(Product, Product.id == Lot.product_id).where(Lot.id == lot_id)
    ).one_or_none()
    if lot_row is None:
        raise LotNotFoundError(f"Lot {lot_id} was not found")

    lot, product_sku = lot_row
    defect_rows = session.execute(
        select(Defect, Station.code, Machine.code)
        .join(Station, Station.id == Defect.station_id)
        .outerjoin(Machine, Machine.id == Defect.machine_id)
        .where(Defect.lot_id == lot_id)
        .order_by(Defect.quantity.desc(), Defect.id)
    ).all()
    event_rows = session.execute(
        select(ProcessEvent, Station.code, Machine.code)
        .join(Station, Station.id == ProcessEvent.station_id)
        .join(Machine, Machine.id == ProcessEvent.machine_id)
        .where(ProcessEvent.lot_id == lot_id)
        .order_by(ProcessEvent.event_time)
    ).all()

    defects = [
        DefectSummary(
            defect_type=defect.defect_type,
            quantity=defect.quantity,
            severity=defect.severity,
            station=station_code,
            machine=machine_code,
        )
        for defect, station_code, machine_code in defect_rows
    ]
    evidence = [
        ProcessEvidence(
            station=station_code,
            machine=machine_code,
            event_type=event.event_type,
            is_anomaly=event.is_anomaly,
            parameters=event.parameters,
        )
        for event, station_code, machine_code in event_rows
    ]

    return LotAnalysis(
        lot_id=lot.id,
        product_sku=product_sku,
        anomaly_type=lot.anomaly_type,
        yield_percent=round(lot.good_units / lot.total_units * 100, 2),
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
