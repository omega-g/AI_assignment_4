"""5x5 stochastic grid-world Markov Decision Process (MDP) environment."""

from typing import Dict, List, Tuple

from config import (
    ACTION_DELTAS,
    ACTIONS,
    BASE_REWARD_GRID,
    EXIT_ACTION,
    GAMMA,
    GRID_COLS,
    GRID_ROWS,
    INTENDED_PROB,
    TERMINAL_R1,
    TERMINAL_R2,
    TERMINAL_STATES,
    UNINTENDED_PROB,
    State,
)


class GridWorldMDP:
    """Stochastic 5x5 grid world with leaving-state rewards and Exit terminals.

    Reward convention:
        The agent receives R(s) upon LEAVING state s, independent of the
        resulting next state s'. In terminal states R1=(0,0) and R2=(0,4), the
        only available action is Exit, which collects R(s) and ends the episode.
        Consequently, V(R1) = R1 and V(R2) = R2 remain fixed.
    """

    def __init__(
        self,
        r1: float,
        r2: float,
        gamma: float = GAMMA,
        rows: int = GRID_ROWS,
        cols: int = GRID_COLS,
    ) -> None:
        self.rows = rows
        self.cols = cols
        self.r1 = float(r1)
        self.r2 = float(r2)
        self.gamma = float(gamma)

        self.terminal_states: Tuple[State, ...] = TERMINAL_STATES
        self.states: List[State] = [
            (r, c) for r in range(self.rows) for c in range(self.cols)
        ]

        # Build reward grid and lookup dictionary
        self.reward_grid: List[List[float]] = [
            [float(val) for val in row] for row in BASE_REWARD_GRID
        ]
        self.reward_grid[TERMINAL_R1[0]][TERMINAL_R1[1]] = self.r1
        self.reward_grid[TERMINAL_R2[0]][TERMINAL_R2[1]] = self.r2
        self.rewards: Dict[State, float] = {
            (r, c): self.reward_grid[r][c] for r, c in self.states
        }

        # Precompute transition probabilities P(s' | s, a) for all non-terminal states
        self._transitions: Dict[Tuple[State, str], Dict[State, float]] = {}
        self._build_transitions()

    def is_terminal(self, state: State) -> bool:
        """Return True if state is one of the terminal states (R1 or R2)."""
        return state in self.terminal_states

    def available_actions(self, state: State) -> Tuple[str, ...]:
        """Return valid actions for the given state."""
        if self.is_terminal(state):
            return (EXIT_ACTION,)
        return ACTIONS

    def get_reward(self, state: State) -> float:
        """Return the leaving-state reward R(state)."""
        return self.rewards[state]

    def _move(self, state: State, direction: str) -> State:
        """Compute deterministic next state for a movement direction with wall bounce."""
        row, col = state
        dr, dc = ACTION_DELTAS[direction]
        new_row = row + dr
        new_col = col + dc
        if 0 <= new_row < self.rows and 0 <= new_col < self.cols:
            return (new_row, new_col)
        return state  # Wall collision: remain in current state

    def _build_transitions(self) -> None:
        """Build merged transition distribution P(s' | s, a) for all (s, a)."""
        for state in self.states:
            if self.is_terminal(state):
                # Exit terminates the episode; no next state inside the grid.
                continue

            for intended_action in ACTIONS:
                probs: Dict[State, float] = {}
                for outcome_action in ACTIONS:
                    prob = (
                        INTENDED_PROB
                        if outcome_action == intended_action
                        else UNINTENDED_PROB
                    )
                    next_state = self._move(state, outcome_action)
                    # Combine probabilities when wall collisions map to the same state
                    probs[next_state] = probs.get(next_state, 0.0) + prob
                self._transitions[(state, intended_action)] = probs

    def get_transitions(self, state: State, action: str) -> Dict[State, float]:
        """Return mapping {next_state: probability} for a non-terminal (state, action)."""
        if self.is_terminal(state):
            raise ValueError(
                f"Terminal state {state} only allows '{EXIT_ACTION}' and has no grid transitions."
            )
        if action not in ACTIONS:
            raise ValueError(f"Invalid action '{action}' for state {state}.")
        return self._transitions[(state, action)]

    def expected_return(
        self,
        state: State,
        action: str,
        values: Dict[State, float],
    ) -> float:
        """Compute Q(s, a) = sum_{s'} P(s' | s, a) * [R(s) + gamma * V(s')]."""
        if self.is_terminal(state):
            if action != EXIT_ACTION:
                raise ValueError(
                    f"Terminal state {state} only supports '{EXIT_ACTION}'."
                )
            return self.get_reward(state)

        reward_s = self.get_reward(state)
        total = 0.0
        for next_state, prob in self.get_transitions(state, action).items():
            total += prob * (reward_s + self.gamma * values[next_state])
        return total

    def initialize_values(self) -> Dict[State, float]:
        """Initialize state values to 0.0 for non-terminal states and fixed R for terminals."""
        values: Dict[State, float] = {}
        for state in self.states:
            if self.is_terminal(state):
                values[state] = self.get_reward(state)
            else:
                values[state] = 0.0
        return values

    def values_to_matrix(self, values: Dict[State, float]) -> List[List[float]]:
        """Convert a state-value dict to a 5x5 nested list."""
        return [
            [values[(r, c)] for c in range(self.cols)] for r in range(self.rows)
        ]

    def policy_to_matrix(self, policy: Dict[State, str]) -> List[List[str]]:
        """Convert a policy dict to a 5x5 nested list of action names."""
        return [
            [policy[(r, c)] for c in range(self.cols)] for r in range(self.rows)
        ]
