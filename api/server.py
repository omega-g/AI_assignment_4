"""Thin zero-dependency HTTP API adapter around the existing MDP implementation.

This module does NOT reimplement or modify any RL algorithms. It imports and
invokes the existing code in `src/` directly so Python remains the single
source of truth for every mathematical calculation.

Usage:
    python api/server.py
    python api/server.py --port 8000
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Tuple
from urllib.parse import urlparse

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from config import (
    ACTION_ARROWS,
    ACTIONS,
    EXIT_ACTION,
    GAMMA,
    GRID_COLS,
    GRID_ROWS,
    INTENDED_PROB,
    RANDOM_SEED,
    REWARD_CONFIGS,
    TERMINAL_R1,
    TERMINAL_R2,
    THETA,
    TIE_TOL,
    UNINTENDED_PROB,
)
from environment import GridWorldMDP
from policy_iteration import policy_iteration
from value_iteration import compute_bellman_residual, extract_greedy_policy, value_iteration


def _validate_reward(value: Any, name: str) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"'{name}' must be a finite number.")
    num = float(value)
    if not math.isfinite(num):
        raise ValueError(f"'{name}' must be a finite number.")
    if abs(num) > 1e6:
        raise ValueError(f"'{name}' magnitude must be <= 1,000,000.")
    return num


def _serialize_q_matrix(mdp: GridWorldMDP, q_values: Dict) -> List[List[Dict[str, float]]]:
    return [[q_values[(r, c)] for c in range(mdp.cols)] for r in range(mdp.rows)]


def _serialize_ties_matrix(mdp: GridWorldMDP, tied_actions: Dict) -> List[List[List[str]]]:
    return [[tied_actions[(r, c)] for c in range(mdp.cols)] for r in range(mdp.rows)]


def _serialize_transitions(mdp: GridWorldMDP) -> List[List[Dict[str, List[Dict[str, Any]]]]]:
    """Serialize merged transition probabilities for every non-terminal (s, a)."""
    grid: List[List[Dict[str, List[Dict[str, Any]]]]] = []
    for r in range(mdp.rows):
        row_data = []
        for c in range(mdp.cols):
            state = (r, c)
            if mdp.is_terminal(state):
                row_data.append({})
                continue
            action_map: Dict[str, List[Dict[str, Any]]] = {}
            for action in ACTIONS:
                trans = mdp.get_transitions(state, action)
                entries = [
                    {"row": ns[0], "col": ns[1], "probability": prob}
                    for ns, prob in sorted(trans.items())
                ]
                action_map[action] = entries
            row_data.append(action_map)
        grid.append(row_data)
    return grid


def build_health_payload() -> Dict[str, Any]:
    return {
        "status": "ok",
        "backend": "python-stdlib-adapter",
        "grid_rows": GRID_ROWS,
        "grid_cols": GRID_COLS,
        "gamma": GAMMA,
        "theta": THETA,
        "tie_tol": TIE_TOL,
        "random_seed": RANDOM_SEED,
        "actions": list(ACTIONS),
        "exit_action": EXIT_ACTION,
        "action_arrows": ACTION_ARROWS,
        "intended_prob": INTENDED_PROB,
        "unintended_prob": UNINTENDED_PROB,
        "terminal_states": {
            "R1": [TERMINAL_R1[0], TERMINAL_R1[1]],
            "R2": [TERMINAL_R2[0], TERMINAL_R2[1]],
        },
        "predefined_configs": [
            {
                "config_id": cfg.config_id,
                "name": cfg.name,
                "r1": cfg.r1,
                "r2": cfg.r2,
            }
            for cfg in REWARD_CONFIGS
        ],
    }


def solve_configuration(r1: float, r2: float, include_pi: bool = True) -> Dict[str, Any]:
    """Solve the grid world using the existing Value Iteration and Policy Iteration."""
    mdp = GridWorldMDP(r1=r1, r2=r2, gamma=GAMMA)
    vi = value_iteration(mdp, theta=THETA, tie_tol=TIE_TOL)

    vi_ties = [
        {"state": [s[0], s[1]], "actions": vi.tied_actions[s]}
        for s in mdp.states
        if not mdp.is_terminal(s) and len(vi.tied_actions[s]) > 1
    ]

    payload: Dict[str, Any] = {
        "r1": mdp.r1,
        "r2": mdp.r2,
        "gamma": mdp.gamma,
        "theta": THETA,
        "tie_tol": TIE_TOL,
        "grid_rows": mdp.rows,
        "grid_cols": mdp.cols,
        "terminal_states": {
            "R1": [TERMINAL_R1[0], TERMINAL_R1[1]],
            "R2": [TERMINAL_R2[0], TERMINAL_R2[1]],
        },
        "reward_grid": mdp.reward_grid,
        "transitions": _serialize_transitions(mdp),
        "value_iteration": {
            "iterations": vi.iterations,
            "final_delta": vi.final_delta,
            "bellman_residual": vi.bellman_residual,
            "values": mdp.values_to_matrix(vi.values),
            "policy": mdp.policy_to_matrix(vi.policy),
            "q_values": _serialize_q_matrix(mdp, vi.q_values),
            "tied_actions": _serialize_ties_matrix(mdp, vi.tied_actions),
            "ties_list": vi_ties,
            "delta_history": vi.delta_history,
        },
    }

    if include_pi:
        pi = policy_iteration(mdp, seed=RANDOM_SEED, theta=THETA, tie_tol=TIE_TOL)
        max_value_diff = max(abs(vi.values[s] - pi.values[s]) for s in mdp.states)
        policy_diffs = []
        non_tie_diffs = []
        for s in mdp.states:
            if vi.policy[s] != pi.policy[s]:
                gap = abs(vi.q_values[s][vi.policy[s]] - vi.q_values[s][pi.policy[s]])
                policy_diffs.append({
                    "state": [s[0], s[1]],
                    "vi_action": vi.policy[s],
                    "pi_action": pi.policy[s],
                    "q_gap": gap,
                })
                if gap > 1e-9:
                    non_tie_diffs.append([s[0], s[1]])

        payload["policy_iteration"] = {
            "seed": pi.seed,
            "iterations": pi.iterations,
            "total_eval_sweeps": pi.total_eval_sweeps,
            "bellman_residual": pi.bellman_residual,
            "initial_policy": mdp.policy_to_matrix(pi.initial_policy),
            "values": mdp.values_to_matrix(pi.values),
            "policy": mdp.policy_to_matrix(pi.policy),
            "q_values": _serialize_q_matrix(mdp, pi.q_values),
            "tied_actions": _serialize_ties_matrix(mdp, pi.tied_actions),
            "step_history": [
                {
                    "iteration": st.iteration,
                    "eval_sweeps": st.eval_sweeps,
                    "eval_final_delta": st.eval_final_delta,
                    "actions_changed": st.actions_changed,
                    "policy_stable": st.policy_stable,
                }
                for st in pi.step_history
            ],
        }
        payload["comparison"] = {
            "max_value_diff": max_value_diff,
            "exact_policy_match": len(policy_diffs) == 0,
            "policy_differences": policy_diffs,
            "non_tie_differences": non_tie_diffs,
        }

    return payload


def build_value_iteration_trace(r1: float, r2: float, max_iterations: int = 1000) -> Dict[str, Any]:
    """Generate iteration-by-iteration Value Iteration snapshots using existing MDP methods."""
    mdp = GridWorldMDP(r1=r1, r2=r2, gamma=GAMMA)
    values = mdp.initialize_values()

    init_policy, _, init_ties = extract_greedy_policy(mdp, values, tie_tol=TIE_TOL)
    snapshots: List[Dict[str, Any]] = [
        {
            "iteration": 0,
            "delta": None,
            "converged": False,
            "bellman_residual": compute_bellman_residual(mdp, values),
            "values": mdp.values_to_matrix(values),
            "policy": mdp.policy_to_matrix(init_policy),
            "tied_actions": _serialize_ties_matrix(mdp, init_ties),
        }
    ]

    converged = False
    for iteration in range(1, max_iterations + 1):
        new_values: Dict[Tuple[int, int], float] = {}
        delta = 0.0

        for state in mdp.states:
            if mdp.is_terminal(state):
                new_values[state] = mdp.get_reward(state)
                continue

            best_q = max(mdp.expected_return(state, action, values) for action in ACTIONS)
            new_values[state] = best_q
            diff = abs(new_values[state] - values[state])
            if diff > delta:
                delta = diff

        values = new_values
        converged = delta < THETA
        policy, _, tied_actions = extract_greedy_policy(mdp, values, tie_tol=TIE_TOL)
        snapshots.append(
            {
                "iteration": iteration,
                "delta": delta,
                "converged": converged,
                "bellman_residual": compute_bellman_residual(mdp, values),
                "values": mdp.values_to_matrix(values),
                "policy": mdp.policy_to_matrix(policy),
                "tied_actions": _serialize_ties_matrix(mdp, tied_actions),
            }
        )
        if converged:
            break

    final_snapshot = snapshots[-1]
    return {
        "r1": mdp.r1,
        "r2": mdp.r2,
        "gamma": mdp.gamma,
        "theta": THETA,
        "tie_tol": TIE_TOL,
        "reward_grid": mdp.reward_grid,
        "final_iterations": final_snapshot["iteration"],
        "converged": converged,
        "snapshots": snapshots,
    }


def compute_cell_q_values(
    r1: float,
    r2: float,
    row: int,
    col: int,
    values_matrix: List[List[float]],
) -> Dict[str, Any]:
    """Compute exact Q(s, a) for one cell given a 5x5 value matrix using GridWorldMDP."""
    mdp = GridWorldMDP(r1=r1, r2=r2, gamma=GAMMA)
    if not (0 <= row < mdp.rows and 0 <= col < mdp.cols):
        raise ValueError(f"Cell ({row}, {col}) is out of bounds for 5x5 grid.")
    if len(values_matrix) != mdp.rows or any(len(r) != mdp.cols for r in values_matrix):
        raise ValueError("values must be a 5x5 matrix.")

    values = {
        (r, c): float(values_matrix[r][c])
        for r in range(mdp.rows)
        for c in range(mdp.cols)
    }
    state = (row, col)
    if mdp.is_terminal(state):
        return {
            "row": row,
            "col": col,
            "is_terminal": True,
            "optimal_action": EXIT_ACTION,
            "q_values": {EXIT_ACTION: mdp.get_reward(state)},
            "tied_actions": [EXIT_ACTION],
        }

    q_scores = {a: mdp.expected_return(state, a, values) for a in ACTIONS}
    best_action = max(ACTIONS, key=lambda a: q_scores[a])
    best_q = q_scores[best_action]
    ties = [a for a in ACTIONS if abs(best_q - q_scores[a]) <= TIE_TOL]
    return {
        "row": row,
        "col": col,
        "is_terminal": False,
        "optimal_action": best_action,
        "q_values": q_scores,
        "tied_actions": ties,
    }


class MDPRequestHandler(BaseHTTPRequestHandler):
    """HTTP JSON request handler for the thin RL API adapter."""

    def _send_json(self, status_code: int, payload: Dict[str, Any]) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(raw)

    def _read_json_body(self) -> Dict[str, Any]:
        length_str = self.headers.get("Content-Length", "0")
        length = int(length_str) if length_str.isdigit() else 0
        if length == 0:
            return {}
        if length > 2_000_000:
            raise ValueError("Request body too large.")
        raw = self.rfile.read(length)
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Request JSON must be an object.")
        return data

    def log_message(self, format: str, *args: Any) -> None:
        # Keep console output crisp and concise
        sys.stderr.write(f"[api] {self.address_string()} - {format % args}\n")

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path.rstrip("/")
        if path in ("/api/health", "/health"):
            self._send_json(200, build_health_payload())
            return
        self._send_json(404, {"error": f"Not found: {path}"})

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path.rstrip("/")
        try:
            body = self._read_json_body()
            if path == "/api/solve":
                r1 = _validate_reward(body.get("r1", 100), "r1")
                r2 = _validate_reward(body.get("r2", 110), "r2")
                include_pi = bool(body.get("include_pi", True))
                self._send_json(200, solve_configuration(r1, r2, include_pi=include_pi))
                return

            if path == "/api/value-iteration/trace":
                r1 = _validate_reward(body.get("r1", 100), "r1")
                r2 = _validate_reward(body.get("r2", 110), "r2")
                self._send_json(200, build_value_iteration_trace(r1, r2))
                return

            if path == "/api/inspect-cell":
                r1 = _validate_reward(body.get("r1", 100), "r1")
                r2 = _validate_reward(body.get("r2", 110), "r2")
                row = int(body["row"])
                col = int(body["col"])
                values_matrix = body["values"]
                self._send_json(200, compute_cell_q_values(r1, r2, row, col, values_matrix))
                return

            self._send_json(404, {"error": f"Not found: {path}"})
        except (ValueError, KeyError, json.JSONDecodeError) as exc:
            self._send_json(400, {"error": str(exc)})
        except Exception as exc:  # pragma: no cover - defensive runtime boundary
            self._send_json(500, {"error": f"Internal error: {exc}"})


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the thin GridWorld MDP HTTP API server.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind address (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Port to listen on (default: 8000)")
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), MDPRequestHandler)
    print(f"GridWorld MDP API running on http://{args.host}:{args.port}")
    print("Endpoints: GET /api/health, POST /api/solve, POST /api/value-iteration/trace, POST /api/inspect-cell")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down API server.")
        server.server_close()


if __name__ == "__main__":
    main()
