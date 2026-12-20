# Universal Engineering Digital Twin Platform

Students and engineers studying state estimation can start with this **experimental preview**. Replay synthetic observations and estimate thermal, mechanical and electrical model states in a local digital twin.

[Release notes](RELEASE_NOTES.md) · [Wider ecosystem and tested integrations](ECOSYSTEM.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT license](LICENSE)

## First run and checks

From a clean checkout with Python 3.14 in an activated virtual environment, run the following commands. Use a fresh working directory for examples that write results.

~~~shell
python -m pip install -e "./backend[dev]"
python examples/science.py
cd backend
python -m pytest -q
~~~

Run one local backend per database. Keep real telemetry and credentials out of examples. No physical commissioning is implied.

UEDTP **0.1.0** is a local scientific application for synthetic engineering twins.
It combines identifiable assets, trusted mathematical models, time-indexed
observations, Kalman estimates, uncertainty, forecasts, provenance and replay.

## Run locally

Requires Python 3.11+ and Node 24 LTS (tested). On Windows PowerShell:

```powershell
python -m venv .venv
./.venv/Scripts/python -m pip install -e './backend[dev]'
cd frontend
npm ci
cd ..
./.venv/Scripts/python -m uvicorn uedtp.api:app --host 127.0.0.1 --port 8000
```

In a second terminal:

```powershell
cd frontend
npm run dev
```

Open http://127.0.0.1:5173. The API documentation is at
http://127.0.0.1:8000/docs. Set `UEDTP_DB` to select a SQLite database; the
default is `uedtp.sqlite3` in the server working directory. Data survives
server restarts. Keep one backend process per database.

With the backend running, execute `./.venv/Scripts/python examples/workflow.py`
for complete synthetic API/SDK workflows for all three models. Run
`./.venv/Scripts/python examples/science.py` for the standalone numerical example.

Create a twin, ingest synthetic observations, estimate, forecast and replay
using the workspace controls. Every displayed engineering series comes from
the API or explicitly labeled synthetic observation generation.

## Verify and build

```powershell
cd backend
../.venv/Scripts/python -m pytest -q
../.venv/Scripts/python -m ruff check .
../.venv/Scripts/python -m mypy --strict src/uedtp
../.venv/Scripts/python -m pip install 'setuptools>=75,<81' 'wheel>=0.45,<1'
../.venv/Scripts/python -m build --no-isolation
cd ../frontend
npm test
npm run typecheck
npm run build
```

See [verification report](docs/verification-report.md) for executed results,
[architecture](docs/architecture.md), [API](docs/api.md),
[models](docs/mathematical-models.md), [security](docs/security.md), and
[scientific limitations](docs/scientific-limitations.md). See [model definitions](docs/mathematical-models.md) and [replay semantics](docs/replay.md).

## Scope

Thermal, mass-spring-damper and RC examples are synthetic. Convergence, replay
agreement and analytical fixtures establish specific software properties;
they do not establish physical sensor accuracy or industrial certification.
No hardware, cloud service, CFD/FEA solver or external ecosystem repository is
required. MIT licensed. Run locally with synthetic inputs.

## Public preview

Experimental local release. Release checks used Windows with Python 3.14. Other platforms depend on the tested configurations for each component. Use one local backend per database. The example twin models use synthetic inputs.

After installing development dependencies, run `python -m pytest` from `backend/`. See [license](LICENSE), [contributing](CONTRIBUTING.md) and [security reporting](SECURITY.md).
