"""Minimal YieldGuard LangGraph workflow."""

import re
from collections.abc import Callable
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from agent.reporting import ReportGenerator, create_report_generator
from models.quality import AgentReport, LotAnalysis
from tools.lot_analysis import get_lot_analysis

LOT_ID_PATTERN = re.compile(r"\bLOT-\d{6}\b", re.IGNORECASE)


class AgentState(TypedDict, total=False):
    query: str
    intent: str
    lot_id: str
    analysis: LotAnalysis
    report: AgentReport


def create_quality_workflow(
    analysis_tool: Callable[[str], LotAnalysis] = get_lot_analysis,
    report_generator: ReportGenerator | None = None,
):
    """Compile the intent -> tool -> report generation graph."""

    generator = report_generator or create_report_generator()

    def detect_intent(state: AgentState) -> AgentState:
        match = LOT_ID_PATTERN.search(state["query"])
        if match is None:
            raise ValueError("Query must contain a lot identifier such as LOT-000901")
        return {
            "intent": "lot_quality_analysis",
            "lot_id": match.group(0).upper(),
        }

    def call_analysis_tool(state: AgentState) -> AgentState:
        return {"analysis": analysis_tool(state["lot_id"])}

    def generate_report(state: AgentState) -> AgentState:
        return {"report": generator.generate(state["query"], state["analysis"])}

    graph = StateGraph(AgentState)
    graph.add_node("intent", detect_intent)
    graph.add_node("get_lot_analysis", call_analysis_tool)
    graph.add_node("generate_analysis", generate_report)
    graph.add_edge(START, "intent")
    graph.add_edge("intent", "get_lot_analysis")
    graph.add_edge("get_lot_analysis", "generate_analysis")
    graph.add_edge("generate_analysis", END)
    return graph.compile()


def run_quality_analysis(query: str) -> AgentReport:
    result = create_quality_workflow().invoke({"query": query})
    return result["report"]
