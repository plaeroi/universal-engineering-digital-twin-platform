# Local API Host and Origin boundary

The API previously accepted a state-changing request with an arbitrary Host or Origin, including text/plain CSV ingestion. It now constrains Host to the supported local names and rejects untrusted browser origins before parsing/processing the request. The configured localhost/127.0.0.1 frontend origins and same-origin requests remain supported; origin-free local SDK requests remain supported.

Regressions verify rejected requests create no twins/observations and that local frontend/SDK calls still work. In-memory/disposable databases are used in tests. This is local browser-boundary hardening, not authentication for remote multi-user deployment.

Validation includes before/after regressions, full backend tests, lint/type checks, frontend tests/build, and the existing real application browser flow (creation, ingestion, estimation, forecast, diagnostics, replay and persistence). Demonstration observations are explicitly synthetic; they do not establish sensor or physical validation.
