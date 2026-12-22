export type ActionName = "Up" | "Down" | "Right" | "Left" | "Exit";
export type MovementAction = "Up" | "Down" | "Right" | "Left";

export interface PredefinedConfig {
  config_id: number;
  name: string;
  r1: number;
  r2: number;
}

export interface HealthResponse {
  status: string;
  backend: string;
  grid_rows: number;
  grid_cols: number;
  gamma: number;
  theta: number;
  tie_tol: number;
  random_seed: number;
  actions: MovementAction[];
  exit_action: "Exit";
  action_arrows: Record<ActionName, string>;
  intended_prob: number;
  unintended_prob: number;
  terminal_states: {
    R1: [number, number];
    R2: [number, number];
  };
  predefined_configs: PredefinedConfig[];
}

export interface TransitionEntry {
  row: number;
  col: number;
  probability: number;
}

export type TransitionMatrix = Record<string, TransitionEntry[]>[][];

export interface ValueIterationData {
  iterations: number;
  final_delta: number;
  bellman_residual: number;
  values: number[][];
  policy: ActionName[][];
  q_values: Record<string, number>[][];
  tied_actions: ActionName[][][];
  ties_list: { state: [number, number]; actions: ActionName[] }[];
  delta_history: number[];
}

export interface PolicyIterationStep {
  iteration: number;
  eval_sweeps: number;
  eval_final_delta: number;
  actions_changed: number;
  policy_stable: boolean;
}

export interface PolicyIterationData {
  seed: number;
  iterations: number;
  total_eval_sweeps: number;
  bellman_residual: number;
  initial_policy: ActionName[][];
  values: number[][];
  policy: ActionName[][];
  q_values: Record<string, number>[][];
  tied_actions: ActionName[][][];
  step_history: PolicyIterationStep[];
}

export interface AlgorithmComparison {
  max_value_diff: number;
  exact_policy_match: boolean;
  policy_differences: {
    state: [number, number];
    vi_action: ActionName;
    pi_action: ActionName;
    q_gap: number;
  }[];
  non_tie_differences: [number, number][];
}

export interface SolveResponse {
  r1: number;
  r2: number;
  gamma: number;
  theta: number;
  tie_tol: number;
  grid_rows: number;
  grid_cols: number;
  terminal_states: {
    R1: [number, number];
    R2: [number, number];
  };
  reward_grid: number[][];
  transitions: TransitionMatrix;
  value_iteration: ValueIterationData;
  policy_iteration?: PolicyIterationData;
  comparison?: AlgorithmComparison;
}

export interface TraceSnapshot {
  iteration: number;
  delta: number | null;
  converged: boolean;
  bellman_residual: number;
  values: number[][];
  policy: ActionName[][];
  tied_actions: ActionName[][][];
}

export interface TraceResponse {
  r1: number;
  r2: number;
  gamma: number;
  theta: number;
  tie_tol: number;
  reward_grid: number[][];
  final_iterations: number;
  converged: boolean;
  snapshots: TraceSnapshot[];
}

export interface CellQResponse {
  row: number;
  col: number;
  is_terminal: boolean;
  optimal_action: ActionName;
  q_values: Record<string, number>;
  tied_actions: ActionName[];
}

export interface SelectedCell {
  row: number;
  col: number;
}
