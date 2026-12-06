"""Where the telemetry service keeps readings.

The endpoints talk to a ReadingStore, never to a dict or a database
directly, so the storage can change without touching the API.
There are two implementations: in memory, and the PostgreSQL table
daily_readings (see tables.py).
"""

from typing import Protocol

from sqlalchemy import Engine, func, select, text
from sqlalchemy.dialects.postgresql import insert

from models import DailyReading
from tables import daily_readings


class ReadingStore(Protocol):
    name: str
    """Short label shown on /health, e.g. "memory" or "postgres"."""

    def upsert(self, reading: DailyReading) -> int:
        """Store a reading. A repeated (patient_id, day) replaces the earlier one.

        Returns how many days are now recorded for that patient.
        """
        ...

    def list_for_patient(self, patient_id: int) -> list[DailyReading]:
        """All readings for one patient in day order. Empty list if none."""
        ...

    def clear(self) -> None:
        """Delete every reading, so the simulator can replay from day 1."""
        ...

    def counts(self) -> tuple[int, int]:
        """(patients with at least one reading, total readings)."""
        ...


class InMemoryReadingStore:
    """Readings in a dict. Lost when the process stops."""

    name = "memory"

    def __init__(self) -> None:
        # patient_id -> day -> reading
        self._readings: dict[int, dict[int, DailyReading]] = {}

    def upsert(self, reading: DailyReading) -> int:
        days = self._readings.setdefault(reading.patient_id, {})
        days[reading.day] = reading
        return len(days)

    def list_for_patient(self, patient_id: int) -> list[DailyReading]:
        days = self._readings.get(patient_id, {})
        return [days[d] for d in sorted(days)]

    def clear(self) -> None:
        self._readings.clear()

    def counts(self) -> tuple[int, int]:
        return len(self._readings), sum(len(days) for days in self._readings.values())


class PostgresReadingStore:
    """Readings in the daily_readings table. Kept across restarts."""

    name = "postgres"

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def upsert(self, reading: DailyReading) -> int:
        values = reading.model_dump()
        stmt = insert(daily_readings).values(**values)
        # Same patient and day again: overwrite that row instead of failing.
        stmt = stmt.on_conflict_do_update(
            index_elements=["patient_id", "day"],
            set_={col: stmt.excluded[col] for col in values if col not in ("patient_id", "day")},
        )
        days_recorded = (select(func.count()).select_from(daily_readings)
                         .where(daily_readings.c.patient_id == reading.patient_id))
        with self._engine.begin() as conn:
            conn.execute(stmt)
            return conn.execute(days_recorded).scalar_one()

    def list_for_patient(self, patient_id: int) -> list[DailyReading]:
        query = (select(daily_readings)
                 .where(daily_readings.c.patient_id == patient_id)
                 .order_by(daily_readings.c.day))
        with self._engine.connect() as conn:
            return [DailyReading.model_validate(dict(row._mapping)) for row in conn.execute(query)]

    def clear(self) -> None:
        with self._engine.begin() as conn:
            conn.execute(text("TRUNCATE TABLE daily_readings"))

    def counts(self) -> tuple[int, int]:
        query = select(func.count(daily_readings.c.patient_id.distinct()), func.count()).select_from(daily_readings)
        with self._engine.connect() as conn:
            patients, readings = conn.execute(query).one()
        return patients, readings
