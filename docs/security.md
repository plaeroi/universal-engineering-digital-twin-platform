# Security and resource boundaries

The threat model is untrusted local HTTP/CSV input. The application is an
unauthenticated localhost research tool; run with `--host 127.0.0.1` and a
single worker. Do not forward the port or bind to a network interface without
adding authentication and a deployment security review. Browser CORS allows
only localhost and 127.0.0.1 on port 5173. CORS is not authentication.

Only compiled-in trusted model keys execute. There is no eval, pickle,
dynamic import path, shell execution, file upload destination or API-supplied
database path. SQL uses bound values. Error responses do not expose internal
tracebacks or configured filesystem paths. The local database is not encrypted;
the operating system must protect files and backups.

| Resource | Bound |
| --- | --- |
| HTTP request body / CSV | 1 MiB |
| JSON nesting | 12 levels |
| Twins | 100 |
| Observation batch | 1000 |
| Observations per twin | 10000 |
| State history per twin | 10000 |
| Forecast points | 1000 per request |
| Forecast time step | 1 microsecond to 3600 s, whole microseconds |
| Forecast horizon | 86400 s |
| Prediction records | 1000 per twin |
| Replay sessions | 100 per twin |
| Replay events | 30000 |
| Numerical covariance dimension | 16 (trusted models use 1 or 2) |
| Model transition time step | >0 to 86400 s |
| Direct trajectory steps | 10000 |

Limits reject work; they do not silently evict provenance. JSON is checked
before model allocation and nonstandard NaN/Infinity constants are rejected.
CSV headers, row shape and numerical values are validated; formula text in
numeric cells fails parsing. No spreadsheet CSV export is provided.

Tests cover malformed/nested/oversized input, nonfinite values, unknown fields,
path-like identifiers, bad covariance, unknown model keys, duplicate ingestion,
rollback, late timestamps, invalid CSV, CORS and excessive horizons. This is
a bounded local prototype, not a penetration-test or security certification.
