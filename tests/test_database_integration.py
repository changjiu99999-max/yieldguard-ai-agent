import os

import pytest
from sqlalchemy import func, select

from database.session import session_scope
from models.database import Lot, ProcessEvent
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
        analysis = get_lot_analysis("LOT-000901", session=session)

    assert analysis.yield_percent < 95
    assert any(
        event.station == "AOI"
        and any(finding.status == "out_of_limit" for finding in event.parameter_findings)
        for event in analysis.process_evidence
    )
