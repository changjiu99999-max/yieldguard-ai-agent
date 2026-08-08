"""Report generation implementations for the final workflow node."""

from typing import ClassVar, Protocol

from langchain_openai import ChatOpenAI

from backend.config import Settings, get_settings
from models.quality import ActionCategory, AgentReport, LotAnalysis, RootCauseCategory


class ReportGenerator(Protocol):
    def generate(self, query: str, analysis: LotAnalysis) -> AgentReport: ...


class DeterministicReportGenerator:
    """Offline development fallback with explicit, evidence-bound rules."""

    SIGNATURES: ClassVar[dict[RootCauseCategory, frozenset[tuple[str, str]]]] = {
        "machine_drift": frozenset(
            {
                ("AOI", "calibration_offset_mm"),
                ("AOI", "false_call_rate_pct"),
            }
        ),
        "material_issue": frozenset(
            {
                ("SMT", "material_moisture_pct"),
                ("SMT", "feeder_alarm_count"),
            }
        ),
        "process_parameter_shift": frozenset(
            {
                ("REFLOW", "peak_temperature_c"),
                ("REFLOW", "conveyor_speed_m_min"),
            }
        ),
    }
    ROOT_CAUSE_TEXT: ClassVar[dict[RootCauseCategory, str]] = {
        "machine_drift": (
            "machine_drift candidate: AOI calibration and false-call measurements exceed "
            "their engineering limits."
        ),
        "material_issue": (
            "material_issue candidate: SMT material moisture or feeder alarms exceed "
            "their engineering limits."
        ),
        "process_parameter_shift": (
            "process_parameter_shift candidate: reflow recipe measurements are outside "
            "their approved engineering window."
        ),
        "no_abnormality": (
            "No abnormal root-cause candidate is supported by the observable process values."
        ),
        "undetermined": (
            "Yield or defect observations require investigation, but no configured process "
            "signature identifies a root-cause candidate."
        ),
    }
    ACTIONS: ClassVar[dict[RootCauseCategory, list[str]]] = {
        "machine_drift": [
            "Hold the lot for review and recalibrate the implicated AOI machine.",
            "Run a golden-board verification before releasing production.",
        ],
        "material_issue": [
            "Quarantine the material batch and verify moisture and storage history.",
            "Run incoming-material inspection before restarting the lot.",
        ],
        "process_parameter_shift": [
            "Hold the lot and restore the approved reflow recipe.",
            "Verify oven profiling and re-inspect affected assemblies.",
        ],
        "no_abnormality": ["Continue standard monitoring; investigate only if the trend degrades."],
        "undetermined": [
            "Hold the lot for engineering review and collect additional process measurements."
        ],
    }
    ACTION_CATEGORIES: ClassVar[dict[RootCauseCategory, ActionCategory]] = {
        "machine_drift": "equipment_calibration_and_containment",
        "material_issue": "material_quarantine_and_inspection",
        "process_parameter_shift": "process_recipe_control",
        "no_abnormality": "standard_monitoring",
        "undetermined": "engineering_investigation",
    }

    def _derive_root_cause(self, analysis: LotAnalysis) -> RootCauseCategory:
        observed_violations = {
            (event.station, finding.parameter)
            for event in analysis.process_evidence
            for finding in event.parameter_findings
            if finding.status == "out_of_limit"
        }
        scores = {
            category: len(signature & observed_violations)
            for category, signature in self.SIGNATURES.items()
        }
        highest_score = max(scores.values())
        if highest_score > 0:
            candidates = [category for category, score in scores.items() if score == highest_score]
            if len(candidates) == 1:
                return candidates[0]
            return "undetermined"
        if analysis.yield_percent < 95 or any(
            defect.severity == "high" for defect in analysis.defects
        ):
            return "undetermined"
        return "no_abnormality"

    def generate(self, query: str, analysis: LotAnalysis) -> AgentReport:
        del query
        defect_count = sum(item.quantity for item in analysis.defects)
        facts = [
            f"Lot {analysis.lot_id} produced a {analysis.yield_percent:.2f}% yield.",
            f"Recorded defect quantity is {defect_count}.",
            f"Product is {analysis.product_sku}.",
            f"Material batch is {analysis.material_batch}.",
        ]
        evidence = [
            (
                f"{event.station}/{event.machine} {finding.parameter}="
                f"{finding.observed_value:g}; engineering limit {finding.expected_range}."
            )
            for event in analysis.process_evidence
            for finding in event.parameter_findings
            if finding.status == "out_of_limit"
        ]
        if not evidence:
            evidence = ["No observed process parameter is outside a configured engineering limit."]

        predicted_root_cause = self._derive_root_cause(analysis)
        root_cause_text = self.ROOT_CAUSE_TEXT[predicted_root_cause]
        if analysis.defects:
            defect_types = ", ".join(dict.fromkeys(item.defect_type for item in analysis.defects))
            root_cause_text += f" Corroborating observed defect types: {defect_types}."

        return AgentReport(
            facts=facts,
            evidence=evidence,
            possible_root_cause=[root_cause_text],
            recommended_action=self.ACTIONS[predicted_root_cause],
            predicted_root_cause=predicted_root_cause,
            action_category=self.ACTION_CATEGORIES[predicted_root_cause],
        )


class OpenAIReportGenerator:
    """LLM-backed generator constrained to a structured evidence-based response."""

    def __init__(self, settings: Settings) -> None:
        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")

        model_options: dict[str, object] = {
            "model": settings.llm_model,
            "api_key": settings.openai_api_key,
            "temperature": 0,
        }
        if settings.openai_base_url:
            model_options["base_url"] = settings.openai_base_url
        self._model = ChatOpenAI(**model_options).with_structured_output(AgentReport)

    def generate(self, query: str, analysis: LotAnalysis) -> AgentReport:
        prompt = f"""You are a manufacturing quality engineer.
Answer the user query using only the supplied lot analysis. Do not invent evidence.
Clearly separate observed facts from hypotheses. Recommendations must be actionable
and must not claim a root cause is proven when evidence only shows correlation.
Select Predicted Root Cause and Action Category only from the schema's allowed values,
based solely on raw measurements, derived engineering-limit findings, defects, and yield.

User query:
{query}

Lot analysis:
{analysis.model_dump_json(by_alias=True, indent=2)}
"""
        response = self._model.invoke(prompt)
        if isinstance(response, AgentReport):
            return response
        return AgentReport.model_validate(response)


def create_report_generator(settings: Settings | None = None) -> ReportGenerator:
    resolved_settings = settings or get_settings()
    if resolved_settings.llm_provider == "openai":
        return OpenAIReportGenerator(resolved_settings)
    return DeterministicReportGenerator()
