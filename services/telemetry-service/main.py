"""Telemetry service: receives and stores daily readings.

Deliberately knows nothing about patients beyond their id, and nothing
about what a reading means. Today the simulator posts here; later a patient
app does. Readings live behind a ReadingStore (store.py): PostgreSQL when
DATABASE_URL is set, otherwise in memory. Clearing all readings is allowed
only when ALLOW_RESET=true.
"""

import logging
import os
from typing import Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError

from db import database_url, make_engine
from models import DailyReading, SimulationConfig
from store import InMemoryReadingStore, PostgresReadingStore, ReadingStore

log = logging.getLogger("telemetry")

app = FastAPI(title="PulseGuard Telemetry Service", version="0.3.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def make_store() -> ReadingStore:
    """PostgreSQL when DATABASE_URL is set, otherwise memory."""
    url = database_url()
    if url is None:
        return InMemoryReadingStore()
    return PostgresReadingStore(make_engine(url))


store: ReadingStore = make_store()

# DELETE /readings wipes every patient's data. The simulator uses it to replay
# from day 1, so it works only when the service is started with ALLOW_RESET=true
# (Docker Compose sets it for the demo).
ALLOW_RESET = os.getenv("ALLOW_RESET", "false").lower() in ("1", "true", "yes")

@app.exception_handler(OperationalError)
async def database_unreachable(request: Request, exc: OperationalError):
    """On any endpoint, a lost database connection is a 503 rather than a bare 500."""
    log.warning("%s %s failed, database unreachable: %s", request.method, request.url.path, exc.orig)
    return JSONResponse(status_code=503, content={"detail": "Database unreachable"})


# Set by the simulator so the dashboard can label demo time. Demo state only,
# so it stays in memory.
SIMULATION: dict[str, Optional[float]] = {"seconds_per_day": None, "total_days": None}


@app.get("/health")
def health():
    """200 when readings can be served, 503 when the database cannot be reached."""
    try:
        patients_with_data, readings = store.counts()
    except OperationalError as exc:
        log.warning("Health check failed, database unreachable: %s", exc.orig)
        return JSONResponse(status_code=503, content={
            "status": "unavailable", "service": "telemetry", "storage": store.name,
            "database": "unreachable"})
    return {"status": "ok", "service": "telemetry", "storage": store.name,
            "patients_with_data": patients_with_data,
            "readings": readings}


@app.post("/readings", status_code=201)
def add_reading(reading: DailyReading):
    days_recorded = store.upsert(reading)
    return {"message": "Reading stored", "patient_id": reading.patient_id,
            "day": reading.day, "days_recorded": days_recorded}


@app.get("/readings/{patient_id}", response_model=list[DailyReading])
def get_readings(patient_id: int):
    """All readings for a patient in day order. Empty list if none yet."""
    return store.list_for_patient(patient_id)


@app.delete("/readings", status_code=204)
def reset_readings():
    """Clear everything so the simulator can replay from day 1. Demo only."""
    if not ALLOW_RESET:
        raise HTTPException(status_code=403,
                            detail="Reset is disabled. Start the service with ALLOW_RESET=true to allow it.")
    store.clear()


@app.get("/simulation")
def get_simulation():
    return SIMULATION


@app.put("/simulation")
def set_simulation(config: SimulationConfig):
    SIMULATION.update(config.model_dump())
    return SIMULATION
