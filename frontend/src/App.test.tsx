import { describe, it, expect, vi, beforeEach } from "vitest";
import {
  render,
  screen,
  fireEvent,
  waitFor,
  cleanup,
  act,
} from "@testing-library/react";
import App from "./App";
import { chartRows } from "./charts/StateChart";
import { parseObservations, synthetic } from "./services/synthetic";
import type { Twin, Model, State } from "./types";
const model: Model = {
  id: "thermal",
  name: "Linear thermal",
  version: "1.0.0",
  state_names: ["temperature"],
  units: ["K"],
  defaults: { ambient: 293.15, tau: 10 },
};
const initial: State = {
  id: "s0",
  timestamp: "2026-12-14T00:00:00Z",
  state: [300],
  covariance: [[1]],
  method: "initial",
};
const twin: Twin = {
  id: "t1",
  name: "Research rig",
  model_id: "thermal",
  model_version: "1.0.0",
  parameters: model.defaults,
  created_at: initial.timestamp,
  state: initial,
};
let calls: { url: string; body: unknown }[] = [];
beforeEach(() => {
  cleanup();
  localStorage.clear();
  calls = [];
  vi.stubGlobal(
    "ResizeObserver",
    class {
      observe() {}
      unobserve() {}
      disconnect() {}
    },
  );
  vi.spyOn(HTMLElement.prototype, "getBoundingClientRect").mockReturnValue({
    width: 800,
    height: 300,
    x: 0,
    y: 0,
    left: 0,
    right: 800,
    top: 0,
    bottom: 300,
    toJSON: () => ({}),
  });
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string, options?: RequestInit) => {
      url = url.split("?")[0];
      const body = options?.body ? JSON.parse(String(options.body)) : undefined;
      calls.push({ url, body });
      let data: unknown = [];
      if (url.endsWith("/models")) data = [model];
      else if (url.endsWith("/twins")) data = body ? twin : [twin];
      else if (url.endsWith("/history"))
        data = [
          initial,
          {
            ...initial,
            id: "s1",
            timestamp: "2026-12-14T00:00:01Z",
            state: [299],
          },
        ];
      else if (url.endsWith("/diagnostics"))
        data = { count: 1, rmse: 0.1, mae: 0.1, bias: 0.1 };
      else if (url.endsWith("/predict"))
        data = {
          points: [{ ...initial, id: "p1", timestamp: "2026-12-14T00:00:02Z" }],
        };
      else if (url.endsWith("/replay")) data = { matched: true };
      return { ok: true, json: async () => data };
    }),
  );
});
describe("engineering studio", () => {
  it("navigates accessible registry and creates a model-pinned twin", async () => {
    render(<App />);
    await screen.findByText("Research rig");
    fireEvent.click(screen.getByRole("button", { name: /Twin Registry/ }));
    fireEvent.change(screen.getByLabelText("Asset name"), {
      target: { value: "New asset" },
    });
    fireEvent.change(screen.getByLabelText("Mathematical model"), {
      target: { value: "thermal" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create twin" }));
    await waitFor(() =>
      expect(
        calls.some(
          (c) =>
            c.url.endsWith("/twins") &&
            (c.body as { name?: string })?.name === "New asset",
        ),
      ).toBe(true),
    );
    expect(
      await screen.findByText("Twin created with declared model defaults."),
    ).toBeVisible();
  });
  it("ingests labeled synthetic measurements then estimates pending observations", async () => {
    render(<App />);
    await screen.findByText("Research rig");
    fireEvent.click(screen.getByRole("button", { name: /^Observations/ }));
    fireEvent.click(
      await screen.findByRole("button", { name: "Generate synthetic batch" }),
    );
    await waitFor(() =>
      expect(calls.some((c) => c.url.endsWith("/observations") && c.body)).toBe(
        true,
      ),
    );
    const batch = calls.find((c) => c.url.endsWith("/observations") && c.body)
      ?.body as { observations: { source: string }[] };
    expect(batch.observations).toHaveLength(30);
    expect(batch.observations[0].source).toBe("synthetic-seed-42");
    fireEvent.click(
      screen.getByRole("button", { name: "Estimate pending observations" }),
    );
    await waitFor(() =>
      expect(calls.some((c) => c.url.endsWith("/estimate"))).toBe(true),
    );
  });
  it("forecasts and verifies persisted replay with working timeline controls", async () => {
    render(<App />);
    await screen.findByText("Research rig");
    fireEvent.click(screen.getByRole("button", { name: /^Predictions/ }));
    fireEvent.click(
      await screen.findByRole("button", { name: "Generate forecast" }),
    );
    await screen.findByText(/1 forecast points generated/);
    expect(calls.find((c) => c.url.endsWith("/predict"))?.body).toEqual({
      steps: 30,
      dt: 1,
      input_value: 0,
    });
    fireEvent.click(screen.getByRole("button", { name: /Historical Replay/ }));
    const timeline = await screen.findByRole("slider", {
      name: "History timeline",
    });
    fireEvent.click(screen.getByRole("button", { name: "Step backward" }));
    expect(timeline).toHaveValue("0");
    fireEvent.click(screen.getByRole("button", { name: "Step forward" }));
    expect(timeline).toHaveValue("1");
    fireEvent.change(screen.getByLabelText("Replay speed"), {
      target: { value: "4" },
    });
    fireEvent.click(
      screen.getByRole("button", { name: "Verify deterministic replay" }),
    );
    expect(
      await screen.findByText("Replay matched persisted state history."),
    ).toBeVisible();
  });
  it("shows backend failures as actionable errors", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockRejectedValue(Error("connection refused")),
    );
    render(<App />);
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Backend unavailable: connection refused",
    );
  });
  it("rejects malformed JSON before calling ingestion", async () => {
    render(<App />);
    await screen.findByText("Research rig");
    fireEvent.click(screen.getByRole("button", { name: /^Observations/ }));
    fireEvent.change(await screen.findByLabelText("Observation payload"), {
      target: { value: "invalid" },
    });
    fireEvent.click(
      screen.getByRole("button", { name: "Ingest observations" }),
    );
    expect(await screen.findByRole("alert")).toBeVisible();
    expect(
      calls.filter((c) => c.url.endsWith("/observations") && c.body),
    ).toHaveLength(0);
  });
});
describe("scientific data mapping", () => {
  it("maps marginal Gaussian intervals without treating missing observations as zero", () => {
    const mapped = chartRows(
      [initial],
      [
        {
          source: "test",
          variable: "temperature",
          value: null,
          unit: "K",
          timestamp: initial.timestamp,
          uncertainty: 1,
        },
      ],
      [],
    );
    expect(mapped[0].interval).toEqual([298.04, 301.96]);
    expect(mapped[0].observed).toBeNull();
  });
  it("parses missing CSV values and deterministic synthetic provenance", () => {
    expect(
      parseObservations(
        "source,variable,value,unit,timestamp,uncertainty\na,temperature,,K,2026-12-14T00:00:00Z,0.2",
        "CSV",
      )[0].value,
    ).toBeNull();
    expect(synthetic(twin, model)).toEqual(synthetic(twin, model));
    expect(synthetic(twin, model)[0].provenance?.kind).toBe("synthetic");
  });
});

