# PulseGuard Operations Runbook

## Overview

This runbook provides instructions for operating and troubleshooting the PulseGuard prototype.

## System Startup

Start the full stack (the first time, copy `.env.example` to `.env` and set your own passwords):

```bash
docker compose up --build
```

Expected result: PostgreSQL starts first, then the one-off `telemetry-migrate` job applies any database migrations and exits, then the three services, the dashboard and the simulator start. The dashboard is available at `http://localhost:3000`.

`docker compose ps -a` should show `telemetry-migrate` as `Exited (0)` and every other container as running.

## System Shutdown

```bash
docker compose down
```

## Viewing Logs

All services:

```bash
docker compose logs -f
```

One service:

```bash
docker compose logs -f alert-service
```

Service names: `postgres`, `telemetry-migrate`, `patient-service`, `telemetry-service`, `alert-service`, `dashboard`, `simulator`.

## Verification Checks

### All at Once

```bash
python scripts/smoke_test.py
```

Expected result: every line starts with `PASS`, ending with `All end-to-end checks passed.` The script restarts the simulator, so the replay starts again from day 1.

### Patient Service

Open `http://localhost:8001/health`.

Expected response:

```json
{ "status": "ok" }
```

### Telemetry Service

Open `http://localhost:8002/health`.

Expected response: `"status": "ok"` and `"storage": "postgres"`, with the number of stored readings.

### Database

```bash
docker compose exec postgres psql -U telemetry_user -d telemetry_db -c "SELECT count(*) FROM daily_readings;"
```

Expected result: the same count as `readings` in the telemetry health response.

### Alert Service

Open `http://localhost:8003/health`.

### Dashboard

Open `http://localhost:3000`.

Expected result: patient cards and service status pills are visible.

## Troubleshooting

### Dashboard Shows No Data

Possible cause: alert service not running.

Solution:

```bash
docker compose restart alert-service
```

### Service Shows as Down in Dashboard

Possible cause: container failed its health check.

Solution:

```bash
docker compose logs alert-service
docker compose restart alert-service
```

### Port Already in Use

Possible cause: another process is using one of the required ports (8001, 8002, 8003, 3000).

Solution: identify and stop the conflicting process, then restart the stack.

Windows:

```bash
netstat -ano | findstr :3000
taskkill /PID <pid> /F
```

### No Patient Data After Startup

Possible cause: simulator has not started yet or exited early. The simulator exits if the telemetry or alert service is briefly unavailable (see Known Limitations).

Solution:

```bash
docker compose logs simulator
docker compose restart simulator
```

### Telemetry Shows as Down: Database Unreachable

Symptoms: `http://localhost:8002/health` returns `503` with `"database": "unreachable"`, and the dashboard shows telemetry as down. After about 50 seconds Docker also marks `telemetry-service` as unhealthy.

Possible cause: the `postgres` container is stopped or failing.

Solution:

```bash
docker compose ps postgres
docker compose logs postgres
docker compose start postgres
```

Telemetry reconnects by itself once PostgreSQL is healthy; it does not need a restart.

### Telemetry Does Not Start: Migration Failed

Symptoms: `docker compose up` stops with `service "telemetry-migrate" didn't complete successfully`, and `telemetry-service` stays in the `Created` state.

Solution: read the job's output:

```bash
docker compose logs telemetry-migrate
```

A common cause is `password authentication failed for user "telemetry_user"`. The database login is created only when the `pgdata` volume is first created, so changing `TELEMETRY_DB_PASSWORD` in `.env` later does not change it. Put the old password back, or delete the database and start again (see Resetting All Data).

### Resetting All Data

Readings are stored in PostgreSQL, so they survive `docker compose down` and restarts.

To replay the demo from day 1, restart the simulator. It clears all readings first, which telemetry allows because Compose sets `ALLOW_RESET=true`:

```bash
docker compose restart simulator
```

To delete the database completely, remove its volume. This permanently deletes every stored reading. The database and its login are created again, from `.env`, on the next start:

```bash
docker compose down -v
docker compose up --build
```

## Known Limitations

- The simulator exits if the telemetry or alert service is unreachable for a moment, for example while telemetry restarts. Restart it with `docker compose restart simulator`.
- While the database is down, `POST /readings` and `GET /readings/{patient_id}` return a plain `500` error. Only `/health` explains the cause.

## Future Operational Features

Future versions of PulseGuard will include:

- PostgreSQL for the patient service, and an alert database for GP actions
- Database passwords as Docker or Kubernetes secrets instead of environment variables
- Separate liveness and readiness checks
- Structured logging with a request ID across services
- Prometheus and Grafana dashboards
- Alerting on service health
- Kubernetes deployment
