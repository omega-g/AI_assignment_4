"""Automated mathematical verification suite for the 5x5 grid-world MDP."""

import math
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from config import (
    ACTIONS,
    BASE_REWARD_GRID,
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
    UNINTENDED_PROB,
)
from environment import GridWorldMDP
from policy_iteration import (
    generate_random_policy,
    policy_evaluation,
    policy_improvement,
    policy_iteration,
)
from value_iteration import value_iteration


class TestGridWorldEnvironment(unittest.TestCase):
    """Verify state space, reward grid, terminal states, and transitions."""

    def setUp(self) -> None:
        self.mdp = GridWorldMDP(r1=100.0, r2=110.0)

    def test_grid_dimensions_and_state_count(self) -> None:
        self.assertEqual(self.mdp.rows, GRID_ROWS)
        self.assertEqual(self.mdp.cols, GRID_COLS)
        self.assertEqual(len(self.mdp.states), 25)
        self.assertEqual(len(set(self.mdp.states)), 25)

    def test_terminal_states_and_exit_only(self) -> None:
        self.assertEqual(TERMINAL_R1, (0, 0))
        self.assertEqual(TERMINAL_R2, (0, 4))
        for t in (TERMINAL_R1, TERMINAL_R2):
            self.assertTrue(self.mdp.is_terminal(t))
            self.assertEqual(self.mdp.available_actions(t), (EXIT_ACTION,))
            with self.assertRaises(ValueError):
                self.mdp.get_transitions(t, "Up")
        for s in self.mdp.states:
            if s not in (TERMINAL_R1, TERMINAL_R2):
                self.assertFalse(self.mdp.is_terminal(s))
                self.assertEqual(self.mdp.available_actions(s), ACTIONS)

    def test_reward_grid_values(self) -> None:
        self.assertEqual(self.mdp.get_reward((0, 0)), 100.0)
        self.assertEqual(self.mdp.get_reward((0, 4)), 110.0)
        for r in range(5):
            for c in range(5):
                if (r, c) not in (TERMINAL_R1, TERMINAL_R2):
                    self.assertEqual(self.mdp.get_reward((r, c)), BASE_REWARD_GRID[r][c])

    def test_transition_probabilities_sum_to_one(self) -> None:
        for s in self.mdp.states:
            if self.mdp.is_terminal(s):
                continue
            for a in ACTIONS:
                trans = self.mdp.get_transitions(s, a)
                total = sum(trans.values())
                self.assertAlmostEqual(total, 1.0, places=12, msg=f"Failed at {s}, {a}")
                for ns, p in trans.items():
                    self.assertGreater(p, 0.0)
                    self.assertLessEqual(p, 1.0)
                    self.assertIn(ns, self.mdp.states)

    def test_interior_transition_distribution(self) -> None:
        s = (2, 2)
        trans = self.mdp.get_transitions(s, "Up")
        self.assertAlmostEqual(trans[(1, 2)], INTENDED_PROB, places=12)
        self.assertAlmostEqual(trans[(3, 2)], UNINTENDED_PROB, places=12)
        self.assertAlmostEqual(trans[(2, 1)], UNINTENDED_PROB, places=12)
        self.assertAlmostEqual(trans[(2, 3)], UNINTENDED_PROB, places=12)

        trans_r = self.mdp.get_transitions(s, "Right")
        self.assertAlmostEqual(trans_r[(2, 3)], INTENDED_PROB, places=12)
        self.assertAlmostEqual(trans_r[(2, 1)], UNINTENDED_PROB, places=12)
        self.assertAlmostEqual(trans_r[(1, 2)], UNINTENDED_PROB, places=12)
        self.assertAlmostEqual(trans_r[(3, 2)], UNINTENDED_PROB, places=12)

    def test_wall_collision_probability_merging(self) -> None:
        # Bottom-left corner (4, 0): Down and Left both hit walls and stay at (4, 0)
        trans_down = self.mdp.get_transitions((4, 0), "Down")
        self.assertAlmostEqual(trans_down[(4, 0)], 0.7 + 0.1, places=12)
        self.assertAlmostEqual(trans_down[(3, 0)], 0.1, places=12)
        self.assertAlmostEqual(trans_down[(4, 1)], 0.1, places=12)

        trans_up = self.mdp.get_transitions((4, 0), "Up")
        self.assertAlmostEqual(trans_up[(4, 0)], 0.1 + 0.1, places=12)
        self.assertAlmostEqual(trans_up[(3, 0)], 0.7, places=12)
        self.assertAlmostEqual(trans_up[(4, 1)], 0.1, places=12)

        # Top edge (0, 2): Up hits wall -> stays at (0, 2)
        trans_edge = self.mdp.get_transitions((0, 2), "Up")
        self.assertAlmostEqual(trans_edge[(0, 2)], 0.7, places=12)
        self.assertAlmostEqual(trans_edge[(1, 2)], 0.1, places=12)
        self.assertAlmostEqual(trans_edge[(0, 1)], 0.1, places=12)
        self.assertAlmostEqual(trans_edge[(0, 3)], 0.1, places=12)

    def test_leaving_state_reward_convention(self) -> None:
        # With zero future values, Q(s, a) MUST equal R(s) regardless of destination s'
        zero_vals = {s: 0.0 for s in self.mdp.states}
        for s in self.mdp.states:
            if self.mdp.is_terminal(s):
                self.assertAlmostEqual(
                    self.mdp.expected_return(s, EXIT_ACTION, zero_vals),
                    self.mdp.get_reward(s),
                    places=12,
                )
            else:
                for a in ACTIONS:
                    q = self.mdp.expected_return(s, a, zero_vals)
                    self.assertAlmostEqual(q, self.mdp.get_reward(s), places=12)

        # With non-zero V(s'), Q(s, a) = R(s) + gamma * sum P(s'|s,a) V(s')
        test_vals = {s: float(s[0] * 10 + s[1]) for s in self.mdp.states}
        s = (1, 0)  # R(s) = 2
        q_up = self.mdp.expected_return(s, "Up", test_vals)
        expected_v = (
            0.7 * test_vals[(0, 0)]
            + 0.1 * test_vals[(2, 0)]
            + 0.1 * test_vals[(1, 0)]  # Left hits wall
            + 0.1 * test_vals[(1, 1)]
        )
        self.assertAlmostEqual(q_up, 2.0 + GAMMA * expected_v, places=12)


