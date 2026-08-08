"""YieldGuard HTTP API."""

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

from agent.workflow import run_quality_analysis
from database.quality_data import (
    QualityContextNotFoundError,
    get_data_summary,
    get_quality_context,
)
from models.defect_analysis import DefectAnalysis
from models.quality import AgentReport, AnalysisRequest
from models.quality_context import DataSummaryResponse, QualityContextResponse
from tools.defect_analysis import DefectAnalysisNotFoundError, get_defect_analysis
from tools.lot_analysis import LotNotFoundError


class HealthResponse(BaseModel):
    status: str
    service: str


app = FastAPI(
    title="YieldGuard AI Agent",
    version="0.1.0",
    description="Evidence-grounded manufacturing lot quality analysis.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.get("/health", response_model=HealthResponse, tags=["system"])
def health() -> HealthResponse:
    return HealthResponse(status="ok", service="yieldguard")


@app.get(
    "/api/v1/lots/{lot_id}/quality-context",
    response_model=QualityContextResponse,
    tags=["quality-data"],
)
def quality_context(lot_id: str) -> QualityContextResponse:
    try:
        return get_quality_context(lot_id)
    except QualityContextNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="制造数据库暂时不可用，请稍后重试。",
        ) from exc


@app.get(
    "/api/v1/data/summary",
    response_model=DataSummaryResponse,
    tags=["quality-data"],
)
def data_summary() -> DataSummaryResponse:
    try:
        return get_data_summary()
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="制造数据库暂时不可用，请稍后重试。",
        ) from exc


@app.get(
    "/api/v1/lots/{lot_id}/defect-analysis",
    response_model=DefectAnalysis,
    tags=["quality-data"],
)
def defect_analysis(lot_id: str) -> DefectAnalysis:
    try:
        return get_defect_analysis(lot_id)
    except DefectAnalysisNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="制造数据库暂时不可用，请稍后重试。",
        ) from exc


@app.post("/api/v1/analyze", response_model=AgentReport, tags=["analysis"])
def analyze(request: AnalysisRequest) -> AgentReport:
    try:
        return run_quality_analysis(request.query)
    except LotNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="制造数据库暂时不可用，请稍后重试。",
        ) from exc
