import json
from pathlib import Path


def test_evaluation_suite_has_required_coverage() -> None:
    cases_path = Path(__file__).parents[1] / "evaluation" / "cases.json"
    cases = json.loads(cases_path.read_text(encoding="utf-8"))

    assert len(cases) >= 10
    anomaly_types = {case["expected_anomaly_type"] for case in cases}
    assert anomaly_types == {
        None,
        "machine_drift",
        "material_issue",
        "process_parameter_shift",
    }
    assert len({case["case_id"] for case in cases}) == len(cases)
