# Artificial Intelligence — Assignment 4: Reinforcement Learning

Implementation of **Value Iteration** and **Policy Iteration** from scratch for a stochastic 5 × 5 grid-world Markov Decision Process (MDP) with leaving-state rewards, wall collisions, Exit-only terminal states, and discount factor `γ = 0.95`.

---

## Project Overview

The agent operates in a 5 × 5 grid world (25 states) with reward structure:

| Col 0 | Col 1 | Col 2 | Col 3 | Col 4 |
| :---: | :---: | :---: | :---: | :---: |
| **R1** (Exit) | `1` | `0` | `-1` | **R2** (Exit) |
| `2` | `1` | `0` | `-1` | `-2` |
| `2` | `1` | `0` | `-1` | `-2` |
| `2` | `1` | `0` | `-1` | `-2` |
| `2` | `1` | `0` | `-1` | `-2` |

### Key MDP Properties
- **Terminal states**: `R1` at `(0, 0)` and `R2` at `(0, 4)`. Only the `Exit` action is available, collecting the terminal reward and terminating the episode (`V(R1) = R1`, `V(R2) = R2` remain fixed).
- **Leaving-state rewards**: The agent receives `R(s)` when **leaving** state `s`, regardless of destination `s'`.
- **Stochastic transitions**: `0.7` probability in the intended direction; `0.1` in each of the other three directions.
- **Wall collisions**: Attempts to move outside the 5 × 5 grid leave the agent in its current state. Probabilities of outcomes leading to the same state are summed so every `(s, a)` sums to `1.0`.
- **Discount factor**: `γ = 0.95`.
- **Convergence threshold**: `θ = 1e-10`.
- **Reward configurations**:
  1. Configuration 1: `R1 = 100, R2 = 110`
  2. Configuration 2: `R1 = 10,  R2 = 100`
  3. Configuration 3: `R1 = 1,   R2 = 10`
  4. Configuration 4: `R1 = 10,  R2 = 15`
- **Bonus Policy Iteration**: Always initialized from a **reproducible random policy** (`seed = 42`), NOT from Value Iteration output.

---

## Project Structure

```text
fourth_assignment/
├── src/
│   ├── config.py             # Constants, grid rewards, actions, tolerances, seed
│   ├── environment.py        # GridWorldMDP class & merged transition model
│   ├── value_iteration.py    # Synchronous Value Iteration & greedy policy extraction
│   ├── policy_iteration.py   # Random init, Policy Evaluation, Improvement, Stability
│   ├── visualization.py      # Vector SVG figure generator (zero external dependencies)
│   ├── main.py               # Runs all 4 configurations, saves JSON/summary/SVGs
│   └── generate_report.py    # Builds report/report.html & exports PDF (if browser available)
├── tests/
│   └── test_mdp.py           # Automated unittest suite (11 mathematical checks)
├── results/
│   ├── results.json          # Complete structured numerical results & Q-values
│   ├── summary.txt           # Formatted console summary of all runs
│   └── figures/              # 10 publication-grade SVG visualizations
├── report/
│   ├── report.html           # Complete academic report with embedded SVGs
│   └── Assignment4_RL_Report.pdf
├── requirements.txt
└── README.md
```

---

## Installation

No third-party Python packages are required. Only **Python 3.10+** (standard library) is needed.

To export the HTML report to PDF automatically, Google Chrome or Microsoft Edge must be installed (or open `report/report.html` in any browser and use *Print → Save as PDF*).

---

## How to Run and Reproduce Results

From the project root directory (`fourth_assignment`):

1. **Run the automated mathematical test suite (11 checks):**
   ```bash
   python tests/test_mdp.py
   ```
   *(If `python` is not on PATH on Windows, use `C:\msys64\ucrt64\bin\python.exe` or your local Python 3 executable.)*

2. **Execute Value Iteration & Policy Iteration for all 4 reward configurations and regenerate all figures:**
   ```bash
   python src/main.py
   ```
   Outputs generated:
   - `results/results.json`
   - `results/summary.txt`
   - `results/figures/config{1-4}_overview.svg`
   - `results/figures/config{1-4}_vi_vs_pi.svg`
   - `results/figures/all_policies_comparison.svg`
   - `results/figures/convergence_analysis.svg`

3. **Generate the academic HTML & PDF report from `results/results.json`:**
   ```bash
   python src/generate_report.py
   ```
   Outputs generated:
   - `report/report.html`
   - `report/Assignment4_RL_Report.pdf` (when Chrome/Edge is detected)

### Reproducibility
All Policy Iteration runs start from the deterministic pseudo-random seed `RANDOM_SEED = 42` defined in `src/config.py`, and action tie-breaking uses the fixed order `("Up", "Down", "Right", "Left")`. Exact results are reproduced identically across runs.

---

## Summary of Key Results

| Config | (R1, R2) | VI Iters | PI Outer Steps | PI Eval Sweeps | max \|V_VI − V_PI\| | Policy Match | Notable Behavior |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **1** | (100, 110) | 80 | 3 | 495 | 2.69e-11 | Exact | Splits basin between R1 (left/bottom-center) and R2 (right/upper-center) |
| **2** | (10, 100) | 86 | 4 | 663 | 9.48e-12 | Exact | Every non-terminal state routes toward R2, crossing negative columns |
| **3** | (1, 10) | 460 | 3 | 1127 | 3.86e-11 | Exact | Avoids both terminals; farms +2 column near (4, 0) (`Down`/`Left` tie) |
| **4** | (10, 15) | 457 | 4 | 1414 | 2.05e-11 | Exact | Same avoidance behavior; max value `36.87` at `(4, 0)` exceeds both R1 & R2 |

All 11 automated tests pass, including an independent Gaussian elimination verification of `(I − γ P^π) V = R`.
