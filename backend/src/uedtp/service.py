"""Transactional orchestration. Observation order is fixed by measurement time then identifier."""

import hashlib
import json
from datetime import timedelta
from typing import Any
from uuid import uuid4

import numpy as np

from .contracts import Batch, Estimate, Predict, TwinCreate, now, parse_time
from .estimation import covariance, kalman_step
from .models import get_model
from .persistence import Store
from .units import convert, convert_uncertainty


def uid() -> str:
    return str(uuid4())


class Service:
    def __init__(self, store: Store) -> None:
        self.store = store

    def model(self, twin: dict[str, Any]) -> Any:
        model = get_model(twin["model_id"], twin["parameters"])
        if model.version != twin["model_version"]:
            raise ValueError("pinned model version is unavailable")
        return model

    def twin(self, identifier: str) -> dict[str, Any]:
        with self.store.lock:
            twin = self.store.get("twin", identifier)
            twin["state"] = self.store.list("state", identifier)[-1]
            return twin

    def create(self, request: TwinCreate) -> dict[str, Any]:
        model = get_model(request.model_id, request.parameters)
        state = (
            request.initial_state
            if request.initial_state is not None
            else ([293.15] if model.id == "thermal" else [0.0] * model.dimension)
        )
        if len(state) != model.dimension or not np.all(np.isfinite(state)):
            raise ValueError("initial state dimension or values invalid")
        model.validate_state(state)
        cov = covariance(request.initial_covariance, model.dimension)
        timestamp = parse_time(request.initial_timestamp or request.timestamp or now()).isoformat()
        if parse_time(timestamp) > parse_time(now()) + timedelta(seconds=300):
            raise ValueError("initial timestamp is too far in future")
        twin: dict[str, Any] = {
            "id": uid(),
            "name": request.name,
            "model_id": model.id,
            "model_version": model.version,
            "parameters": model.parameters,
            "created_at": now(),
            "asset_id": uid(),
            "schema_version": "1",
        }
        initial = {
            "id": uid(),
            "timestamp": timestamp,
            "state": list(state),
            "covariance": cov.tolist(),
            "model_version": model.version,
            "method": "initial",
            "prior_state_id": None,
            "observation_ids": [],
        }
        with self.store.transaction():
            if len(self.store.list("twin")) >= 100:
                raise ValueError("twin limit reached (100)")
            self.store.put(
                "model",
                {
                    "id": twin["id"],
                    "model_id": model.id,
                    "version": model.version,
                    "parameters": model.parameters,
                },
            )
            self.store.put(
                "asset",
                {
                    "id": twin["asset_id"],
                    "name": request.name,
                    "domain": "synthetic engineering",
                    "description": "Synthetic engineering asset",
                    "observable_variables": [model.state_names[0]],
                    "state_variables": [
                        {
                            "name": name,
                            "unit": model.units[i],
                            "numerical_type": "float64",
                            "bounds": [0, None] if model.id == "thermal" else None,
                            "description": name,
                            "initial_value": state[i],
                            "uncertainty": float(np.sqrt(cov[i, i])),
                            "directly_observed": i == 0,
                        }
                        for i, name in enumerate(model.state_names)
                    ],
                    "units": model.units,
                    "model_id": model.id,
                    "created_at": now(),
                    "schema_version": "1",
                },
            )
            self.store.put("twin", twin)
            self.store.put("state", initial, twin["id"])
            self.event(twin["id"], "created", None, initial["id"], {})
        return self.twin(twin["id"])

    def event(
        self, twin_id: str, kind: str, prior: str | None, state: str | None, payload: dict[str, Any]
    ) -> None:
        self.store.put(
            "event",
            {
                "id": uid(),
                "sequence": len(self.store.list("event", twin_id)) + 1,
                "timestamp": now(),
                "type": kind,
                "twin_id": twin_id,
                "prior_state_id": prior,
                "new_state_id": state,
                "payload": payload,
                "provenance": {"application": "uedtp-0.1.0"},
            },
            twin_id,
        )

    def ingest(self, twin_id: str, batch: Batch) -> dict[str, Any]:
        digest = hashlib.sha256(batch.model_dump_json().encode()).hexdigest()
        with self.store.transaction():
            twin = self.twin(twin_id)
            model = self.model(twin)
            previous = self.store.connection.execute(
                "SELECT digest,result FROM batches WHERE twin_id=? AND key=?",
                (twin_id, batch.idempotency_key),
            ).fetchone()
            if previous:
                if previous[0] != digest:
                    raise ValueError("idempotency key was already used with different content")
                return json.loads(previous[1])  # type: ignore[no-any-return]
            existing = {row["id"]: row for row in self.store.list("observation", twin_id)}
            if len(existing) + len(batch.observations) > 10000:
                raise ValueError("observation history limit reached (10000)")
            inserted = []
            for observation in batch.observations:
                row = observation.model_dump()
                row["id"] = row["id"] or uid()
                if row["id"] in existing:
                    raise ValueError("duplicate observation identifier")
                existing[row["id"]] = row
                time = parse_time(row["timestamp"])
                if time < parse_time(twin["state"]["timestamp"]):
                    raise ValueError("late observation rejected; cannot revise committed history")
                if time > parse_time(now()) + timedelta(seconds=300):
                    raise ValueError("observation is too far in future")
                if row["variable"] != model.state_names[0]:
                    raise ValueError("unsupported observable variable")
                row["canonical_value"], row["canonical_uncertainty"] = self.convert(
                    row["value"], row["uncertainty"], row["unit"], model.observation_unit
                )
                row["quality_decision"] = row["quality"]
                if (
                    model.id == "thermal"
                    and row["canonical_value"] is not None
                    and row["canonical_value"] < 0
                ):
                    row["quality_decision"] = "OUT_OF_RANGE"
                row.update(twin_id=twin_id, ingested_at=now(), measurement_time=time.isoformat())
                self.store.put("observation", row, twin_id)
                self.store.put(
                    "provenance",
                    {
                        "id": uid(),
                        "observation_id": row["id"],
                        "original": observation.model_dump(),
                        "ingested_at": row["ingested_at"],
                    },
                    twin_id,
                )
                inserted.append(row["id"])
            result = {"accepted": len(inserted), "observation_ids": inserted}
            self.store.connection.execute(
                "INSERT INTO batches VALUES(?,?,?,?)",
                (twin_id, batch.idempotency_key, digest, json.dumps(result)),
            )
            self.event(twin_id, "ingested", twin["state"]["id"], None, {"observation_ids": inserted})
            return result

    @staticmethod
    def convert(
        value: float | None, uncertainty: float, unit: str, target: str
    ) -> tuple[float | None, float]:
        return (
            None if value is None else convert(value, unit, target),
            convert_uncertainty(uncertainty, unit, target),
        )

    def step(
        self,
        model: Any,
        prior: dict[str, Any],
        timestamp: str,
        request: dict[str, Any],
        observation: dict[str, Any] | None,
    ) -> dict[str, Any]:
        dt = (parse_time(timestamp) - parse_time(prior["timestamp"])).total_seconds()
        if dt < 0 or dt > 86400:
            raise ValueError("estimation interval must be between zero and one day")
        if dt == 0:
            F = np.eye(model.dimension)
            H = model.matrices(1.0)[2]
            predicted = np.asarray(prior["state"])
        else:
            F, _, H = model.matrices(dt)
            predicted = model.predict_state(np.asarray(prior["state"]), dt, request["input_value"])
        eligible = observation is not None and observation["quality_decision"] in ("VALID", "SUSPECT")
        z = (
            None
            if observation is None or not eligible or observation["canonical_value"] is None
            else [observation["canonical_value"]]
        )
        R = None if observation is None else [[observation["canonical_uncertainty"] ** 2]]
        result = kalman_step(
            prior["state"],
            prior["covariance"],
            F,
            np.eye(model.dimension) * request["process_noise"] * dt,
            H,
            z=z,
            R=R,
            predicted_state=predicted,
            gate=request["gate"],
        )
        result.update(prior_state=prior["state"], predicted_state=predicted.tolist())
        result.update(
            id=uid(),
            timestamp=timestamp,
            model_version=model.version,
            prior_state_id=prior["id"],
            observation_ids=[] if observation is None else [observation["id"]],
            method="linear Kalman (Joseph)",
        )
        return result

    def estimate(self, twin_id: str, request: Estimate) -> dict[str, Any]:
        with self.store.transaction():
            twin = self.twin(twin_id)
            model = self.model(twin)
            history = self.store.list("state", twin_id)
            used = {oid for state in history for oid in state["observation_ids"]}
            pending = sorted(
                (o for o in self.store.list("observation", twin_id) if o["id"] not in used),
                key=lambda o: (o["measurement_time"], o["id"]),
            )
            if len(history) + max(1, len(pending)) > 10000:
                raise ValueError("state history limit reached")
            if request.timestamp:
                target = parse_time(request.timestamp)
                if target > parse_time(now()) + timedelta(seconds=300):
                    raise ValueError("estimate target is too far in future")
                pending = [o for o in pending if parse_time(o["measurement_time"]) <= target]
            else:
                target = None
            prior: dict[str, Any] = twin["state"]
            operations: list[tuple[str, dict[str, Any] | None]] = [
                (o["measurement_time"], o) for o in pending
            ]
            if (
                target is not None
                and target > parse_time(prior["timestamp"])
                and (not operations or target > parse_time(operations[-1][0]))
            ):
                operations.append((target.isoformat(), None))
            if not operations:
                if target is not None and target < parse_time(prior["timestamp"]):
                    raise ValueError("estimate cannot move backwards")
                return prior
            for timestamp, observation in operations:
                result = self.step(model, prior, timestamp, request.model_dump(), observation)
                self.store.put("state", result, twin_id)
                self.event(
                    twin_id,
                    "estimated",
                    prior["id"],
                    result["id"],
                    {"request": request.model_dump(), "observation": observation, "timestamp": timestamp},
                )
                prior = result
            return prior

    def predict(self, twin_id: str, request: Predict) -> dict[str, Any]:
        if request.steps * request.dt > 86400:
            raise ValueError("forecast duration limit is one day")
        with self.store.transaction():
            twin = self.twin(twin_id)
            if self.store.count("prediction", twin_id) >= 1000:
                raise ValueError("prediction count limit reached")
            model = self.model(twin)
            prior: dict[str, Any] = twin["state"]
            points = []
            for _ in range(request.steps):
                timestamp = (parse_time(prior["timestamp"]) + timedelta(seconds=request.dt)).isoformat()
                result = self.step(model, prior, timestamp, {**request.model_dump(), "gate": 9.0}, None)
                result["predicted_observation"] = (
                    model.matrices(request.dt)[2] @ np.array(result["state"])
                ).tolist()
                points.append(result)
                prior = result
            prediction = {
                "id": uid(),
                "timestamp": now(),
                "model_version": model.version,
                "prior_state_id": twin["state"]["id"],
                "horizon": request.steps * request.dt,
                "points": points,
                "provenance": {"request": request.model_dump()},
            }
            self.store.put("prediction", prediction, twin_id)
            return prediction

    def replay(self, twin_id: str, tolerance: float) -> dict[str, Any]:
        with self.store.transaction():
            twin = self.twin(twin_id)
            if self.store.count("replay", twin_id) >= 100:
                raise ValueError("replay session limit reached (100)")
            model = self.model(twin)
            states = self.store.list("state", twin_id)
            events = self.store.list("event", twin_id)
            if len(events) > 30000:
                raise ValueError("replay length limit exceeded")
            prior = states[0]
            by_id = {state["id"]: state for state in states}
            replayed = [prior]
            matched = True
            if prior["model_version"] != model.version or prior["prior_state_id"] is not None:
                raise ValueError("initial state metadata does not match pinned history")
            if len(states) != 1 + sum(event["type"] == "estimated" for event in events):
                raise ValueError("state history does not match estimated event count")
            for index, event in enumerate(events, 1):
                if event["sequence"] != index:
                    raise ValueError("event sequence corrupted")
                if event["type"] != "estimated":
                    continue
                payload = event["payload"]
                if event["prior_state_id"] != prior["id"]:
                    raise ValueError("replay event prior-state chain is corrupted")
                result = self.step(
                    model, prior, payload["timestamp"], payload["request"], payload["observation"]
                )
                expected = by_id[event["new_state_id"]]
                for key in ("timestamp", "model_version", "prior_state_id", "observation_ids"):
                    matched = matched and result[key] == expected.get(key)
                matched = matched and bool(
                    np.allclose(result["state"], expected["state"], rtol=0, atol=tolerance)
                )
                matched = matched and bool(
                    np.allclose(result["covariance"], expected["covariance"], rtol=0, atol=tolerance)
                )
                result["id"] = expected["id"]
                replayed.append(result)
                prior = result
            replay = {
                "id": uid(),
                "matched": matched,
                "states": replayed,
                "model_version": model.version,
                "tolerance": tolerance,
                "timestamp": now(),
                "event_count": len(events),
                "status": "complete",
            }
            self.store.put("replay", {k: v for k, v in replay.items() if k != "states"}, twin_id)
            return replay

    def diagnostics(self, twin_id: str) -> dict[str, Any]:
        self.twin(twin_id)
        residuals = []
        for state in self.store.list("state", twin_id):
            innovation = state.get("innovation")
            if innovation is not None and len(innovation):
                residual = float(innovation[0])
                S = state.get("innovation_covariance")
                normalized = residual / np.sqrt(S[0][0]) if S and S[0][0] > 0 else None
                residuals.append(
                    {
                        "timestamp": state["timestamp"],
                        "residual": residual,
                        "normalized_residual": normalized,
                        "gated": state.get("gated", False),
                    }
                )
        values = np.array([r["residual"] for r in residuals])
        return {
            "count": len(values),
            "rmse": float(np.sqrt(np.mean(values**2))) if len(values) else None,
            "mae": float(np.mean(abs(values))) if len(values) else None,
            "bias": float(np.mean(values)) if len(values) else None,
            "residuals": residuals,
            "dataset": "all persisted innovations including gated measurements",
            "interpretation": "model discrepancy; not experimental validation or failure diagnosis",
        }
