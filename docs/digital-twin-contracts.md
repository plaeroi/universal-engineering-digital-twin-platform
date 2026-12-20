# Digital twin contracts

Identifiers have distinct Python NewType declarations for TwinID, AssetID,
ModelID, ObservationID, StateEstimateID, PredictionID and ReplaySessionID.
Persisted UUID identities are independent of names; trusted models use stable
registry keys and separate versions. Caller observation and idempotency IDs
are bounded strings restricted to letters, digits, underscore, dot, colon and
hyphen. Schema version is 1; package version is 0.1.0; model version is 1.0.0.

An asset declares its identity, name, synthetic domain, description, state and
observable descriptors, canonical units, model association and creation time.
Each state descriptor names a float64 variable, unit, applicable bounds,
description, initial value, initial uncertainty and direct-observation status.
Current v0.1 observers measure only the first state variable; oscillator
velocity is inferred through the transition and covariance.

Observation records retain original unit/value/timestamp/quality/provenance,
canonical value and standard deviation, normalized measurement time, ingestion
time and a separate quality decision. Null is missing, never numeric zero.

State records contain vector, covariance, method, timestamp, pinned version,
prior and observation references, innovation, innovation covariance, NIS,
gain, gating/missing status, prior/predicted state and numerical warnings.
Initial records carry initial conditions and have no measurement diagnostics.

Forecast records carry a prediction ID, creation timestamp, horizon, model
version, prior reference, configuration provenance and predicted state/observation
points with covariance. Events carry sequence, timestamps, twin and state
references and operation payload/provenance. Replay records retain numerical
comparison metadata and never mutate the live posterior.

Supported conversion families: K/degC/C/°C, m/cm/mm, m/s, V/mV. Unknown units
and cross-dimensional conversions fail. Temperature offsets apply to values,
never to standard deviations. The model forcing units are K/s, N and V.
