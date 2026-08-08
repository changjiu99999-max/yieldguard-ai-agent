"""Report generation implementations for the final workflow node."""

from typing import ClassVar, Protocol

from langchain_openai import ChatOpenAI

from backend.config import Settings, get_settings
from models.quality import ActionCategory, AgentReport, LotAnalysis, RootCauseCategory


class ReportGenerator(Protocol):
    def generate(self, query: str, analysis: LotAnalysis) -> AgentReport: ...


class DeterministicReportGenerator:
    """Offline development fallback with explicit, evidence-bound rules."""

    PRODUCT_NAMES: ClassVar[dict[str, str]] = {
        "PCB-CTRL-A": "控制板A型",
        "PCB-POWER-B": "电源板B型",
        "PCB-SENSOR-C": "传感器板C型",
    }
    STATION_NAMES: ClassVar[dict[str, str]] = {
        "SMT": "SMT贴片",
        "REFLOW": "回流焊",
        "AOI": "AOI自动光学检测",
        "TEST": "功能测试",
    }
    PARAMETER_NAMES: ClassVar[dict[str, tuple[str, str]]] = {
        "placement_accuracy_mm": ("贴装精度", "mm"),
        "material_moisture_pct": ("物料含水率", "%"),
        "feeder_alarm_count": ("供料器报警次数", "次"),
        "peak_temperature_c": ("回流焊峰值温度", "℃"),
        "conveyor_speed_m_min": ("输送速度", "m/min"),
        "calibration_offset_mm": ("设备校准偏移量", "mm"),
        "false_call_rate_pct": ("AOI误判率", "%"),
        "pass_rate_pct": ("一次通过率", "%"),
    }
    DEFECT_NAMES: ClassVar[dict[str, str]] = {
        "inspection_false_reject": "检验误判",
        "insufficient_solder": "锡量不足",
        "component_tombstone": "元器件立碑",
        "minor_cosmetic": "轻微外观缺陷",
    }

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
        "machine_drift": ("根因候选为设备漂移：AOI设备校准偏移量或误判率超出工程限值。"),
        "material_issue": ("根因候选为物料异常：SMT物料含水率或供料器报警次数超出工程限值。"),
        "process_parameter_shift": (
            "根因候选为工艺参数漂移：回流焊配方测量值超出已批准的工程窗口。"
        ),
        "no_abnormality": "现有可观测工艺数据未支持明显异常根因候选。",
        "undetermined": ("良率或缺陷记录需要进一步调查，但现有规则暂无法确定根因候选。"),
    }
    ACTIONS: ClassVar[dict[RootCauseCategory, list[str]]] = {
        "machine_drift": [
            "暂缓放行该批次，并对相关AOI设备执行校准。",
            "恢复生产前使用标准样板进行验证。",
        ],
        "material_issue": [
            "隔离相关物料批次，并核查含水率和存储记录。",
            "恢复该批次生产前执行来料复检。",
        ],
        "process_parameter_shift": [
            "暂缓放行该批次，并恢复已批准的回流焊配方。",
            "复核炉温曲线，并对受影响的组件重新检验。",
        ],
        "no_abnormality": ["继续执行常规监控；如趋势恶化，再启动专项调查。"],
        "undetermined": ["暂缓放行该批次，提交工程分析并补充采集工艺测量数据。"],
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
        product_name = self.PRODUCT_NAMES.get(analysis.product_sku, analysis.product_sku)
        facts = [
            f"生产批次 {analysis.lot_id} 的批次良率为 {analysis.yield_percent:.2f}%。",
            f"已记录缺陷数量为 {defect_count}。",
            f"产品为{product_name}（{analysis.product_sku}）。",
            f"原物料批次为 {analysis.material_batch}。",
        ]
        evidence = []
        for event in analysis.process_evidence:
            for finding in event.parameter_findings:
                if finding.status != "out_of_limit":
                    continue
                parameter_name, unit = self.PARAMETER_NAMES.get(
                    finding.parameter, (finding.parameter, "")
                )
                station_name = self.STATION_NAMES.get(event.station, event.station)
                expected_range = (
                    finding.expected_range.replace(" to ", "～")
                    .replace(">=", "≥")
                    .replace("<=", "≤")
                )
                unit_suffix = f" {unit}" if unit else ""
                evidence.append(
                    f"{station_name}（{event.station}）/{event.machine}："
                    f"{parameter_name}（{finding.parameter}）测量值为 "
                    f"{finding.observed_value:g}{unit_suffix}；工程限值为 "
                    f"{expected_range}{unit_suffix}。"
                )
        if not evidence:
            evidence = ["未发现可观测工艺参数超出已配置的工程限值。"]

        predicted_root_cause = self._derive_root_cause(analysis)
        root_cause_text = self.ROOT_CAUSE_TEXT[predicted_root_cause]
        if analysis.defects:
            defect_types = "、".join(
                dict.fromkeys(
                    self.DEFECT_NAMES.get(item.defect_type, item.defect_type)
                    for item in analysis.defects
                )
            )
            root_cause_text += f" 可供参考的已观测缺陷类型：{defect_types}。"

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
Write all user-facing report text in Simplified Chinese. Keep schema keys and enum values
unchanged, and retain raw station and parameter codes in parentheses beside Chinese labels.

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
