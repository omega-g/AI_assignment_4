"""Main entry point to run Value Iteration and Policy Iteration experiments."""

import json
import sys
from pathlib import Path
from typing import Dict, List

# Ensure sibling imports work when invoked from any working directory
SRC_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SRC_DIR.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from config import (
    ACTION_ARROWS,
    GAMMA,
    GRID_COLS,
    GRID_ROWS,
    RANDOM_SEED,
    REWARD_CONFIGS,
    THETA,
    TIE_TOL,
)
from environment import GridWorldMDP
from policy_iteration import policy_iteration
from value_iteration import value_iteration
from visualization import generate_all_visualizations


def format_matrix_str(matrix: List[List[float]], decimals: int = 2, width: int = 9) -> str:
    """Format a 5x5 numeric matrix as aligned text."""
    lines = []
    for row in matrix:
        lines.append("  " + " ".join(f"{val:{width}.{decimals}f}" for val in row))
    return "\n".join(lines)


def format_policy_str(matrix: List[List[str]], width: int = 6) -> str:
    """Format a 5x5 policy matrix using arrows and EXIT."""
    lines = []
    for row in matrix:
        lines.append("  " + " ".join(f"{ACTION_ARROWS[a]:^{width}}" for a in row))
    return "\n".join(lines)


def serialize_q_values(
    mdp: GridWorldMDP, q_values: Dict
) -> List[List[Dict[str, float]]]:
    return [
        [q_values[(r, c)] for c in range(mdp.cols)]
        for r in range(mdp.rows)
    ]


def serialize_ties(
    mdp: GridWorldMDP, tied_actions: Dict
) -> List[List[List[str]]]:
    return [
        [tied_actions[(r, c)] for c in range(mdp.cols)]
        for r in range(mdp.rows)
    ]


def run_all_experiments() -> dict:
    """Execute Value Iteration and Policy Iteration for all 4 reward configurations."""
    config_results: List[dict] = []

    for cfg in REWARD_CONFIGS:
        mdp = GridWorldMDP(r1=cfg.r1, r2=cfg.r2, gamma=GAMMA)
        vi = value_iteration(mdp, theta=THETA, tie_tol=TIE_TOL)
        pi = policy_iteration(mdp, seed=RANDOM_SEED, theta=THETA, tie_tol=TIE_TOL)

        # Cross-algorithm comparison
        max_value_diff = max(
            abs(vi.values[s] - pi.values[s]) for s in mdp.states
        )
        direct_policy_diffs = []
        non_tie_policy_diffs = []
        for s in mdp.states:
            if vi.policy[s] != pi.policy[s]:
                direct_policy_diffs.append({
                    "state": list(s),
                    "vi_action": vi.policy[s],
                    "pi_action": pi.policy[s],
                    "vi_q_for_vi": vi.q_values[s][vi.policy[s]],
                    "vi_q_for_pi": vi.q_values[s][pi.policy[s]],
                    "q_gap": abs(vi.q_values[s][vi.policy[s]] - vi.q_values[s][pi.policy[s]]),
                })
                if abs(vi.q_values[s][vi.policy[s]] - vi.q_values[s][pi.policy[s]]) > 1e-9:
                    non_tie_policy_diffs.append(list(s))

        # Ties detected in optimal Q-values
        vi_ties = [
            {"state": list(s), "actions": vi.tied_actions[s]}
            for s in mdp.states
            if not mdp.is_terminal(s) and len(vi.tied_actions[s]) > 1
        ]

        config_results.append({
            "config_id": cfg.config_id,
            "name": cfg.name,
            "r1": cfg.r1,
            "r2": cfg.r2,
            "reward_grid": mdp.reward_grid,
            "value_iteration": {
                "iterations": vi.iterations,
                "final_delta": vi.final_delta,
                "bellman_residual": vi.bellman_residual,
                "values": mdp.values_to_matrix(vi.values),
                "policy": mdp.policy_to_matrix(vi.policy),
                "q_values": serialize_q_values(mdp, vi.q_values),
                "tied_actions": serialize_ties(mdp, vi.tied_actions),
                "ties_list": vi_ties,
                "delta_history": vi.delta_history,
            },
            "policy_iteration": {
                "seed": pi.seed,
                "iterations": pi.iterations,
                "total_eval_sweeps": pi.total_eval_sweeps,
                "bellman_residual": pi.bellman_residual,
                "initial_policy": mdp.policy_to_matrix(pi.initial_policy),
                "values": mdp.values_to_matrix(pi.values),
                "policy": mdp.policy_to_matrix(pi.policy),
                "q_values": serialize_q_values(mdp, pi.q_values),
                "tied_actions": serialize_ties(mdp, pi.tied_actions),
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
            },
            "comparison": {
                "max_value_diff": max_value_diff,
                "exact_policy_match": len(direct_policy_diffs) == 0,
                "direct_policy_differences": direct_policy_diffs,
                "non_tie_differences": non_tie_policy_diffs,
            },
        })

    return {
        "grid_rows": GRID_ROWS,
        "grid_cols": GRID_COLS,
        "gamma": GAMMA,
        "theta": THETA,
        "tie_tol": TIE_TOL,
        "random_seed": RANDOM_SEED,
        "configurations": config_results,
    }


