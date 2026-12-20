import { useEffect, useState, useCallback, useRef } from "react";
import {
  Activity,
  ArrowRight,
  Box,
  ChartNoAxesCombined,
  ChevronLeft,
  ChevronRight,
  Database,
  FlaskConical,
  Gauge,
  Layers,
  Pause,
  Play,
  Plus,
  RefreshCw,
  Settings,
  SlidersHorizontal,
  Timer,
  TriangleAlert,
  AudioLines,
} from "lucide-react";
import type { Model, Twin, State, Observation, Diagnostics } from "./types";
import { request, rows, paginated } from "./services/api";
import { synthetic, parseObservations } from "./services/synthetic";
import StateChart from "./charts/StateChart";
const navigation = [
  ["Overview", Gauge],
  ["Twin Registry", Database],
  ["Twin Workspace", Box],
  ["State Estimation", SlidersHorizontal],
  ["Predictions", ChartNoAxesCombined],
  ["Observations", AudioLines],
  ["Historical Replay", Timer],
  ["Diagnostics", Activity],
  ["Model Library", Layers],
  ["Settings", Settings],
] as const;
const number = (v: unknown) =>
  typeof v === "number"
    ? v.toLocaleString(undefined, { maximumFractionDigits: 5 })
    : "—";
function ScientificVisual({
  twin,
  model,
  state,
}: {
  twin: Twin;
  model: Model;
  state: State;
}) {
  const value = state.state[0];
  return (
    <div className="system-visual">
      <span className="eyebrow">STATE-DRIVEN SCHEMATIC · SYNTHETIC ASSET</span>
      <svg
        viewBox="0 0 500 135"
        role="img"
        aria-label={`${model.name} schematic, state ${number(value)} ${model.units[0]}`}
      >
        <defs>
          <pattern
            id="grid"
            width="20"
            height="20"
            patternUnits="userSpaceOnUse"
          >
            <path
              d="M 20 0 L 0 0 0 20"
              fill="none"
              stroke="#263140"
              strokeWidth=".6"
            />
          </pattern>
        </defs>
        <rect width="500" height="135" fill="url(#grid)" />
        {model.id.includes("thermal") ? (
          <>
            <rect
              x="180"
              y="25"
              width="120"
              height="80"
              rx="8"
              fill="#b8803030"
              stroke="#e8b45f"
            />
            <text
              x="240"
              y="70"
              textAnchor="middle"
              fill="#e8b45f"
              fontSize="22"
            >
              {number(value)} {model.units[0]}
            </text>
            <path d="M80 65H165 M315 65H420" stroke="#45c9dc" strokeWidth="2" />
            <text x="70" y="95" fill="#93a4b9" fontSize="12">
              ambient
            </text>
          </>
        ) : model.id.includes("rc") ? (
          <>
            <path
              d="M65 65H175 l8 -13 12 26 12 -26 12 26 8 -13 H260 M260 40V90 M275 40V90 M275 65H430"
              fill="none"
              stroke="#45c9dc"
              strokeWidth="2"
            />
            <text x="250" y="120" fill="#e8b45f" textAnchor="middle">
              {number(value)} {model.units[0]}
            </text>
          </>
        ) : (
          <>
            <path
              d={`M50 35V100 M50 65H80 ${Array.from({ length: 12 }, (_, i) => `L${90 + i * 10} ${i % 2 ? 78 : 52}`).join(" ")} L${250 + Math.tanh(value) * 80} 65`}
              fill="none"
              stroke="#45c9dc"
              strokeWidth="2"
            />
            <rect
              x={250 + Math.tanh(value) * 80}
              y="35"
              width="65"
              height="60"
              fill="#e8b45f20"
              stroke="#e8b45f"
            />
            <path d="M40 105H450" stroke="#526175" />
            <text x="350" y="25" fill="#e8b45f">
              x = {number(value)} m
            </text>
          </>
        )}
      </svg>
      <span className="subtle">
        {twin.model_id} / v{twin.model_version} · geometry is illustrative;
        numbers are persisted state
      </span>
    </div>
  );
}
export default function App() {
  const [page, setPage] = useState("Overview"),
    [api, setApi] = useState(() => localStorage.getItem("uedtp-api") ?? "/api"),
    [apiDraft, setApiDraft] = useState(api),
    [models, setModels] = useState<Model[]>([]),
    [twins, setTwins] = useState<Twin[]>([]),
    [selected, setSelected] = useState(""),
    [history, setHistory] = useState<State[]>([]),
    [observations, setObservations] = useState<Observation[]>([]),
    [forecast, setForecast] = useState<State[]>([]),
    [diagnostics, setDiagnostics] = useState<Diagnostics>({}),
    [error, setError] = useState(""),
    [notice, setNotice] = useState(""),
    [busy, setBusy] = useState(false),
    [connected, setConnected] = useState(false),
    [name, setName] = useState("Thermal research rig"),
    [modelId, setModelId] = useState(""),
    [input, setInput] = useState(""),
    [format, setFormat] = useState("JSON"),
    [horizon, setHorizon] = useState(30),
    [dt, setDt] = useState(1),
    [control, setControl] = useState(0),
    [cursor, setCursor] = useState(0),
    [playing, setPlaying] = useState(false),
    [speed, setSpeed] = useState(1),
    [replay, setReplay] = useState<null | {
      matched: boolean;
      [key: string]: unknown;
    }>(null),
    [variable, setVariable] = useState(0);
  const requestGeneration = useRef(0),
    loadGeneration = useRef(0);
  const selectionRef = useRef({ selected, api });
  if (
    selectionRef.current.selected !== selected ||
    selectionRef.current.api !== api
  ) {
    selectionRef.current = { selected, api };
    requestGeneration.current++;
  }
  const twin = twins.find((t) => t.id === selected),
    model = models.find((m) => m.id === twin?.model_id);
  const load = useCallback(async () => {
    const generation = ++loadGeneration.current;
    const [m, t] = await Promise.all([
      request<Model[]>(api, "/models"),
      request<Twin[]>(api, "/twins"),
    ]);
    if (
      generation !== loadGeneration.current ||
      selectionRef.current.api !== api
    )
      return;
    setModels(rows(m));
    setTwins(rows(t));
    setConnected(true);
    setModelId((current) => current || rows(m)[0]?.id || "");
    setSelected((current) =>
      rows(t).some((x) => x.id === current) ? current : (rows(t)[0]?.id ?? ""),
    );
  }, [api]);
  const detail = useCallback(
    async (id: string) => {
      const generation = ++requestGeneration.current;
      const [h, o, d] = await Promise.all([
        paginated<State>(api, `/twins/${id}/history`),
        paginated<Observation>(api, `/twins/${id}/observations`),
        request<Diagnostics>(api, `/twins/${id}/diagnostics`),
      ]);
      if (
        generation !== requestGeneration.current ||
        selectionRef.current.selected !== id ||
        selectionRef.current.api !== api
      )
        return;
      setHistory(rows(h));
      setObservations(rows(o));
      setDiagnostics(d);
      setCursor(Math.max(0, rows(h).length - 1));
    },
    [api],
  );
  const action = async (fn: () => Promise<void>) => {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await fn();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };
  useEffect(() => {
    load().catch((e) => {
      setConnected(false);
      setError(`Backend unavailable: ${e.message}`);
    });
  }, [load]);
  useEffect(() => {
    setForecast([]);
    setReplay(null);
    setVariable(0);
    setPlaying(false);
    setHistory([]);
    setObservations([]);
    setDiagnostics({});
    if (selected)
      detail(selected).catch((e) => {
        if (
          selectionRef.current.selected === selected &&
          selectionRef.current.api === api
        )
          setError(e.message);
      });
  }, [selected, detail, api]);
  useEffect(() => {
    if (!playing) return;
    const timer = setInterval(
      () =>
        setCursor((c) => {
          if (c >= history.length - 1) {
            setPlaying(false);
            return c;
          }
          return c + 1;
        }),
      1000 / speed,
    );
    return () => clearInterval(timer);
  }, [playing, speed, history.length]);
  const refresh = async () => {
    await load();
    if (selected) await detail(selected);
  };
  const create = async () => {
    const t = await request<Twin>(api, "/twins", { name, model_id: modelId });
    await load();
    setSelected(t.id);
    setPage("Twin Workspace");
    setNotice("Twin created with declared model defaults.");
  };
  const ingest = async (data: Observation[]) => {
    await request(api, `/twins/${selected}/observations`, {
      observations: data,
      idempotency_key: crypto.randomUUID(),
    });
    await detail(selected);
    setNotice(
      `${data.length} observations submitted. Run estimation to synchronize state.`,
    );
  };
  const estimate = async () => {
    await request(api, `/twins/${selected}/estimate`, { input_value: control });
    await refresh();
    setNotice("Estimation complete. Inspect innovations and covariance below.");
  };
  const activeState =
    page === "Historical Replay" ? history[cursor] : twin?.state;
  const chart = (
    <>
      <label className="variable-control">
        State variable
        <select
          aria-label="Chart state variable"
          value={variable}
          onChange={(e) => setVariable(Number(e.target.value))}
        >
          {model?.state_names.map((n, i) => (
            <option key={n} value={i}>
              {n} ({model.units[i]})
            </option>
          ))}
        </select>
      </label>
      <StateChart
        history={history}
        observations={observations.filter(
          (o) => o.variable === model?.state_names[variable],
        )}
        forecast={forecast}
        index={variable}
        unit={model?.units[variable] ?? ""}
      />
    </>
  );
  const selection = (
    <div className="selection">
      <label>
        Active twin
        <select
          aria-label="Active twin"
          value={selected}
          onChange={(e) => setSelected(e.target.value)}
        >
          <option value="">Select a twin</option>
          {twins.map((t) => (
            <option key={t.id} value={t.id}>
              {t.name}
            </option>
          ))}
        </select>
      </label>
      {twin && (
        <>
          <span className="chip">{twin.model_id}</span>
          <span className="subtle mono">MODEL v{twin.model_version}</span>
        </>
      )}
    </div>
  );
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a
          className="brand"
          href="#"
          onClick={(e) => {
            e.preventDefault();
            setPage("Overview");
          }}
        >
          <span className="brand-mark">
            <Layers size={23} />
          </span>
          <span>
            UEDTP<small>ENGINEERING STUDIO</small>
          </span>
        </a>
        <div className="workspace-tag">
          <span className="dot" />
          LOCAL WORKSPACE <span>01</span>
        </div>
        <nav aria-label="Main navigation">
          {navigation.map(([label, Icon], i) => (
            <button
              key={label}
              className={page === label ? "nav-item active" : "nav-item"}
              onClick={() => setPage(label)}
            >
              <Icon size={17} />
              {label}
              <span className="nav-index">
                {String(i + 1).padStart(2, "0")}
              </span>
            </button>
          ))}
        </nav>
        <div className="sidebar-footer">
          <FlaskConical size={19} />
          <div>
            Research preview<small>v0.1.0 · Local-first</small>
          </div>
        </div>
      </aside>
      <div className="main-shell">
        <header className="topbar">
          <div className="breadcrumb">
            Workspace <ChevronRight size={13} /> <strong>{page}</strong>
          </div>
          <div className="connection">
            <span className={`dot ${connected ? "" : "offline"}`} />
            {connected ? "API connected" : "API unavailable"}
            <span className="separator" />
            SYNTHETIC SYSTEMS
          </div>
        </header>
        <main>
          <div className="page-heading">
            <div>
              <p className="eyebrow">
                UNIVERSAL ENGINEERING DIGITAL TWIN PLATFORM
              </p>
              <h1>{page}</h1>
              <p className="subtle">
                {page === "Overview"
                  ? "A precise view of your engineering systems, from observation to prediction."
                  : "Explore persisted engineering state, uncertainty, and model provenance."}
              </p>
            </div>
            <button
              disabled={busy}
              className="secondary"
              onClick={() => action(refresh)}
            >
              <RefreshCw size={15} /> Refresh
            </button>
          </div>
          {error && (
            <div className="alert error" role="alert">
              <TriangleAlert size={18} />
              <span>{error}</span>
              <button aria-label="Dismiss error" onClick={() => setError("")}>
                ×
              </button>
            </div>
          )}
          {notice && (
            <div className="alert success" role="status">
              {notice}
            </div>
          )}
          {page === "Overview" && (
            <>
              <div className="metrics">
                <Metric
                  label="REGISTERED TWINS"
                  value={twins.length}
                  note="Persistent asset identities"
                />
                <Metric
                  label="TRUSTED MODELS"
                  value={models.length}
                  note="Version-pinned mathematics"
                />
                <Metric
                  label="STATE RECORDS"
                  value={history.length}
                  note="Selected twin · persisted"
                />
                <Metric
                  label="OBSERVATIONS"
                  value={observations.length}
                  note="Selected twin · ingested"
                />
              </div>
              <div className="two-columns">
                <section className="panel">
                  <PanelTitle
                    title="Twin fleet"
                    subtitle="Your local engineering assets"
                  />
                  <TwinTable
                    twins={twins}
                    models={models}
                    open={(id) => {
                      setSelected(id);
                      setPage("Twin Workspace");
                    }}
                  />
                  {!twins.length && (
                    <Empty
                      text="Create your first twin to begin a reproducible experiment."
                      action={() => setPage("Twin Registry")}
                      label="Create a twin"
                    />
                  )}
                </section>
                <section className="panel">
                  <PanelTitle
                    title="Experiment workflow"
                    subtitle="Observe → estimate → predict → replay"
                  />
                  <div className="workflow">
                    {[
                      [
                        "01",
                        "Register an asset",
                        "Choose a trusted, versioned mathematical model.",
                      ],
                      [
                        "02",
                        "Observe and synchronize",
                        "Import measurements or a clearly labeled synthetic batch.",
                      ],
                      [
                        "03",
                        "Quantify uncertainty",
                        "Inspect posterior covariance, innovations, and forecasts.",
                      ],
                    ].map(([n, t, d]) => (
                      <div key={n}>
                        <span>{n}</span>
                        <div>
                          <h3>{t}</h3>
                          <p>{d}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                  <div className="scientific-note">
                    Research software. Synthetic examples do not establish
                    experimental validation or industrial certification.
                  </div>
                </section>
              </div>
              {twin && (
                <section className="panel">
                  <PanelTitle
                    title="Latest state trajectory"
                    subtitle={`${twin.name} · ${model?.units[0] ?? ""}`}
                  />
                  {chart}
                </section>
              )}
            </>
          )}
          {page === "Twin Registry" && (
            <>
              <section className="panel">
                <PanelTitle
                  title="Register an engineering asset"
                  subtitle="A stable identity with a pinned mathematical model"
                />
                <form
                  className="form-row"
                  onSubmit={(e) => {
                    e.preventDefault();
                    action(create);
                  }}
                >
                  <label>
                    Asset name
                    <input
                      required
                      maxLength={120}
                      value={name}
                      onChange={(e) => setName(e.target.value)}
                    />
                  </label>
                  <label>
                    Mathematical model
                    <select
                      aria-label="Mathematical model"
                      value={modelId}
                      onChange={(e) => setModelId(e.target.value)}
                    >
                      {models.map((m) => (
                        <option key={m.id} value={m.id}>
                          {m.name} · v{m.version}
                        </option>
                      ))}
                    </select>
                  </label>
                  <button disabled={busy || !modelId}>
                    <Plus size={16} />
                    Create twin
                  </button>
                </form>
                <p className="subtle">
                  Initial state, covariance, and parameters use the model's
                  validated defaults.
                </p>
              </section>
              <section className="panel">
                <PanelTitle
                  title="Registered twins"
                  subtitle={`${twins.length} assets in this workspace`}
                />
                <TwinTable
                  twins={twins}
                  models={models}
                  open={(id) => {
                    setSelected(id);
                    setPage("Twin Workspace");
                  }}
                />
              </section>
            </>
          )}
          {[
            "Twin Workspace",
            "State Estimation",
            "Predictions",
            "Observations",
            "Historical Replay",
            "Diagnostics",
          ].includes(page) && (
            <>
              {selection}
              {!twin || !model ? (
                <Empty
                  text="Select or create a twin to inspect engineering data."
                  action={() => setPage("Twin Registry")}
                  label="Open registry"
                />
              ) : (
                <>
                  {page === "Twin Workspace" && (
                    <>
                      <div className="metrics">
                        {twin.state.state.map((value, i) => (
                          <Metric
                            key={i}
                            label={model.state_names[i] ?? `State ${i}`}
                            value={`${number(value)} ${model.units[i] ?? ""}`}
                            note={`σ = ${number(Math.sqrt(twin.state.covariance[i]?.[i] ?? 0))} ${model.units[i] ?? ""}`}
                          />
                        ))}
                        <Metric
                          label="MODEL VERSION"
                          value={twin.model_version}
                          note={twin.model_id}
                        />
                        <Metric
                          label="LAST SYNCHRONIZED"
                          value={new Date(
                            twin.state.timestamp,
                          ).toLocaleTimeString()}
                          note={new Date(
                            twin.state.timestamp,
                          ).toLocaleDateString()}
                        />
                      </div>
                      <div className="two-columns">
                        <section className="panel">
                          <PanelTitle
                            title="System state"
                            subtitle="Actual persisted values"
                          />
                          {activeState && (
                            <ScientificVisual
                              twin={twin}
                              model={model}
                              state={activeState}
                            />
                          )}
                        </section>
                        <section className="panel">
                          <PanelTitle
                            title="Asset provenance"
                            subtitle="Stable identity and synchronization boundary"
                          />
                          <dl>
                            <dt>Twin identifier</dt>
                            <dd className="mono">{twin.id}</dd>
                            <dt>Created</dt>
                            <dd>
                              {new Date(twin.created_at).toLocaleString()}
                            </dd>
                            <dt>Parameters</dt>
                            <dd className="mono">
                              {JSON.stringify(twin.parameters)}
                            </dd>
                            <dt>Synchronization</dt>
                            <dd>
                              Explicit batch updates · no live hardware
                              connected
                            </dd>
                          </dl>
                        </section>
                      </div>
                      <section className="panel">
                        <PanelTitle
                          title="State trajectory"
                          subtitle="Observation, posterior estimate, and forecast"
                        />
                        {chart}
                        <p className="chart-note">
                          Bands show marginal ±1.96 standard deviations under
                          the linear Gaussian model assumptions; they do not
                          include unknown model discrepancy.
                        </p>
                      </section>
                      <section className="panel">
                        <PanelTitle
                          title="Latest observations"
                          subtitle="Measurement time is preserved"
                        />
                        <ObservationTable
                          observations={observations.slice(-8)}
                        />
                      </section>
                    </>
                  )}
                  {page === "State Estimation" && (
                    <>
                      <section className="panel">
                        <PanelTitle
                          title="Kalman synchronization"
                          subtitle="Process pending observations in measurement-time order"
                        />
                        <div className="form-row">
                          <label>
                            Constant model input ({model.input_unit})
                            <input
                              type="number"
                              step="any"
                              value={control}
                              onChange={(e) =>
                                setControl(Number(e.target.value))
                              }
                            />
                          </label>
                          <button
                            disabled={busy}
                            onClick={() => action(estimate)}
                          >
                            <Activity size={16} />
                            Run estimation
                          </button>
                        </div>
                        <p className="subtle">
                          Joseph covariance update · normalized innovation
                          gating · explicit missing observations
                        </p>
                      </section>
                      <div className="two-columns">
                        <section className="panel">
                          <PanelTitle
                            title="Latest measurement update"
                            subtitle="Persisted estimator record"
                          />
                          <dl>
                            <dt>Prior state</dt>
                            <dd>
                              {twin.state.prior_state?.map(number).join(", ") ??
                                (history.length > 1
                                  ? history[history.length - 2].state
                                      .map(number)
                                      .join(", ")
                                  : "Initial state")}
                            </dd>
                            <dt>Predicted state</dt>
                            <dd>
                              {twin.state.predicted_state
                                ?.map(number)
                                .join(", ") ?? "No transition recorded"}
                            </dd>
                            <dt>Posterior state</dt>
                            <dd>{twin.state.state.map(number).join(", ")}</dd>
                            <dt>Innovation</dt>
                            <dd>
                              {twin.state.innovation?.map(number).join(", ") ??
                                "No measurement update"}
                            </dd>
                            <dt>Normalized innovation squared</dt>
                            <dd>{number(twin.state.nis)}</dd>
                            <dt>Method</dt>
                            <dd>{twin.state.method ?? "Initial condition"}</dd>
                          </dl>
                        </section>
                        <section className="panel">
                          <PanelTitle
                            title="Posterior covariance"
                            subtitle="Canonical state units squared / cross-products"
                          />
                          <table>
                            <thead>
                              <tr>
                                <th>State</th>
                                {model.state_names.map((n) => (
                                  <th key={n}>{n}</th>
                                ))}
                              </tr>
                            </thead>
                            <tbody>
                              {twin.state.covariance.map((row, i) => (
                                <tr key={i}>
                                  <td>{model.state_names[i]}</td>
                                  {row.map((v, j) => (
                                    <td className="mono" key={j}>
                                      {number(v)}
                                    </td>
                                  ))}
                                </tr>
                              ))}
                            </tbody>
                          </table>
                          {twin.state.warnings?.map((w) => (
                            <p className="warning" key={w}>
                              {w}
                            </p>
                          ))}
                        </section>
                      </div>
                      <section className="panel">
                        <PanelTitle title="Observation / estimate comparison" />
                        {chart}
                      </section>
                    </>
                  )}
                  {page === "Predictions" && (
                    <>
                      <section className="panel">
                        <PanelTitle
                          title="Short-horizon forecast"
                          subtitle="Open-loop propagation from the current posterior"
                        />
                        <div className="form-row">
                          <label>
                            Steps
                            <input
                              type="number"
                              min="1"
                              max="1000"
                              value={horizon}
                              onChange={(e) =>
                                setHorizon(Number(e.target.value))
                              }
                            />
                          </label>
                          <label>
                            Time step (s)
                            <input
                              type="number"
                              min="0.001"
                              max="3600"
                              step="any"
                              value={dt}
                              onChange={(e) => setDt(Number(e.target.value))}
                            />
                          </label>
                          <label>
                            Constant model input ({model.input_unit})
                            <input
                              type="number"
                              step="any"
                              value={control}
                              onChange={(e) =>
                                setControl(Number(e.target.value))
                              }
                            />
                          </label>
                          <button
                            disabled={busy}
                            onClick={() =>
                              action(async () => {
                                const p = await request<{ points: State[] }>(
                                  api,
                                  `/twins/${selected}/predict`,
                                  { steps: horizon, dt, input_value: control },
                                );
                                setForecast(p.points);
                                setNotice(
                                  `${p.points.length} forecast points generated with pinned model v${twin.model_version}.`,
                                );
                              })
                            }
                          >
                            Generate forecast
                            <ArrowRight size={16} />
                          </button>
                        </div>
                      </section>
                      <section className="panel">
                        <PanelTitle
                          title="Forecast envelope"
                          subtitle="Amber: prediction · cyan: posterior history"
                        />
                        {chart}
                        <p className="chart-note">
                          Marginal Gaussian ±1.96σ intervals. Forecasts assume
                          fixed parameters and constant input; they are not
                          physical validation.
                        </p>
                      </section>
                      {forecast.length > 0 && (
                        <section className="panel">
                          <PanelTitle title="Forecast points" />
                          <StateTable states={forecast} model={model} />
                        </section>
                      )}
                    </>
                  )}
                  {page === "Observations" && (
                    <>
                      <div className="two-columns">
                        <section className="panel">
                          <PanelTitle
                            title="Import observations"
                            subtitle="JSON batch or unquoted comma-separated CSV"
                          />
                          <label>
                            Format
                            <select
                              value={format}
                              onChange={(e) => setFormat(e.target.value)}
                            >
                              <option>JSON</option>
                              <option>CSV</option>
                            </select>
                          </label>
                          <label>
                            Observation payload
                            <textarea
                              rows={10}
                              value={input}
                              onChange={(e) => setInput(e.target.value)}
                              placeholder={
                                format === "JSON"
                                  ? '[{"source":"lab","variable":"temperature","value":295,"unit":"K","timestamp":"2026-12-14T12:00:00Z","uncertainty":0.2}]'
                                  : "source,variable,value,unit,timestamp,uncertainty"
                              }
                            />
                          </label>
                          <input
                            type="file"
                            aria-label="Import observation file"
                            accept=".json,.csv"
                            onChange={(e) => {
                              const file = e.target.files?.[0];
                              if (file) {
                                if (file.size > 1000000) {
                                  setError("Import file exceeds 1 MB");
                                  return;
                                }
                                file.text().then(setInput);
                                setFormat(
                                  file.name.endsWith(".csv") ? "CSV" : "JSON",
                                );
                              }
                            }}
                          />
                          <button
                            disabled={busy || !input.trim()}
                            onClick={() =>
                              action(() =>
                                ingest(parseObservations(input, format)),
                              )
                            }
                          >
                            Ingest observations
                          </button>
                        </section>
                        <section className="panel">
                          <PanelTitle
                            title="Synthetic experiment"
                            subtitle="Deterministic seed 42 · no physical sensors"
                          />
                          <div className="synthetic-icon">
                            <FlaskConical size={38} />
                          </div>
                          <h3>Reproducible noisy observations</h3>
                          <p className="subtle">
                            Generate 30 samples at 1 s intervals using
                            independent analytical dynamics, zero input, and
                            Gaussian noise with σ = 0.1 in the first
                            observable's canonical unit.
                          </p>
                          <p className="scientific-note">
                            Every sample carries synthetic provenance. Samples
                            are measurements for a declared demonstration, not
                            hardware telemetry.
                          </p>
                          <button
                            disabled={busy}
                            onClick={() =>
                              action(() => ingest(synthetic(twin, model)))
                            }
                          >
                            <Plus size={16} />
                            Generate synthetic batch
                          </button>
                          <button
                            className="secondary"
                            disabled={busy}
                            onClick={() => action(estimate)}
                          >
                            Estimate pending observations
                          </button>
                        </section>
                      </div>
                      <section className="panel">
                        <PanelTitle
                          title="Observation ledger"
                          subtitle={`${observations.length} records · table shows latest 200 · original measurement timestamps`}
                        />
                        <ObservationTable observations={observations} />
                      </section>
                    </>
                  )}
                  {page === "Historical Replay" && (
                    <>
                      <section className="panel">
                        <PanelTitle
                          title="Persisted history player"
                          subtitle={`Model ${twin.model_id} · pinned version ${twin.model_version}`}
                        />
                        {history.length ? (
                          <>
                            <div className="replay-controls">
                              <button
                                className="secondary"
                                aria-label="Step backward"
                                disabled={cursor === 0}
                                onClick={() => {
                                  setPlaying(false);
                                  setCursor((c) => Math.max(0, c - 1));
                                }}
                              >
                                <ChevronLeft size={17} />
                              </button>
                              <button
                                aria-label={
                                  playing ? "Pause replay" : "Play replay"
                                }
                                onClick={() => {
                                  if (cursor === history.length - 1)
                                    setCursor(0);
                                  setPlaying((p) => !p);
                                }}
                              >
                                {playing ? (
                                  <Pause size={17} />
                                ) : (
                                  <Play size={17} />
                                )}
                              </button>
                              <button
                                className="secondary"
                                aria-label="Step forward"
                                disabled={cursor === history.length - 1}
                                onClick={() => {
                                  setPlaying(false);
                                  setCursor((c) =>
                                    Math.min(history.length - 1, c + 1),
                                  );
                                }}
                              >
                                <ChevronRight size={17} />
                              </button>
                              <input
                                aria-label="History timeline"
                                type="range"
                                min="0"
                                max={history.length - 1}
                                value={cursor}
                                onChange={(e) => {
                                  setPlaying(false);
                                  setCursor(Number(e.target.value));
                                }}
                              />
                              <label>
                                Speed
                                <select
                                  aria-label="Replay speed"
                                  value={speed}
                                  onChange={(e) =>
                                    setSpeed(Number(e.target.value))
                                  }
                                >
                                  <option value=".5">0.5×</option>
                                  <option value="1">1×</option>
                                  <option value="2">2×</option>
                                  <option value="4">4×</option>
                                </select>
                              </label>
                              <span className="mono">
                                {cursor + 1} / {history.length}
                              </span>
                            </div>
                            {activeState && (
                              <>
                                <ScientificVisual
                                  twin={twin}
                                  model={model}
                                  state={activeState}
                                />
                                <dl>
                                  <dt>Record / timestamp</dt>
                                  <dd className="mono">
                                    {activeState.id} / {activeState.timestamp}
                                  </dd>
                                  <dt>State</dt>
                                  <dd>
                                    {activeState.state.map(number).join(", ")}
                                  </dd>
                                  <dt>Observation references</dt>
                                  <dd>
                                    {activeState.observation_ids?.join(", ") ||
                                      "None · prediction / initial state"}
                                  </dd>
                                  <dt>Method</dt>
                                  <dd>
                                    {activeState.method ?? "Initial condition"}
                                  </dd>
                                </dl>
                              </>
                            )}
                          </>
                        ) : (
                          <p className="empty">
                            No persisted history available.
                          </p>
                        )}
                        <p className="chart-note">
                          Playback advances through stored records only. No
                          interpolated states are fabricated.
                        </p>
                        <button
                          disabled={busy}
                          onClick={() =>
                            action(async () => {
                              const r = await request<{ matched: boolean }>(
                                api,
                                `/twins/${selected}/replay`,
                                {},
                              );
                              setReplay(r);
                              if (!r.matched)
                                setError(
                                  "Replay mismatch: reconstructed states differ from persisted history.",
                                );
                            })
                          }
                        >
                          Verify deterministic replay
                        </button>
                        {replay && (
                          <p
                            role="status"
                            className={replay.matched ? "positive" : "warning"}
                          >
                            {replay.matched
                              ? "Replay matched persisted state history."
                              : "Replay mismatch — inspect backend diagnostics."}
                          </p>
                        )}
                      </section>
                    </>
                  )}
                  {page === "Diagnostics" && (
                    <>
                      <div className="metrics">
                        <Metric
                          label="INNOVATION RMSE"
                          value={number(diagnostics.rmse)}
                          note={`${model.units[0]} · all measurement innovations`}
                        />
                        <Metric
                          label="MEAN ABSOLUTE ERROR"
                          value={number(diagnostics.mae)}
                          note={model.units[0]}
                        />
                        <Metric
                          label="RESIDUAL BIAS"
                          value={number(diagnostics.bias)}
                          note={model.units[0]}
                        />
                        <Metric
                          label="RESIDUAL SAMPLES"
                          value={diagnostics.count ?? 0}
                          note="Defined diagnostic dataset"
                        />
                      </div>
                      <section className="panel">
                        <PanelTitle
                          title="Innovation residuals"
                          subtitle="Measurement minus prior predicted observation"
                        />
                        <StateChart
                          history={history}
                          observations={[]}
                          forecast={[]}
                          unit={model.units[0]}
                          residual
                        />
                        <p className="chart-note">
                          A large residual may indicate noise, model
                          discrepancy, timing, or other causes. It does not
                          establish component failure.
                        </p>
                      </section>
                      <section className="panel">
                        <PanelTitle title="Diagnostic record" />
                        <pre>{JSON.stringify(diagnostics, null, 2)}</pre>
                      </section>
                    </>
                  )}
                </>
              )}
            </>
          )}
          {page === "Model Library" && (
            <>
              <div className="model-grid">
                {models.map((m) => (
                  <section className="panel model-card" key={m.id}>
                    <span className="model-symbol">
                      {m.id.includes("thermal")
                        ? "T"
                        : m.id.includes("rc")
                          ? "RC"
                          : "m–k"}
                    </span>
                    <span className="chip">TRUSTED · v{m.version}</span>
                    <h2>{m.name}</h2>
                    <p className="subtle">
                      {m.description ??
                        "Linear state-space model with explicit engineering units and validated parameter bounds."}
                    </p>
                    <dl>
                      <dt>State variables</dt>
                      <dd>
                        {m.state_names
                          .map((n, i) => `${n} [${m.units[i]}]`)
                          .join(", ")}
                      </dd>
                      <dt>Default parameters</dt>
                      <dd className="mono">{JSON.stringify(m.defaults)}</dd>
                      <dt>Estimator</dt>
                      <dd>Discrete linear Kalman filter</dd>
                    </dl>
                    <button
                      className="secondary"
                      onClick={() => {
                        setModelId(m.id);
                        setPage("Twin Registry");
                      }}
                    >
                      Create with this model
                      <ArrowRight size={15} />
                    </button>
                  </section>
                ))}
              </div>
              <p className="scientific-note">
                Only registered trusted implementations run on the backend.
                Arbitrary executable models are not accepted.
              </p>
            </>
          )}
          {page === "Settings" && (
            <section className="panel settings-panel">
              <PanelTitle
                title="Local connection"
                subtitle="No cloud services are required"
              />
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  localStorage.setItem("uedtp-api", apiDraft);
                  setApi(apiDraft);
                  setNotice("API connection saved.");
                }}
              >
                <label>
                  Backend API base URL
                  <input
                    required
                    value={apiDraft}
                    onChange={(e) => setApiDraft(e.target.value)}
                    placeholder="/api or http://127.0.0.1:8000"
                  />
                </label>
                <p className="subtle">
                  The default /api uses the Vite development proxy. The backend
                  binds to localhost by default; use its configured origin for a
                  separate production frontend.
                </p>
                <button>Save connection</button>
              </form>
              <hr />
              <h3>Scientific interpretation</h3>
              <p className="subtle">
                All initial demonstrations are synthetic. Covariance describes
                model-dependent uncertainty; unmodeled physical effects are not
                included. Live sensor integration, nonlinear filtering, and
                industrial certification are outside this release.
              </p>
              <h3>Storage</h3>
              <p className="subtle">
                Engineering state is persisted by the backend in SQLite. Only
                this API URL is stored in your browser.
              </p>
            </section>
          )}
          <footer className="main-footer">
            <span>
              <span className="dot" />
              LOCAL-FIRST · ENGINEERING RESEARCH
            </span>
            <span>
              UEDTP / 0.1.0 <span className="amber">PREVIEW</span>
            </span>
          </footer>
        </main>
      </div>
    </div>
  );
}
function PanelTitle({ title, subtitle }: { title: string; subtitle?: string }) {
  return (
    <div className="panel-title">
      <div>
        <h2>{title}</h2>
        {subtitle && <p>{subtitle}</p>}
      </div>
      <span className="panel-dots">•••</span>
    </div>
  );
}
function Metric({
  label,
  value,
  note,
}: {
  label: string;
  value: string | number;
  note: string;
}) {
  return (
    <div className="metric">
      <span>{label}</span>
      <strong>{value}</strong>
      <small>{note}</small>
    </div>
  );
}
function Empty({
  text,
  action,
  label,
}: {
  text: string;
  action: () => void;
  label: string;
}) {
  return (
    <div className="empty">
      <Box size={30} />
      <p>{text}</p>
      <button onClick={action}>{label}</button>
    </div>
  );
}
function TwinTable({
  twins,
  models,
  open,
}: {
  twins: Twin[];
  models: Model[];
  open: (id: string) => void;
}) {
  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Asset / identity</th>
            <th>Model</th>
            <th>Current state</th>
            <th>Version</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {twins.map((t) => (
            <tr key={t.id}>
              <td>
                <strong>{t.name}</strong>
                <small className="mono">{t.id.slice(0, 12)}</small>
              </td>
              <td>
                {models.find((m) => m.id === t.model_id)?.name ?? t.model_id}
              </td>
              <td className="mono">{t.state.state.map(number).join(" / ")}</td>
              <td>
                <span className="chip">v{t.model_version}</span>
              </td>
              <td>
                <button
                  className="icon-button"
                  aria-label={`Open ${t.name}`}
                  onClick={() => open(t.id)}
                >
                  <ArrowRight size={16} />
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
function ObservationTable({ observations }: { observations: Observation[] }) {
  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Measurement time</th>
            <th>Source</th>
            <th>Variable</th>
            <th>Value</th>
            <th>σ</th>
            <th>Quality</th>
          </tr>
        </thead>
        <tbody>
          {observations.slice(-200).map((o, i) => (
            <tr key={o.id ?? i}>
              <td className="mono">{new Date(o.timestamp).toLocaleString()}</td>
              <td>{o.source}</td>
              <td>{o.variable}</td>
              <td className="mono">
                {o.value === null ? "Missing" : number(o.value)} {o.unit}
              </td>
              <td>{number(o.uncertainty)}</td>
              <td>
                <span className="chip">{o.quality ?? "VALID"}</span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {!observations.length && (
        <p className="empty">No observations ingested.</p>
      )}
    </div>
  );
}
function StateTable({ states, model }: { states: State[]; model: Model }) {
  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Timestamp</th>
            {model.state_names.map((n, i) => (
              <th key={n}>
                {n} ({model.units[i]})
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {states.slice(0, 100).map((s, i) => (
            <tr key={s.id ?? i}>
              <td>{new Date(s.timestamp).toLocaleString()}</td>
              {s.state.map((v, j) => (
                <td className="mono" key={j}>
                  {number(v)} ±{" "}
                  {number(1.96 * Math.sqrt(s.covariance[j]?.[j] ?? 0))}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
