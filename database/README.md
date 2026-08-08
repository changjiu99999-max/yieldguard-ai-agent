# Database

On first PostgreSQL container startup, `init/001_schema.sql` creates the pgvector
extension and manufacturing schema. `init/002_seed_data.sql` then inserts exactly
1,000 deterministic synthetic lots, 4,000 process events, 1,000 summarized defect
records, 140 material lots, 3,000 material-usage links, and 3,940 inspection results.

The business schema intentionally contains no synthetic root-cause label or
precomputed process abnormality flag. Raw parameter values are evaluated against
engineering thresholds by the analysis Tool at request time.

## Work Package A seed shape

- Stable baseline observations cover the established production population.
- Elevated AOI calibration and false-call measurements support machine-history analysis.
- Shifted reflow measurements support later process-window analysis.
- Observable incoming moisture and quality scores are linked through material usage.
- Out-of-spec AOI measurements provide inspection-failure records independent of yield.
- Twenty lots contain only one inspection and use a material lot with one usage record,
  creating an explicit lack-of-history condition without a label column.

These are data characteristics, not stored scenario or root-cause labels. The seed SQL
derives `inspection_result.result` solely from numeric values and specification limits.

To recreate the seed database, remove only the Compose-managed `postgres_data`
volume and start PostgreSQL again. This destroys local database data and should be
done explicitly by a developer, never by an application startup script.

The evaluation-integrity change alters the Sprint 0 schema. Any database created from
the earlier baseline must be recreated before running integration tests.

For a clean initialization after this Work Package:

```bash
docker compose down -v
docker compose up -d postgres redis
```

The first command deletes the Compose-managed PostgreSQL volume. Use it only when local
seed data can be discarded.
