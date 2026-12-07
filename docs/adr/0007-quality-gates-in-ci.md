# ADR 0007: Test against real PostgreSQL and the whole stack in CI

**Status:** Accepted · **Date:** 7 December 2026 (phase 1)

## Context

CI ran unit tests with in-memory storage only. A bug in the PostgreSQL store, a model change made without a migration, or broken wiring between containers would all have passed unnoticed.

## Options considered

1. **Unit tests in memory only,** as before. Fast, but proves nothing about the database or the containers.
2. **Store tests against a real PostgreSQL in CI,** plus `alembic check`. Covers the database code and migrations, but not the stack as a whole.
3. **Option 2, plus an end-to-end check of the whole Compose stack in CI.** Covers the wiring too, at the cost of slower CI that depends on timing.

Other approaches were considered and turned down:

- starting PostgreSQL from the tests with Testcontainers (an extra library);
- running the API tests against PostgreSQL (would mean restructuring them).

## Decision

Option 3.

- **PostgreSQL tests:**
    - A `telemetry-postgres` CI job runs PostgreSQL 16 as a service container, with a login that is not a superuser.
    - It applies the migrations, runs `alembic check`, then runs every store test against both stores.
    - Outside CI, these tests run only when `TEST_DATABASE_URL` is set. In CI, a missing URL is an error rather than a skip.
    - They refuse any database whose name doesn't end in `_test`, because they empty the table.
- **End-to-end check:**
    - `scripts/smoke_test.py` checks a running stack: every service is healthy, readings flow from the simulator to the dashboard's `/api` proxy, and readings survive a telemetry restart.
    - The CI job **Build images and run end-to-end check** builds and starts the stack, runs the script, and then removes the stack.

## Consequences

- **Good:**
    - The database code, the migrations and the wiring are checked on every pull request to `main`.
    - The same smoke test can be run before a demo.
    - A mistyped URL can't wipe real data.
- **Bad:**
    - CI takes longer, and slow start-ups could cause false failures. Generous timeouts reduce the risk.
    - Running the PostgreSQL tests locally needs a `telemetry_test` database, created once.
    - The database's CHECK constraints are not yet covered by an automated test.

## Updates

- **7 December 2026:** the CHECK constraints are now covered: `test_store.py` inserts out-of-range rows directly and expects PostgreSQL to reject them.
