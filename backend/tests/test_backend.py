import sqlite3

import pytest
from fastapi.testclient import TestClient

from uedtp.api import create_app


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(str(tmp_path / "test.sqlite")))


def twin(client):
    result = client.post(
        "/twins", json={"name": "RC fixture", "model_id": "rc", "initial_timestamp": "2025-01-01T00:00:00Z"}
    )
    assert result.status_code == 201, result.text
    return result.json()["id"]


def batch():
    return {
        "idempotency_key": "batch1",
        "observations": [
            {
                "id": "o1",
                "source": "synthetic",
                "variable": "voltage",
                "value": 0.5,
                "unit": "V",
                "timestamp": "2025-01-01T00:00:01Z",
                "uncertainty": 0.1,
            }
        ],
    }


def test_lifecycle_replay_and_restart(client, tmp_path):
    tid = twin(client)
    body = batch()
    assert client.post(f"/twins/{tid}/observations", json=body).status_code == 200
    assert client.post(f"/twins/{tid}/observations", json=body).json()["accepted"] == 1
    assert len(client.get(f"/twins/{tid}/observations").json()) == 1
    result = client.post(f"/twins/{tid}/estimate", json={})
    assert result.status_code == 200, result.text
    assert result.json()["state"][0] > 0
    assert client.post(f"/twins/{tid}/estimate", json={}).json()["id"] == result.json()["id"]
    assert client.post(f"/twins/{tid}/predict", json={"steps": 5, "dt": 1.0}).status_code == 200
    assert client.post(f"/twins/{tid}/replay", json={}).json()["matched"]
    assert client.get(f"/twins/{tid}/diagnostics").json()["count"] == 1
    restarted = TestClient(create_app(str(tmp_path / "test.sqlite")))
    assert restarted.get(f"/twins/{tid}/state").json()["id"] == result.json()["id"]


def test_atomic_ingestion_and_key_conflict(client):
    tid = twin(client)
    body = batch()
    body["observations"].append({**body["observations"][0], "id": "o2", "unit": "bananas"})
    assert client.post(f"/twins/{tid}/observations", json=body).status_code == 422
    assert client.get(f"/twins/{tid}/observations").json() == []
    assert client.post(f"/twins/{tid}/observations", json=batch()).status_code == 200
    body = batch()
    body["observations"][0]["value"] = 0.9
    assert client.post(f"/twins/{tid}/observations", json=body).status_code == 422


def test_late_observations_and_pinned_model(client):
    tid = twin(client)
    assert client.post(f"/twins/{tid}/observations", json=batch()).status_code == 200
    assert client.post(f"/twins/{tid}/estimate", json={}).status_code == 200
    body = batch()
    body["idempotency_key"] = "late"
    body["observations"][0]["id"] = "late"
    body["observations"][0]["timestamp"] = "2025-01-01T00:00:00Z"
    assert client.post(f"/twins/{tid}/observations", json=body).status_code == 422
    service = client.app.state.service
    import json

    record = service.store.get("twin", tid)
    record["model_version"] = "unavailable"
    service.store.connection.execute(
        "UPDATE records SET data=? WHERE kind=? AND id=?", (json.dumps(record), "twin", tid)
    )
    assert client.post(f"/twins/{tid}/replay", json={}).status_code == 422


def test_security_contracts(client):
    assert client.post("/twins", json={"name": "bad", "model_id": "../../shell"}).status_code == 422
    assert (
        client.post("/twins", json={"name": "bad", "model_id": "rc", "initial_state": []}).status_code == 422
    )
    assert (
        client.post(
            "/twins", json={"name": "bad", "model_id": "thermal", "initial_state": [-1.0]}
        ).status_code
        == 422
    )
    assert (
        client.post("/twins", json={"name": "bad", "model_id": "rc", "initial_covariance": -1.0}).status_code
        == 422
    )
    tid = twin(client)
    assert client.post(f"/twins/{tid}/predict", json={"steps": 1001}).status_code == 422
    assert client.post(f"/twins/{tid}/predict", json={"steps": 1000, "dt": 3600.0}).status_code == 422
    body = batch()
    body["observations"][0]["timestamp"] = "2025-01-01T00:00:01"
    assert client.post(f"/twins/{tid}/observations", json=body).status_code == 422
    assert client.post("/twins", content="x" * 1048577).status_code == 413
    assert (
        client.post(
            "/twins", content="[" * 20 + "0" + "]" * 20, headers={"Content-Type": "application/json"}
        ).status_code
        == 422
    )


def test_missing_and_csv(client):
    tid = twin(client)
    content = (
        "source,variable,value,unit,timestamp,uncertainty\nsynthetic,voltage,,V,2025-01-01T00:00:01Z,0.1\n"
    )
    result = client.post(
        f"/twins/{tid}/observations/csv",
        content=content,
        headers={"Content-Type": "text/csv", "Idempotency-Key": "csv1"},
    )
    assert result.status_code == 200, result.text
    state = client.post(f"/twins/{tid}/estimate", json={}).json()
    assert state["missing"] and state["state"] == [0.0]


def test_event_append_only_and_transaction_recovery(client):
    tid = twin(client)
    store = client.app.state.service.store
    with pytest.raises(sqlite3.IntegrityError), store.transaction():
        store.connection.execute("DELETE FROM records WHERE kind='event'")
    assert len(store.list("event", tid)) == 1
    assert client.post(f"/twins/{tid}/observations", json=batch()).status_code == 200
    service = client.app.state.service
    original = service.event

    def fail(*args, **kwargs):
        raise RuntimeError("interrupted")

    service.event = fail
    with pytest.raises(RuntimeError):
        client.post(f"/twins/{tid}/estimate", json={})
    assert len(store.list("state", tid)) == 1
    service.event = original
    assert client.post(f"/twins/{tid}/estimate", json={}).status_code == 200
    assert client.post(f"/twins/{tid}/replay", json={}).json()["matched"]


def test_nonfinite_ragged_csv_and_future_target(client):
    tid = twin(client)
    assert (
        client.post(
            "/twins",
            content='{"name":"x","model_id":"rc","initial_state":[NaN]}',
            headers={"Content-Type": "application/json"},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/twins",
            content='{"name":"x","model_id":"rc","initial_state":[1e999]}',
            headers={"Content-Type": "application/json"},
        ).status_code
        == 422
    )
    assert (
        client.post(f"/twins/{tid}/estimate", json={"timestamp": "2099-01-01T00:00:00Z"}).status_code == 422
    )
    assert (
        client.post(
            f"/twins/{tid}/observations/csv", content="source,value\na,1", headers={"Idempotency-Key": "bad"}
        ).status_code
        == 422
    )
    content = "source,variable,value,unit,timestamp,uncertainty\na,voltage,1,V,2025-01-01T00:00:01Z"
    assert (
        client.post(
            f"/twins/{tid}/observations/csv", content=content, headers={"Idempotency-Key": "bad"}
        ).status_code
        == 422
    )
