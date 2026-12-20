# Public API

Default URL: `http://127.0.0.1:8000`. Interactive typed schemas: `/docs`;
machine-readable OpenAPI: `/openapi.json`. All POST bodies reject unknown
fields. Failures have a `detail` field; validation errors are 422, unknown
resources 404, storage identifier conflicts 409 and oversized bodies 413.

| Method | Path | Behavior |
| --- | --- | --- |
| GET | /health, /version | Local readiness and version |
| GET | /models, /models/{id} | Trusted versioned model metadata |
| POST | /twins | Create asset, initial state, covariance and pinned twin (201) |
| GET | /twins, /twins/{id} | List twins or retrieve current twin |
| POST | /twins/{id}/observations | Atomic JSON batch ingestion |
| POST | /twins/{id}/observations/csv | CSV ingestion with Idempotency-Key header |
| GET | /twins/{id}/observations | Original/canonical observation ledger |
| POST | /twins/{id}/estimate | Assimilate pending data, optional prediction-only target |
| GET | /twins/{id}/state | Latest persisted posterior |
| POST | /twins/{id}/predict | Persist bounded forecast without changing posterior |
| GET | /twins/{id}/predictions | Persisted forecast records |
| GET | /twins/{id}/history | Persisted state records |
| GET | /twins/{id}/events | Append-only state-change events |
| POST | /twins/{id}/replay | Reconstruct and compare numerical history |
| GET | /twins/{id}/diagnostics | Innovations and aggregate residual metrics |

List endpoints accept `limit` and `offset`. Histories and observations default
to 1000 items; fetch subsequent pages explicitly. See OpenAPI for exact bounds.

```json
{"name":"Thermal rig","model_id":"thermal","initial_state":[300.0],"initial_covariance":1.0,"initial_timestamp":"2025-01-01T00:00:00Z"}
```

```json
{"idempotency_key":"batch-1","observations":[{"id":"sensor-1","source":"synthetic","variable":"temperature","value":299.0,"unit":"K","timestamp":"2025-01-01T00:00:01Z","uncertainty":0.2,"quality":"VALID","provenance":{"fixture":"documented example"}}]}
```

An estimate body may be `{}` or contain `input_value`, `process_noise`,
`gate` and `timestamp`. Forecast body: `{"steps":20,"dt":1.0,"input_value":0.0}`.
Replay body: `{}` or `{"tolerance":1e-10}`. Initial covariance is a scalar
isotropic variance or a full state covariance matrix; observation uncertainty
is a standard deviation. These quantities are deliberately different.

The Python SDK provides `uedtp.sdk.Client`: `create_twin`, `ingest`, `estimate`,
`predict`, `replay`, `get`, `post`, and `close`. SDK calls use the same public
contracts and raise HTTP errors on rejected data. Close the client after use.
