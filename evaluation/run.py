"""Run the Sprint 0 deterministic evaluation suite against the seeded database."""

import json
from pathlib import Path
from typing import Any

from agent.workflow import run_quality_analysis
from tools.lot_analysis import get_lot_analysis

CASES_PATH = Path(__file__).with_name("cases.json")


def evaluate_case(case: dict[str, Any]) -> list[str]:
    failures: list[str] = []
    analysis = get_lot_analysis(case["lot_id"])
    report = run_quality_analysis(case["query"])

    if analysis.anomaly_type != case["expected_anomaly_type"]:
        failures.append("anomaly type mismatch")
    if "expected_yield_min" in case and analysis.yield_percent < case["expected_yield_min"]:
        failures.append("yield below expected minimum")
    if "expected_yield_max" in case and analysis.yield_percent > case["expected_yield_max"]:
        failures.append("yield above expected maximum")

    expected_station = case["expected_evidence_station"]
    anomalous_stations = {event.station for event in analysis.process_evidence if event.is_anomaly}
    if expected_station is not None and expected_station not in anomalous_stations:
        failures.append("expected anomalous station missing")
    if not all(
        [report.facts, report.evidence, report.possible_root_cause, report.recommended_action]
    ):
        failures.append("one or more required report sections are empty")
    return failures


def main() -> int:
    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    failed = 0
    for case in cases:
        failures = evaluate_case(case)
        outcome = "PASS" if not failures else f"FAIL: {', '.join(failures)}"
        print(f"{case['case_id']}: {outcome}")
        failed += bool(failures)
    print(f"{len(cases) - failed}/{len(cases)} evaluation cases passed")
    return int(failed > 0)


if __name__ == "__main__":
    raise SystemExit(main())
