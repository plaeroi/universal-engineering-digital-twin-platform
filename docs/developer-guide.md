# Developer guide

See the root README for installation. Use a project virtual environment and
`npm ci` with the committed frontend lockfile. The backend source is under
`backend/src/uedtp`; tests are under `backend/tests`. The frontend uses Vite,
React, TypeScript, Recharts and Vitest. No cloud credentials are needed.

Run backend checks from `backend`: `python -m pytest -q`, `python -m ruff check .`,
`python -m mypy --strict src/uedtp`. Run frontend checks from `frontend`:
`npm test`, `npm run typecheck`, `npm run build`. Build Python distributions
with `python -m build --no-isolation` after installing the build-system range.

The numerical package depends on NumPy and SciPy (matrix exponential for the
oscillator). NumPy is bounded below 2.4 so strict Python 3.11 target analysis
can consume the installed stubs on the current Python runtime. The SciPy
compiled import boundary uses a targeted missing-stubs override; project
functions themselves remain subject to strict Mypy.

Add trusted models through reviewed source, parameter contracts and independent
analytical fixtures. Preserve historical model versions when transitions
change. Never infer model validity from a dashboard or filter convergence.
Use new migration versions for storage changes and add upgrade fixtures.

`scripts/benchmark.py` writes measured API/numerical timings;
`examples/science.py` exercises synthetic scientific assumptions. Keep generated
databases, environments, build output and dependencies out of Git. All commits
are local. No remote publication is part of this release.
