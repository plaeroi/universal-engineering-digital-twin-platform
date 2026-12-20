import {
  ResponsiveContainer,
  ComposedChart,
  Line,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  Scatter,
} from "recharts";
import type { State, Observation } from "../types";
export function chartRows(
  history: State[],
  observations: Observation[],
  forecast: State[],
  index = 0,
) {
  const map = new Map<string, Record<string, unknown>>();
  for (const s of history) {
    const sigma = Math.sqrt(Math.max(0, s.covariance[index]?.[index] ?? 0));
    map.set(new Date(s.timestamp).toISOString(), {
      time: new Date(s.timestamp).toISOString(),
      estimate: s.state[index],
      interval: [s.state[index] - 1.96 * sigma, s.state[index] + 1.96 * sigma],
      residual: s.innovation?.[0],
    });
  }
  for (const o of observations) {
    const r = map.get(new Date(o.timestamp).toISOString()) ?? {
      time: new Date(o.timestamp).toISOString(),
    };
    r.observed = o.canonical_value !== undefined ? o.canonical_value : o.value;
    map.set(new Date(o.timestamp).toISOString(), r);
  }
  for (const s of forecast) {
    const sigma = Math.sqrt(Math.max(0, s.covariance[index]?.[index] ?? 0));
    const r = map.get(new Date(s.timestamp).toISOString()) ?? {
      time: new Date(s.timestamp).toISOString(),
    };
    r.forecast = s.state[index];
    r.forecastInterval = [
      s.state[index] - 1.96 * sigma,
      s.state[index] + 1.96 * sigma,
    ];
    map.set(new Date(s.timestamp).toISOString(), r);
  }
  return [...map.values()].sort((a, b) =>
    String(a.time).localeCompare(String(b.time)),
  );
}
export default function StateChart({
  history,
  observations,
  forecast,
  unit,
  residual = false,
  index = 0,
}: {
  history: State[];
  observations: Observation[];
  forecast: State[];
  unit: string;
  residual?: boolean;
  index?: number;
}) {
  const data = chartRows(history, observations, forecast, index);
  return (
    <div
      className="chart"
      role="img"
      aria-label={`${residual ? "Innovation residual" : "Observed, estimated and forecast state"} chart in ${unit}`}
    >
      <ResponsiveContainer width="100%" height={300}>
        <ComposedChart
          data={data}
          margin={{ top: 15, right: 20, bottom: 5, left: 0 }}
        >
          <CartesianGrid stroke="#26303d" strokeDasharray="3 4" />
          <XAxis
            dataKey="time"
            tickFormatter={(v) => new Date(v).toLocaleTimeString()}
            minTickGap={60}
          />
          <YAxis
            domain={["auto", "auto"]}
            tickFormatter={(v) => Number(v).toPrecision(3)}
            width={65}
          />
          <Tooltip
            labelFormatter={(v) => new Date(String(v)).toLocaleString()}
            contentStyle={{
              background: "#17202c",
              border: "1px solid #405066",
            }}
          />
          <Legend />
          {residual ? (
            <Line
              isAnimationActive={false}
              dataKey="residual"
              name="Innovation"
              stroke="#f5bd63"
              dot={false}
            />
          ) : (
            <>
              <Area
                isAnimationActive={false}
                dataKey="interval"
                name="Estimate ±1.96σ"
                stroke="none"
                fill="#45c9dc"
                fillOpacity={0.13}
              />
              <Area
                isAnimationActive={false}
                dataKey="forecastInterval"
                name="Forecast ±1.96σ"
                stroke="none"
                fill="#f5bd63"
                fillOpacity={0.1}
              />
              <Line
                isAnimationActive={false}
                dataKey="estimate"
                name="Posterior"
                stroke="#45c9dc"
                dot={false}
                connectNulls
              />
              <Line
                isAnimationActive={false}
                dataKey="forecast"
                name="Forecast"
                stroke="#f5bd63"
                strokeDasharray="5 4"
                dot={false}
                connectNulls
              />
              <Scatter
                isAnimationActive={false}
                dataKey="observed"
                name="Observation"
                fill="#d9e2ee"
              />
            </>
          )}
        </ComposedChart>
      </ResponsiveContainer>
      {!data.length && (
        <p className="empty">
          No persisted samples yet. Ingest observations and run estimation.
        </p>
      )}
    </div>
  );
}
