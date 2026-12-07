"""Behaviour every ReadingStore must have, checked directly on the store.

Every test runs once per store in STORES. The in-memory store always runs.
The PostgreSQL store runs only when TEST_DATABASE_URL points at a migrated
database whose name ends in _test, because these tests empty the table:

    export TEST_DATABASE_URL=postgresql://telemetry_user:PASSWORD@localhost:5433/telemetry_test
    DATABASE_URL=$TEST_DATABASE_URL alembic upgrade head
    pytest test_store.py

CI sets REQUIRE_POSTGRES_TESTS=true, so there a missing TEST_DATABASE_URL is
an error rather than a quiet skip.
"""

import os
from datetime import datetime, timezone
from functools import cache

import pytest
from sqlalchemy import insert
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError

from db import database_url, make_engine
from models import DailyReading
from store import InMemoryReadingStore, PostgresReadingStore
from tables import daily_readings

TEST_DATABASE_URL = database_url("TEST_DATABASE_URL")
REQUIRE_POSTGRES = os.getenv("REQUIRE_POSTGRES_TESTS", "false").lower() in ("1", "true", "yes")

if TEST_DATABASE_URL is None and REQUIRE_POSTGRES:
    raise RuntimeError("REQUIRE_POSTGRES_TESTS is set but TEST_DATABASE_URL is not.")

# Refuse anything but a test database: a wrong URL must not wipe real readings.
if TEST_DATABASE_URL is not None:
    _name = make_url(TEST_DATABASE_URL).database or ""
    if not _name.endswith("_test"):
        raise RuntimeError(f"TEST_DATABASE_URL names database '{_name}'. These tests delete "
                           "every reading, so it must be a database whose name ends in _test.")

needs_postgres = pytest.mark.skipif(TEST_DATABASE_URL is None, reason="TEST_DATABASE_URL is not set")


@cache
def postgres_engine():
    return make_engine(TEST_DATABASE_URL)


def postgres_store():
    return PostgresReadingStore(postgres_engine())


STORES = [
    pytest.param(InMemoryReadingStore, id="InMemoryReadingStore"),
    pytest.param(postgres_store, id="PostgresReadingStore", marks=needs_postgres),
]


def reading(patient_id, day, steps=2500):
    return DailyReading(patient_id=patient_id, day=day, steps=steps,
                        resting_hr=65, sleep_hours=7.0, pain=3)


@pytest.fixture(params=STORES)
def store(request):
    s = request.param()
    s.clear()
    yield s
    s.clear()


def test_empty_store(store):
    assert store.list_for_patient(1) == []
    assert store.counts() == (0, 0)


def test_upsert_returns_days_recorded(store):
    assert store.upsert(reading(1, 1)) == 1
    assert store.upsert(reading(1, 2)) == 2
    assert store.upsert(reading(2, 1)) == 1


def test_repeated_day_replaces(store):
    store.upsert(reading(1, 1, steps=1000))
    assert store.upsert(reading(1, 1, steps=4000)) == 1
    [only] = store.list_for_patient(1)
    assert only.steps == 4000


def test_list_is_in_day_order_and_per_patient(store):
    for day in (3, 1, 2):
        store.upsert(reading(1, day))
    store.upsert(reading(2, 5))
    assert [r.day for r in store.list_for_patient(1)] == [1, 2, 3]
    assert [r.day for r in store.list_for_patient(2)] == [5]


def test_counts_and_clear(store):
    store.upsert(reading(1, 1))
    store.upsert(reading(1, 2))
    store.upsert(reading(2, 1))
    assert store.counts() == (2, 3)
    store.clear()
    assert store.counts() == (0, 0)
    assert store.list_for_patient(1) == []


@pytest.fixture
def postgres():
    s = postgres_store()
    s.clear()
    yield s
    s.clear()


@needs_postgres
def test_postgres_returns_what_memory_returns(postgres):
    """Same readings in, same readings out: times stay UTC, fractional sleep is not rounded."""
    memory = InMemoryReadingStore()
    rows = [
        DailyReading(patient_id=7, day=2, steps=3100, resting_hr=71, sleep_hours=7.25, pain=4,
                     recorded_at=datetime(2026, 12, 6, 9, 30, tzinfo=timezone.utc)),
        DailyReading(patient_id=7, day=1, steps=1999, resting_hr=69, sleep_hours=6.1, pain=6),
        DailyReading(patient_id=7, day=2, steps=3300, resting_hr=70, sleep_hours=1 / 3, pain=3),
    ]
    for r in rows:
        assert postgres.upsert(r) == memory.upsert(r)
    assert postgres.list_for_patient(7) == memory.list_for_patient(7)
    assert postgres.counts() == memory.counts() == (1, 2)


VALID_ROW = {"patient_id": 1, "day": 1, "steps": 2500, "resting_hr": 65, "sleep_hours": 7.0, "pain": 3}


@needs_postgres
def test_database_accepts_a_valid_row(postgres):
    """Control for the test below: the row it starts from is valid."""
    with postgres_engine().begin() as conn:
        conn.execute(insert(daily_readings).values(VALID_ROW))
    assert postgres.counts() == (1, 1)


@needs_postgres
@pytest.mark.parametrize("column, value", [
    ("day", 0), ("steps", -1), ("resting_hr", 29), ("resting_hr", 201),
    ("sleep_hours", -0.5), ("sleep_hours", 24.5), ("pain", -1), ("pain", 11),
])
def test_database_rejects_out_of_range_values(postgres, column, value):
    """The table's CHECK constraints hold even when the API's validation is bypassed."""
    with pytest.raises(IntegrityError):
        with postgres_engine().begin() as conn:
            conn.execute(insert(daily_readings).values({**VALID_ROW, column: value}))
    assert postgres.counts() == (0, 0)
