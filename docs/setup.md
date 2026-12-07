# PulseGuard Setup Guide

## Overview

This guide explains how to set up and run the PulseGuard prototype locally.

## Prerequisites

The following software must be installed:

- Docker
- Docker Compose
- Git

## Clone Repository

```bash
git clone https://github.com/Ibukunn7/pulseguard-prototype.git
```

Navigate into the repository:

```bash
cd pulseguard-prototype
```

## Running with Docker Compose

The first time only, create your local `.env` file and set your own passwords in it:

```bash
cp .env.example .env
```

Build and start all services:

```bash
docker compose up --build
```

The following ports will be available:

| Service           | Port |
|-------------------|------|
| Patient service   | 8001 |
| Telemetry service | 8002 |
| Alert service     | 8003 |
| Dashboard         | 3000 |
| PostgreSQL        | 5433 (this machine only) |

PostgreSQL starts first. A one-off `telemetry-migrate` job then brings the telemetry database up to date and exits, and only then does the telemetry service start. Telemetry readings are stored in PostgreSQL, in the `pgdata` volume, so they survive restarts.

The simulator starts automatically and begins replaying patient data.

Open the dashboard at `http://localhost:3000`.

## Checking the Stack

With the stack running, run the end-to-end smoke test from the repository root:

```bash
python scripts/smoke_test.py
```

It checks that every service is healthy, that readings flow from the simulator to the dashboard, and that readings survive a telemetry restart. It needs only Python 3 and Docker. It restarts the simulator, so the replay starts again from day 1.

## Stopping the Stack

```bash
docker compose down
```

This keeps the database. To delete the database as well, and lose every stored reading, add `-v`:

```bash
docker compose down -v
```

## Running Without Docker

If Docker is not available, each service can be run manually.

### Manual Prerequisites

- Python 3.12
- Node.js 20
- npm

### Patient Service

```bash
cd services/patient-service
pip install -r requirements.txt
uvicorn main:app --port 8001
```

### Telemetry Service

```bash
cd services/telemetry-service
pip install -r requirements.txt
ALLOW_RESET=true uvicorn main:app --port 8002
```

Without `DATABASE_URL` the telemetry service keeps readings in memory. `ALLOW_RESET=true` lets the simulator clear them at the start of each replay; without it, `DELETE /readings` is refused. In PowerShell, set it first with `$env:ALLOW_RESET = "true"`.

To store readings in the Compose PostgreSQL instead, start it with `docker compose up -d postgres`, then point the service at it and apply the migrations:

```bash
export DATABASE_URL=postgresql://telemetry_user:PASSWORD@localhost:5433/telemetry_db
alembic upgrade head
ALLOW_RESET=true uvicorn main:app --port 8002
```

Replace `PASSWORD` with `TELEMETRY_DB_PASSWORD` from your `.env`.

### Alert Service

```bash
cd services/alert-service
pip install -r requirements.txt
uvicorn main:app --port 8003
```

### Dashboard

```bash
cd frontend
npm install
npm run dev
```

The dashboard will be available at `http://localhost:5173`.

### Simulator

```bash
cd simulator
pip install -r requirements.txt
python patient_simulator.py
```

## Expected Behaviour

The simulator generates five patient recoveries over 42 days.

The alert service evaluates readings and flags patients who drift.

The dashboard displays patients ranked by flag count and updates every two seconds during the demo.
