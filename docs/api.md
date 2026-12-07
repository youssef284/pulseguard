# PulseGuard API Documentation

## Overview

PulseGuard exposes three backend services, each on its own port.

| Service           | Base URL                  |
|-------------------|---------------------------|
| Patient service   | http://localhost:8001     |
| Telemetry service | http://localhost:8002     |
| Alert service     | http://localhost:8003     |

---

## Patient Service

### GET /health

Returns the health status of the service.

Response:

```json
{ "status": "ok" }
```

### GET /patients

Returns all registered patients.

Response:

```json
[
  {
    "id": 1,
    "name": "John Doe",
    "age": 67,
    "surgery_date": "2026-10-07",
    "walking_ability": "unaided"
  }
]
```

Walking ability values: `unaided`, `stick`, `frame`.

### GET /patients/{id}

Returns a single patient by ID.

Returns `404` if the patient does not exist.

### POST /patients

Creates a new patient.

Request body:

```json
{
  "name": "string",
  "age": 18,
  "surgery_date": "YYYY-MM-DD",
  "walking_ability": "unaided"
}
```

---

## Telemetry Service

### GET /health

Returns the health status of the service, where readings are stored (`memory` or `postgres`) and how many there are.

Response (`200`):

```json
{
  "status": "ok",
  "service": "telemetry",
  "storage": "postgres",
  "patients_with_data": 5,
  "readings": 210
}
```

If the database cannot be reached, it returns `503` instead:

```json
{
  "status": "unavailable",
  "service": "telemetry",
  "storage": "postgres",
  "database": "unreachable"
}
```

### POST /readings

Stores a daily reading for a patient.

One reading per patient per day. A second POST for the same patient and day replaces the first.

Returns `201` on success.

Request body:

```json
{
  "patient_id": 1,
  "day": 7,
  "steps": 2400,
  "resting_hr": 72,
  "sleep_hours": 7.2,
  "pain": 3
}
```

`recorded_at` is optional. If it is missing, the service uses the current time. Times are stored in UTC.

Returns `503` with `{"detail": "Database unreachable"}` if the database cannot be reached.

Returns `422` if a value is out of range: `day` from 1, `steps` from 0, `resting_hr` 30–200, `sleep_hours` 0–24, `pain` 0–10.

### GET /readings/{patient_id}

Returns all readings for a patient, ordered by day.

Returns `[]` if no readings exist.

Returns `503` with `{"detail": "Database unreachable"}` if the database cannot be reached.

Response:

```json
[
  {
    "patient_id": 1,
    "day": 1,
    "steps": 2253,
    "resting_hr": 63,
    "sleep_hours": 5.6,
    "pain": 6,
    "recorded_at": "2026-12-07T10:15:02.123456Z"
  }
]
```

### DELETE /readings

Deletes all readings for all patients. The simulator calls it at the start of each replay.

Returns `204`.

Returns `403` unless the service was started with `ALLOW_RESET=true`. Docker Compose sets it for the demo; leave it unset anywhere real data is kept.

Returns `503` with `{"detail": "Database unreachable"}` if the database cannot be reached.

### GET /simulation

Returns the current simulator configuration.

Response:

```json
{
  "seconds_per_day": 1.5,
  "total_days": 42
}
```

### PUT /simulation

Updates the simulator configuration.

Request body:

```json
{
  "seconds_per_day": 1.5,
  "total_days": 42
}
```

---

## Alert Service

### GET /health

Returns the health status of the service.

### GET /status

Returns the health status of all three services and the current simulator configuration.

A service is `up` when its `/health` answers `200`, otherwise `down`. For example, telemetry shows as `down` while its database is unreachable.

Response:

```json
{
  "services": {
    "alert": "up",
    "patient": "up",
    "telemetry": "up"
  },
  "simulation": {
    "seconds_per_day": 1.5,
    "total_days": 42
  }
}
```

### GET /patients

Returns all patients ranked by flag count, then by recovery day.

Each patient includes:

- Current recovery day and week
- Latest reading
- Heart rate baseline
- Three flag evaluations (mobilisation, complication, pain)
- Total flag count

Flag status values: `clear`, `flagged`, `pending`.

### GET /patients/{id}

Returns full detail for a single patient.

Includes all fields from `GET /patients` plus:

- Full reading history
- Expected step band per week

Returns `404` if the patient does not exist.

---

## Future API Enhancements

Planned features include:

- Authentication
- GP controls: acknowledge, snooze, per-patient thresholds
- Alert history endpoints
- User roles and permissions
