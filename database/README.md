# Database

On first PostgreSQL container startup, `init/001_schema.sql` creates the pgvector
extension and manufacturing schema. `init/002_seed_data.sql` then inserts exactly
1,000 deterministic synthetic lots, 4,000 process events, and 1,000 summarized
defect records.

To recreate the seed database, remove only the Compose-managed `postgres_data`
volume and start PostgreSQL again. This destroys local database data and should be
done explicitly by a developer, never by an application startup script.
