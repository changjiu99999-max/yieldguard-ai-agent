import json
import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from backend.main import app
from database.session import session_scope
from models.database import InspectionResult, Lot, LotMaterialUsage, MaterialLot

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.getenv("RUN_DB_TESTS") != "1",
        reason="set RUN_DB_TESTS=1 with the seeded PostgreSQL service running",
    ),
]

client = TestClient(app)


def test_quality_context_api_returns_observable_lot_data() -> None:
    response = client.get("/api/v1/lots/LOT-000001/quality-context")

    assert response.status_code == 200
    payload = response.json()
    assert payload["lot"]["lot_id"] == "LOT-000001"
    assert payload["lot"]["product"] == "PCB-CTRL-A"
    assert payload["lot"]["yield"] > 99
    assert payload["lot"]["legacy_material_batch"] == "MAT-001"
    assert len(payload["materials"]) == 3
    assert len(payload["inspections"]) == 4


def test_quality_context_api_returns_404_for_missing_lot() -> None:
    response = client.get("/api/v1/lots/LOT-999999/quality-context")

    assert response.status_code == 404
    assert response.json()["detail"] == ("未找到生产批次 LOT-999999，请检查批次编号是否正确。")


def test_quality_context_material_associations_are_correct() -> None:
    payload = client.get("/api/v1/lots/LOT-000902/quality-context").json()
    materials_by_role = {item["usage_role"]: item for item in payload["materials"]}

    assert set(materials_by_role) == {"solder_paste", "bare_board", "component_set"}
    assert materials_by_role["solder_paste"]["material_lot_id"] == "ML-000038"
    assert materials_by_role["solder_paste"]["moisture_pct"] > 0.15
    assert materials_by_role["solder_paste"]["supplier_code"]


def test_quality_context_inspection_associations_are_correct() -> None:
    payload = client.get("/api/v1/lots/LOT-000871/quality-context").json()
    failed_inspections = [item for item in payload["inspections"] if item["result"] == "fail"]

    assert len(payload["inspections"]) == 4
    assert len(failed_inspections) == 1
    assert failed_inspections[0]["station"] == "AOI"
    assert failed_inspections[0]["machine"].startswith("AOI-")
    assert failed_inspections[0]["metric_name"] == "solder_joint_acceptance_pct"
    assert failed_inspections[0]["numeric_value"] < failed_inspections[0]["lower_spec"]


def test_data_summary_api_uses_database_counts() -> None:
    response = client.get("/api/v1/data/summary")

    with session_scope() as session:
        expected = {
            "lot_count": session.scalar(select(func.count()).select_from(Lot)),
            "material_lot_count": session.scalar(select(func.count()).select_from(MaterialLot)),
            "material_usage_count": session.scalar(
                select(func.count()).select_from(LotMaterialUsage)
            ),
            "inspection_result_count": session.scalar(
                select(func.count()).select_from(InspectionResult)
            ),
            "failed_inspection_count": session.scalar(
                select(func.count())
                .select_from(InspectionResult)
                .where(InspectionResult.result == "fail")
            ),
        }

    assert response.status_code == 200
    assert response.json() == expected


def test_quality_data_runtime_responses_contain_no_hidden_labels() -> None:
    context_payload = client.get("/api/v1/lots/LOT-000902/quality-context").json()
    summary_payload = client.get("/api/v1/data/summary").json()
    serialized_response = json.dumps([context_payload, summary_payload]).lower()

    for forbidden_label in (
        "ground_truth",
        "anomaly_type",
        "root_cause",
        "expected_root_cause",
        "is_anomaly",
    ):
        assert forbidden_label not in serialized_response
