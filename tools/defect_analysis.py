"""Read-only deterministic defect statistics for one manufacturing lot."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from database.session import session_scope
from models.database import Defect, Lot, Machine, Station
from models.defect_analysis import (
    DefectAnalysis,
    DefectParetoItem,
    MachineDefectDistribution,
    StationDefectDistribution,
)


class DefectAnalysisNotFoundError(LookupError):
    """Raised when the requested production lot does not exist."""


def _percentage(quantity: int, total: int) -> float:
    return round(quantity / total * 100, 2) if total else 0.0


def _query_defect_analysis(session: Session, lot_id: str) -> DefectAnalysis:
    if session.scalar(select(Lot.id).where(Lot.id == lot_id)) is None:
        raise DefectAnalysisNotFoundError(f"未找到生产批次 {lot_id}，请检查批次编号是否正确。")

    defect_rows = session.execute(
        select(
            Defect.defect_type,
            func.sum(Defect.quantity).label("quantity"),
        )
        .where(Defect.lot_id == lot_id)
        .group_by(Defect.defect_type)
        .having(func.sum(Defect.quantity) > 0)
        .order_by(func.sum(Defect.quantity).desc(), Defect.defect_type.asc())
    ).all()
    station_rows = session.execute(
        select(
            Station.code.label("station"),
            func.sum(Defect.quantity).label("quantity"),
        )
        .join(Station, Station.id == Defect.station_id)
        .where(Defect.lot_id == lot_id)
        .group_by(Station.code)
        .having(func.sum(Defect.quantity) > 0)
        .order_by(func.sum(Defect.quantity).desc(), Station.code.asc())
    ).all()
    machine_rows = session.execute(
        select(
            func.coalesce(Machine.code, "UNASSIGNED").label("machine"),
            Station.code.label("station"),
            func.sum(Defect.quantity).label("quantity"),
        )
        .join(Station, Station.id == Defect.station_id)
        .outerjoin(Machine, Machine.id == Defect.machine_id)
        .where(Defect.lot_id == lot_id)
        .group_by(Machine.code, Station.code)
        .having(func.sum(Defect.quantity) > 0)
        .order_by(
            func.sum(Defect.quantity).desc(),
            Station.code.asc(),
            Machine.code.asc(),
        )
    ).all()

    total = sum(int(row.quantity) for row in defect_rows)
    cumulative_quantity = 0
    pareto: list[DefectParetoItem] = []
    for index, row in enumerate(defect_rows):
        quantity = int(row.quantity)
        cumulative_quantity += quantity
        cumulative = (
            100.0 if index == len(defect_rows) - 1 else _percentage(cumulative_quantity, total)
        )
        pareto.append(
            DefectParetoItem(
                defect_type=row.defect_type,
                quantity=quantity,
                percentage=_percentage(quantity, total),
                cumulative_percentage=cumulative,
            )
        )

    stations = [
        StationDefectDistribution(
            station=row.station,
            quantity=int(row.quantity),
            percentage=_percentage(int(row.quantity), total),
        )
        for row in station_rows
    ]
    machines = [
        MachineDefectDistribution(
            machine=row.machine,
            station=row.station,
            quantity=int(row.quantity),
            percentage=_percentage(int(row.quantity), total),
        )
        for row in machine_rows
    ]

    return DefectAnalysis(
        lot_id=lot_id,
        total_defect_quantity=total,
        defect_pareto=pareto,
        station_distribution=stations,
        machine_distribution=machines,
        top_defect=pareto[0] if pareto else None,
        top_station=stations[0] if stations else None,
        top_machine=machines[0] if machines else None,
    )


def get_defect_analysis(lot_id: str, *, session: Session | None = None) -> DefectAnalysis:
    """Aggregate observable defect records without inferring a root cause."""

    normalized_lot_id = lot_id.strip().upper()
    if session is not None:
        return _query_defect_analysis(session, normalized_lot_id)
    with session_scope() as managed_session:
        return _query_defect_analysis(managed_session, normalized_lot_id)
