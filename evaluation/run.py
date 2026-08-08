"""Score agent predictions against hidden Sprint 0 ground truth."""

import json
from pathlib import Path
from typing import Any

from agent.workflow import run_quality_analysis
from models.quality import AgentReport, LotAnalysis
from tools.lot_analysis import get_lot_analysis

EVALUATION_DIR = Path(__file__).parent
CASES_PATH = EVALUATION_DIR / "cases.json"
GROUND_TRUTH_PATH = EVALUATION_DIR / "ground_truth.json"


def load_evaluation_data() -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    """Load prompts and hidden targets exclusively inside the evaluation boundary."""

    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    truth_rows = json.loads(GROUND_TRUTH_PATH.read_text(encoding="utf-8"))
    return cases, {row["lot_id"]: row for row in truth_rows}


def _check_expected_evidence(
    expected_evidence: list[dict[str, str]], analysis: LotAnalysis, report: AgentReport
) -> list[str]:
    failures: list[str] = []
    report_text = " ".join(report.evidence)
    observable_findings = {
        (event.station, finding.parameter)
        for event in analysis.process_evidence
        for finding in event.parameter_findings
        if finding.status == "out_of_limit"
    }
    for expected in expected_evidence:
        evidence_key = (expected["station"], expected["parameter"])
        if evidence_key not in observable_findings:
            failures.append(f"observable evidence missing: {evidence_key}")
        if expected["station"] not in report_text or expected["parameter"] not in report_text:
            failures.append(f"reported evidence missing: {evidence_key}")
    return failures


def evaluate_case(
    case: dict[str, Any], truth: dict[str, Any], analysis: LotAnalysis, report: AgentReport
) -> list[str]:
    failures: list[str] = []
    if report.predicted_root_cause != truth["expected_root_cause"]:
        failures.append(
            f"root cause: predicted={report.predicted_root_cause}, "
            f"expected={truth['expected_root_cause']}"
        )
    if report.action_category != truth["expected_action_category"]:
        failures.append(
            f"action: predicted={report.action_category}, "
            f"expected={truth['expected_action_category']}"
        )
    if "expected_yield_min" in truth and analysis.yield_percent < truth["expected_yield_min"]:
        failures.append("yield below hidden expected minimum")
    if "expected_yield_max" in truth and analysis.yield_percent > truth["expected_yield_max"]:
        failures.append("yield above hidden expected maximum")
    failures.extend(_check_expected_evidence(truth["expected_evidence"], analysis, report))
    if not all(
        [report.facts, report.evidence, report.possible_root_cause, report.recommended_action]
    ):
        failures.append("one or more required report sections are empty")
    if case["lot_id"] != analysis.lot_id:
        failures.append("tool returned the wrong lot")
    return failures


def main() -> int:
    cases, truth_by_lot = load_evaluation_data()
    failed = 0
    for case in cases:
        analysis = get_lot_analysis(case["lot_id"])
        report = run_quality_analysis(case["query"])
        failures = evaluate_case(case, truth_by_lot[case["lot_id"]], analysis, report)
        outcome = "PASS" if not failures else f"FAIL: {', '.join(failures)}"
        print(f"{case['case_id']}: {outcome}")
        failed += bool(failures)
    print(f"{len(cases) - failed}/{len(cases)} evaluation cases passed")
    return int(failed > 0)


if __name__ == "__main__":
    raise SystemExit(main())
