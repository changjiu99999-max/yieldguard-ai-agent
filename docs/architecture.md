# Sprint 0 architecture

```text
Vue 3 -> FastAPI -> LangGraph
                     | intent extraction
                     | get_lot_analysis
                     | structured report generation
                     v
                PostgreSQL + pgvector

Redis is provisioned for future checkpoints, caching, and job coordination.
```

The workflow is intentionally a single, auditable graph rather than a multi-agent
system. The tool owns database access and returns a typed `LotAnalysis`; the report
generator receives only that structure. This boundary makes data access testable and
prevents an LLM from constructing arbitrary SQL.

`LotAnalysis` contains only observable production facts: yield, defects, material
batch, station, machine, raw process parameters, and explainable threshold findings.
The business database has no root-cause target or precomputed abnormality flag.

```text
Agent prediction -----------------------> evaluation scorer
                                                ^
Hidden evaluation/ground_truth.json -----------|
```

Only code in `evaluation/` reads hidden targets. The backend container does not copy
the evaluation directory, so production runtime has no filesystem path to them.

The deterministic report generator is the offline default. `LLM_PROVIDER=openai`
selects the LLM-backed implementation, which uses structured output and an explicit
evidence-only prompt. Production provider approval, redaction, and tracing are outside
Sprint 0.

pgvector is enabled in the database, but no vector corpus is introduced in Sprint 0.
The `rag/` package is a deliberate future boundary rather than an unused hidden
retrieval implementation.
