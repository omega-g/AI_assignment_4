# GridWorld RL Lab — Next.js Frontend

Interactive dark-theme dashboard for visualizing the existing 5×5 stochastic grid-world MDP implementation in `../src/` without duplicating any Reinforcement Learning logic in TypeScript.

## Architecture

- **Backend adapter**: `../api/server.py` (zero-dependency Python stdlib HTTP API importing `src/config.py`, `src/environment.py`, `src/value_iteration.py`, and `src/policy_iteration.py` directly).
- **Frontend**: Next.js (App Router), TypeScript, Tailwind CSS, Recharts, Lucide React.
- **Proxy**: `next.config.ts` proxies `/api/*` requests to `http://127.0.0.1:8000/api/*` (override via `PYTHON_API_URL`).

## Running Locally

1. **Start the Python API adapter** (from the repository root `fourth_assignment/`):
   ```powershell
   C:\msys64\ucrt64\bin\python.exe api/server.py
   ```
   *(Or `python api/server.py` if Python 3.10+ is on your `PATH`.)*

2. **Start the Next.js development server** (in a second terminal):
   ```powershell
   npm.cmd --prefix frontend run dev
   ```
   Open `http://localhost:3000`.

## Production Build

```powershell
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run start
```

## Features

- **Grid World Dashboard**: Interactive 5×5 grid displaying reward `R(s)`, optimal action arrow / `EXIT`, state value `V(s)`, tie badges, optional value-heatmap tint toggle, and click-to-inspect cell details (exact Python Q-values for all four actions and merged stochastic transition probabilities).
- **Reward Configuration Selector**: Predefined Configurations 1–4 plus custom `R1` and `R2` inputs solved live by Python.
- **Value Iteration Studio**: Step-by-step playback (`Start`, `Pause`, `Resume`, `Step −1`, `Step +1`, `Reset`, `Run to Convergence`, speed selector, iteration scrubber), live metrics (`k`, `Δ`, convergence status, final iterations, Bellman residual), Recharts convergence & value-evolution charts, and numeric matrix views.
- **VI vs. Policy Iteration**: Side-by-side policy comparison showing the seeded random initial policy, VI optimal policy, PI optimal policy, sweep bar chart, and step-by-step PI log.
