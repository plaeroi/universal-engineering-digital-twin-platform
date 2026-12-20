# Testing and evidence

Scientific tests compare thermal and RC states to independent exponential
solutions and oscillator state/energy to sinusoidal free response. A free-mass
forced case exercises the zero-stiffness transition. Kalman tests include a
hand-calculated scalar reference, covariance PSD/symmetry, singular and poorly
conditioned innovations, gating, missing data and same-time observation-order
invariance under independent noise.

Twelve seeded random-walk runs measure bias, innovation mean, NIS and normalized
estimation error after burn-in. These are controlled statistical fixtures,
not validation against physical equipment. Their assumptions and measured
numbers appear in [uncertainty](uncertainty.md).

Backend tests exercise persisted lifecycle and restart, transaction rollback,
idempotency, model version isolation, immutable events, JSON/CSV ingestion,
timestamps, resource limits and adversarial input. Independent acceptance probes
exercise all three models through the public API, unit conversion, missing data,
forecasts and replay. Frontend tests cover components, API failures, data mapping,
model selection, ingestion and replay controls.

See [verification report](verification-report.md) for actual totals, tool output,
real browser results, packaging/install evidence and remaining coverage gaps.
Do not treat an unavailable browser/runtime or unexecuted check as a pass.
