# Database

On first PostgreSQL container startup, `init/001_schema.sql` creates the pgvector
extension and manufacturing schema. `init/002_seed_data.sql` then inserts exactly
1,000 deterministic synthetic lots, 4,000 process events, and 1,000 summarized
defect records.

The business schema intentionally contains no synthetic root-cause label or
precomputed process abnormality flag. Raw parameter values are evaluated against
engineering thresholds by the analysis Tool at request time.

To recreate the seed database, remove only the Compose-managed `postgres_data`
volume and start PostgreSQL again. This destroys local database data and should be
done explicitly by a developer, never by an application startup script.

The evaluation-integrity change alters the Sprint 0 schema. Any database created from
the earlier baseline must be recreated before running integration tests.
