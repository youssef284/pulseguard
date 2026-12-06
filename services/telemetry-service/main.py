"""Telemetry service: receives and stores daily readings.

Deliberately knows nothing about patients beyond their id, and nothing
about what a reading means. Today the simulator posts here; later a patient
app does. Readings live behind a ReadingStore (store.py): PostgreSQL when
DATABASE_URL is set, otherwise in memory.
"""

from typing import Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from db import database_url, make_engine
from models import DailyReading, SimulationConfig
from store import InMemoryReadingStore, PostgresReadingStore, ReadingStore

app = FastAPI(title="PulseGuard Telemetry Service", version="0.3.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def make_store() -> ReadingStore:
    """PostgreSQL when DATABASE_URL is set, otherwise memory."""
    url = database_url()
    if url is None:
        return InMemoryReadingStore()
    return PostgresReadingStore(make_engine(url))


store: ReadingStore = make_store()

# Set by the simulator so the dashboard can label demo time. Demo state only,
# so it stays in memory.
SIMULATION: dict[str, Optional[float]] = {"seconds_per_day": None, "total_days": None}


@app.get("/health")
def health():
    patients_with_data, readings = store.counts()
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
    """Clear everything so the simulator can replay from day 1."""
    store.clear()


@app.get("/simulation")
def get_simulation():
    return SIMULATION


@app.put("/simulation")
def set_simulation(config: SimulationConfig):
    SIMULATION.update(config.model_dump())
    return SIMULATION
