# UEDTP v0.1.0 — final local engineering report

Date: 2026-12-14 (Asia/Calcutta). Outcome: a working local synthetic engineering
application, with the checks below executed. This evidence does not establish
experimental validity, industrial certification or distributed reliability.

| # | Requested report item | Result |
| --- | --- | --- |
| 1 | Repository | `<HOME>\OneDrive\Documents\GitHub\UNIVERSAL ENGINEERING DIGITAL TWIN PLATFORM` |
| 2 | Branch | `implementation/uedtp-v0.1.0` |
| 3 | Local checkpoints | `54f2c83` scientific core; `555c0e0` transactional backend; `d522540` frontend/browser evidence. The final packaging/documentation checkpoint follows these; its hash is in the final delivery message and `git log -1`. |
| 4 | Package version | Python `uedtp` 0.1.0; frontend 0.1.0; schema 1; models 1.0.0 |
| 5 | Python | CPython 3.14.3, Windows x64 |
| 6 | Node | Node 24.24.0; npm 11.21.3 |
| 7 | Backend architecture | Trusted model registry → linear estimation → transactional SQLite service → typed FastAPI boundary; public Python HTTP SDK. [Architecture](architecture.md). |
| 8 | Frontend architecture | React 19, TypeScript, Vite 7, Recharts, accessible local UI; typed HTTP/pagination service and independent synthetic generator. Source formatted with Prettier. [Frontend](frontend.md). |
| 9 | Model contracts | Stable IDs, pinned versions, parameter ranges, state/input/observation dimensions, units, supported estimator and numerical limits. Assets retain state descriptors; requests reject unknown fields. [Contracts](digital-twin-contracts.md). |
| 10 | Synthetic models | First-order thermal, mass-spring-damper, electrical RC. Exact piecewise-constant transitions; oscillator uses augmented matrix exponential. [Models](mathematical-models.md). |
| 11 | Kalman methods | `x-=F x+Bu+offset`, `P-=F P Fᵀ+Q`, `y=z-Hx-`, `S=H P- Hᵀ+R`, linear solves for K/NIS, Joseph posterior covariance. No explicit inverse. [Filter](kalman-filter.md). |
| 12 | Covariance validation | Finite entries, dimensions ≤16, symmetry and PSD with floating-point tolerance; singular/ill-conditioned innovation rejection; prediction-only missing data. Invalid covariance tested. |
| 13 | Ingestion | Atomic JSON batches, bounded CSV, finite seeded synthetic streams, content-digest idempotency, duplicate-ID rejection, explicit quality decisions and original provenance. [Ingestion](observation-ingestion.md). |
| 14 | Time | Aware ISO timestamps, original text preserved, normalized UTC ordering, separate ingestion time; explicit late-data rejection and future allowance. Whole-microsecond forecast steps; UTC overflow validation. [Time](time-semantics.md). |
| 15 | Database | Migration 1, `records` typed JSON, `batches` idempotency, `migrations`; indexed twin histories; asset/model/observation/state/prediction/event/replay/provenance kinds. [Persistence](persistence.md). |
| 16 | Transactions | BEGIN IMMEDIATE and local RLock; batch/state/event writes commit together or roll back. Unique constraints and immutable-event triggers. Single application owner. |
| 17 | Replay | Recompute pinned model from initial state and ordered estimation events; compare state, covariance, timestamp, version and state/observation references; verify sequence and chain. Interrupted replay rolls back and restarts. [Replay](replay.md). |
| 18 | Prediction | Bounded, fixed-input propagation from posterior; state and predicted observation, covariance and provenance persisted; live posterior unchanged. |
| 19 | Residuals | Signed/normalized innovations, NIS and gating records; RMSE, MAE and bias over the explicitly declared persisted innovation dataset, including gated data. No failure diagnosis inferred. |
| 20 | API | Health/version, model registry, twins, JSON/CSV observations, estimate/state, predict/predictions, history/events, replay and diagnostics. All functional; [endpoint table](api.md) and `/docs`. |
| 21 | Frontend panels | Overview, Twin Registry, Twin Workspace, State Estimation, Predictions, Observations, Historical Replay, Diagnostics, Model Library, Settings. |
| 22 | Visualizations | Canonical-unit observed/estimated/forecast charts, marginal ±1.96σ bands, innovation chart, covariance matrix, prior/predicted/posterior values, persisted replay controls and state-derived thermal/oscillator/RC SVG schematics. |
| 23 | Independent fixtures | Analytical thermal/RC exponentials; sinusoidal oscillator and energy preservation; constant-force free mass; scalar hand Kalman reference; PSD/symmetry/order/unit metamorphic tests. |
| 24 | Statistics | 12 seeds, 3,588 retained random-walk samples: bias 0.0061032; innovation mean −0.0135343; mean NIS 0.9933265; mean NEES 0.9457655; RMSE 0.2784497. Assumptions below. |
| 25 | Security | Localhost commands, narrow CORS, strict schemas, bounded bodies/nesting, sanitized validation errors, trusted models only, parameterized SQL. No API eval/pickle/shell/dynamic user modules. [Security](security.md). |
| 26 | Limits | 100 twins; batches 1000; observations/states 10000 each per twin; forecast 1000 points/one day; prediction records 1000; replay sessions 100/events 30000; 1 MiB requests; nesting 12. Quotas checked before numerical work. |
| 27 | Backend tests | **54 passed**: 32 scientific, 7 backend lifecycle/security, 15 independent acceptance/security/recovery probes. Latest full run 8.52 s. One upstream TestClient/httpx deprecation warning; no failures. |
| 28 | Frontend tests | **12 passed**, 2 files, Vitest 5.1.2. Components, model selection, API errors, ingestion, forecast/replay, canonical charts, strict provenance, CSV, pagination, stale-response protection. |
| 29 | Real end-to-end | **Passed** in headless Chromium against real localhost FastAPI and built Vite production assets. Create → 30 observations → estimate → forecast → diagnostics → deterministic replay → reload. Desktop and 390 px responsive layout; no page errors. [Raw evidence](e2e-results.json). |
| 30 | Ruff | **Passed**, backend and Python scripts/examples. Source also formatted with Ruff. |
| 31 | Mypy | **Passed**, strict, all 9 source modules. Project config targets Python 3.11; only the SciPy external compiled import boundary has a missing-stubs override. |
| 32 | TypeScript | **Passed**, `tsc --noEmit`; also enforced by production build. |
| 33 | Python compatibility | Runtime verification **passed on 3.14.3 only**. Python 3.11–3.13 execution **BLOCKED/unexecuted**: no corresponding interpreters installed. Declared syntax floor and static target are 3.11. |
| 34 | Python distributions | **Built** `backend/dist/uedtp-0.1.0-py3-none-any.whl` and `uedtp-0.1.0.tar.gz`, with license, README, package typing marker and scientific/backend tests in sdist. Wheel built from sdist. |
| 35 | Frontend bundle | **Built**, `frontend/dist`; app JS 248.47 kB, charts 482.68 kB, CSS 10.66 kB before compression. Production preview assets loaded in Chromium. |
| 36 | Isolated install | **Passed**: fresh virtual environment outside repository, offline dependency wheelhouse, isolated-mode import, scientific scalar fixture, model call and real ASGI twin creation. [Installation evidence](installation-results.json). |
| 37 | Performance | Actual local medians recorded below and in [raw benchmark JSON](benchmark-results.json); browser timing includes automation overhead. No production scalability claim. |
| 38 | Documentation | README, CHANGELOG, LICENSE, architecture, contracts, models, filter, uncertainty, ingestion, time, persistence, replay, API, frontend, security, scientific limits, integration roadmap, developer guide, testing, preserved specification, plan, evidence and this report. |
| 39 | Scientific limitations | Linear synthetic models, scalar observation channel, fixed parameters, model-dependent Gaussian uncertainty, no physical sensors or experimental verification, no EKF. [Scientific limitations](scientific-limitations.md). |
| 40 | Software limitations | One local owner; no distributed/multiprocess consistency, authentication, realtime streaming, retention/export UI, model upgrades, late-data smoothing or resumable replay checkpoints. Custom parameters/initial covariance available through API/SDK; UI uses defaults. |
| 41 | Verification gaps | Other Python runtimes, browsers/OSs, screen-reader/manual accessibility audit, long-duration/max-storage load, real sensors and industrial cybersecurity/certification remain unverified. Adversarial fixtures are bounded examples, not exhaustive penetration testing. |
| 42 | Working tree | Source, tests, docs and evidence preserved in local checkpoints. Final clean/dirty result is checked after final commit and recorded in the delivery message. Build/dependency/database directories are intentionally ignored. No remotes configured or publication performed. |
| 43 | v0.2 priorities | Multi-runtime CI, browser/accessibility matrix, migration upgrade fixtures, async multichannel observations, parameter uncertainty and independently verified model adapters; authentication before network access, retention/export and validated realtime synchronization. |

