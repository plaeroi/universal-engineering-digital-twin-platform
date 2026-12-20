import type { Model, Observation, Twin } from "../types";
// Closed-form homogeneous dynamics, independent from backend matrix exponential.
export function synthetic(twin: Twin, model: Model, count = 30): Observation[] {
  let seed = 42;
  const random = () => {
    seed = (1664525 * seed + 1013904223) >>> 0;
    return (seed + 0.5) / 4294967296;
  };
  const initial = twin.state.state,
    p = twin.parameters,
    start = Date.parse(twin.state.timestamp);
  const out: Observation[] = [];
  for (let t = 1; t <= count; t++) {
    let truth: number;
    if (model.id === "thermal") {
      const ambient = p.ambient ?? 293.15;
      truth = ambient + (initial[0] - ambient) * Math.exp(-t / (p.tau ?? 10));
    } else if (model.id === "rc")
      truth =
        initial[0] *
        Math.exp(-t / ((p.resistance ?? 1000) * (p.capacitance ?? 0.001)));
    else {
      const a = (p.damping ?? 0.2) / (2 * (p.mass ?? 1)),
        w2 = (p.stiffness ?? 4) / (p.mass ?? 1),
        disc = w2 - a * a,
        v = initial[1] ?? 0,
        x = initial[0];
      if (Math.abs(disc) < 1e-12)
        truth = Math.exp(-a * t) * (x + (v + a * x) * t);
      else if (disc > 0) {
        const w = Math.sqrt(disc);
        truth =
          Math.exp(-a * t) *
          (x * Math.cos(w * t) + ((v + a * x) * Math.sin(w * t)) / w);
      } else {
        const d = Math.sqrt(-disc),
          r1 = -a + d,
          r2 = -a - d,
          c1 = (v - r2 * x) / (r1 - r2);
        truth = c1 * Math.exp(r1 * t) + (x - c1) * Math.exp(r2 * t);
      }
    }
    const noise =
      Math.sqrt(-2 * Math.log(random())) * Math.cos(2 * Math.PI * random());
    out.push({
      source: "synthetic-seed-42",
      variable: model.state_names[0],
      value: truth + noise * 0.1,
      unit: model.units[0],
      timestamp: new Date(start + t * 1000).toISOString(),
      uncertainty: 0.1,
      quality: "VALID",
      provenance: {
        kind: "synthetic",
        seed: "42",
        method: "independent analytical zero-input dynamics",
        input: "0",
      },
    });
  }
  return out;
}
export function parseObservations(text: string, format: string): Observation[] {
  if (format === "JSON") {
    const parsed = JSON.parse(text);
    const batch = Array.isArray(parsed) ? parsed : parsed.observations;
    if (!Array.isArray(batch) || !batch.length)
      throw Error("Expected a nonempty observation array");
    return batch;
  }
  const lines = text.trim().split(/\r?\n/);
  const headers = lines
    .shift()!
    .split(",")
    .map((v) => v.trim());
  if (
    !["source", "variable", "value", "unit", "timestamp", "uncertainty"].every(
      (key) => headers.includes(key),
    )
  )
    throw Error(
      "CSV requires source, variable, value, unit, timestamp, uncertainty columns",
    );
  return lines.filter(Boolean).map((line) => {
    const cells = line.split(",");
    if (cells.length !== headers.length || line.includes('"'))
      throw Error(
        "Use unquoted CSV with one cell per column, or JSON for complex values",
      );
    const row = Object.fromEntries(
      headers.map((h, i) => [h, cells[i]?.trim()]),
    );
    const value = row.value === "" ? null : Number(row.value),
      uncertainty = Number(row.uncertainty);
    if (
      (value !== null && !Number.isFinite(value)) ||
      !Number.isFinite(uncertainty) ||
      uncertainty <= 0
    )
      throw Error(
        "CSV value must be finite or empty; uncertainty must be finite and positive",
      );
    return { ...row, value, uncertainty } as unknown as Observation;
  });
}