def build_summary_text(results: dict) -> str:
    """Create a human-readable summary of all numerical results."""
    parts = [
        "=" * 78,
        "ARTIFICIAL INTELLIGENCE - ASSIGNMENT 4: REINFORCEMENT LEARNING",
        f"5x5 Stochastic Grid World | gamma = {results['gamma']} | theta = {results['theta']:.0e} | PI seed = {results['random_seed']}",
        "=" * 78,
        "",
    ]

    for cfg in results["configurations"]:
        vi = cfg["value_iteration"]
        pi = cfg["policy_iteration"]
        cmp_res = cfg["comparison"]

        parts.extend([
            "-" * 78,
            f"{cfg['name']}: R1 = {cfg['r1']:g}, R2 = {cfg['r2']:g}",
            "-" * 78,
            "Reward Grid:",
            format_matrix_str(cfg["reward_grid"], decimals=0, width=6),
            "",
            f"VALUE ITERATION (converged in {vi['iterations']} iterations, final delta = {vi['final_delta']:.3e}, residual = {vi['bellman_residual']:.3e}):",
            "State-Value Function V*(s):",
            format_matrix_str(vi["values"], decimals=4, width=10),
            "",
            "Optimal Policy:",
            format_policy_str(vi["policy"]),
            "",
            f"Tied optimal actions: {vi['ties_list'] if vi['ties_list'] else 'None'}",
            "",
            f"POLICY ITERATION (seed={pi['seed']}, {pi['iterations']} policy improvement iterations, {pi['total_eval_sweeps']} total eval sweeps, residual = {pi['bellman_residual']:.3e}):",
            "Initial Random Policy:",
            format_policy_str(pi["initial_policy"]),
            "",
            "Step-by-step PI history:",
        ])
        for st in pi["step_history"]:
            parts.append(
                f"  Iter {st['iteration']}: eval_sweeps={st['eval_sweeps']}, "
                f"eval_delta={st['eval_final_delta']:.2e}, "
                f"actions_changed={st['actions_changed']}, stable={st['policy_stable']}"
            )
        parts.extend([
            "",
            "Final State-Value Function V*(s):",
            format_matrix_str(pi["values"], decimals=4, width=10),
            "",
            "Final Optimal Policy:",
            format_policy_str(pi["policy"]),
            "",
            "VI vs PI Comparison:",
            f"  max |V_VI(s) - V_PI(s)| = {cmp_res['max_value_diff']:.3e}",
            f"  Exact policy match      = {cmp_res['exact_policy_match']}",
            f"  Non-tie differences     = {cmp_res['non_tie_differences']}",
            "",
        ])

    return "\n".join(parts)


def main() -> None:
    results_dir = PROJECT_ROOT / "results"
    figures_dir = results_dir / "figures"
    results_dir.mkdir(parents=True, exist_ok=True)

    results = run_all_experiments()

    json_path = results_dir / "results.json"
    json_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    summary = build_summary_text(results)
    summary_path = results_dir / "summary.txt"
    summary_path.write_text(summary, encoding="utf-8")

    generated_svgs = generate_all_visualizations(results, figures_dir)

    print(summary)
    print(f"Saved JSON results : {json_path}")
    print(f"Saved text summary : {summary_path}")
    print(f"Generated {len(generated_svgs)} SVG figures in: {figures_dir}")


if __name__ == "__main__":
    main()
