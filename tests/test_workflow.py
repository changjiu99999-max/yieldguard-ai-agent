import pytest

from agent.reporting import DeterministicReportGenerator
from agent.workflow import create_quality_workflow


def test_workflow_calls_tool_and_generates_four_sections(anomalous_lot_analysis) -> None:
    calls: list[str] = []

    def fake_tool(lot_id: str):
        calls.append(lot_id)
        return anomalous_lot_analysis

    workflow = create_quality_workflow(
        analysis_tool=fake_tool,
        report_generator=DeterministicReportGenerator(),
    )
    result = workflow.invoke({"query": "Why did lot-000901 lose yield?"})

    assert calls == ["LOT-000901"]
    assert result["intent"] == "lot_quality_analysis"
    assert result["report"].facts
    assert result["report"].evidence
    assert result["report"].possible_root_cause
    assert result["report"].recommended_action
    assert result["report"].predicted_root_cause == "machine_drift"
    assert "生产批次" in result["report"].facts[0]
    assert "设备漂移" in result["report"].possible_root_cause[0]


def test_workflow_rejects_query_without_lot_id(anomalous_lot_analysis) -> None:
    workflow = create_quality_workflow(
        analysis_tool=lambda lot_id: anomalous_lot_analysis,
        report_generator=DeterministicReportGenerator(),
    )

    with pytest.raises(ValueError, match="生产批次编号"):
        workflow.invoke({"query": "Why did yield fall?"})
