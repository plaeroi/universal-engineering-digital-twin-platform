"""Trusted, exact piecewise-constant-input synthetic engineering models."""

import math
from dataclasses import dataclass
from typing import Any

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.linalg import expm

Array = NDArray[np.float64]
DEFAULTS = {
    "thermal": {"ambient": 293.15, "tau": 10.0},
    "oscillator": {"mass": 1.0, "damping": 0.2, "stiffness": 4.0},
    "rc": {"resistance": 1000.0, "capacitance": 0.001},
}


@dataclass(frozen=True)
class Model:
    id: str
    parameters: dict[str, float]
    version: str = "1.0.0"

    @property
    def state_names(self) -> list[str]:
        return {"thermal": ["temperature"], "oscillator": ["position", "velocity"], "rc": ["voltage"]}[
            self.id
        ]

    @property
    def units(self) -> list[str]:
        return {"thermal": ["K"], "oscillator": ["m", "m/s"], "rc": ["V"]}[self.id]

    @property
    def observation_unit(self) -> str:
        return self.units[0]

    @property
    def dimension(self) -> int:
        return len(self.units)

    def matrices(self, dt: float) -> tuple[Array, Array, Array]:
        if not math.isfinite(dt) or not 0 < dt <= 86400:
            raise ValueError("dt must be finite, positive and at most 86400 seconds")
        p = self.parameters
        if self.id == "thermal":
            decay = math.exp(-dt / p["tau"])
            return np.array([[decay]]), np.array([[p["tau"] * -math.expm1(-dt / p["tau"])]]), np.ones((1, 1))
        if self.id == "rc":
            exponent = -dt / (p["resistance"] * p["capacitance"])
            return np.array([[math.exp(exponent)]]), np.array([[-math.expm1(exponent)]]), np.ones((1, 1))
        # Augmented matrix exponential computes the input integral even for k=0.
        augmented = np.array(
            [
                [0.0, 1.0, 0.0],
                [-p["stiffness"] / p["mass"], -p["damping"] / p["mass"], 1 / p["mass"]],
                [0.0, 0.0, 0.0],
            ]
        )
        discrete = np.asarray(expm(augmented * dt), dtype=np.float64)
        return discrete[:2, :2], discrete[:2, 2:3], np.array([[1.0, 0.0]])

    def offset(self, dt: float) -> Array:
        self.matrices(dt)
        return (
            np.array([-math.expm1(-dt / self.parameters["tau"]) * self.parameters["ambient"]])
            if self.id == "thermal"
            else np.zeros(self.dimension)
        )

    def validate_state(self, state: ArrayLike) -> Array:
        result = np.asarray(state, dtype=np.float64)
        if result.shape != (self.dimension,) or not np.all(np.isfinite(result)):
            raise ValueError("state must be finite and match model dimension")
        if self.id == "thermal" and result[0] < 0:
            raise ValueError("absolute temperature cannot be negative")
        return result

    def predict_state(self, state: ArrayLike, dt: float, input_value: float = 0.0) -> Array:
        if not math.isfinite(input_value):
            raise ValueError("input must be finite")
        f, b, _ = self.matrices(dt)
        return self.validate_state(f @ self.validate_state(state) + b[:, 0] * input_value + self.offset(dt))

    def predict_observation(self, state: ArrayLike) -> Array:
        return self.validate_state(state)[:1].copy()

    def simulate_trajectory(
        self, state: ArrayLike, dt: float, steps: int, input_value: float = 0.0
    ) -> list[Array]:
        if isinstance(steps, bool) or not isinstance(steps, int) or not 0 <= steps <= 10000:
            raise ValueError("steps must be an integer in [0, 10000]")
        self.matrices(dt)
        result = [self.validate_state(state).copy()]
        for _ in range(steps):
            result.append(self.predict_state(result[-1], dt, input_value))
        return result


def validate_model_parameters(model_id: str, parameters: dict[str, float] | None = None) -> dict[str, float]:
    if model_id not in DEFAULTS:
        raise ValueError("unknown trusted model")
    result = DEFAULTS[model_id].copy()
    for key, value in (parameters or {}).items():
        if key not in result or isinstance(value, bool) or not math.isfinite(value):
            raise ValueError("unknown or non-finite model parameter")
        minimum = 0 if key in {"ambient", "damping", "stiffness"} else 1e-9
        if not minimum <= value <= 1e9:
            raise ValueError("model parameter outside supported bounds")
        result[key] = float(value)
    return result


def get_model(model_id: str, parameters: dict[str, float] | None = None) -> Model:
    return Model(model_id, validate_model_parameters(model_id, parameters))


MODELS: list[dict[str, Any]] = [
    {
        "id": key,
        "version": "1.0.0",
        "state_names": get_model(key).state_names,
        "units": get_model(key).units,
        "observation_unit": get_model(key).observation_unit,
        "dimension": get_model(key).dimension,
        "input_dimension": 1,
        "observation_dimension": 1,
        "parameters": value,
        "parameter_schema": {
            name: {"minimum": 0 if name in {"ambient", "damping", "stiffness"} else 1e-9, "maximum": 1e9}
            for name in value
        },
        "supported_estimators": ["linear_kalman"],
        "numerical_limits": {"max_dt": 86400, "max_steps": 10000},
        "input_unit": {"thermal": "K/s", "oscillator": "N", "rc": "V"}[key],
    }
    for key, value in DEFAULTS.items()
]
