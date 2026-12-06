"""Where the telemetry service keeps readings.

The endpoints talk to a ReadingStore, never to a dict or a database
directly, so the storage can change without touching the API.
Today there is one implementation, in memory; PostgreSQL comes next.
"""

from typing import Protocol

from models import DailyReading


class ReadingStore(Protocol):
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
