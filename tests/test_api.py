from fastapi.testclient import TestClient

import backend.main
from models.quality import AgentReport


def test_analysis_response_uses_required_section_names(monkeypatch) -> None:
    report = AgentReport(
        facts=["fact"],
        evidence=["evidence"],
        possible_root_cause=["hypothesis"],
        recommended_action=["action"],
        predicted_root_cause="machine_drift",
        action_category="equipment_calibration_and_containment",
    )
    monkeypatch.setattr(backend.main, "run_quality_analysis", lambda query: report)

    response = TestClient(backend.main.app).post(
        "/api/v1/analyze", json={"query": "Analyze LOT-000901"}
    )

    assert response.status_code == 200
    assert response.json() == {
        "Facts": ["fact"],
        "Evidence": ["evidence"],
        "Possible Root Cause": ["hypothesis"],
        "Recommended Action": ["action"],
        "Predicted Root Cause": "machine_drift",
        "Action Category": "equipment_calibration_and_containment",
    }
