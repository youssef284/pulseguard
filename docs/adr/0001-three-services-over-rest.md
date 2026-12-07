# ADR 0001: Split into three services, with a stateless alert service calling the others over REST

**Status:** Accepted · **Date:** 16 November 2026 (version 0.3.0) · Recorded retrospectively in December 2026

## Context

Version 0.1.0 was one FastAPI backend that received readings, classified risk and served the dashboard, with everything in memory.

The project's goals include demonstrating DevOps practice: containerisation, CI/CD and, later, Kubernetes. The data also falls into three distinct parts: who the patients are, what they recorded each day, and what that means clinically. Working out a flag needs both the patient and their readings.

## Options considered

1. **Keep one backend (a monolith).** Simplest to run and debug, with one deployment. But a single container shows little of containerisation or orchestration, and data intake stays tied to the clinical rules.
2. **A modular monolith:** separate modules inside one service. Clean boundaries in code without network calls, but still one unit to build and deploy.
3. **Three services, with a stateless alert service** that fetches patients and readings over REST on every request and works out the flags on the spot.
4. **Three services, event-driven:** telemetry publishes each reading to a message broker, and the alert service consumes them and keeps its own state. Loosely coupled and scalable, but adds a broker and more moving parts to a prototype.

## Decision

Option 3, following the usual reasons for microservices: independent development, deployment and scaling of each part (Dragoni et al., 2017).

- **The three services**, each with its own Dockerfile, dependencies and tests:
    - patient service: the registry;
    - telemetry service: receiving and storing readings;
    - alert service: the clinical rules.
- Telemetry knows nothing clinical, and the alert service stores nothing.
- Upstream URLs are configurable, and each call has a 3-second timeout. If a call fails, the alert service answers 503 or 502, naming the service that failed.

## Consequences

- **Good:**
    - Each service can be built, tested, deployed and scaled on its own.
    - Telemetry can later take data from a phone app without touching the clinical rules.
    - A rule change applies at once to all history, with no stored copy of the data to keep in sync.
    - Each service can own its own database ([ADR 0005](0005-postgresql-database-per-service.md)).
- **Bad:**
    - Services now talk over the network, and the alert service only works while both other services are up.
    - Every dashboard refresh recalculates everything. Measured on a laptop, the ranked list took about 1.5 s (median), mostly because each upstream call opens a new HTTP client. Pooled clients are planned.
    - GP actions such as acknowledge and snooze need stored state, so the "stateless" part will be revisited when an alert database is added.

## References

Dragoni, N. et al. (2017) 'Microservices: yesterday, today, and tomorrow', in Mazzara, M. and Meyer, B. (eds) *Present and ulterior software engineering*. Cham: Springer, pp. 195–216. doi:10.1007/978-3-319-67425-4_12.
