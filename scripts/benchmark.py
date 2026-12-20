"""Measure local synthetic operations; not a production scaling claim."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from functools import partial
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from fastapi.testclient import TestClient
from uedtp.api import create_app
from uedtp.estimation import kalman_step


def main() -> None:
    measurements: dict[str, list[float]] = {}

    def timed(name: str, operation):
        start = perf_counter()
        result = operation()
        measurements.setdefault(name, []).append((perf_counter() - start) * 1000)
        return result

    with TemporaryDirectory() as directory:
        app = create_app(str(Path(directory) / "benchmark.db"))
        client = TestClient(app)
        start_time = datetime(2025, 1, 1, tzinfo=UTC)
        for run in range(8):
            response = timed(
                "twin_creation_api_ms",
                partial(
                    client.post,
                    "/twins",
                    json={
                        "name": f"Benchmark {run}",
                        "model_id": "rc",
                        "initial_timestamp": start_time.isoformat(),
                    },
                ),
            )
            response.raise_for_status()
            twin_id = response.json()["id"]
            prefix = f"/twins/{twin_id}"
            observations = [
                {
                    "id": f"r{run}-{index}",
                    "source": "benchmark",
                    "variable": "voltage",
                    "value": 0.0,
                    "unit": "V",
                    "timestamp": (start_time + timedelta(seconds=index)).isoformat(),
                    "uncertainty": 0.1,
                }
                for index in range(1, 101)
            ]
            timed(
                "ingest_100_api_ms",
                partial(
                    client.post,
                    prefix + "/observations",
                    json={
                        "idempotency_key": f"bench-{run}",
                        "observations": observations,
                    },
                ),
            ).raise_for_status()
            timed(
                "estimate_100_api_ms",
                partial(client.post, prefix + "/estimate", json={}),
            ).raise_for_status()
            timed(
                "forecast_100_api_ms",
                partial(client.post, prefix + "/predict", json={"steps": 100}),
            ).raise_for_status()
            replay = timed(
                "replay_100_api_ms", partial(client.post, prefix + "/replay", json={})
            )
            replay.raise_for_status()
            assert replay.json()["matched"]
            timed(
                "state_get_api_ms", partial(client.get, prefix + "/state")
            ).raise_for_status()
        for _ in range(1000):
            timed(
                "kalman_scalar_ms",
                lambda: kalman_step([0.0], 1.0, [[1.0]], 0.01, [[1.0]], [0.1], 0.1),
            )
        app.state.service.store.connection.close()
    result = {
        name: {
            "samples": len(values),
            "median_ms": median(values),
            "min_ms": min(values),
            "max_ms": max(values),
        }
        for name, values in measurements.items()
    }
    output = Path(__file__).resolve().parents[1] / "docs" / "benchmark-results.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
