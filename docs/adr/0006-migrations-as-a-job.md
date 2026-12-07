# ADR 0006: Version the schema with Alembic and apply it with a one-off job

**Status:** Accepted · **Date:** 6–7 December 2026 (phase 1)

## Context

Telemetry's `daily_readings` table must exist, at its latest version, before the service accepts readings. The schema will change as the project grows, and changes must reach every environment the same way: laptops, CI and, later, Kubernetes.

## Options considered

1. **Create the tables from the code at start-up.** No extra tool, but there is no history of changes, and existing tables can't be altered safely.
2. **Alembic migrations, run in telemetry's start command.** Versioned, but they run on every start, two copies of telemetry would both try at once, and preparing the database gets mixed with serving requests.
3. **Alembic migrations, run by a separate one-off job** (the same image) before telemetry starts.
4. **Alembic migrations, run by hand.** Explicit, but easy to forget, and a fresh clone fails until someone does it.

## Decision

Option 3.

- **The table definition:**
    - It is written once with SQLAlchemy Core in `tables.py`, and Alembic migrations in `migrations/` create and change it.
    - The database enforces the same limits as the API, using CHECK constraints.
- **Applying migrations:**
    - A one-off `telemetry-migrate` Compose service runs `alembic upgrade head` once PostgreSQL is healthy, then exits.
    - `telemetry-service` starts only after that job succeeds (`service_completed_successfully`).
- CI runs `alembic check`, which fails if `tables.py` and the migrations disagree.

## Consequences

- **Good:**
    - The schema is versioned alongside the code.
    - Safe with several copies of telemetry.
    - The same pattern as a Kubernetes Job or init container.
    - A failed migration stops telemetry starting, with a clear message from Compose.
- **Bad:**
    - One more service in Compose.
    - The table is described twice, in `tables.py` and in the migrations. `alembic check` guards against them drifting apart.
    - Commands that start dependent services also re-run the job. This is harmless, because a database already at the latest version is left unchanged.
