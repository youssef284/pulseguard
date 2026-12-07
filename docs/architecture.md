# PulseGuard Architecture

## Overview

PulseGuard is a microservices-based Remote Patient Monitoring platform for knee replacement recovery.

The system ingests daily patient readings, evaluates them against recovery rules, and presents the results through a GP dashboard.

## System Architecture

```mermaid
graph TD
    SIM[Simulator] --> TEL[Telemetry Service :8002]
    TEL --> PG[(PostgreSQL :5433<br/>telemetry_db)]
    MIG[telemetry-migrate job] --> PG
    PAT[Patient Service :8001] --> ALT[Alert Service :8003]
    TEL --> ALT
    ALT --> DASH[Dashboard :3000]
```

Arrows show the direction data flows. The alert service fetches patients and readings from the other two services on each request, and the dashboard reaches the alert service through Nginx at `/api/`.

Everything runs as containers under Docker Compose: the three services, the dashboard, the simulator, PostgreSQL, and a one-off migration job that exits once the telemetry database is up to date.

The key architectural decisions, with the options considered and their consequences, are recorded in the [Architecture Decision Records](adr/index.md).

## Components

### Patient Service

Maintains the patient registry.

Responsibilities:

- Store patient records (name, age, surgery date, walking ability)
- Expose patient list and individual patient lookup
- Walking ability is used by the alert service to adjust step targets

Port: `8001`

### Telemetry Service

Stores daily readings. Has no knowledge of clinical meaning.

Responsibilities:

- Accept and store one reading per patient per day
- Expose readings by patient in day order
- Manage simulator configuration (seconds per day, total days)

Readings are kept behind a `ReadingStore` interface: in PostgreSQL when `DATABASE_URL` is set, as it is under Docker Compose, and in memory otherwise ([ADR 0005](adr/0005-postgresql-database-per-service.md)). The simulator configuration is demo state and stays in memory.

Every endpoint answers `503` when the database is unreachable, with `/health` saying why, and `DELETE /readings` works only when the service runs with `ALLOW_RESET=true` (see [smaller decisions](adr/index.md#smaller-decisions)).

A reading contains:

- Steps
- Resting heart rate
- Sleep hours
- Pain score (0–10)
- Recovery day

Port: `8002`

### Alert Service

Evaluates readings against recovery rules. Stores nothing.

Responsibilities:

- Fetch patients and readings from the other services on each request
- Compute the expected step band for each recovery week
- Calculate each patient's heart rate baseline (mean of first three days)
- Evaluate three flags per patient
- Return patients ranked by flag count

Port: `8003`

### Dashboard

React frontend served by Nginx.

Responsibilities:

- Display patients ranked by urgency
- Show flag status and reason per patient
- Render trend charts against the expected band and personal baseline
- Display demo clock when simulator is attached

Port: `3000`

### Simulator

Replays synthetic six-week recoveries for five patients.

Responsibilities:

- POST one reading per patient per day on each tick
- Drift two patients on purpose so all three flags fire
- Run as a container; does not expose an HTTP port

## Data Storage

| Service | Storage | Notes |
|---|---|---|
| Patient | In memory | Five synthetic patients, recreated on start. PostgreSQL is planned. |
| Telemetry | PostgreSQL `telemetry_db` | Survives restarts, in the `pgdata` volume |
| Alert | None | Recalculates on every request ([ADR 0001](adr/0001-three-services-over-rest.md)) |

One PostgreSQL 16 server holds a separate database and login per service, so each service can reach only its own data ([ADR 0005](adr/0005-postgresql-database-per-service.md)). There are no foreign keys between services: telemetry accepts any `patient_id`.

The `daily_readings` table in `telemetry_db`:

| Column | Type | Rule |
|---|---|---|
| `patient_id` | integer | Primary key, with `day` |
| `day` | integer | 1 or more |
| `steps` | integer | 0 or more |
| `resting_hr` | smallint | 30–200 |
| `sleep_hours` | double precision | 0–24 |
| `pain` | smallint | 0–10 |
| `recorded_at` | timestamptz | UTC; defaults to the time of insert |

Posting the same patient and day again replaces the earlier reading (`INSERT … ON CONFLICT DO UPDATE`).

The table is defined with SQLAlchemy Core in `tables.py` and created by Alembic migrations in `services/telemetry-service/migrations/`. Compose runs them in the `telemetry-migrate` job before telemetry starts ([ADR 0006](adr/0006-migrations-as-a-job.md)). The login comes from `TELEMETRY_DB_PASSWORD` in `.env` ([ADR 0005](adr/0005-postgresql-database-per-service.md)).

## Flag Rules

### Mobilisation

Steps below the expected weekly band for seven consecutive days, or no week-on-week increase after day 14.

The step target is adjusted by walking ability: unaided 1.0, stick 0.85, frame 0.70.

Status: `pending` until day 7.

### Complication

Resting heart rate 10 BPM or more above the personal baseline for three consecutive days.

Baseline is the mean resting heart rate from the first three days of readings.

Status: `pending` until day 3.

### Pain

Pain score 7 or above for three consecutive days, or sleep under five hours with pain 5 or above for three consecutive nights.

Status: `pending` until day 3.

## Technology Stack

### Frontend

- React
- Vite
- JavaScript
- Nginx

### Backend

- Python
- FastAPI
- Pydantic
- httpx
- SQLAlchemy (Core)
- Alembic
- psycopg 3

### Data

- PostgreSQL 16

### Infrastructure

- Docker
- Docker Compose
- GitHub Actions

### Simulation

- Python
- Requests

## Future Architecture

Future development will include:

- PostgreSQL for the patient service, and an alert database for GP actions
- Authentication and role-based access control
- HealthKit and Health Connect wearable integration
- Kubernetes deployment
- Continuous deployment of the services
- Monitoring and logging
