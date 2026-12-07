# ADR 0005: Store data in PostgreSQL, with one server and a database per service

**Status:** Accepted · **Date:** 6–7 December 2026 (phase 1)

## Context

Every service kept its data in memory, so a restart lost all readings. The docs already promised "PostgreSQL per service, with migrations", and planned GP features (acknowledge, snooze, alert history) need stored state.

Each microservice should own its data, and the whole stack still has to run on a laptop. The move should not change the telemetry API, the alert service, the dashboard or the fast tests.

## Options considered

1. **One shared database for all services.** Simple, and joins work across data, but services become coupled through one schema.
2. **A separate PostgreSQL container per service.** The strongest isolation, but several database servers to run on a laptop.
3. **One PostgreSQL server with a separate database and login per service.** Each service can reach only its own data, with one container to run.
4. **A time-series database** (TimescaleDB, InfluxDB) for readings. Built for high-frequency data, but readings are one row per patient per day, which plain tables handle easily.

## Decision

Option 3, with PostgreSQL 16 in Docker Compose, starting with the telemetry service.

- **Database set-up:**
    - An init script creates `telemetry_user` and `telemetry_db`, owned by that user, and removes all public access to the database.
    - Data lives in the named volume `pgdata`.
    - The port is published on `127.0.0.1:5433` only, so other machines can't reach it.
- **How telemetry uses it:**
    - Telemetry's code reaches storage through a `ReadingStore` interface. It uses PostgreSQL when `DATABASE_URL` is set and memory otherwise, so no caller changed.
    - Compose builds `DATABASE_URL` from `TELEMETRY_DB_PASSWORD` in the git-ignored `.env` file.
- **Next:** the patient service, then an alert database for GP actions.

## Consequences

- **Good:**
    - Readings survive restarts.
    - Each service has the least access it needs.
    - Moving a database to its own server or a managed service later only changes its URL.
    - Quick local runs still work in memory, with no database.
- **Bad:**
    - There are no foreign keys across services: telemetry accepts any `patient_id` without checking it exists. This is deliberate, so data intake doesn't depend on the patient service.
    - The one server is a shared point of failure.
    - The password sits in the container's environment, visible to anyone who can inspect it. Docker or Kubernetes secrets are planned.
    - Two store implementations must be kept in step. The same tests run against both ([ADR 0007](0007-quality-gates-in-ci.md)).
