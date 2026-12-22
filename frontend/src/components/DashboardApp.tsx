"use client";

import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  GitCompare,
  Grid3X3,
  Loader2,
  RefreshCw,
} from "lucide-react";
import ConfigSelector from "./ConfigSelector";
import GridWorld from "./GridWorld";
import CellInspector from "./CellInspector";
import ValueIterationPanel from "./ValueIterationPanel";
import PolicyComparisonPanel from "./PolicyComparisonPanel";
import {
  fetchHealth,
  fetchValueIterationTrace,
  solveConfiguration,
} from "@/lib/api";
import type {
  HealthResponse,
  PredefinedConfig,
  SelectedCell,
  SolveResponse,
  TraceResponse,
} from "@/lib/types";
import { formatSci } from "@/lib/format";

type ViewTab = "dashboard" | "vi" | "compare";

const FALLBACK_CONFIGS: PredefinedConfig[] = [
  { config_id: 1, name: "Configuration 1", r1: 100, r2: 110 },
  { config_id: 2, name: "Configuration 2", r1: 10, r2: 100 },
  { config_id: 3, name: "Configuration 3", r1: 1, r2: 10 },
  { config_id: 4, name: "Configuration 4", r1: 10, r2: 15 },
];

export default function DashboardApp() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [apiError, setApiError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<ViewTab>("dashboard");
  const [activeR1, setActiveR1] = useState(100);
  const [activeR2, setActiveR2] = useState(110);
  const [solveData, setSolveData] = useState<SolveResponse | null>(null);
  const [traceData, setTraceData] = useState<TraceResponse | null>(null);
  const [loadingSolve, setLoadingSolve] = useState(true);
  const [loadingTrace, setLoadingTrace] = useState(false);
  const [selectedCell, setSelectedCell] = useState<SelectedCell>({
    row: 0,
    col: 2,
  });
  const [valueHeatMode, setValueHeatMode] = useState(false);

  const loadConfig = useCallback(async (r1: number, r2: number) => {
    setActiveR1(r1);
    setActiveR2(r2);
    setLoadingSolve(true);
    setLoadingTrace(true);
    setApiError(null);

    try {
      const [h, solved, trace] = await Promise.all([
        fetchHealth(),
        solveConfiguration(r1, r2, true),
        fetchValueIterationTrace(r1, r2),
      ]);
      setHealth(h);
      setSolveData(solved);
      setTraceData(trace);
    } catch (err) {
      const message =
        err instanceof Error
          ? err.message
          : "Could not reach the Python API server.";
      setApiError(message);
    } finally {
      setLoadingSolve(false);
      setLoadingTrace(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    Promise.all([
      fetchHealth(),
      solveConfiguration(100, 110, true),
      fetchValueIterationTrace(100, 110),
    ])
      .then(([h, solved, trace]) => {
        if (cancelled) return;
        setHealth(h);
        setSolveData(solved);
        setTraceData(trace);
        setApiError(null);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        const message =
          err instanceof Error
            ? err.message
            : "Could not reach the Python API server.";
        setApiError(message);
      })
      .finally(() => {
        if (cancelled) return;
        setLoadingSolve(false);
        setLoadingTrace(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const configs = health?.predefined_configs ?? FALLBACK_CONFIGS;

  const selectedReward = solveData
    ? solveData.reward_grid[selectedCell.row][selectedCell.col]
    : null;
  const selectedValue = solveData
    ? solveData.value_iteration.values[selectedCell.row][selectedCell.col]
    : null;
  const selectedAction = solveData
    ? solveData.value_iteration.policy[selectedCell.row][selectedCell.col]
    : null;
  const selectedQ = solveData
    ? solveData.value_iteration.q_values[selectedCell.row][selectedCell.col]
    : null;
  const selectedTies = solveData
    ? solveData.value_iteration.tied_actions[selectedCell.row][selectedCell.col]
    : [];
  const selectedTrans = solveData
    ? solveData.transitions[selectedCell.row][selectedCell.col]
    : null;

  return (
    <div className="min-h-screen bg-[#0b0e14] text-[#e8edf5]">
      {/* Top header */}
      <header className="sticky top-0 z-30 border-b border-[#232c3d] bg-[#0b0e14]/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-sky-400/30 bg-sky-500/15 text-sky-300">
              <Grid3X3 className="h-4 w-4" />
            </div>
            <div>
              <h1 className="text-sm font-semibold tracking-tight text-[#e8edf5] sm:text-base">
                GridWorld RL Lab
              </h1>
              <p className="text-[11px] text-[#69778f]">
                5×5 Stochastic MDP &bull; Value Iteration &amp; Policy Iteration
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-[11px]">
            <span className="rounded-md border border-[#232c3d] bg-[#11161f] px-2 py-1 font-mono text-[#9aa7bd]">
              γ = <strong className="text-[#e8edf5]">{health?.gamma ?? 0.95}</strong>
            </span>
            <span className="rounded-md border border-[#232c3d] bg-[#11161f] px-2 py-1 font-mono text-[#9aa7bd]">
              θ = <strong className="text-[#e8edf5]">{health ? health.theta.toExponential(0) : "1e-10"}</strong>
            </span>
            <span className="inline-flex items-center gap-1.5 rounded-md border border-[#232c3d] bg-[#11161f] px-2.5 py-1 font-mono">
              <span
                className={[
                  "h-2 w-2 rounded-full",
                  apiError
                    ? "bg-rose-400"
                    : health
                    ? "bg-emerald-400"
                    : "bg-amber-400",
                ].join(" ")}
              />
              <span className="text-[#9aa7bd]">
                {apiError ? "API Offline" : health ? "Python API Live" : "Connecting"}
              </span>
            </span>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-4 px-4 py-5 sm:px-6">
        {/* Config selector */}
        <ConfigSelector
          key={`${activeR1}-${activeR2}`}
          configs={configs}
          activeR1={activeR1}
          activeR2={activeR2}
          loading={loadingSolve}
          onSelect={(r1, r2) => void loadConfig(r1, r2)}
        />

        {/* Offline / error banner */}
        {apiError && (
          <div className="flex flex-col gap-3 rounded-xl border border-rose-400/35 bg-rose-500/10 p-4 text-sm text-rose-200 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-start gap-2.5">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-300" />
              <div>
                <p className="font-medium">Cannot connect to the Python MDP API</p>
                <p className="mt-0.5 text-xs text-rose-200/80">
                  {apiError} — Start the backend from the project root with{" "}
                  <code className="rounded bg-black/30 px-1.5 py-0.5 font-mono text-[11px]">
                    python api/server.py
                  </code>
                  .
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => void loadConfig(activeR1, activeR2)}
              className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-rose-400/40 bg-rose-500/20 px-3 py-1.5 text-xs font-medium text-rose-100 hover:bg-rose-500/30"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Retry
            </button>
          </div>
        )}

        {/* Section Tabs */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#232c3d] pb-2.5">
          <nav className="flex flex-wrap gap-1.5" aria-label="Dashboard sections">
            <button
              type="button"
              onClick={() => setActiveTab("dashboard")}
              className={[
                "inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors",
                activeTab === "dashboard"
                  ? "border-sky-400/50 bg-sky-500/15 text-sky-200"
                  : "border-transparent text-[#9aa7bd] hover:bg-[#11161f] hover:text-[#e8edf5]",
              ].join(" ")}
            >
              <Grid3X3 className="h-3.5 w-3.5" />
              Grid World Dashboard
            </button>
            <button
              type="button"
              onClick={() => setActiveTab("vi")}
              className={[
                "inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors",
                activeTab === "vi"
                  ? "border-sky-400/50 bg-sky-500/15 text-sky-200"
                  : "border-transparent text-[#9aa7bd] hover:bg-[#11161f] hover:text-[#e8edf5]",
              ].join(" ")}
            >
              <Activity className="h-3.5 w-3.5" />
              Value Iteration Studio
            </button>
            <button
              type="button"
              onClick={() => setActiveTab("compare")}
              className={[
                "inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors",
                activeTab === "compare"
                  ? "border-sky-400/50 bg-sky-500/15 text-sky-200"
                  : "border-transparent text-[#9aa7bd] hover:bg-[#11161f] hover:text-[#e8edf5]",
              ].join(" ")}
            >
              <GitCompare className="h-3.5 w-3.5" />
              VI vs Policy Iteration
            </button>
          </nav>

          {solveData && activeTab === "dashboard" && (
            <button
              type="button"
              onClick={() => setValueHeatMode((v) => !v)}
              className={[
                "rounded-lg border px-2.5 py-1 text-[11px] font-medium transition-colors",
                valueHeatMode
                  ? "border-teal-400/40 bg-teal-500/15 text-teal-200"
                  : "border-[#232c3d] bg-[#11161f] text-[#9aa7bd] hover:text-[#e8edf5]",
              ].join(" ")}
            >
              {valueHeatMode ? "Cell Tint: Value Heatmap" : "Cell Tint: Reward Type"}
            </button>
          )}
        </div>

        {/* Loading state */}
        {loadingSolve && !solveData ? (
          <div className="flex min-h-[420px] items-center justify-center rounded-xl border border-[#232c3d] bg-[#11161f] text-sm text-[#9aa7bd]">
            <Loader2 className="mr-2 h-4 w-4 animate-spin text-sky-400" />
            Solving MDP via Python backend…
          </div>
        ) : solveData ? (
          <>
            {activeTab === "dashboard" && (
              <div className="space-y-4">
                {/* Compact summary bar */}
                <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
                  <div className="rounded-lg border border-[#232c3d] bg-[#11161f] px-3.5 py-2.5">
                    <div className="text-[10px] uppercase tracking-wider text-[#69778f]">
                      VI Iterations
                    </div>
                    <div className="mt-1 font-mono text-lg font-semibold tabular-nums text-[#e8edf5]">
                      {solveData.value_iteration.iterations}
                    </div>
                  </div>
                  <div className="rounded-lg border border-[#232c3d] bg-[#11161f] px-3.5 py-2.5">
                    <div className="text-[10px] uppercase tracking-wider text-[#69778f]">
                      Final Δ
                    </div>
                    <div className="mt-1 font-mono text-lg font-semibold tabular-nums text-sky-300">
                      {formatSci(solveData.value_iteration.final_delta, 2)}
                    </div>
                  </div>
                  <div className="rounded-lg border border-[#232c3d] bg-[#11161f] px-3.5 py-2.5">
                    <div className="text-[10px] uppercase tracking-wider text-[#69778f]">
                      Bellman Residual
                    </div>
                    <div className="mt-1 font-mono text-lg font-semibold tabular-nums text-[#e8edf5]">
                      {formatSci(solveData.value_iteration.bellman_residual, 2)}
                    </div>
                  </div>
                  <div className="rounded-lg border border-[#232c3d] bg-[#11161f] px-3.5 py-2.5">
                    <div className="text-[10px] uppercase tracking-wider text-[#69778f]">
                      Optimal Ties
                    </div>
                    <div className="mt-1 font-mono text-sm font-semibold text-violet-300">
                      {solveData.value_iteration.ties_list.length === 0
                        ? "None"
                        : solveData.value_iteration.ties_list
                            .map((t) => `(${t.state[0]},${t.state[1]})`)
                            .join(", ")}
                    </div>
                  </div>
                </div>

                {/* Main grid + Cell inspector */}
                <div className="grid grid-cols-1 gap-4 xl:grid-cols-[minmax(0,1.45fr)_minmax(310px,0.9fr)]">
                  <div className="relative rounded-xl border border-[#232c3d] bg-[#11161f] p-4 sm:p-5">
                    {loadingSolve && (
                      <div className="absolute right-4 top-4 inline-flex items-center gap-1.5 rounded-full border border-sky-400/30 bg-[#0b0e14]/90 px-2.5 py-1 text-[11px] text-sky-300">
                        <Loader2 className="h-3 w-3 animate-spin" />
                        Updating…
                      </div>
                    )}
                    <GridWorld
                      rewardGrid={solveData.reward_grid}
                      values={solveData.value_iteration.values}
                      policy={solveData.value_iteration.policy}
                      tiedActions={solveData.value_iteration.tied_actions}
                      selectedCell={selectedCell}
                      onSelectCell={setSelectedCell}
                      valueHeatMode={valueHeatMode}
                      subtitle={`Converged Optimal Solution — R1 = ${solveData.r1}, R2 = ${solveData.r2} (leaving-state rewards)`}
                    />
                  </div>

                  <CellInspector
                    cell={selectedCell}
                    reward={selectedReward}
                    value={selectedValue}
                    optimalAction={selectedAction}
                    qValues={selectedQ}
                    tiedActions={selectedTies}
                    transitions={selectedTrans}
                    iterationLabel={`Converged (k = ${solveData.value_iteration.iterations})`}
                  />
                </div>
              </div>
            )}

            {activeTab === "vi" && (
              <ValueIterationPanel
                key={traceData ? `${traceData.r1}-${traceData.r2}` : "no-trace"}
                trace={traceData}
                loading={loadingTrace}
                transitions={solveData.transitions}
                selectedCell={selectedCell}
                onSelectCell={setSelectedCell}
                valueHeatMode={valueHeatMode}
                onToggleHeatMode={() => setValueHeatMode((v) => !v)}
              />
            )}

            {activeTab === "compare" && (
              <PolicyComparisonPanel data={solveData} />
            )}
          </>
        ) : null}

        <footer className="border-t border-[#1b2332] pt-3 pb-4 text-center text-[11px] text-[#69778f]">
          All values, Q-values, transition probabilities, and policies are computed live
          by the original Python MDP implementation in <code>src/</code> via{" "}
          <code>api/server.py</code>.
        </footer>
      </main>
    </div>
  );
}
