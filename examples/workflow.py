"""Live SDK workflows: synthetic models, fixed parameters and Gaussian sensor noise."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import numpy as np
from uedtp.models import get_model
from uedtp.sdk import Client


def main() -> None:
    client = Client()
    try:
        for model_id, initial in (
            ("thermal", [300.0]),
            ("oscillator", [0.2, 0.0]),
            ("rc", [1.0]),
        ):
            model = get_model(model_id)
            origin = datetime(2025, 1, 1, tzinfo=UTC)
            twin = client.create_twin(
                f"Synthetic SDK {model_id}",
                model_id,
                initial_state=initial,
                initial_timestamp=origin.isoformat(),
            )
            truth = np.array(initial)
            rng = np.random.default_rng(2026)
            observations = []
            for index in range(1, 11):
                truth = model.predict_state(truth, 1.0)
                value = None if index == 5 else float(truth[0] + rng.normal(0, 0.1))
                if index == 8:
                    value = float(truth[0] + 20.0)
                observations.append(
                    {
                        "id": str(uuid4()),
                        "source": "synthetic-sdk",
                        "variable": model.state_names[0],
                        "value": value,
                        "unit": model.observation_unit,
                        "timestamp": (origin + timedelta(seconds=index)).isoformat(),
                        "uncertainty": 0.1,
                        "quality": "MISSING" if value is None else "VALID",
                        "provenance": {
                            "kind": "synthetic",
                            "seed": "2026",
                            "input": "0",
                        },
                    }
                )
            key = str(uuid4())
            original = client.ingest(twin["id"], observations, key)
            assert client.ingest(twin["id"], observations, key) == original
            state = client.estimate(twin["id"])
            prediction = client.predict(twin["id"], steps=5, dt=1.0)
            replay = client.replay(twin["id"])
            assert replay["matched"]
            assert len(client.get(f"/twins/{twin['id']}/history")) == 11
            assert client.get(f"/twins/{twin['id']}/state")["id"] == state["id"]
            print(
                model_id,
                "state",
                state["state"],
                "forecast points",
                len(prediction["points"]),
                "replay matched",
                replay["matched"],
                "diagnostics",
                client.get(f"/twins/{twin['id']}/diagnostics")["count"],
            )
    finally:
        client.close()


if __name__ == "__main__":
    main()
