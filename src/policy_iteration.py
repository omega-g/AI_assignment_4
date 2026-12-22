"""From-scratch Policy Iteration algorithm with random policy initialization."""

import random
from dataclasses import dataclass
from typing import Dict, List, Tuple

from config import ACTIONS, EXIT_ACTION, RANDOM_SEED, THETA, TIE_TOL, State
from environment import GridWorldMDP
from value_iteration import compute_bellman_residual, extract_greedy_policy


@dataclass
class PolicyIterationStep:
    """Diagnostics captured during one Policy Iteration cycle."""

    iteration: int
    eval_sweeps: int
    eval_final_delta: float
    actions_changed: int
    policy_stable: bool


@dataclass
class PolicyIterationResult:
    """Outputs and diagnostics from a Policy Iteration run."""

    seed: int
    initial_policy: Dict[State, str]
    values: Dict[State, float]
    policy: Dict[State, str]
    q_values: Dict[State, Dict[str, float]]
    tied_actions: Dict[State, List[str]]
    iterations: int
    total_eval_sweeps: int
    step_history: List[PolicyIterationStep]
    bellman_residual: float


def generate_random_policy(mdp: GridWorldMDP, seed: int = RANDOM_SEED) -> Dict[State, str]:
    """Generate a reproducible random policy for all non-terminal states.

    Terminal states are always assigned the Exit action.
    """
    rng = random.Random(seed)
    policy: Dict[State, str] = {}
    for state in mdp.states:
        if mdp.is_terminal(state):
            policy[state] = EXIT_ACTION
        else:
            policy[state] = rng.choice(ACTIONS)
    return policy


def policy_evaluation(
    mdp: GridWorldMDP,
    policy: Dict[State, str],
    theta: float = THETA,
    initial_values: Dict[State, float] | None = None,
    max_sweeps: int = 100_000,
) -> Tuple[Dict[State, float], int, float]:
    """Evaluate policy pi using the Bellman expectation equation.

    V^pi_{k+1}(s) = sum_{s'} P(s' | s, pi(s)) * [R(s) + gamma * V^pi_k(s')]

    Terminal states remain fixed at their assigned reward values.
    """
    if initial_values is None:
        values = mdp.initialize_values()
    else:
        values = dict(initial_values)
        for t in mdp.terminal_states:
            values[t] = mdp.get_reward(t)

    sweeps = 0
    final_delta = float("inf")

    for sweeps in range(1, max_sweeps + 1):
        new_values: Dict[State, float] = {}
        delta = 0.0

        for state in mdp.states:
            if mdp.is_terminal(state):
                new_values[state] = mdp.get_reward(state)
                continue

            action = policy[state]
            new_values[state] = mdp.expected_return(state, action, values)
            diff = abs(new_values[state] - values[state])
            if diff > delta:
                delta = diff

        values = new_values
        final_delta = delta

        if delta < theta:
            break
    else:
        raise RuntimeError(
            f"Policy Evaluation did not converge within {max_sweeps} sweeps "
            f"(final delta = {final_delta:.3e})."
        )

    return values, sweeps, final_delta


def policy_improvement(
    mdp: GridWorldMDP,
    values: Dict[State, float],
    current_policy: Dict[State, str],
    tie_tol: float = TIE_TOL,
) -> Tuple[Dict[State, str], bool, int]:
    """Perform one greedy policy improvement step over all non-terminal states.

    To avoid oscillation among numerically tied optimal actions, the existing
    action is preserved if its Q-value is within `tie_tol` of the maximum.
    """
    new_policy: Dict[State, str] = {}
    actions_changed = 0

    for state in mdp.states:
        if mdp.is_terminal(state):
            new_policy[state] = EXIT_ACTION
            continue

        old_action = current_policy[state]
        q_scores = {
            action: mdp.expected_return(state, action, values) for action in ACTIONS
        }
        best_action = max(ACTIONS, key=lambda a: q_scores[a])
        best_q = q_scores[best_action]

        if abs(best_q - q_scores[old_action]) <= tie_tol:
            chosen_action = old_action
        else:
            chosen_action = best_action

        new_policy[state] = chosen_action
        if chosen_action != old_action:
            actions_changed += 1

    policy_stable = actions_changed == 0
    return new_policy, policy_stable, actions_changed


def policy_iteration(
    mdp: GridWorldMDP,
    seed: int = RANDOM_SEED,
    theta: float = THETA,
    tie_tol: float = TIE_TOL,
    max_iterations: int = 1_000,
) -> PolicyIterationResult:
    """Run Policy Iteration starting from a randomly generated initial policy."""
    initial_policy = generate_random_policy(mdp, seed=seed)
    policy = dict(initial_policy)
    values = mdp.initialize_values()

    step_history: List[PolicyIterationStep] = []
    total_eval_sweeps = 0
    iteration = 0

    for iteration in range(1, max_iterations + 1):
        # Step 2: Policy Evaluation (warm-started from previous values for efficiency)
        values, eval_sweeps, eval_delta = policy_evaluation(
            mdp, policy, theta=theta, initial_values=values
        )
        total_eval_sweeps += eval_sweeps

        # Step 3: Policy Improvement
        new_policy, policy_stable, actions_changed = policy_improvement(
            mdp, values, policy, tie_tol=tie_tol
        )

        step_history.append(
            PolicyIterationStep(
                iteration=iteration,
                eval_sweeps=eval_sweeps,
                eval_final_delta=eval_delta,
                actions_changed=actions_changed,
                policy_stable=policy_stable,
            )
        )

        policy = new_policy

        # Step 4: Policy Stability check
        if policy_stable:
            break
    else:
        raise RuntimeError(
            f"Policy Iteration did not stabilize within {max_iterations} iterations."
        )

    # Extract final Q-values and tie information (keeping PI's stabilized policy intact)
    _, q_values, tied_actions = extract_greedy_policy(mdp, values, tie_tol=tie_tol)
    bellman_residual = compute_bellman_residual(mdp, values)

    return PolicyIterationResult(
        seed=seed,
        initial_policy=initial_policy,
        values=values,
        policy=policy,
        q_values=q_values,
        tied_actions=tied_actions,
        iterations=iteration,
        total_eval_sweeps=total_eval_sweeps,
        step_history=step_history,
        bellman_residual=bellman_residual,
    )
