"""From-scratch Value Iteration algorithm for the 5x5 stochastic grid world."""

from dataclasses import dataclass
from typing import Dict, List

from config import ACTIONS, EXIT_ACTION, THETA, TIE_TOL, State
from environment import GridWorldMDP


@dataclass
class ValueIterationResult:
    """Outputs and diagnostics from a Value Iteration run."""

    values: Dict[State, float]
    policy: Dict[State, str]
    q_values: Dict[State, Dict[str, float]]
    tied_actions: Dict[State, List[str]]
    iterations: int
    final_delta: float
    delta_history: List[float]
    bellman_residual: float


def extract_greedy_policy(
    mdp: GridWorldMDP,
    values: Dict[State, float],
    tie_tol: float = TIE_TOL,
) -> tuple[Dict[State, str], Dict[State, Dict[str, float]], Dict[State, List[str]]]:
    """Extract optimal deterministic policy, Q-values, and tied optimal actions.

    Actions are evaluated in deterministic order (Up, Down, Right, Left).
    Any action whose Q-value lies within `tie_tol` of the maximum is recorded
    in `tied_actions[state]`.
    """
    policy: Dict[State, str] = {}
    q_values: Dict[State, Dict[str, float]] = {}
    tied_actions: Dict[State, List[str]] = {}

    for state in mdp.states:
        if mdp.is_terminal(state):
            policy[state] = EXIT_ACTION
            q_values[state] = {EXIT_ACTION: mdp.get_reward(state)}
            tied_actions[state] = [EXIT_ACTION]
            continue

        state_q: Dict[str, float] = {
            action: mdp.expected_return(state, action, values) for action in ACTIONS
        }
        best_action = max(ACTIONS, key=lambda a: state_q[a])
        best_q = state_q[best_action]
        ties = [a for a in ACTIONS if abs(best_q - state_q[a]) <= tie_tol]

        policy[state] = best_action
        q_values[state] = state_q
        tied_actions[state] = ties

    return policy, q_values, tied_actions


def compute_bellman_residual(
    mdp: GridWorldMDP, values: Dict[State, float]
) -> float:
    """Return max_s |V(s) - max_a sum_{s'} P(s'|s,a)[R(s) + gamma V(s')]|."""
    max_res = 0.0
    for state in mdp.states:
        if mdp.is_terminal(state):
            res = abs(values[state] - mdp.get_reward(state))
        else:
            best_q = max(
                mdp.expected_return(state, action, values) for action in ACTIONS
            )
            res = abs(values[state] - best_q)
        if res > max_res:
            max_res = res
    return max_res


def value_iteration(
    mdp: GridWorldMDP,
    theta: float = THETA,
    max_iterations: int = 100_000,
    tie_tol: float = TIE_TOL,
) -> ValueIterationResult:
    """Run synchronous Value Iteration using the Bellman optimality equation.

    V_{k+1}(s) = max_a sum_{s'} P(s' | s, a) * [R(s) + gamma * V_k(s')]

    Terminal states R1 and R2 keep their assigned reward values fixed.
    """
    values = mdp.initialize_values()
    delta_history: List[float] = []
    iteration = 0
    final_delta = float("inf")

    for iteration in range(1, max_iterations + 1):
        new_values: Dict[State, float] = {}
        delta = 0.0

        for state in mdp.states:
            if mdp.is_terminal(state):
                # Keep terminal state values fixed: V(R1) = R1, V(R2) = R2
                new_values[state] = mdp.get_reward(state)
                continue

            best_q = max(
                mdp.expected_return(state, action, values) for action in ACTIONS
            )
            new_values[state] = best_q
            diff = abs(new_values[state] - values[state])
            if diff > delta:
                delta = diff

        values = new_values
        delta_history.append(delta)
        final_delta = delta

        if delta < theta:
            break
    else:
        raise RuntimeError(
            f"Value Iteration did not converge within {max_iterations} iterations "
            f"(final delta = {final_delta:.3e})."
        )

    policy, q_values, tied_actions = extract_greedy_policy(
        mdp, values, tie_tol=tie_tol
    )
    bellman_residual = compute_bellman_residual(mdp, values)

    return ValueIterationResult(
        values=values,
        policy=policy,
        q_values=q_values,
        tied_actions=tied_actions,
        iterations=iteration,
        final_delta=final_delta,
        delta_history=delta_history,
        bellman_residual=bellman_residual,
    )
