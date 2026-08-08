"""Report generation implementations for the final workflow node."""

from typing import ClassVar, Protocol

from langchain_openai import ChatOpenAI

from backend.config import Settings, get_settings
from models.quality import AgentReport, LotAnalysis


class ReportGenerator(Protocol):
    def generate(self, query: str, analysis: LotAnalysis) -> AgentReport: ...


class DeterministicReportGenerator:
    """Offline development fallback with explicit, evidence-bound rules."""

    ROOT_CAUSES: ClassVar[dict[str, str]] = {
        "machine_drift": "AOI machine calibration drift is correlated with the defect increase.",
        "material_issue": "Incoming material condition is correlated with the solder defects.",
        "process_parameter_shift": (
            "Reflow temperature and conveyor settings shifted outside the baseline."
        ),
    }
    ACTIONS: ClassVar[dict[str, list[str]]] = {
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
    }

    def generate(self, query: str, analysis: LotAnalysis) -> AgentReport:
        del query
        defect_count = sum(item.quantity for item in analysis.defects)
        facts = [
            f"Lot {analysis.lot_id} produced a {analysis.yield_percent:.2f}% yield.",
            f"Recorded defect quantity is {defect_count}.",
            f"Product is {analysis.product_sku}.",
        ]
        anomalous_events = [event for event in analysis.process_evidence if event.is_anomaly]
        evidence = [
            f"{event.station}/{event.machine}: {event.parameters}" for event in anomalous_events
        ]
        if not evidence:
            evidence = ["No process event is flagged as anomalous for this lot."]

        if analysis.anomaly_type:
            root_causes = [self.ROOT_CAUSES[analysis.anomaly_type]]
            actions = self.ACTIONS[analysis.anomaly_type]
        else:
            root_causes = ["No abnormal root cause is supported by the available process evidence."]
            actions = ["Continue standard monitoring; investigate only if the trend degrades."]

        return AgentReport(
            facts=facts,
            evidence=evidence,
            possible_root_cause=root_causes,
            recommended_action=actions,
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
