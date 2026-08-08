import json
import os
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from backend.main import app
from database.session import session_scope
from models.database import Defect, Lot, Machine, Product, Station
from tools.defect_analysis import get_defect_analysis

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.getenv("RUN_DB_TESTS") != "1",
        reason="set RUN_DB_TESTS=1 with the seeded PostgreSQL service running",
    ),
]

client = TestClient(app)


def test_defect_analysis_api_returns_structured_statistics() -> None:
    response = client.get("/api/v1/lots/LOT-000903/defect-analysis")

    assert response.status_code == 200
    payload = response.json()
    assert payload["lot_id"] == "LOT-000903"
    assert payload["total_defect_quantity"] == 122
    assert len(payload["defect_pareto"]) == 5
    assert payload["top_defect"] == payload["defect_pareto"][0]
    assert payload["top_station"] == payload["station_distribution"][0]
    assert payload["top_machine"] == payload["machine_distribution"][0]


def test_pareto_sorting_percentages_and_cumulative_values() -> None:
    payload = client.get("/api/v1/lots/LOT-000901/defect-analysis").json()
    pareto = payload["defect_pareto"]

    assert [(item["quantity"], item["defect_type"]) for item in pareto] == sorted(
        [(item["quantity"], item["defect_type"]) for item in pareto],
        key=lambda item: (-item[0], item[1]),
    )
    assert sum(item["percentage"] for item in pareto) == pytest.approx(100, abs=0.02)
    cumulative = [item["cumulative_percentage"] for item in pareto]
    assert cumulative == sorted(cumulative)
    assert cumulative[-1] == pytest.approx(100)
    assert all(0 <= item["percentage"] <= 100 for item in pareto)


def test_station_distribution_matches_observable_defect_rows() -> None:
    payload = client.get("/api/v1/lots/LOT-000902/defect-analysis").json()

    with session_scope() as session:
        expected = session.execute(
            select(Station.code, func.sum(Defect.quantity))
            .join(Station, Station.id == Defect.station_id)
            .where(Defect.lot_id == "LOT-000902")
            .group_by(Station.code)
            .order_by(func.sum(Defect.quantity).desc(), Station.code.asc())
        ).all()

    assert [(item["station"], item["quantity"]) for item in payload["station_distribution"]] == [
        (station, int(quantity)) for station, quantity in expected
    ]
    assert sum(item["percentage"] for item in payload["station_distribution"]) == pytest.approx(
        100, abs=0.02
    )


def test_machine_distribution_matches_observable_defect_rows() -> None:
    payload = client.get("/api/v1/lots/LOT-000902/defect-analysis").json()

    with session_scope() as session:
        expected = session.execute(
            select(Machine.code, Station.code, func.sum(Defect.quantity))
            .join(Machine, Machine.id == Defect.machine_id)
            .join(Station, Station.id == Defect.station_id)
            .where(Defect.lot_id == "LOT-000902")
            .group_by(Machine.code, Station.code)
            .order_by(
                func.sum(Defect.quantity).desc(),
                Station.code.asc(),
                Machine.code.asc(),
            )
        ).all()

    assert [
        (item["machine"], item["station"], item["quantity"])
        for item in payload["machine_distribution"]
    ] == [(machine, station, int(quantity)) for machine, station, quantity in expected]
    assert sum(item["percentage"] for item in payload["machine_distribution"]) == pytest.approx(
        100, abs=0.02
    )


def test_zero_defect_lot_returns_empty_analysis() -> None:
    with session_scope() as session:
        product_id = session.scalar(select(Product.id).order_by(Product.id).limit(1))
        session.add(
            Lot(
                id="LOT-TEST-ZERO",
                product_id=product_id,
                material_batch="MAT-TEST",
                started_at=datetime(2026, 1, 1, tzinfo=UTC),
                completed_at=datetime(2026, 1, 1, 1, tzinfo=UTC),
                total_units=100,
                good_units=100,
            )
        )
        session.flush()
        analysis = get_defect_analysis("LOT-TEST-ZERO", session=session)
        session.rollback()

    assert analysis.total_defect_quantity == 0
    assert analysis.defect_pareto == []
    assert analysis.station_distribution == []
    assert analysis.machine_distribution == []
    assert analysis.top_defect is None
    assert analysis.top_station is None
    assert analysis.top_machine is None


def test_missing_lot_returns_localized_404() -> None:
    response = client.get("/api/v1/lots/LOT-999999/defect-analysis")

    assert response.status_code == 404
    assert response.json()["detail"] == ("未找到生产批次 LOT-999999，请检查批次编号是否正确。")


def test_runtime_response_contains_no_hidden_labels() -> None:
    payload = client.get("/api/v1/lots/LOT-000902/defect-analysis").json()
    serialized = json.dumps(payload).lower()

    for forbidden_label in (
        "ground_truth",
        "root_cause",
        "expected_root_cause",
        "anomaly_type",
        "is_abnormal",
        "scenario_type",
    ):
        assert forbidden_label not in serialized


def test_frontend_mapping_covers_all_seeded_defect_types() -> None:
    mapping_source = (
        Path(__file__).parents[1] / "frontend" / "src" / "displayMappings.js"
    ).read_text(encoding="utf-8")
    with session_scope() as session:
        defect_types = session.scalars(
            select(Defect.defect_type).distinct().order_by(Defect.defect_type)
        ).all()

    assert len(defect_types) == 9
    for defect_type in defect_types:
        assert f"  {defect_type}:" in mapping_source


def test_existing_analysis_api_contract_is_unchanged() -> None:
    response = client.post(
        "/api/v1/analyze",
        json={"query": "分析生产批次 LOT-000901"},
    )

    assert response.status_code == 200
    assert set(response.json()) == {
        "Facts",
        "Evidence",
        "Possible Root Cause",
        "Recommended Action",
        "Predicted Root Cause",
        "Action Category",
    }
