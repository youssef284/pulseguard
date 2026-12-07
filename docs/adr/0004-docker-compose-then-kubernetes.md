# ADR 0004: Run everything in containers with Docker Compose, moving to Kubernetes later

**Status:** Accepted · **Date:** 16 November 2026 (version 0.3.0) · Recorded retrospectively in December 2026

## Context

Three services, the dashboard and the simulator, and later a database, must run the same way on any laptop and in CI. Showing containerisation is one of the project's goals.

## Options considered

1. **Run each process directly** (uvicorn, npm, python). No Docker needed, but the setup differs on every machine and needs a terminal per process.
2. **Docker Compose.** One command starts everything, in a health-checked order, from the same images CI builds.
3. **Kubernetes now,** on a local cluster. The closest to production, but heavy for day-to-day development and a lot to learn at once.

## Decision

Option 2.

- Each component has its own Dockerfile and health check.
- `docker compose up --build` starts the stack, and `depends_on` with health conditions sets the start-up order.
- Kubernetes stays on the roadmap. Later choices keep that move easy, for example running migrations as a one-off job ([ADR 0006](0006-migrations-as-a-job.md)).

## Consequences

- **Good:**
    - One command starts the whole system.
    - CI starts the stack the same way for its end-to-end check ([ADR 0007](0007-quality-gates-in-ci.md)).
- **Bad:**
    - Compose runs on one host only.
    - It doesn't restart unhealthy containers or scale services.
    - Moving to Kubernetes will need manifests and secrets.
