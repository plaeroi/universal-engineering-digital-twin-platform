# Engineering studio

React and TypeScript run through Vite. `src/App.tsx` owns the active twin,
navigation and asynchronous API state. Small presentation components render
metrics, tables and model-specific SVG schematics. `services/api.ts` handles
HTTP errors and paginated history. `services/synthetic.ts` generates finite
seeded observations from independent analytical homogeneous solutions.
`charts/StateChart.tsx` maps canonical-unit values and normalized timestamps
to Recharts series with marginal Gaussian uncertainty bands.

The ten functional panels are Overview, Twin Registry, Twin Workspace, State
Estimation, Predictions, Observations, Historical Replay, Diagnostics, Model
Library and Settings. Forms have visible labels and keyboard-operable controls;
errors use alert semantics and operation results use status semantics. Local
storage holds the API URL only. Twin history remains in backend SQLite.

Observation import accepts JSON and a deliberately limited unquoted CSV format;
the public backend CSV endpoint also supports the standard CSV parser. The
frontend never hides errors as successful ingestion. Synthetic batches declare
seed, independent analytical model, standard deviation and zero forcing. Model
defaults can be used through the UI; custom parameters/initial covariance are
available through the public API and SDK.

Charts distinguish observations, posterior history, forecast and uncertainty.
The first model variable is observable; other state variables can be selected
without presenting position measurements as velocity. Residuals are prior
innovation values and aggregate metrics include gated observations as declared
by the backend dataset. ±1.96σ bands describe scalar marginal model uncertainty,
not simultaneous trajectory guarantees or unknown physical discrepancy.

Replay playback advances stored records only. Play/pause, forward/backward,
speed and timeline controls inspect those states and their observation
references. Deterministic verification calls the backend; numerical mismatch
has an explicit error. No interpolated or random animation states are invented.
The oscillator schematic maps state displacement through tanh solely to fit
the drawing; numerical state and units remain explicit.

Development uses `/api` proxy to localhost:8000. `npm run build` creates
`frontend/dist`; `npm exec vite -- preview --host 127.0.0.1 --port 5173` serves
the local production preview with the same proxy. A deployed static host must
provide the corresponding same-origin API route or configure a permitted
backend origin. The supplied default requires no cloud service.