class TestAlgorithmsAndEquivalence(unittest.TestCase):
    """Verify Value Iteration, Policy Iteration, and their equivalence."""

    def test_discount_factor(self) -> None:
        self.assertAlmostEqual(GAMMA, 0.95, places=12)

    def test_random_initial_policy_is_reproducible_and_valid(self) -> None:
        mdp = GridWorldMDP(r1=10.0, r2=15.0)
        p1 = generate_random_policy(mdp, seed=RANDOM_SEED)
        p2 = generate_random_policy(mdp, seed=RANDOM_SEED)
        p3 = generate_random_policy(mdp, seed=RANDOM_SEED + 1)
        self.assertEqual(p1, p2)
        self.assertNotEqual(p1, p3)
        self.assertEqual(p1[TERMINAL_R1], EXIT_ACTION)
        self.assertEqual(p1[TERMINAL_R2], EXIT_ACTION)
        for s in mdp.states:
            if not mdp.is_terminal(s):
                self.assertIn(p1[s], ACTIONS)

        # Ensure random policy is genuinely distinct from the optimal policy
        vi = value_iteration(mdp, theta=THETA)
        self.assertNotEqual(p1, vi.policy)

    def test_all_configurations_vi_and_pi(self) -> None:
        for cfg in REWARD_CONFIGS:
            with self.subTest(config=cfg.name):
                mdp = GridWorldMDP(r1=cfg.r1, r2=cfg.r2, gamma=GAMMA)
                vi = value_iteration(mdp, theta=THETA)
                pi = policy_iteration(mdp, seed=RANDOM_SEED, theta=THETA)

                # Terminal values remain strictly fixed
                self.assertEqual(vi.values[TERMINAL_R1], cfg.r1)
                self.assertEqual(vi.values[TERMINAL_R2], cfg.r2)
                self.assertEqual(pi.values[TERMINAL_R1], cfg.r1)
                self.assertEqual(pi.values[TERMINAL_R2], cfg.r2)

                # Terminal policies remain Exit
                self.assertEqual(vi.policy[TERMINAL_R1], EXIT_ACTION)
                self.assertEqual(vi.policy[TERMINAL_R2], EXIT_ACTION)
                self.assertEqual(pi.policy[TERMINAL_R1], EXIT_ACTION)
                self.assertEqual(pi.policy[TERMINAL_R2], EXIT_ACTION)

                # Convergence residuals satisfy tolerance
                self.assertLess(vi.final_delta, THETA)
                self.assertLess(vi.bellman_residual, 1e-8)
                self.assertLess(pi.bellman_residual, 1e-8)

                # Policy Iteration started randomly and ended stable
                self.assertNotEqual(pi.initial_policy, vi.policy)
                self.assertTrue(pi.step_history[-1].policy_stable)
                self.assertEqual(pi.step_history[-1].actions_changed, 0)

                # Verify policy evaluation matches exact Bellman expectation
                eval_vals, _, _ = policy_evaluation(mdp, pi.policy, theta=THETA)
                for s in mdp.states:
                    self.assertAlmostEqual(eval_vals[s], pi.values[s], places=8)

                # Verify extracted policy is greedy w.r.t. final values
                _, stable, changed = policy_improvement(mdp, vi.values, vi.policy)
                self.assertTrue(stable)
                self.assertEqual(changed, 0)

                # Cross-algorithm numeric equivalence
                for s in mdp.states:
                    self.assertAlmostEqual(
                        vi.values[s],
                        pi.values[s],
                        delta=1e-7,
                        msg=f"Value mismatch at {s} in {cfg.name}",
                    )
                    if not mdp.is_terminal(s):
                        # Policy equivalence in Q-value (allows exact ties)
                        q_vi = vi.q_values[s][vi.policy[s]]
                        q_pi = vi.q_values[s][pi.policy[s]]
                        self.assertAlmostEqual(
                            q_vi,
                            q_pi,
                            delta=1e-8,
                            msg=f"Non-equivalent policy action at {s} in {cfg.name}",
                        )

    def test_exact_linear_system_consistency_for_pi(self) -> None:
        """Verify PI values solve (I - gamma P^pi) V = R directly via Gaussian elimination."""
        mdp = GridWorldMDP(r1=10.0, r2=100.0, gamma=GAMMA)
        pi = policy_iteration(mdp, seed=RANDOM_SEED, theta=THETA)

        non_terminals = [s for s in mdp.states if not mdp.is_terminal(s)]
        idx = {s: i for i, s in enumerate(non_terminals)}
        n = len(non_terminals)

        # Build augmented matrix [A | b] where A = I - gamma P_NN, b = R_N + gamma P_NT R_T
        aug = [[0.0] * (n + 1) for _ in range(n)]
        for i, s in enumerate(non_terminals):
            aug[i][i] = 1.0
            rhs = mdp.get_reward(s)
            action = pi.policy[s]
            for ns, prob in mdp.get_transitions(s, action).items():
                if mdp.is_terminal(ns):
                    rhs += GAMMA * prob * mdp.get_reward(ns)
                else:
                    aug[i][idx[ns]] -= GAMMA * prob
            aug[i][n] = rhs

        # Gaussian elimination with partial pivoting
        for col in range(n):
            pivot = max(range(col, n), key=lambda r: abs(aug[r][col]))
            aug[col], aug[pivot] = aug[pivot], aug[col]
            pv = aug[col][col]
            for j in range(col, n + 1):
                aug[col][j] /= pv
            for r in range(n):
                if r != col:
                    factor = aug[r][col]
                    for j in range(col, n + 1):
                        aug[r][j] -= factor * aug[col][j]

        for i, s in enumerate(non_terminals):
            exact_v = aug[i][n]
            self.assertAlmostEqual(
                pi.values[s], exact_v, delta=1e-7, msg=f"Exact check failed at {s}"
            )
            self.assertTrue(math.isfinite(exact_v))


if __name__ == "__main__":
    unittest.main(verbosity=2)
