"""Configuration constants for the 5x5 stochastic grid-world MDP assignment."""

from dataclasses import dataclass
from typing import Dict, List, Tuple

State = Tuple[int, int]

# Grid dimensions
GRID_ROWS: int = 5
GRID_COLS: int = 5

# Special terminal states
TERMINAL_R1: State = (0, 0)
TERMINAL_R2: State = (0, 4)
TERMINAL_STATES: Tuple[State, State] = (TERMINAL_R1, TERMINAL_R2)

# Action definitions (deterministic order used for tie-breaking and reporting)
ACTIONS: Tuple[str, ...] = ("Up", "Down", "Right", "Left")
EXIT_ACTION: str = "Exit"

ACTION_DELTAS: Dict[str, Tuple[int, int]] = {
    "Up": (-1, 0),
    "Down": (1, 0),
    "Right": (0, 1),
    "Left": (0, -1),
}

ACTION_ARROWS: Dict[str, str] = {
    "Up": "↑",
    "Down": "↓",
    "Right": "→",
    "Left": "←",
    "Exit": "EXIT",
}

# Stochastic transition probabilities
INTENDED_PROB: float = 0.7
UNINTENDED_PROB: float = 0.1

# Discount factor and numerical tolerances
GAMMA: float = 0.95
THETA: float = 1e-10
TIE_TOL: float = 1e-12

# Reproducible random seed for Policy Iteration initial policy
RANDOM_SEED: int = 42

# Base 5x5 reward grid (entries at (0,0) and (0,4) are replaced by R1 and R2)
BASE_REWARD_GRID: List[List[float]] = [
    [0.0, 1.0, 0.0, -1.0, 0.0],
    [2.0, 1.0, 0.0, -1.0, -2.0],
    [2.0, 1.0, 0.0, -1.0, -2.0],
    [2.0, 1.0, 0.0, -1.0, -2.0],
    [2.0, 1.0, 0.0, -1.0, -2.0],
]


@dataclass(frozen=True)
class RewardConfig:
    """Reward configuration for terminal states R1 and R2."""

    config_id: int
    name: str
    r1: float
    r2: float


REWARD_CONFIGS: Tuple[RewardConfig, ...] = (
    RewardConfig(config_id=1, name="Configuration 1", r1=100.0, r2=110.0),
    RewardConfig(config_id=2, name="Configuration 2", r1=10.0, r2=100.0),
    RewardConfig(config_id=3, name="Configuration 3", r1=1.0, r2=10.0),
    RewardConfig(config_id=4, name="Configuration 4", r1=10.0, r2=15.0),
)
