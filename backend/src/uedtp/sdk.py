"""Small typed local HTTP client; never executes model code supplied by callers."""

from typing import Any, cast

import httpx


class Client:
    def __init__(self, base_url: str = "http://127.0.0.1:8000") -> None:
        self.http = httpx.Client(base_url=base_url, timeout=30)

    def close(self) -> None:
        self.http.close()

    def get(self, path: str) -> Any:
        response = self.http.get(path)
        response.raise_for_status()
        return response.json()

    def post(self, path: str, **data: Any) -> Any:
        response = self.http.post(path, json=data)
        response.raise_for_status()
        return response.json()

    def create_twin(self, name: str, model_id: str, **options: Any) -> dict[str, Any]:
        return self.post("/twins", name=name, model_id=model_id, **options)  # type: ignore[no-any-return]

    def ingest(
        self, twin_id: str, observations: list[dict[str, Any]], idempotency_key: str
    ) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            self.post(
                f"/twins/{twin_id}/observations", observations=observations, idempotency_key=idempotency_key
            ),
        )

    def estimate(self, twin_id: str, **options: Any) -> dict[str, Any]:
        return self.post(f"/twins/{twin_id}/estimate", **options)  # type: ignore[no-any-return]

    def predict(self, twin_id: str, **options: Any) -> dict[str, Any]:
        return self.post(f"/twins/{twin_id}/predict", **options)  # type: ignore[no-any-return]

    def replay(self, twin_id: str) -> dict[str, Any]:
        return self.post(f"/twins/{twin_id}/replay")  # type: ignore[no-any-return]
