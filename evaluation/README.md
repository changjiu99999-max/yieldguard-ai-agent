# Evaluation baseline

`cases.json` contains deterministic normal and anomalous lot scenarios. The checks
cover anomaly classification, yield bands, evidence station attribution, and the
presence of every required report section.

With PostgreSQL running and seeded:

```bash
uv run python -m evaluation.run
```

Sprint 0 evaluation verifies contract behavior; it is not yet a statistical LLM
quality benchmark. Human-scored groundedness and recommendation-quality rubrics are
deferred to Sprint 1.
