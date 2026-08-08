from agent.reporting import DeterministicReportGenerator
from evaluation.run import evaluate_case, load_evaluation_data


def test_evaluation_suite_has_required_coverage() -> None:
    cases, truth_by_lot = load_evaluation_data()

    assert len(cases) >= 10
    assert all(set(case) == {"case_id", "query", "lot_id"} for case in cases)
    assert set(truth_by_lot) == {case["lot_id"] for case in cases}
    root_causes = {truth["expected_root_cause"] for truth in truth_by_lot.values()}
    assert root_causes == {
        "no_abnormality",
        "machine_drift",
        "material_issue",
        "process_parameter_shift",
    }
    assert len({case["case_id"] for case in cases}) == len(cases)


def test_evaluation_compares_prediction_with_hidden_truth(anomalous_lot_analysis) -> None:
    report = DeterministicReportGenerator().generate("analyze", anomalous_lot_analysis)
    case = {
        "case_id": "machine-drift-test",
        "query": "Analyze LOT-000901",
        "lot_id": "LOT-000901",
    }
    hidden_truth = {
        "lot_id": "LOT-000901",
        "expected_root_cause": "machine_drift",
        "expected_evidence": [
            {"station": "AOI", "parameter": "calibration_offset_mm"},
            {"station": "AOI", "parameter": "false_call_rate_pct"},
        ],
        "expected_action_category": "equipment_calibration_and_containment",
        "expected_yield_max": 95.0,
    }

    assert evaluate_case(case, hidden_truth, anomalous_lot_analysis, report) == []

    wrong_prediction = report.model_copy(update={"predicted_root_cause": "material_issue"})
    failures = evaluate_case(case, hidden_truth, anomalous_lot_analysis, wrong_prediction)
    assert any(failure.startswith("root cause:") for failure in failures)
