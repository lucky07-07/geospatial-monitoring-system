# Database Layer

PostgreSQL 16 with PostGIS 3.4. Schemas and tables are defined as SQLAlchemy
models in `backend/app/db/models/`. Migrations are managed by Alembic.

## Local bootstrap

`init/01-init-postgis.sql` is mounted into the `postgres` Docker container at
`/docker-entrypoint-initdb.d/`. It runs once on first container creation and
enables the PostGIS extensions.

## Migrations

Alembic env is configured under `backend/alembic`. Run from the backend folder:

```bash
alembic revision --autogenerate -m "create core tables"
alembic upgrade head
```

For Phase 1 we provision the schema by calling `Base.metadata.create_all()`
indirectly through Alembic; on a fresh database the tables in
`backend/app/db/models/` will be created.
