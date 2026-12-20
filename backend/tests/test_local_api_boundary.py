"""Reject untrusted browser authorities before any persistent mutation."""

import pytest
from fastapi.testclient import TestClient

from uedtp.api import create_app


@pytest.mark.parametrize(
    ("headers", "status"),
    [({"host": "attacker.example"}, 400),
     ({"origin": "http://attacker.example"}, 403),
     ({"origin": "null"}, 403),
     ({"origin": "http://localhost:5173.attacker.example"}, 403)],
)
def test_untrusted_authority_cannot_create_twin(headers: dict[str, str], status: int) -> None:
    app = create_app(":memory:")
    client = TestClient(app)
    response = client.post("/twins", headers=headers, json={"name": "blocked", "model_id": "rc"})
    assert response.status_code == status
    assert app.state.service.store.count("twin") == 0


def test_untrusted_origin_cannot_ingest_csv() -> None:
    app = create_app(":memory:")
    client = TestClient(app)
    twin = client.post("/twins", json={"name": "local", "model_id": "rc"}).json()
    response = client.post(
        f"/twins/{twin['id']}/observations/csv",
        headers={"origin": "http://attacker.example", "content-type": "text/plain",
                 "idempotency-key": "blocked-csv"},
        content="source,variable,value,unit,timestamp,uncertainty\n"
                f"external,voltage,1,V,{twin['state']['timestamp']},0.1\n",
    )
    assert response.status_code == 403
    assert app.state.service.store.count("observation", twin["id"]) == 0


@pytest.mark.parametrize("origin", [None, "http://localhost:5173", "http://127.0.0.1:5173",
                                    "http://127.0.0.1:8000"])
def test_local_sdk_frontend_and_same_origin_requests_remain_supported(origin: str | None) -> None:
    client = TestClient(create_app(":memory:"), base_url="http://127.0.0.1:8000")
    response = client.post(
        "/twins", headers={} if origin is None else {"origin": origin},
        json={"name": "local", "model_id": "rc"},
    )
    assert response.status_code == 201
    assert client.get("/twins").json()[0]["id"] == response.json()["id"]