## Measured performance

Eight local TestClient samples per API operation, each with a fresh RC twin and
100 observations. These timings include HTTP adapter, serialization, SQLite and
Python work; they are not network throughput or parallel-client measurements.

| Operation | Median ms |
| --- | ---: |
| Twin creation API | 14.45 |
| Ingest 100 observations | 26.20 |
| Estimate 100 observations | 320.26 |
| Forecast 100 points | 66.79 |
| Replay 100 updates | 133.66 |
| Read state API | 13.14 |
| Scalar Kalman update, 1000 samples | 0.939 |
| Browser workspace/chart mount, 31 states, 7 samples | 186.24 |

Browser timing measures navigation, chart mount, two frames and automation
overhead. It is not an isolated renderer microbenchmark. Charts disable animated
transitions. Screenshot: [persisted workspace](screenshots/workspace.png).

## Statistical assumptions and interpretation

The independent scalar random-walk fixture uses Q=0.04, R=0.25, independent
Gaussian process and measurement noise, 350 steps per seed, and discards the
first 51 steps. Gating is effectively disabled for calibration measurements to
avoid selection bias. Means near the expected scalar NIS/NEES value of 1 support
this controlled fixture only; they do not imply calibrated physical uncertainty.
The three engineering models have separate analytical fixtures. API process
noise uses the declared approximation `Q = process_noise × dt × I`, not an exact
continuous-noise discretization for every model.

## Reproduction

Follow the root README for setup, tests and builds. With the API running,
`python examples/workflow.py` executes SDK ingestion, retry idempotency, missing
data, outliers, forecast, diagnostics and replay for all three models.
`python examples/science.py` runs standalone numerical demonstrations.
`python scripts/benchmark.py` regenerates API timings.
`node scripts/e2e.mjs` exercises the live UI after Chromium installation.
`python scripts/verify_install.py` verifies a built wheel using dependencies
cached by `pip download --dest .build-tmp/wheelhouse backend/dist/uedtp-0.1.0-py3-none-any.whl`.

The verified Python 3.14 environment is recorded in
`verified-python314-environment.txt`; frontend resolutions are in
`frontend/package-lock.json`. The Python environment list is evidence for this
runtime, not a promise that the same binary package set installs on Python 3.11.
