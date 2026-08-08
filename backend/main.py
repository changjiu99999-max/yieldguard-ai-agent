"""YieldGuard HTTP API."""

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

from agent.workflow import run_quality_analysis
from models.quality import AgentReport, AnalysisRequest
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
            detail="Manufacturing database is unavailable",
        ) from exc
