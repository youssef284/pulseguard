"""Behaviour every ReadingStore must have, checked directly on the store.

Today only the in-memory store exists. The PostgreSQL store will be added
to STORES so it has to pass the same checks.
"""

import pytest

from models import DailyReading
from store import InMemoryReadingStore

STORES = [InMemoryReadingStore]


def reading(patient_id, day, steps=2500):
    return DailyReading(patient_id=patient_id, day=day, steps=steps,
                        resting_hr=65, sleep_hours=7.0, pain=3)


@pytest.fixture(params=STORES, ids=lambda cls: cls.__name__)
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
