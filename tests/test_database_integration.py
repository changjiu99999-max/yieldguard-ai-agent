import os

import pytest
from sqlalchemy import and_, func, or_, select

from database.session import session_scope
from models.database import (
    Defect,
    InspectionResult,
    Lot,
    LotMaterialUsage,
    Machine,
    MaterialLot,
    ProcessEvent,
)
from tools.lot_analysis import get_lot_analysis


@pytest.mark.integration
@pytest.mark.skipif(
    os.getenv("RUN_DB_TESTS") != "1",
    reason="set RUN_DB_TESTS=1 with the seeded PostgreSQL service running",
)
def test_seeded_database_and_business_tool() -> None:
    with session_scope() as session:
        assert session.scalar(select(func.count()).select_from(Lot)) == 1000
        assert session.scalar(select(func.count()).select_from(ProcessEvent)) == 4000
        assert session.scalar(select(func.count()).select_from(Defect)) == 1400
        assert session.scalar(select(func.count()).select_from(MaterialLot)) == 140
        assert session.scalar(select(func.count()).select_from(LotMaterialUsage)) == 3000
        assert session.scalar(select(func.count()).select_from(InspectionResult)) == 3940
        assert (
            session.scalar(
                select(func.count())
                .select_from(InspectionResult)
                .where(InspectionResult.result == "fail")
            )
            == 230
        )
        analysis = get_lot_analysis("LOT-000901", session=session)

    assert analysis.yield_percent < 95
    assert any(
        event.station == "AOI"
        and any(finding.status == "out_of_limit" for finding in event.parameter_findings)
        for event in analysis.process_evidence
    )


@pytest.mark.integration
@pytest.mark.skipif(
    os.getenv("RUN_DB_TESTS") != "1",
    reason="set RUN_DB_TESTS=1 with the seeded PostgreSQL service running",
)
def test_quality_intelligence_referential_integrity() -> None:
    inspection_counts = (
        select(
            InspectionResult.lot_id,
            func.count(InspectionResult.id).label("inspection_count"),
        )
        .group_by(InspectionResult.lot_id)
        .subquery()
    )
    material_usage_counts = (
        select(
            LotMaterialUsage.material_lot_id,
            func.count().label("usage_count"),
        )
        .group_by(LotMaterialUsage.material_lot_id)
        .subquery()
    )
    inside_spec = and_(
        InspectionResult.numeric_value >= InspectionResult.lower_spec,
        InspectionResult.numeric_value <= InspectionResult.upper_spec,
    )

    with session_scope() as session:
        assert session.scalar(select(func.count(func.distinct(LotMaterialUsage.lot_id)))) == 1000
        assert (
            session.scalar(
                select(func.count())
                .select_from(inspection_counts)
                .where(inspection_counts.c.inspection_count < 2)
            )
            == 20
        )
        assert (
            session.scalar(
                select(func.count())
                .select_from(material_usage_counts)
                .where(material_usage_counts.c.usage_count == 1)
            )
            == 20
        )
        assert (
            session.scalar(
                select(func.count())
                .select_from(InspectionResult)
                .join(Machine, Machine.id == InspectionResult.machine_id)
                .where(Machine.station_id != InspectionResult.station_id)
            )
            == 0
        )
        assert (
            session.scalar(
                select(func.count())
                .select_from(Defect)
                .join(Machine, Machine.id == Defect.machine_id)
                .where(Machine.station_id != Defect.station_id)
            )
            == 0
        )
        assert (
            session.scalar(
                select(func.count())
                .select_from(InspectionResult)
                .where(
                    or_(
                        and_(InspectionResult.result == "pass", ~inside_spec),
                        and_(InspectionResult.result == "fail", inside_spec),
                    )
                )
            )
            == 0
        )
        assert (
            session.scalar(
                select(func.count())
                .select_from(LotMaterialUsage)
                .join(Lot, Lot.id == LotMaterialUsage.lot_id)
                .join(MaterialLot, MaterialLot.id == LotMaterialUsage.material_lot_id)
                .where(MaterialLot.received_at > Lot.started_at)
            )
            == 0
        )
