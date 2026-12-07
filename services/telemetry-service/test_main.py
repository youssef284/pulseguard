import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

import main

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def reset():
    main.store.clear()
    yield
    main.store.clear()


def post_day(patient_id, day, **kw):
    body = {"patient_id": patient_id, "day": day, "steps": 2500,
            "resting_hr": 65, "sleep_hours": 7.0, "pain": 3}
    body.update(kw)
    return client.post("/readings", json=body)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["service"] == "telemetry"


def database_down():
    return OperationalError("SELECT 1", {}, Exception("connection refused"))


class UnreachableStore:
    """Stands in for PostgreSQL when the database is down."""
    name = "postgres"

    def counts(self):
        raise database_down()

    def upsert(self, reading):
        raise database_down()

    def list_for_patient(self, patient_id):
        raise database_down()

    def clear(self):
        raise database_down()


def test_health_when_database_unreachable(monkeypatch):
    monkeypatch.setattr(main, "store", UnreachableStore())
    r = client.get("/health")
    assert r.status_code == 503
    assert r.json() == {"status": "unavailable", "service": "telemetry",
                        "storage": "postgres", "database": "unreachable"}


def test_readings_endpoints_return_503_when_database_unreachable(monkeypatch):
    monkeypatch.setattr(main, "store", UnreachableStore())
    monkeypatch.setattr(main, "ALLOW_RESET", True)
    for response in (client.get("/readings/1"), post_day(1, 1), client.delete("/readings")):
        assert response.status_code == 503
        assert response.json() == {"detail": "Database unreachable"}


def test_store_and_read_in_day_order():
    post_day(1, 3)
    post_day(1, 1)
    post_day(1, 2)
    days = [r["day"] for r in client.get("/readings/1").json()]
    assert days == [1, 2, 3]


def test_repeated_day_replaces():
    post_day(1, 1, steps=1000)
    post_day(1, 1, steps=4000)
    readings = client.get("/readings/1").json()
    assert len(readings) == 1 and readings[0]["steps"] == 4000


def test_unknown_patient_returns_empty_list():
    assert client.get("/readings/42").json() == []


def test_invalid_reading_rejected():
    assert post_day(1, 1, pain=11).status_code == 422
    assert post_day(1, 0).status_code == 422


def test_simulation_config_roundtrip():
    r = client.put("/simulation", json={"seconds_per_day": 1.5, "total_days": 42})
    assert r.status_code == 200
    assert client.get("/simulation").json() == {"seconds_per_day": 1.5, "total_days": 42}


def test_reset_refused_by_default(monkeypatch):
    monkeypatch.setattr(main, "ALLOW_RESET", False)
    post_day(1, 1)
    assert client.delete("/readings").status_code == 403
    assert len(client.get("/readings/1").json()) == 1


def test_reset_clears_everything_when_allowed(monkeypatch):
    monkeypatch.setattr(main, "ALLOW_RESET", True)
    post_day(1, 1)
    post_day(2, 1)
    assert client.delete("/readings").status_code == 204
    assert client.get("/readings/1").json() == []
    assert client.get("/health").json()["readings"] == 0
