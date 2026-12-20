# Architecture

`models.py` contains a trusted versioned model registry and exact transitions.
`estimation.py` provides dimension/PSD validation and a Joseph-form Kalman
update. `units.py` declares supported conversions. `contracts.py` validates
untrusted requests. `service.py` owns twin synchronization, ingestion,
assimilation, forecasts, residuals and deterministic replay. `persistence.py`
owns SQLite transactions and migration version 1. `api.py` exposes FastAPI;
`sdk.py` is a typed HTTP client. React consumes the same public API.

The local ASGI process serializes writes using an RLock and BEGIN IMMEDIATE.
Events and state records retain the observation and estimation configuration
needed to reproduce each transition. Twin display names are never primary
keys. Every twin pins a trusted model ID, version and parameter snapshot.

The system is independent of the other engineering ecosystem projects. Their
future adapter boundaries appear in [integration roadmap](integration-roadmap.md).
There is no dynamic Python registration, uploaded solver execution, network
sensor synchronization, nonlinear filter or distributed ownership protocol.
