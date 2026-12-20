"""Independent integration probes beyond the component-owned test suites."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from uedtp.api import create_app


@pytest.mark.parametrize(
    "model_id,variable,unit,initial",
    [
        ("thermal", "temperature", "degC", [293.15]),
        ("oscillator", "position", "cm", [0.0, 0.0]),
        ("rc", "voltage", "mV", [0.0]),
    ],
)
def test_all_models_units_missing_forecast_replay(tmp_path, model_id, variable, unit, initial):
    app = create_app(str(tmp_path / "models.db"))
    with TestClient(app) as client:
        origin = datetime(2025, 1, 1, tzinfo=UTC)
        response = client.post(
            "/twins",
            json={
                "name": model_id,
                "model_id": model_id,
                "initial_state": initial,
                "initial_timestamp": origin.isoformat(),
            },
        )
        assert response.status_code == 201, response.text
        twin = response.json()
        path = f"/twins/{twin['id']}"
        observations = [
            {
                "id": f"obs-{i}",
                "source": "independent-fixture",
                "variable": variable,
                "value": None if i == 2 else 20.0 if model_id == "thermal" else 0.0,
                "unit": unit,
                "timestamp": (origin + timedelta(seconds=i)).isoformat(),
                "uncertainty": 0.1,
                "quality": "MISSING" if i == 2 else "VALID",
            }
            for i in (3, 1, 2)
        ]
        assert (
            client.post(
                path + "/observations", json={"idempotency_key": "fixture", "observations": observations}
            ).status_code
            == 200
        )
        state = client.post(path + "/estimate", json={})
        assert state.status_code == 200, state.text
        history = client.get(path + "/history").json()
        assert len(history) == 4
        assert history[2]["missing"]
        assert [h["timestamp"] for h in history] == sorted(h["timestamp"] for h in history)
        forecast = client.post(path + "/predict", json={"steps": 3, "dt": 0.5})
        assert forecast.status_code == 200, forecast.text
        assert len(forecast.json()["points"]) == 3
        assert client.get(path + "/state").json()["id"] == state.json()["id"]
        assert client.post(path + "/replay", json={}).json()["matched"]
        assert client.get(path + "/diagnostics").json()["count"] == 2
    app.state.service.store.connection.close()


def test_cors_unknown_fields_and_pagination(tmp_path):
    app = create_app(str(tmp_path / "security.db"))
    with TestClient(app) as client:
        response = client.options(
            "/twins", headers={"Origin": "https://untrusted.example", "Access-Control-Request-Method": "POST"}
        )
        assert "access-control-allow-origin" not in response.headers
        assert (
            client.post("/twins", json={"name": "x", "model_id": "rc", "python": "eval(1)"}).status_code
            == 422
        )
        assert client.get("/twins?limit=0").status_code == 422
        assert client.get("/twins?offset=-1").status_code == 422
        assert client.get("/models/not-trusted").status_code == 404
        assert client.get("/twins/not-found/history").status_code == 404
    app.state.service.store.connection.close()


def test_timestamp_boundary_is_validation_error(tmp_path):
    app = create_app(str(tmp_path / "timestamp.db"))
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.post(
            "/twins", json={"name": "boundary", "model_id": "rc", "timestamp": "0001-01-01T00:00:00+01:00"}
        )
        assert response.status_code == 422
    app.state.service.store.connection.close()


@pytest.mark.parametrize("dt", [4e-7, 1.5e-6])
def test_prediction_rejects_unrepresentable_time_resolution(tmp_path, dt):
    app = create_app(str(tmp_path / "resolution.db"))
    with TestClient(app) as client:
        twin = client.post("/twins", json={"name": "resolution", "model_id": "rc"}).json()
        response = client.post(f"/twins/{twin['id']}/predict", json={"steps": 2, "dt": dt})
        assert response.status_code == 422
    app.state.service.store.connection.close()


@pytest.mark.parametrize(
    "field,value",
    [
        ("timestamp", "2025-01-01T00:00:20+00:00"),
        ("model_version", "unavailable-9"),
        ("prior_state_id", "incorrect-reference"),
        ("observation_ids", ["unrecorded-observation"]),
    ],
)
def test_replay_detects_metadata_corruption(tmp_path, field, value):
    import json

    app = create_app(str(tmp_path / "integrity.db"))
    with TestClient(app) as client:
        twin = client.post(
            "/twins", json={"name": "integrity", "model_id": "rc", "timestamp": "2025-01-01T00:00:00Z"}
        ).json()
        path = f"/twins/{twin['id']}"
        state = client.post(path + "/estimate", json={"timestamp": "2025-01-01T00:00:01Z"}).json()
        state[field] = value
        app.state.service.store.connection.execute(
            "UPDATE records SET data=? WHERE kind='state' AND id=?", (json.dumps(state), state["id"])
        )
        response = client.post(path + "/replay", json={})
        assert response.status_code == 422 or response.json()["matched"] is False
    app.state.service.store.connection.close()


def test_interrupted_replay_rolls_back_and_restarts(tmp_path):
    app = create_app(str(tmp_path / "recovery.db"))
    with TestClient(app) as client:
        twin = client.post(
            "/twins", json={"name": "recovery", "model_id": "rc", "timestamp": "2025-01-01T00:00:00Z"}
        ).json()
        path = f"/twins/{twin['id']}"
        expected = client.post(path + "/estimate", json={"timestamp": "2025-01-01T00:00:01Z"}).json()
        service = app.state.service
        original = service.step

        def interrupted(*args, **kwargs):
            raise RuntimeError("simulated replay interruption")

        service.step = interrupted
        with pytest.raises(RuntimeError, match="interruption"):
            client.post(path + "/replay", json={})
        assert service.store.list("replay", twin["id"]) == []
        assert client.get(path + "/state").json() == expected
        service.step = original
        replay = client.post(path + "/replay", json={}).json()
        assert replay["matched"] and replay["status"] == "complete"
    app.state.service.store.connection.close()


def test_duplicate_ids_quality_and_limits(tmp_path):
    app = create_app(str(tmp_path / "quality.db"))
    with TestClient(app) as client:
        twin = client.post(
            "/twins", json={"name": "quality", "model_id": "thermal", "timestamp": "2025-01-01T00:00:00Z"}
        ).json()
        path = f"/twins/{twin['id']}"
        observation = {
            "id": "quality-1",
            "source": "fixture",
            "variable": "temperature",
            "value": -500.0,
            "unit": "degC",
            "timestamp": "2025-01-01T00:00:01Z",
            "uncertainty": 1.0,
        }
        batch = {"idempotency_key": "original", "observations": [observation]}
        assert client.post(path + "/observations", json=batch).status_code == 200
        stored = client.get(path + "/observations").json()[0]
        assert stored["value"] == -500.0 and stored["quality"] == "VALID"
        assert stored["quality_decision"] == "OUT_OF_RANGE"
        batch["idempotency_key"] = "different-key"
        assert client.post(path + "/observations", json=batch).status_code == 422
        assert client.post(path + "/estimate", json={}).json()["missing"]
        batch["observations"] = [observation] * 1001
        assert client.post(path + "/observations", json=batch).status_code == 422
    app.state.service.store.connection.close()


@pytest.mark.parametrize("kind,limit,route", [("prediction", 1000, "predict"), ("replay", 100, "replay")])
def test_storage_quotas_reject_before_numerical_work(tmp_path, kind, limit, route):
    app = create_app(str(tmp_path / "quota.db"))
    with TestClient(app) as client:
        twin = client.post(
            "/twins", json={"name": "quota", "model_id": "rc", "timestamp": "2025-01-01T00:00:00Z"}
        ).json()
        path = f"/twins/{twin['id']}"
        client.post(path + "/estimate", json={"timestamp": "2025-01-01T00:00:01Z"}).raise_for_status()
        service = app.state.service
        with service.store.transaction():
            for index in range(limit):
                service.store.put(kind, {"id": f"quota-{index}"}, twin["id"])

        def forbidden_work(*args, **kwargs):
            raise RuntimeError("quota should prevent numerical work")

        service.step = forbidden_work
        assert client.post(path + "/" + route, json={}).status_code == 422
    app.state.service.store.connection.close()
