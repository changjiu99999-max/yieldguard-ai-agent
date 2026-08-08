# Evaluation baseline

`cases.json` contains only prompts and lot identifiers. `ground_truth.json` contains
hidden root-cause, evidence, action-category, and yield targets. Only evaluation code
loads the hidden file; Agent, Tool, and Workflow modules do not import or read it.

The scorer compares Agent prediction against hidden targets and verifies root-cause
category, action category, evidence grounding, yield boundaries, and all required
report sections. It never reads a target label from the business database.

With PostgreSQL running and seeded:

```bash
uv run python -m evaluation.run
```

Sprint 0 evaluation verifies contract behavior; it is not yet a statistical LLM
quality benchmark. Human-scored groundedness and recommendation-quality rubrics are
deferred to Sprint 1.
