export interface Model {
  id: string;
  name: string;
  version: string;
  state_names: string[];
  units: string[];
  defaults: Record<string, number>;
  input_unit?: string;
  description?: string;
}
export interface State {
  id: string;
  timestamp: string;
  state: number[];
  covariance: number[][];
  prior_state?: number[];
  predicted_state?: number[];
  innovation?: number[];
  nis?: number;
  method?: string;
  observation_ids?: string[];
  diagnostics?: Record<string, unknown>;
  warnings?: string[];
}
export interface Twin {
  id: string;
  name: string;
  model_id: string;
  model_version: string;
  parameters: Record<string, number>;
  created_at: string;
  state: State;
}
export interface Observation {
  id?: string;
  source: string;
  variable: string;
  value: number | null;
  canonical_value?: number | null;
  unit: string;
  timestamp: string;
  uncertainty: number;
  quality?: string;
  provenance?: Record<string, unknown>;
}
export interface Diagnostics {
  rmse?: number | null;
  mae?: number | null;
  bias?: number | null;
  count?: number;
  [key: string]: unknown;
}
