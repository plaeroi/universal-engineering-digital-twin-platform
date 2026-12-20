"""Local ASGI API. Run: uvicorn uedtp.api:app --host 127.0.0.1."""

import csv
import io
import json
import os
import sqlite3
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import __version__
from .contracts import Batch, Estimate, Predict, Replay, TwinCreate
from .models import MODELS
from .persistence import Store
from .service import Service

MAX_BYTES = 1_048_576
FRONTEND_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]


def create_app(database: str | None = None) -> FastAPI:
    app = FastAPI(title="UEDTP", version=__version__)
    service = Service(Store(database or os.environ.get("UEDTP_DB", "uedtp.sqlite3")))
    app.state.service = service
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "[::1]", "testserver"]
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=FRONTEND_ORIGINS,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "Idempotency-Key"],
    )

    @app.middleware("http")
    async def bounded(request: Request, call_next: Any) -> Any:
        origin = request.headers.get("origin")
        same_origin = f"{request.url.scheme}://{request.headers.get('host', '')}"
        if origin and origin not in FRONTEND_ORIGINS and origin != same_origin:
            return JSONResponse(status_code=403, content={"detail": "untrusted browser origin"})
        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > MAX_BYTES:
                return JSONResponse(status_code=413, content={"detail": "request size limit is 1 MiB"})
        request._body = bytes(body)
        if "application/json" in request.headers.get("content-type", "") and body:
            try:
                data = json.loads(
                    body, parse_constant=lambda value: (_ for _ in ()).throw(ValueError("non-finite number"))
                )
                stack = [(data, 0)]
                while stack:
                    value, depth = stack.pop()
                    if depth > 12:
                        return JSONResponse(
                            status_code=422, content={"detail": "JSON nesting limit exceeded"}
                        )
                    if isinstance(value, dict):
                        stack.extend((child, depth + 1) for child in value.values())
                    elif isinstance(value, list):
                        stack.extend((child, depth + 1) for child in value)
            except (ValueError, RecursionError, UnicodeError):
                return JSONResponse(status_code=422, content={"detail": "invalid JSON"})
        return await call_next(request)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "detail": [
                    {"type": error["type"], "loc": list(error["loc"]), "msg": error["msg"]}
                    for error in exc.errors()
                ]
            },
        )

    @app.exception_handler(KeyError)
    async def missing(request: Request, exc: KeyError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": "resource not found"})

    @app.exception_handler(ValueError)
    async def invalid(request: Request, exc: ValueError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    @app.exception_handler(sqlite3.IntegrityError)
    async def conflict(request: Request, exc: sqlite3.IntegrityError) -> JSONResponse:
        return JSONResponse(status_code=409, content={"detail": "resource conflict"})

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "mode": "local synthetic engineering"}

    @app.get("/version")
    def version() -> dict[str, str]:
        return {"version": __version__, "schema_version": "1"}

    @app.get("/models")
    def models() -> list[dict[str, Any]]:
        return [
            {
                **m,
                "name": {"thermal": "Thermal system", "oscillator": "Mass-spring-damper", "rc": "RC circuit"}[
                    m["id"]
                ],
                "defaults": m["parameters"],
                "description": "Synthetic exact linear model",
            }
            for m in MODELS
        ]

    @app.get("/models/{identifier}")
    def model(identifier: str) -> dict[str, Any]:
        return next((m for m in models() if m["id"] == identifier), None) or missing_sync()

    @app.post("/twins", status_code=201)
    def create(body: TwinCreate) -> dict[str, Any]:
        return service.create(body)

    @app.get("/twins")
    def twins(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> list[dict[str, Any]]:
        return [service.twin(t["id"]) for t in service.store.list("twin")[offset : offset + limit]]

    @app.get("/twins/{identifier}")
    def twin(identifier: str) -> dict[str, Any]:
        return service.twin(identifier)

    @app.get("/twins/{identifier}/state")
    def state(identifier: str) -> dict[str, Any]:
        return service.twin(identifier)["state"]  # type: ignore[no-any-return]

    @app.post("/twins/{identifier}/observations")
    def ingest(identifier: str, body: Batch) -> dict[str, Any]:
        return service.ingest(identifier, body)

    @app.post("/twins/{identifier}/observations/csv")
    async def ingest_csv(identifier: str, request: Request) -> dict[str, Any]:
        text = (await request.body()).decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
        allowed = {"id", "source", "variable", "value", "unit", "timestamp", "uncertainty", "quality"}
        required = {"source", "variable", "value", "unit", "timestamp", "uncertainty"}
        if (
            not reader.fieldnames
            or set(reader.fieldnames) - allowed
            or not required.issubset(reader.fieldnames)
            or len(set(reader.fieldnames)) != len(reader.fieldnames)
        ):
            raise ValueError("unsupported CSV columns")
        observations: list[dict[str, Any]] = []
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError("ragged CSV row")
            if len(observations) >= 1000:
                raise ValueError("CSV row limit exceeded")
            item: dict[str, Any] = {key: value for key, value in row.items() if value != ""}
            item["value"] = None if row.get("value", "") == "" else float(row["value"])
            item["uncertainty"] = float(row["uncertainty"])
            observations.append(item)
        try:
            batch = Batch.model_validate(
                {"observations": observations, "idempotency_key": request.headers.get("Idempotency-Key", "")}
            )
        except ValidationError as exc:
            raise ValueError("invalid CSV observation contract") from exc
        return service.ingest(identifier, batch)

    @app.get("/twins/{identifier}/observations")
    def observations(
        identifier: str, limit: int = Query(1000, ge=1, le=1000), offset: int = Query(0, ge=0)
    ) -> list[dict[str, Any]]:
        service.twin(identifier)
        return service.store.list("observation", identifier)[offset : offset + limit]

    @app.post("/twins/{identifier}/estimate")
    def estimate(identifier: str, body: Estimate) -> dict[str, Any]:
        return service.estimate(identifier, body)

    @app.post("/twins/{identifier}/predict")
    def predict(identifier: str, body: Predict) -> dict[str, Any]:
        return service.predict(identifier, body)

    @app.get("/twins/{identifier}/history")
    def history(
        identifier: str, limit: int = Query(1000, ge=1, le=1000), offset: int = Query(0, ge=0)
    ) -> list[dict[str, Any]]:
        service.twin(identifier)
        return service.store.list("state", identifier)[offset : offset + limit]

    @app.get("/twins/{identifier}/events")
    def events(
        identifier: str, limit: int = Query(1000, ge=1, le=1000), offset: int = Query(0, ge=0)
    ) -> list[dict[str, Any]]:
        service.twin(identifier)
        return service.store.list("event", identifier)[offset : offset + limit]

    @app.get("/twins/{identifier}/predictions")
    def predictions(
        identifier: str, limit: int = Query(100, ge=1, le=100), offset: int = Query(0, ge=0)
    ) -> list[dict[str, Any]]:
        service.twin(identifier)
        return service.store.list("prediction", identifier)[offset : offset + limit]

    @app.post("/twins/{identifier}/replay")
    def replay(identifier: str, body: Replay) -> dict[str, Any]:
        return service.replay(identifier, body.tolerance)

    @app.get("/twins/{identifier}/diagnostics")
    def diagnostics(identifier: str) -> dict[str, Any]:
        return service.diagnostics(identifier)

    return app


def missing_sync() -> Any:
    raise HTTPException(404, "model not found")


app = create_app()
