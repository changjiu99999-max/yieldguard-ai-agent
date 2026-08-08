# YieldGuard AI Agent

YieldGuard is a manufacturing quality analysis agent for lot-level yield analysis,
evidence collection, and root-cause recommendations.

## Sprint 0 scope

- FastAPI service with `GET /health` and `POST /api/v1/analyze`
- PostgreSQL 16 + pgvector manufacturing schema
- Deterministic seed data for 1,000 lots
- `get_lot_analysis(lot_id)` quality-analysis tool
- Minimal LangGraph workflow: intent -> tool -> analysis generation
- Redis and a minimal Vue 3 operator UI
- Ruff, pytest, Docker Compose, and evaluation fixtures

## Prerequisites

- Python 3.12
- [uv](https://docs.astral.sh/uv/)
- Docker with Docker Compose
- Node.js 22+ (only needed when running the frontend outside Docker)

## Quick start

1. Copy `.env.example` to `.env` and set any required values.
2. Start the stack:

   ```bash
   docker compose up --build
   ```

3. Verify the API:

   ```bash
   curl http://localhost:8000/health
   ```

4. Open the frontend at <http://localhost:5173>.

The database is initialized automatically and contains lots `LOT-000001` through
`LOT-001000`. Lots `LOT-000001` through `LOT-000900` are normal; the final 100
contain machine drift, material issues, or process parameter shifts.

## Local backend development

```bash
uv sync --all-groups
uv run uvicorn backend.main:app --reload
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

PostgreSQL and Redis can be started separately with:

```bash
docker compose up -d postgres redis
```

## Agent configuration

The default `LLM_PROVIDER=deterministic` mode makes the complete workflow locally
testable without sending manufacturing data to an external model. It is an explicit
development fallback, not a production LLM.

Set `LLM_PROVIDER=openai`, `OPENAI_API_KEY`, and `LLM_MODEL` to make the final
LangGraph node generate a structured report with an LLM. The database/tool and
workflow behavior are identical in both modes.

Example request:

```bash
curl -X POST http://localhost:8000/api/v1/analyze \
  -H "Content-Type: application/json" \
  -d '{"query":"Analyze lot LOT-000901"}'
```

The response contains `Facts`, `Evidence`, `Possible Root Cause`, and
`Recommended Action` sections.

## Project layout

- `backend/`: FastAPI application and runtime configuration
- `agent/`: LangGraph workflow and report generation
- `tools/`: manufacturing analysis tools
- `models/`: SQLAlchemy and API/domain models
- `rag/`: reserved retrieval boundary for later sprints
- `evaluation/`: repeatable agent evaluation cases
- `database/`: database session, schema, and seed SQL
- `frontend/`: Vue 3 operator UI
- `tests/`: unit and contract tests
- `docs/`: architecture and data-contract documentation

## Safety notes

The included data is synthetic. Do not commit real manufacturing data, credentials,
or customer identifiers. LLM mode must not be enabled for production data until
provider, retention, access-control, and redaction policies are approved.
