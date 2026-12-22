# Artificial Intelligence — Assignment 4: Reinforcement Learning

Implementation of **Value Iteration** and **Policy Iteration** from scratch for a stochastic 5 × 5 grid-world Markov Decision Process (MDP) with leaving-state rewards, wall collisions, Exit-only terminal states, and discount factor `γ = 0.95`—paired with a thin Python API adapter and an interactive **Next.js** visualization dashboard.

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
- **Convergence threshold**: `θ = 1e-10` (tie tolerance `1e-12`).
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
├── src/                      # Core MDP implementation (pure Python stdlib)
│   ├── config.py             # Constants, grid rewards, actions, tolerances, seed
│   ├── environment.py        # GridWorldMDP class & merged transition model
│   ├── value_iteration.py    # Synchronous Value Iteration & greedy policy extraction
│   ├── policy_iteration.py   # Random init, Policy Evaluation, Improvement, Stability
│   ├── visualization.py      # Vector SVG figure generator (zero external dependencies)
│   ├── main.py               # Runs all 4 configurations, saves JSON/summary/SVGs
│   └── generate_report.py    # Builds report/report.html & exports PDF (if browser available)
├── api/
│   └── server.py             # Thin zero-dependency Python HTTP API adapter wrapping src/
├── frontend/                 # Interactive Next.js (App Router) dark-theme dashboard
│   ├── src/
│   │   ├── app/              # Layout, global styles, and entry page
│   │   ├── components/       # GridWorld, CellInspector, ConfigSelector, VI Studio, VI vs PI
│   │   └── lib/              # Typed API client, formatting helpers, TypeScript interfaces
│   ├── next.config.ts        # Proxies /api/* to http://127.0.0.1:8000/api/*
│   ├── package.json
│   └── README.md
├── tests/
│   └── test_mdp.py           # Automated unittest suite (11 mathematical checks)
├── results/
│   ├── results.json          # Complete structured numerical results & Q-values
│   ├── summary.txt           # Formatted console summary of all runs
│   └── figures/              # 10 publication-grade SVG visualizations
├── report/
│   ├── report.html           # Complete academic report with embedded SVGs
│   └── Assignment4_RL_Report.pdf
├── run_all.bat               # One-click Windows launcher for backend API + frontend UI
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Prerequisites

- **Python 3.10+** (standard library only — no third-party Python packages are required for `src/`, `api/`, or `tests/`).
- **Node.js 18+** and **npm** (required only for the interactive Next.js dashboard in `frontend/`).
- **Google Chrome or Microsoft Edge** (optional — used to export `report/report.html` to PDF; you can also open the HTML file in any browser and use *Print → Save as PDF*).

---

## Interactive Web Dashboard (Recommended)

Python remains the **single source of truth** for all mathematical calculations—no RL algorithms are duplicated in TypeScript.

### One-Click Launch (Windows)
Run from File Explorer or a terminal:
```bat
run_all.bat
```
- Auto-detects Python (`C:\msys64\ucrt64\bin\python.exe`, `python`, or `py -3`).
- Installs `frontend\node_modules` automatically if missing.
- Starts the Python MDP API on `http://127.0.0.1:8000` and the Next.js UI on `http://127.0.0.1:3000` in separate windows, then opens your browser.
- Uses the production build if `frontend\.next\BUILD_ID` exists; otherwise runs dev mode. Pass `--dev` (`run_all.bat --dev`) to force hot-reload dev mode.
- Close the two terminal windows (or press `Ctrl+C` in each) to stop both servers.

### Manual Launch
```powershell
# Terminal 1 — Python API adapter (from fourth_assignment/)
python api/server.py --host 127.0.0.1 --port 8000

# Terminal 2 — Next.js frontend (from fourth_assignment/)
npm.cmd --prefix frontend install   # first time only
npm.cmd --prefix frontend run dev
```
*(If `python` is not on PATH on Windows, use `C:\msys64\ucrt64\bin\python.exe`.)*

### API Endpoints (`api/server.py`)
| Method | Endpoint | Purpose |
| :---: | :--- | :--- |
| `GET` | `/api/health` | Backend status, MDP constants (`γ`, `θ`, seed), and predefined configs |
| `POST` | `/api/solve` | Solves any `(R1, R2)` pair with Value Iteration & Policy Iteration |
| `POST` | `/api/value-iteration/trace` | Returns iteration-by-iteration VI snapshots (`k = 0` to convergence) |
| `POST` | `/api/inspect-cell` | Computes exact Python Q-values for a state given a 5×5 value matrix |

### Dashboard Features
- **Grid World Dashboard**: Interactive 5×5 grid showing leaving reward (`R`), optimal action arrow (`↑ ↓ → ←` / `EXIT`), state value (`V`), terminal/tie badges, reward vs. value-heatmap tint toggle, and click-to-inspect cell details (exact Q-values for all four actions and merged transition probabilities).
- **Reward Configuration Selector**: Predefined Configurations 1–4 plus validated custom `R1` and `R2` inputs solved live by Python.
- **Value Iteration Studio**: Step-by-step playback (`Start`, `Pause`, `Resume`, `Step −1`, `Step +1`, `Reset`, `Run to Convergence`, speed `1×`–`20×`, iteration scrubber), live metrics (`k`, `Max Δ`, status, final iterations, Bellman residual), Recharts log₁₀ convergence and state-value evolution charts, and numeric value/policy matrices.
- **VI vs. Policy Iteration**: Side-by-side comparison of the seeded random initial policy, VI optimal policy, PI optimal policy, Recharts evaluation-sweep bar chart, and step-by-step PI log.

---

## Running the Core Python Assignment & Reproducing Results

From the project root directory (`fourth_assignment`):

1. **Run the automated mathematical test suite (11 checks):**
   ```bash
   python tests/test_mdp.py
   ```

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
