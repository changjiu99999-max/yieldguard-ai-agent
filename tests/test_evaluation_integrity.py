from pathlib import Path

from agent.reporting import DeterministicReportGenerator
from models.quality import LotAnalysis, ProcessEvidence
from tools.lot_analysis import create_lot_analysis_tool
from tools.process_rules import evaluate_process_parameters

PROJECT_ROOT = Path(__file__).parents[1]
RUNTIME_DIRECTORIES = ["agent", "backend", "database", "models", "rag", "tools"]


def test_agent_cannot_access_ground_truth() -> None:
    runtime_files = [
        path
        for directory in RUNTIME_DIRECTORIES
        for path in (PROJECT_ROOT / directory).rglob("*.py")
    ]
    for path in runtime_files:
        source = path.read_text(encoding="utf-8")
        assert "ground_truth" not in source, path
        assert "anomaly_type" not in source, path
        assert "is_anomaly" not in source, path


def test_tool_does_not_expose_anomaly_type(anomalous_lot_analysis: LotAnalysis) -> None:
    tool = create_lot_analysis_tool(lambda lot_id: anomalous_lot_analysis)

    payload = tool.invoke({"lot_id": "LOT-000901"})

    assert "anomaly_type" not in LotAnalysis.model_fields
    assert "anomaly_type" not in payload
    assert all("is_anomaly" not in event for event in payload["process evidence"])


def test_root_cause_is_derived_from_observable_evidence(
    anomalous_lot_analysis: LotAnalysis,
) -> None:
    generator = DeterministicReportGenerator()
    machine_report = generator.generate("analyze", anomalous_lot_analysis)
    material_parameters = {"material_moisture_pct": 0.31, "feeder_alarm_count": 4}
    material_analysis = anomalous_lot_analysis.model_copy(
        update={
            "process_evidence": [
                ProcessEvidence(
                    station="SMT",
                    machine="SMT-02",
                    event_type="process_completed",
                    parameters=material_parameters,
                    parameter_findings=evaluate_process_parameters("SMT", material_parameters),
                )
            ]
        }
    )
    material_report = generator.generate("analyze", material_analysis)

    assert machine_report.predicted_root_cause == "machine_drift"
    assert material_report.predicted_root_cause == "material_issue"
    assert machine_report.predicted_root_cause != material_report.predicted_root_cause
