"""Strict public request contracts; timestamps are normalized only after validation."""

import math
from datetime import UTC, datetime
from typing import Annotated, Literal, NewType

from pydantic import BaseModel, ConfigDict, Field, field_validator

TwinID = NewType("TwinID", str)
AssetID = NewType("AssetID", str)
ModelID = NewType("ModelID", str)
ObservationID = NewType("ObservationID", str)
StateEstimateID = NewType("StateEstimateID", str)
PredictionID = NewType("PredictionID", str)
ReplaySessionID = NewType("ReplaySessionID", str)

Finite = Annotated[float, Field(allow_inf_nan=False)]
Identifier = Annotated[str, Field(min_length=1, max_length=100, pattern=r"^[A-Za-z0-9_.:-]+$")]


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class TwinCreate(Request):
    name: Annotated[str, Field(min_length=1, max_length=120)]
    model_id: Identifier
    parameters: dict[str, Finite] = Field(default_factory=dict)
    initial_state: list[Finite] | None = None
    initial_covariance: Finite | list[list[Finite]] = 1.0
    timestamp: str | None = None
    initial_timestamp: str | None = None


class Observation(Request):
    id: Identifier | None = None
    source: Identifier
    variable: Identifier
    value: Finite | None
    unit: Annotated[str, Field(min_length=1, max_length=30)]
    timestamp: str
    uncertainty: Annotated[float, Field(gt=0, le=1e12, allow_inf_nan=False)]
    quality: Literal["VALID", "SUSPECT", "MISSING", "REJECTED", "OUT_OF_RANGE", "UNSUPPORTED"] = "VALID"
    provenance: dict[str, str] = Field(default_factory=dict, max_length=20)

    @field_validator("timestamp")
    @classmethod
    def aware(cls, value: str) -> str:
        parse_time(value)
        return value


class Batch(Request):
    observations: list[Observation] = Field(min_length=1, max_length=1000)
    idempotency_key: Identifier


class Estimate(Request):
    timestamp: str | None = None
    input_value: Finite = 0.0
    process_noise: Annotated[float, Field(ge=0, le=1e6, allow_inf_nan=False)] = 0.001
    gate: Annotated[float, Field(gt=0, le=1e6, allow_inf_nan=False)] = 9.0


class Predict(Request):
    steps: Annotated[int, Field(ge=1, le=1000)] = 20
    dt: Annotated[float, Field(ge=1e-6, le=3600, allow_inf_nan=False)] = 1.0
    input_value: Finite = 0.0
    process_noise: Annotated[float, Field(ge=0, le=1e6, allow_inf_nan=False)] = 0.001

    @field_validator("dt")
    @classmethod
    def timestamp_resolution(cls, value: float) -> float:
        if not math.isclose(value * 1e6, round(value * 1e6), rel_tol=0, abs_tol=1e-5):
            raise ValueError("dt must be a whole number of microseconds")
        return value


class Replay(Request):
    tolerance: Annotated[float, Field(gt=0, le=1e-5, allow_inf_nan=False)] = 1e-10


def parse_time(value: str) -> datetime:
    result = datetime.fromisoformat(value)
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError("timestamp must include a timezone")
    try:
        return result.astimezone(UTC)
    except OverflowError as exc:
        raise ValueError("timestamp lies outside the supported UTC range") from exc


def now() -> str:
    return datetime.now(UTC).isoformat()
