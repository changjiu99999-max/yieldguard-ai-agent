"""Explainable engineering thresholds applied to raw process parameters."""

from dataclasses import dataclass
from typing import Any

from models.quality import ParameterFinding


@dataclass(frozen=True)
class EngineeringThreshold:
    lower: float | None = None
    upper: float | None = None

    @property
    def description(self) -> str:
        if self.lower is not None and self.upper is not None:
            return f"{self.lower:g} to {self.upper:g}"
        if self.lower is not None:
            return f">= {self.lower:g}"
        if self.upper is not None:
            return f"<= {self.upper:g}"
        raise ValueError("An engineering threshold must have at least one boundary")

    def contains(self, value: float) -> bool:
        return (self.lower is None or value >= self.lower) and (
            self.upper is None or value <= self.upper
        )


ENGINEERING_THRESHOLDS: dict[tuple[str, str], EngineeringThreshold] = {
    ("SMT", "placement_accuracy_mm"): EngineeringThreshold(upper=0.08),
    ("SMT", "material_moisture_pct"): EngineeringThreshold(upper=0.15),
    ("SMT", "feeder_alarm_count"): EngineeringThreshold(upper=0),
    ("REFLOW", "peak_temperature_c"): EngineeringThreshold(lower=235, upper=250),
    ("REFLOW", "conveyor_speed_m_min"): EngineeringThreshold(lower=0.80, upper=0.90),
    ("AOI", "calibration_offset_mm"): EngineeringThreshold(lower=-0.10, upper=0.10),
    ("AOI", "false_call_rate_pct"): EngineeringThreshold(upper=3.0),
    ("TEST", "pass_rate_pct"): EngineeringThreshold(lower=95.0),
}


def evaluate_process_parameters(station: str, parameters: dict[str, Any]) -> list[ParameterFinding]:
    """Evaluate observable values against versioned Sprint 0 engineering limits."""

    findings: list[ParameterFinding] = []
    for parameter, raw_value in parameters.items():
        threshold = ENGINEERING_THRESHOLDS.get((station, parameter))
        if threshold is None or not isinstance(raw_value, int | float):
            continue
        observed_value = float(raw_value)
        findings.append(
            ParameterFinding(
                parameter=parameter,
                observed_value=observed_value,
                expected_range=threshold.description,
                status=("within_limit" if threshold.contains(observed_value) else "out_of_limit"),
            )
        )
    return findings
