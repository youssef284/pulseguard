# Changelog

All notable changes to the PulseGuard project are documented in this file.

---

## Version 0.4.0 - December 2026

### PostgreSQL Storage for Telemetry

Telemetry readings are now stored in PostgreSQL and survive restarts.

- PostgreSQL 16 runs in Docker Compose, with a separate database and login per service. Telemetry is the first to use it (`telemetry_db`, `telemetry_user`).
- Passwords come from a git-ignored `.env` file. Copy `.env.example` the first time.
- Readings are stored behind a `ReadingStore` interface. PostgreSQL is used when `DATABASE_URL` is set, memory otherwise.
- The `daily_readings` table is defined with SQLAlchemy Core and created by Alembic migrations.
- A one-off `telemetry-migrate` job applies migrations before telemetry starts.

### API Changes

- Telemetry `/health` now reports `storage` (`memory` or `postgres`), and returns `503` when the database is unreachable.
- `DELETE /readings` returns `403` unless telemetry runs with `ALLOW_RESET=true`. Docker Compose sets it for the demo.
- `recorded_at` is stored and returned in UTC, so it now ends in `Z`.
- Every telemetry endpoint returns `503` with `"Database unreachable"`, instead of a bare `500`, when the database is down.

### Reliability and Performance

- The simulator waits and retries through outages instead of exiting, and Compose restarts it if it fails.
- The alert service reuses one HTTP client instead of opening one per call. In Docker with the same data, the ranked patient list went from 79 ms to 26 ms (median), and a patient's detail from 38 ms to 13 ms.
- All three services now report version 0.4.0.

### Tests and CI

- Telemetry store tests also run against PostgreSQL when `TEST_DATABASE_URL` points at a `_test` database, including tests that the database rejects out-of-range values.
- New CI job: telemetry tests on PostgreSQL, with `alembic check` to catch a model change without a migration.
- New end-to-end smoke test, `scripts/smoke_test.py`. CI runs it against the full Compose stack.

### Documentation

- Architecture Decision Records for the seven key decisions so far, and a table of smaller decisions, in `docs/adr/`.
- Architecture, setup, API, runbook and testing pages updated for PostgreSQL. The CI/CD page is rewritten to match the workflows.

---

## Version 0.3.0 - November 2026

### Microservices and Docker Compose

Split the backend into three independent services:

- Patient service (registry, port 8001)
- Telemetry service (ingestion and storage, port 8002)
- Alert service (flag evaluation, port 8003)

Each service has its own Dockerfile and health check.

Docker Compose wires the full stack with startup ordering via health checks. One command starts all five containers.

### Alert and Flag System

Implemented three clinical flag rules:

- Mobilisation: steps below expected band or no weekly gain after day 14
- Complication: resting heart rate 10+ above personal baseline for three consecutive days
- Pain: pain score 7+ for three days, or short sleep with elevated pain for three nights

Expected step band defined per recovery week, adjusted by walking ability.

Heart rate baseline computed from the first three days of readings.

### Recovery Simulator

Replaced random telemetry with realistic six-week recovery curves for five patients.

Two patients drift on purpose:

- Mark Ryan: heart rate rising from day 18 (complication flag)
- Sarah Smith: elevated pain and poor sleep around days 24–28 (pain flag)
- Tom Murphy: step plateau from day 15 (mobilisation flag)

### GP Dashboard

Rebuilt around flags:

- Patients ranked by flag count
- Flag status and reason displayed per patient
- Trend charts: steps vs expected band, heart rate vs baseline, pain and sleep
- Demo clock labelled on screen

### Testing

Added 33 automated tests across the three services:

- Patient service: 6 tests
- Telemetry service: 6 tests
- Alert service: 21 tests (flag logic and API)

---

## Version 0.1.0 - November 2026

### Initial Prototype

Implemented:

- FastAPI backend
- VitalReading data model
- Telemetry ingestion endpoint
- In-memory data storage
- Synthetic patient telemetry generator
- React dashboard
- Risk classification engine
- Statistics dashboard cards
- Patient monitoring interface

### Alert Classification

Added support for:

- NORMAL status
- MODERATE RISK status
- HIGH RISK status

Rules implemented:

- Heart Rate > 110 BPM → HIGH RISK
- Heart Rate > 95 BPM → MODERATE RISK
- Sleep Hours < 5 → MODERATE RISK

### Documentation

Created:

- Architecture documentation
- Setup guide
- API documentation
- Testing documentation
- Operational runbook
