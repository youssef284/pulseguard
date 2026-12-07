PulseGuard Testing Documentation

Overview 
Testing was performed throughout development to verify that telemetry data could successfully travel through the system and be displayed on the dashboard.

Testing Strategy
The current prototype uses manual testing to validate functionality.

Testing focuses on:

Telemetry generation
API communication
Alert classification
Dashboard updates

Test Case 1 - Backend Health Check
Objective
Verify that the FastAPI backend starts correctly.

Steps
Start the backend service.
Navigate to:
http://127.0.0.1:8000
Expected Result
{
  "message": "PulseGuard Backend Running"
}
Result
PASS

Test Case 2 - Telemetry Ingestion
Objective
Verify that the backend receives telemetry readings.

Steps
Start the simulator.
Monitor backend logs.
Expected Result
Successful POST requests appear in backend logs.

Result
PASS

Test Case 3 - Alert Classification
Objective
Verify that alert rules classify patient risk correctly.

Rules Tested
High Risk
Heart Rate > 110 BPM
Expected:

HIGH RISK
Moderate Risk
Heart Rate > 95 BPM
Expected:

MODERATE RISK
Moderate Risk
Sleep Hours < 5
Expected:

MODERATE RISK
Result
PASS

Test Case 4 - Dashboard Updates
Objective
Verify that the React dashboard displays incoming telemetry.

Steps
Start backend.
Start simulator.
Start frontend.
Expected Result
Patient information appears and updates automatically.

Result
PASS

Test Case 5 - Dashboard Statistics
Objective
Verify that summary cards display accurate patient counts.

Statistics Tested
Total Patients
Normal Patients
Moderate Risk Patients
High Risk Patients
Result
PASS

Future Testing
Future development will introduce:

Unit testing
Integration testing
Automated API testing
CI/CD testing pipelines
Security testing
Performance testing

## PostgreSQL Tests

Added in December 2026. The telemetry store tests in `services/telemetry-service/test_store.py` run every check against both the in-memory store and the PostgreSQL store. One extra test checks that PostgreSQL returns exactly what memory returns, including UTC times and fractional sleep hours.

Without `TEST_DATABASE_URL`, the PostgreSQL runs are skipped and shown as `SKIPPED`. The tests refuse any database whose name does not end in `_test`, because they empty the table.

One-off set-up, with the Compose stack running:

```bash
docker compose exec postgres psql -U postgres -c "CREATE DATABASE telemetry_test OWNER telemetry_user"
```

Then, from `services/telemetry-service`:

```bash
export TEST_DATABASE_URL=postgresql://telemetry_user:PASSWORD@localhost:5433/telemetry_test
DATABASE_URL=$TEST_DATABASE_URL alembic upgrade head
pytest -v test_store.py
```

Replace `PASSWORD` with `TELEMETRY_DB_PASSWORD` from `.env`. CI runs the same tests on every pull request to `main` (see the [CI/CD](cicd.md) page).

The database's CHECK constraints are tested too: rows with out-of-range values, inserted directly so the API's validation is bypassed, must be rejected.

## End-to-End Smoke Test

`scripts/smoke_test.py` checks a running Docker Compose stack:

1. Patient, telemetry, alert and dashboard are healthy, and telemetry stores readings in PostgreSQL.
2. The alert service reports every service as up.
3. The simulator's readings reach telemetry, and the dashboard's `/api/patients` proxy returns ranked patients with their readings.
4. With the simulator paused, every reading is still there after telemetry restarts. The simulator is then started again.

```bash
docker compose up -d --build
python scripts/smoke_test.py
```

Each check prints `PASS` or `FAIL`, and the script exits with `0` or `1`. CI runs it on every pull request to `main`.

Result on 7 December 2026: all checks passed in 22 seconds on a fresh database.
