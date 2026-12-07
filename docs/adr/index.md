# Architecture Decision Records

The key architectural decisions are each recorded as an ADR: the context, the options considered, the decision and its consequences. A decision is key if it shapes the system's structure, is hard to reverse, or is one an assessor would ask about. Smaller choices are listed in the table further down, with a one-line reason.

ADRs 0001 to 0004 cover decisions made before December 2026 and were written afterwards, from the code, commit history, docs and poster. Their options list the realistic alternatives, which are not necessarily the ones discussed at the time.

## Key Decisions

| ADR | Decision | Phase |
|---|---|---|
| [0001](0001-three-services-over-rest.md) | Split into three services, with a stateless alert service calling the others over REST | Prototype, Nov 2026 |
| [0002](0002-daily-signals-and-rule-based-flags.md) | Monitor daily recovery signals with explainable rule-based flags | Prototype, Nov 2026 |
| [0003](0003-recovery-simulator.md) | Use a recovery simulator instead of real wearable data | Prototype, Nov 2026 |
| [0004](0004-docker-compose-then-kubernetes.md) | Run everything in containers with Docker Compose, moving to Kubernetes later | Prototype, Nov 2026 |
| [0005](0005-postgresql-database-per-service.md) | Store data in PostgreSQL, with one server and a database per service | Phase 1, Dec 2026 |
| [0006](0006-migrations-as-a-job.md) | Version the schema with Alembic and apply it with a one-off job | Phase 1, Dec 2026 |
| [0007](0007-quality-gates-in-ci.md) | Test against real PostgreSQL and the whole stack in CI | Phase 1, Dec 2026 |

## Smaller Decisions

| Decision | Why | Date |
|---|---|---|
| Record only the key decisions as ADRs, and list smaller ones here | A few well-argued records are easier to read and defend than one per choice | Dec 2026 |
| Serve the React dashboard from Nginx, which forwards `/api/` to the alert service | One address for the browser, with no cross-origin set-up and no service port exposed | Nov 2026 |
| The dashboard polls every 2 seconds instead of receiving pushed updates | Simple, and fits the stateless alert service. Fine for five patients, not for hundreds. | Nov 2026 |
| GitHub Actions for CI; docs as Markdown built with MkDocs, linted, and published to GitHub Pages | Built into GitHub; docs are reviewed and checked like code | Nov 2026 |
| SQLAlchemy Core tables rather than the ORM | Queries stay close to SQL, with no second model layer next to the Pydantic models | Dec 2026 |
| Posting the same patient and day again replaces the earlier reading (upsert) | Keeps the prototype's behaviour of one reading per patient per day | Dec 2026 |
| `recorded_at` is stored in UTC (`timestamptz`) | One time zone everywhere; the API returns times ending in `Z` | Dec 2026 |
| `sleep_hours` is `double precision` | Minute-level sleep data from wearables isn't silently rounded | Dec 2026 |
| Telemetry answers `503` on every endpoint when the database is down, and `/health` adds `"database": "unreachable"` | Clients can tell an outage from a bug; a clear signal for the dashboard and Docker. A `/health` and `/ready` split is planned for Kubernetes. | Dec 2026 |
| `DELETE /readings` works only when telemetry runs with `ALLOW_RESET=true` | The demo can reset, but one request can't wipe a real deployment | Dec 2026 |
| The simulator waits and retries through outages, and Compose restarts it with `restart: on-failure` | A restart or database outage pauses the demo instead of ending it or replaying from day 1 | Dec 2026 |
| Work on a branch and merge into `main` through a pull request once CI passes | `main` only gets tested code, and merging publishes the docs site | Dec 2026 |
| One version number for the whole project (`0.4.0`), not one per service | Simple while the services are released together. Worth revisiting once they're deployed separately. | Dec 2026 |

## Adding a Record

At the end of each phase, pick its two to four key decisions and record each as an ADR, using the same headings and the next number. Add it to the table above and to `nav` in `mkdocs.yml`. Add smaller choices to the second table.

Don't rewrite an accepted ADR. If a decision changes, write a new one and mark the old one "Superseded by ADR NNNN".