it("merges equivalent timezone timestamps and plots converted canonical observations", () => {
  const mapped = chartRows(
    [initial],
    [
      {
        source: "sensor",
        variable: "temperature",
        value: 26.85,
        canonical_value: 300,
        unit: "degC",
        timestamp: "2026-12-14T00:00:00+00:00",
        uncertainty: 0.1,
      },
    ],
    [],
  );
  expect(mapped).toHaveLength(1);
  expect(mapped[0].observed).toBe(300);
});
it("synthetic batches use string-only provenance required by the strict API", () => {
  for (const o of synthetic(twin, model))
    expect(
      Object.values(o.provenance ?? {}).every((v) => typeof v === "string"),
    ).toBe(true);
});
it("rejects nonnumeric CSV values instead of silently making them missing", () => {
  expect(() =>
    parseObservations(
      "source,variable,value,unit,timestamp,uncertainty\na,temperature,wrong,K,2026-12-14T00:00:00Z,0.2",
      "CSV",
    ),
  ).toThrow("finite");
});
it("discards delayed history for a previously selected twin", async () => {
  let release: () => void = () => {};
  const delayed = new Promise<void>((resolve) => {
    release = resolve;
  });
  const second = {
    ...twin,
    id: "t2",
    name: "Second rig",
    state: { ...initial, id: "second-state", state: [310] },
  };
  vi.stubGlobal(
    "fetch",
    vi.fn(async (raw: string) => {
      const url = raw.split("?")[0];
      let data: unknown = [];
      if (url.endsWith("/models")) data = [model];
      else if (url.endsWith("/twins")) data = [twin, second];
      else if (url.includes("/t1/history")) {
        await delayed;
        data = [{ ...initial, id: "stale-state" }];
      } else if (url.includes("/t2/history")) data = [second.state];
      else if (url.endsWith("/diagnostics")) data = { count: 0 };
      return { ok: true, json: async () => data };
    }),
  );
  render(<App />);
  await screen.findByText("Second rig");
  fireEvent.click(screen.getByRole("button", { name: /Historical Replay/ }));
  fireEvent.change(screen.getByLabelText("Active twin"), {
    target: { value: "t2" },
  });
  await screen.findByText(/second-state \/ /);
  await act(async () => {
    release();
    await delayed;
  });
  await waitFor(() =>
    expect(screen.queryByText(/stale-state \/ /)).not.toBeInTheDocument(),
  );
  expect(screen.getByText(/second-state \/ /)).toBeVisible();
});
