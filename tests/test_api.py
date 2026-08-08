from fastapi.testclient import TestClient

import backend.main
from models.quality import AgentReport


def test_analysis_response_uses_required_section_names(monkeypatch) -> None:
    report = AgentReport(
        facts=["fact"],
        evidence=["evidence"],
        possible_root_cause=["hypothesis"],
        recommended_action=["action"],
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
    }
