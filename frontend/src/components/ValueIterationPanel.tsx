"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import {
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  FastForward,
  Loader2,
  Pause,
  Play,
  RotateCcw,
} from "lucide-react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import GridWorld from "./GridWorld";
import CellInspector from "./CellInspector";
import { inspectCellQ } from "@/lib/api";
import type {
  CellQResponse,
  SelectedCell,
  TraceResponse,
  TransitionMatrix,
} from "@/lib/types";
import { ACTION_ARROWS, formatSci, formatValue, isTerminalCoord } from "@/lib/format";

interface ValueIterationPanelProps {
  trace: TraceResponse | null;
  loading: boolean;
  transitions: TransitionMatrix | null;
  selectedCell: SelectedCell;
  onSelectCell: (cell: SelectedCell) => void;
  valueHeatMode: boolean;
  onToggleHeatMode: () => void;
}

const SPEED_OPTIONS = [
  { label: "1×", intervalMs: 320, step: 1 },
  { label: "3×", intervalMs: 110, step: 1 },
  { label: "8×", intervalMs: 65, step: 2 },
  { label: "20×", intervalMs: 45, step: 5 },
];

export default function ValueIterationPanel({
  trace,
  loading,
  transitions,
  selectedCell,
  onSelectCell,
  valueHeatMode,
  onToggleHeatMode,
}: ValueIterationPanelProps) {
  const [iterIndex, setIterIndex] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [hasStarted, setHasStarted] = useState(false);
  const [speedIdx, setSpeedIdx] = useState(1);
  const [cellQ, setCellQ] = useState<CellQResponse | null>(null);
  const [loadingQ, setLoadingQ] = useState(false);
  const timerRef = useRef<number | null>(null);

  const maxIndex = trace ? trace.snapshots.length - 1 : 0;
  const clampedIndex = Math.min(iterIndex, maxIndex);
  const currentSnapshot = trace ? trace.snapshots[clampedIndex] : null;

  // Animation loop
  useEffect(() => {
    if (!isPlaying || !trace) return;
    const { intervalMs, step } = SPEED_OPTIONS[speedIdx];

    timerRef.current = window.setInterval(() => {
      setIterIndex((prev) => {
        const next = Math.min(prev + step, trace.snapshots.length - 1);
        if (next >= trace.snapshots.length - 1) {
          setIsPlaying(false);
        }
        return next;
      });
    }, intervalMs);

    return () => {
      if (timerRef.current !== null) {
        window.clearInterval(timerRef.current);
        timerRef.current = null;
      }
    };
  }, [isPlaying, speedIdx, trace]);

  // Fetch exact Python-computed Q-values for the selected cell at the current iteration
  useEffect(() => {
    if (!trace || !currentSnapshot) return;
    let cancelled = false;

    const timer = window.setTimeout(async () => {
      setLoadingQ(true);
      try {
        const qRes = await inspectCellQ(
          trace.r1,
          trace.r2,
          selectedCell.row,
          selectedCell.col,
          currentSnapshot.values
        );
        if (!cancelled) setCellQ(qRes);
      } catch {
        if (!cancelled) setCellQ(null);
      } finally {
        if (!cancelled) setLoadingQ(false);
      }
    }, isPlaying ? 90 : 0);

    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [trace, clampedIndex, selectedCell.row, selectedCell.col, isPlaying, currentSnapshot]);

  // Prepare subsampled chart data for responsive rendering on long traces (e.g., 460 iters)
  const deltaChartData = useMemo(() => {
    if (!trace) return [];
    const pts = trace.snapshots.slice(1); // k >= 1
    const stride = Math.max(1, Math.floor(pts.length / 180));
    const sampled: { k: number; logDelta: number; delta: number }[] = [];
    for (let i = 0; i < pts.length; i++) {
      if (i % stride === 0 || i === pts.length - 1 || pts[i].iteration === clampedIndex) {
        const d = Math.max(pts[i].delta ?? 1e-12, 1e-12);
        sampled.push({
          k: pts[i].iteration,
          logDelta: Number(Math.log10(d).toFixed(3)),
          delta: pts[i].delta ?? 0,
        });
      }
    }
    return sampled;
  }, [trace, clampedIndex]);

  const valueEvolutionData = useMemo(() => {
    if (!trace) return [];
    const pts = trace.snapshots;
    const stride = Math.max(1, Math.floor(pts.length / 120));
    const sr = selectedCell.row;
    const sc = selectedCell.col;
    const rows: Record<string, number>[] = [];
    for (let i = 0; i < pts.length; i++) {
      if (i % stride === 0 || i === pts.length - 1 || pts[i].iteration === clampedIndex) {
        rows.push({
          k: pts[i].iteration,
          selected: Number(pts[i].values[sr][sc].toFixed(3)),
          s01: Number(pts[i].values[0][1].toFixed(3)),
          s10: Number(pts[i].values[1][0].toFixed(3)),
          s22: Number(pts[i].values[2][2].toFixed(3)),
          s40: Number(pts[i].values[4][0].toFixed(3)),
        });
      }
    }
    return rows;
  }, [trace, selectedCell.row, selectedCell.col, clampedIndex]);

  const handleStartOrResume = () => {
    if (!trace) return;
    setHasStarted(true);
    if (clampedIndex >= maxIndex) {
      setIterIndex(0);
    }
    setIsPlaying(true);
  };

  const handlePause = () => {
    setIsPlaying(false);
  };

  const handleStepForward = () => {
    if (!trace) return;
    setIsPlaying(false);
    setHasStarted(true);
    setIterIndex((prev) => Math.min(prev + 1, maxIndex));
  };

  const handleStepBack = () => {
    if (!trace) return;
    setIsPlaying(false);
    setIterIndex((prev) => Math.max(prev - 1, 0));
  };

  const handleReset = () => {
    setIsPlaying(false);
    setHasStarted(false);
    setIterIndex(0);
  };

  const handleRunToConvergence = () => {
    if (!trace) return;
    setIsPlaying(false);
    setHasStarted(true);
    setIterIndex(maxIndex);
  };

  if (loading && !trace) {
    return (
      <div className="flex min-h-[380px] items-center justify-center rounded-xl border border-[#232c3d] bg-[#11161f] text-sm text-[#9aa7bd]">
        <Loader2 className="mr-2 h-4 w-4 animate-spin text-sky-400" />
        Computing Value Iteration trace in Python…
      </div>
    );
  }

  if (!trace || !currentSnapshot) {
    return (
      <div className="rounded-xl border border-[#232c3d] bg-[#11161f] p-8 text-center text-sm text-[#9aa7bd]">
        No Value Iteration trace available. Verify the Python API is running.
      </div>
    );
  }

  const isConverged = currentSnapshot.converged;
  const isAtStart = clampedIndex === 0;
  const isAtEnd = clampedIndex >= maxIndex;
  const thetaLog = Math.log10(trace.theta);

  return (
    <div className="space-y-4">
      {/* Playback controls bar */}
      <div className="rounded-xl border border-[#232c3d] bg-[#11161f] p-3.5 sm:p-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap items-center gap-2">
            {!isPlaying ? (
              <button
                type="button"
                onClick={handleStartOrResume}
                className="inline-flex items-center gap-1.5 rounded-lg border border-sky-400/50 bg-sky-500/20 px-3.5 py-1.5 text-xs font-semibold text-sky-100 transition-colors hover:bg-sky-500/30"
              >
                <Play className="h-3.5 w-3.5" />
                {hasStarted && !isAtStart && !isAtEnd ? "Resume" : "Start"}
              </button>
            ) : (
              <button
                type="button"
                onClick={handlePause}
                className="inline-flex items-center gap-1.5 rounded-lg border border-amber-400/50 bg-amber-500/20 px-3.5 py-1.5 text-xs font-semibold text-amber-100 transition-colors hover:bg-amber-500/30"
              >
                <Pause className="h-3.5 w-3.5" />
                Pause
              </button>
            )}

            <button
              type="button"
              onClick={handleStepBack}
              disabled={isAtStart}
              className="inline-flex items-center gap-1 rounded-lg border border-[#232c3d] bg-[#161d29] px-2.5 py-1.5 text-xs font-medium text-[#e8edf5] transition-colors hover:border-[#323f56] disabled:opacity-40"
              title="Previous iteration"
            >
              <ChevronLeft className="h-3.5 w-3.5" />
              Step −1
            </button>

            <button
              type="button"
              onClick={handleStepForward}
              disabled={isAtEnd}
              className="inline-flex items-center gap-1 rounded-lg border border-[#232c3d] bg-[#161d29] px-2.5 py-1.5 text-xs font-medium text-[#e8edf5] transition-colors hover:border-[#323f56] disabled:opacity-40"
              title="Next iteration"
            >
              Step +1
              <ChevronRight className="h-3.5 w-3.5" />
            </button>

            <button
              type="button"
              onClick={handleReset}
              className="inline-flex items-center gap-1 rounded-lg border border-[#232c3d] bg-[#161d29] px-2.5 py-1.5 text-xs font-medium text-[#9aa7bd] transition-colors hover:border-[#323f56] hover:text-[#e8edf5]"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Reset
            </button>

            <button
              type="button"
              onClick={handleRunToConvergence}
              disabled={isAtEnd}
              className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-400/40 bg-emerald-500/15 px-3 py-1.5 text-xs font-medium text-emerald-200 transition-colors hover:bg-emerald-500/25 disabled:opacity-40"
            >
              <FastForward className="h-3.5 w-3.5" />
              Run to Convergence
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <div className="flex items-center gap-1 rounded-lg border border-[#232c3d] bg-[#0b0e14] p-0.5">
              {SPEED_OPTIONS.map((opt, idx) => (
                <button
                  key={opt.label}
                  type="button"
                  onClick={() => setSpeedIdx(idx)}
                  className={[
                    "rounded-md px-2 py-1 font-mono text-[11px] transition-colors",
                    speedIdx === idx
                      ? "bg-[#1c2535] font-semibold text-sky-300"
                      : "text-[#69778f] hover:text-[#e8edf5]",
                  ].join(" ")}
                >
                  {opt.label}
                </button>
              ))}
            </div>

            <button
              type="button"
              onClick={onToggleHeatMode}
              className={[
                "rounded-lg border px-2.5 py-1.5 text-[11px] font-medium transition-colors",
                valueHeatMode
                  ? "border-teal-400/40 bg-teal-500/15 text-teal-200"
                  : "border-[#232c3d] bg-[#161d29] text-[#9aa7bd] hover:text-[#e8edf5]",
              ].join(" ")}
            >
              {valueHeatMode ? "Tint: Value Heat" : "Tint: Reward"}
            </button>
          </div>
        </div>

        {/* Scrubber */}
        <div className="mt-3 flex items-center gap-3">
          <span className="font-mono text-[11px] text-[#69778f] w-14">k = 0</span>
          <input
            type="range"
            min={0}
            max={maxIndex}
            value={clampedIndex}
            onChange={(e) => {
              setIsPlaying(false);
              setHasStarted(true);
              setIterIndex(Number(e.target.value));
            }}
            className="vi-slider flex-1"
            aria-label="Value Iteration step scrubber"
          />
          <span className="font-mono text-[11px] text-[#69778f] w-16 text-right">
            k = {maxIndex}
          </span>
        </div>
      </div>

      {/* Live metrics strip */}
      <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3 lg:grid-cols-5">
        <div className="rounded-lg border border-[#232c3d] bg-[#11161f] px-3.5 py-2.5">
          <div className="text-[10px] uppercase tracking-wider text-[#69778f]">
            Current Iteration
          </div>
          <div className="mt-1 font-mono text-lg font-semibold tabular-nums text-[#e8edf5]">
            {currentSnapshot.iteration}
            <span className="text-xs font-normal text-[#69778f]"> / {maxIndex}</span>
          </div>
        </div>

        <div className="rounded-lg border border-[#232c3d] bg-[#11161f] px-3.5 py-2.5">
          <div className="text-[10px] uppercase tracking-wider text-[#69778f]">
            Max Δ (Value Change)
          </div>
          <div className="mt-1 font-mono text-lg font-semibold tabular-nums text-sky-300">
            {currentSnapshot.delta === null
              ? "—"
              : formatSci(currentSnapshot.delta, 2)}
          </div>
        </div>

        <div className="rounded-lg border border-[#232c3d] bg-[#11161f] px-3.5 py-2.5">
          <div className="text-[10px] uppercase tracking-wider text-[#69778f]">
            Status
          </div>
          <div className="mt-1.5">
            {isConverged ? (
              <span className="inline-flex items-center gap-1 rounded-full border border-emerald-400/40 bg-emerald-500/15 px-2 py-0.5 text-xs font-medium text-emerald-300">
                <CheckCircle2 className="h-3 w-3" />
                Converged
              </span>
            ) : clampedIndex === 0 ? (
              <span className="inline-flex items-center rounded-full border border-slate-400/30 bg-slate-500/10 px-2 py-0.5 text-xs font-medium text-slate-300">
                Initialized
              </span>
            ) : (
              <span className="inline-flex items-center rounded-full border border-sky-400/40 bg-sky-500/15 px-2 py-0.5 text-xs font-medium text-sky-300">
                {isPlaying ? "Iterating…" : "Paused"}
              </span>
            )}
          </div>
        </div>

        <div className="rounded-lg border border-[#232c3d] bg-[#11161f] px-3.5 py-2.5">
          <div className="text-[10px] uppercase tracking-wider text-[#69778f]">
            Final Iterations
          </div>
          <div className="mt-1 font-mono text-lg font-semibold tabular-nums text-[#e8edf5]">
            {trace.final_iterations}
          </div>
        </div>

        <div className="rounded-lg border border-[#232c3d] bg-[#11161f] px-3.5 py-2.5 col-span-2 sm:col-span-1">
          <div className="text-[10px] uppercase tracking-wider text-[#69778f]">
            Bellman Residual
          </div>
          <div className="mt-1 font-mono text-lg font-semibold tabular-nums text-[#e8edf5]">
            {formatSci(currentSnapshot.bellman_residual, 2)}
          </div>
        </div>
      </div>

      {/* Interactive Grid + Inspector */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-[minmax(0,1.45fr)_minmax(310px,0.9fr)]">
        <div className="rounded-xl border border-[#232c3d] bg-[#11161f] p-4 sm:p-5">
          <GridWorld
            rewardGrid={trace.reward_grid}
            values={currentSnapshot.values}
            policy={currentSnapshot.policy}
            tiedActions={currentSnapshot.tied_actions}
            selectedCell={selectedCell}
            onSelectCell={onSelectCell}
            valueHeatMode={valueHeatMode}
            subtitle={`Live Value Iteration Grid — Iteration k = ${currentSnapshot.iteration}`}
          />
        </div>

        <CellInspector
          cell={selectedCell}
          reward={trace.reward_grid[selectedCell.row][selectedCell.col]}
          value={currentSnapshot.values[selectedCell.row][selectedCell.col]}
          optimalAction={currentSnapshot.policy[selectedCell.row][selectedCell.col]}
          qValues={cellQ?.q_values ?? null}
          tiedActions={
            cellQ?.tied_actions ??
            currentSnapshot.tied_actions[selectedCell.row][selectedCell.col]
          }
          transitions={
            transitions?.[selectedCell.row]?.[selectedCell.col] ?? null
          }
          loadingQ={loadingQ}
          iterationLabel={`At iteration k = ${currentSnapshot.iteration}`}
        />
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {/* Log10 Delta Convergence */}
        <div className="rounded-xl border border-[#232c3d] bg-[#11161f] p-4">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h4 className="text-xs font-semibold text-[#e8edf5]">
                Convergence Curve (log₁₀ Δ vs Iteration)
              </h4>
              <p className="text-[11px] text-[#69778f]">
                Stopping threshold θ = {trace.theta.toExponential(0)} (10^{thetaLog})
              </p>
            </div>
            <span className="font-mono text-[11px] text-sky-300">
              k = {clampedIndex}
            </span>
          </div>
          <div className="h-[220px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={deltaChartData} margin={{ top: 8, right: 12, bottom: 4, left: -12 }}>
                <CartesianGrid stroke="#1e2736" strokeDasharray="3 3" />
                <XAxis
                  dataKey="k"
                  stroke="#69778f"
                  fontSize={10}
                  tickLine={false}
                />
                <YAxis
                  stroke="#69778f"
                  fontSize={10}
                  tickLine={false}
                  domain={[-11, "auto"]}
                  tickFormatter={(v) => `1e${v}`}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0b0e14",
                    borderColor: "#323f56",
                    borderRadius: 8,
                    fontSize: 11,
                  }}
                  formatter={(value: unknown) => {
                    const num = Number(value);
                    return [Math.pow(10, num).toExponential(3), "Max Δ"];
                  }}
                  labelFormatter={(label) => `Iteration k = ${label}`}
                />
                <ReferenceLine
                  y={thetaLog}
                  stroke="#f59e0b"
                  strokeDasharray="4 4"
                  label={{
                    value: "θ = 1e-10",
                    position: "insideTopRight",
                    fill: "#fbbf24",
                    fontSize: 10,
                  }}
                />
                {clampedIndex >= 1 && (
                  <ReferenceLine
                    x={clampedIndex}
                    stroke="#38bdf8"
                    strokeWidth={1.5}
                  />
                )}
                <Line
                  type="monotone"
                  dataKey="logDelta"
                  stroke="#60a5fa"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* State Value Evolution */}
        <div className="rounded-xl border border-[#232c3d] bg-[#11161f] p-4">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h4 className="text-xs font-semibold text-[#e8edf5]">
                State-Value Evolution V<sub>k</sub>(s)
              </h4>
              <p className="text-[11px] text-[#69778f]">
                Tracking selected ({selectedCell.row},{selectedCell.col}) and key reference states
              </p>
            </div>
            <span className="font-mono text-[11px] text-emerald-300">
              V={formatValue(currentSnapshot.values[selectedCell.row][selectedCell.col], 2)}
            </span>
          </div>
          <div className="h-[220px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={valueEvolutionData} margin={{ top: 8, right: 12, bottom: 4, left: -8 }}>
                <CartesianGrid stroke="#1e2736" strokeDasharray="3 3" />
                <XAxis
                  dataKey="k"
                  stroke="#69778f"
                  fontSize={10}
                  tickLine={false}
                />
                <YAxis stroke="#69778f" fontSize={10} tickLine={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0b0e14",
                    borderColor: "#323f56",
                    borderRadius: 8,
                    fontSize: 11,
                  }}
                  labelFormatter={(label) => `Iteration k = ${label}`}
                />
                <ReferenceLine x={clampedIndex} stroke="#38bdf8" strokeWidth={1.5} />
                <Line
                  type="monotone"
                  dataKey="selected"
                  name={`(${selectedCell.row},${selectedCell.col}) selected`}
                  stroke="#38bdf8"
                  strokeWidth={2.5}
                  dot={false}
                  isAnimationActive={false}
                />
                <Line
                  type="monotone"
                  dataKey="s01"
                  name="(0,1)"
                  stroke="#34d399"
                  strokeWidth={1.3}
                  strokeOpacity={0.7}
                  dot={false}
                  isAnimationActive={false}
                />
                <Line
                  type="monotone"
                  dataKey="s22"
                  name="(2,2)"
                  stroke="#fbbf24"
                  strokeWidth={1.3}
                  strokeOpacity={0.7}
                  dot={false}
                  isAnimationActive={false}
                />
                <Line
                  type="monotone"
                  dataKey="s40"
                  name="(4,0)"
                  stroke="#a78bfa"
                  strokeWidth={1.3}
                  strokeOpacity={0.7}
                  dot={false}
                  isAnimationActive={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Numeric State-Value Matrix + Current Policy table */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="rounded-xl border border-[#232c3d] bg-[#11161f] p-4">
          <h4 className="mb-2.5 text-xs font-semibold text-[#e8edf5]">
            Current State-Value Matrix V<sub>{currentSnapshot.iteration}</sub>(s)
          </h4>
          <div className="overflow-x-auto">
            <table className="w-full border-collapse font-mono text-xs tabular-nums">
              <thead>
                <tr>
                  <th className="border border-[#232c3d] bg-[#161d29] px-2 py-1.5 text-[10px] text-[#69778f]" />
                  {[0, 1, 2, 3, 4].map((c) => (
                    <th
                      key={c}
                      className="border border-[#232c3d] bg-[#161d29] px-2 py-1.5 text-[10px] text-[#9aa7bd]"
                    >
                      c={c}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {currentSnapshot.values.map((row, r) => (
                  <tr key={r}>
                    <th className="border border-[#232c3d] bg-[#161d29] px-2 py-1.5 text-[10px] text-[#9aa7bd]">
                      r={r}
                    </th>
                    {row.map((val, c) => {
                      const isTerm = isTerminalCoord(r, c) !== null;
                      const isSel =
                        selectedCell.row === r && selectedCell.col === c;
                      return (
                        <td
                          key={c}
                          onClick={() => onSelectCell({ row: r, col: c })}
                          className={[
                            "cursor-pointer border border-[#232c3d] px-2 py-1.5 text-center transition-colors",
                            isSel
                              ? "bg-sky-500/20 text-sky-100 font-semibold"
                              : isTerm
                              ? "bg-amber-500/15 text-amber-200 font-semibold"
                              : "bg-[#0b0e14]/50 text-[#e8edf5] hover:bg-[#161d29]",
                          ].join(" ")}
                        >
                          {val.toFixed(4)}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="rounded-xl border border-[#232c3d] bg-[#11161f] p-4">
          <h4 className="mb-2.5 text-xs font-semibold text-[#e8edf5]">
            Current Greedy Policy π<sub>{currentSnapshot.iteration}</sub>(s)
          </h4>
          <div className="overflow-x-auto">
            <table className="w-full border-collapse font-mono text-xs">
              <thead>
                <tr>
                  <th className="border border-[#232c3d] bg-[#161d29] px-2 py-1.5 text-[10px] text-[#69778f]" />
                  {[0, 1, 2, 3, 4].map((c) => (
                    <th
                      key={c}
                      className="border border-[#232c3d] bg-[#161d29] px-2 py-1.5 text-[10px] text-[#9aa7bd]"
                    >
                      c={c}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {currentSnapshot.policy.map((row, r) => (
                  <tr key={r}>
                    <th className="border border-[#232c3d] bg-[#161d29] px-2 py-1.5 text-[10px] text-[#9aa7bd]">
                      r={r}
                    </th>
                    {row.map((act, c) => {
                      const isTerm = isTerminalCoord(r, c) !== null;
                      const isSel =
                        selectedCell.row === r && selectedCell.col === c;
                      const ties = currentSnapshot.tied_actions[r][c] ?? [];
                      const isTie = !isTerm && ties.length > 1;
                      return (
                        <td
                          key={c}
                          onClick={() => onSelectCell({ row: r, col: c })}
                          className={[
                            "cursor-pointer border border-[#232c3d] px-2 py-1.5 text-center transition-colors",
                            isSel
                              ? "bg-sky-500/20 text-sky-100 font-semibold"
                              : isTerm
                              ? "bg-amber-500/15 text-amber-200 font-bold"
                              : isTie
                              ? "bg-violet-500/15 text-violet-200"
                              : "bg-[#0b0e14]/50 text-sky-200 hover:bg-[#161d29]",
                          ].join(" ")}
                        >
                          {isTerm ? "EXIT" : isTie ? ties.map((a) => ACTION_ARROWS[a]).join("/") : ACTION_ARROWS[act]}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
