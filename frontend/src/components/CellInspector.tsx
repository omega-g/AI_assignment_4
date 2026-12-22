"use client";

import { useState } from "react";
import { Compass, Flag, Info, Shuffle } from "lucide-react";
import type { ActionName, SelectedCell, TransitionEntry } from "@/lib/types";
import {
  ACTION_ARROWS,
  MOVEMENT_ACTIONS,
  formatReward,
  formatValue,
  isTerminalCoord,
} from "@/lib/format";

interface CellInspectorProps {
  cell: SelectedCell | null;
  reward: number | null;
  value: number | null;
  optimalAction: ActionName | null;
  qValues: Record<string, number> | null;
  tiedActions: ActionName[];
  transitions: Record<string, TransitionEntry[]> | null;
  loadingQ?: boolean;
  iterationLabel?: string;
}

export default function CellInspector({
  cell,
  reward,
  value,
  optimalAction,
  qValues,
  tiedActions,
  transitions,
  loadingQ = false,
  iterationLabel,
}: CellInspectorProps) {
  const [activeTransAction, setActiveTransAction] = useState<string>("Up");

  if (!cell || reward === null || value === null || optimalAction === null) {
    return (
      <div className="flex h-full min-h-[300px] flex-col items-center justify-center rounded-xl border border-[#232c3d] bg-[#11161f] p-6 text-center">
        <Info className="mb-2.5 h-6 w-6 text-[#69778f]" />
        <p className="text-sm font-medium text-[#e8edf5]">Inspect a Grid State</p>
        <p className="mt-1 max-w-[230px] text-xs text-[#9aa7bd]">
          Click any cell in the 5×5 grid to view its reward, value, Q-values, and
          stochastic transitions.
        </p>
      </div>
    );
  }

  const termLabel = isTerminalCoord(cell.row, cell.col);
  const isTerminal = termLabel !== null;
  const hasTie = !isTerminal && tiedActions.length > 1;

  // Compute range for subtle Q-value bar visualization
  const qEntries = !isTerminal && qValues
    ? MOVEMENT_ACTIONS.map((a) => ({ action: a, q: qValues[a] }))
    : [];
  const qMin = qEntries.length ? Math.min(...qEntries.map((e) => e.q)) : 0;
  const qMax = qEntries.length ? Math.max(...qEntries.map((e) => e.q)) : 1;
  const qSpan = Math.max(1e-9, qMax - qMin);

  const selectedTransKey = transitions?.[activeTransAction]
    ? activeTransAction
    : optimalAction !== "Exit" && transitions?.[optimalAction]
    ? optimalAction
    : "Up";
  const transEntries = transitions?.[selectedTransKey] ?? [];

  return (
    <aside className="rounded-xl border border-[#232c3d] bg-[#11161f] p-4 sm:p-5">
      {/* Header */}
      <div className="flex items-start justify-between gap-2 border-b border-[#232c3d] pb-3">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="text-sm font-semibold text-[#e8edf5]">
              State ({cell.row}, {cell.col})
            </h3>
            <span
              className={[
                "inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-medium",
                isTerminal
                  ? "bg-amber-500/20 text-amber-200 border border-amber-400/40"
                  : "bg-slate-400/10 text-[#9aa7bd] border border-[#323f56]",
              ].join(" ")}
            >
              {isTerminal ? (
                <>
                  <Flag className="h-2.5 w-2.5" />
                  Terminal {termLabel}
                </>
              ) : (
                "Non-terminal"
              )}
            </span>
          </div>
          {iterationLabel && (
            <p className="mt-1 font-mono text-[11px] text-[#69778f]">
              {iterationLabel}
            </p>
          )}
        </div>

        <div className="flex flex-col items-end">
          <span className="text-[10px] uppercase tracking-wider text-[#69778f]">
            Best Action
          </span>
          <span
            className={[
              "mt-0.5 inline-flex items-center gap-1 rounded-md border px-2 py-0.5 font-mono text-xs font-semibold",
              isTerminal
                ? "border-amber-400/40 bg-amber-500/15 text-amber-200"
                : hasTie
                ? "border-violet-400/40 bg-violet-500/15 text-violet-200"
                : "border-sky-400/40 bg-sky-500/15 text-sky-200",
            ].join(" ")}
          >
            {ACTION_ARROWS[optimalAction]} {optimalAction}
          </span>
        </div>
      </div>

      {/* Reward & Value cards (strictly separated) */}
      <div className="mt-3.5 grid grid-cols-2 gap-2.5">
        <div className="rounded-lg border border-[#232c3d] bg-[#161d29] p-3">
          <div className="text-[10px] uppercase tracking-wider text-[#69778f]">
            Leaving Reward R(s)
          </div>
          <div
            className={[
              "mt-1 font-mono text-lg font-semibold tabular-nums",
              isTerminal
                ? "text-amber-200"
                : reward > 0
                ? "text-emerald-300"
                : reward < 0
                ? "text-rose-300"
                : "text-slate-200",
            ].join(" ")}
          >
            {isTerminal ? formatValue(reward, 1) : formatReward(reward)}
          </div>
          <div className="mt-0.5 text-[10px] text-[#69778f]">
            {isTerminal ? "Collected on Exit" : "Paid when leaving s"}
          </div>
        </div>

        <div className="rounded-lg border border-[#232c3d] bg-[#161d29] p-3">
          <div className="text-[10px] uppercase tracking-wider text-[#69778f]">
            State Value V(s)
          </div>
          <div className="mt-1 font-mono text-lg font-semibold tabular-nums text-[#e8edf5]">
            {formatValue(value, 4)}
          </div>
          <div className="mt-0.5 text-[10px] text-[#69778f]">
            {isTerminal ? "Fixed terminal value" : "Discounted return"}
          </div>
        </div>
      </div>

      {/* Tie notification */}
      {hasTie && (
        <div className="mt-3 rounded-lg border border-violet-400/30 bg-violet-500/10 px-3 py-2 text-[11px] text-violet-200">
          <strong className="font-semibold">Exact Optimal Tie:</strong>{" "}
          {tiedActions.map((a) => `${ACTION_ARROWS[a]} ${a}`).join(" and ")}{" "}
          achieve identical Q-values within tolerance (<code>1e-12</code>).
        </div>
      )}

      {/* Q-values section */}
      <div className="mt-4">
        <div className="mb-2 flex items-center justify-between">
          <span className="inline-flex items-center gap-1.5 text-xs font-medium text-[#e8edf5]">
            <Compass className="h-3.5 w-3.5 text-sky-400" />
            Action Q-Values Q(s, a)
          </span>
          <span className="font-mono text-[10px] text-[#69778f]">Python</span>
        </div>

        {isTerminal ? (
          <div className="rounded-lg border border-[#232c3d] bg-[#161d29] px-3 py-2.5 text-xs text-[#9aa7bd]">
            Terminal state <strong className="text-amber-200">{termLabel}</strong>{" "}
            only allows the <code className="text-amber-200">Exit</code> action,
            returning{" "}
            <span className="font-mono text-[#e8edf5]">
              {formatValue(reward, 4)}
            </span>
            .
          </div>
        ) : loadingQ || !qValues ? (
          <div className="rounded-lg border border-[#232c3d] bg-[#161d29] px-3 py-4 text-center text-xs text-[#69778f]">
            Computing Q-values via Python…
          </div>
        ) : (
          <div className="space-y-2">
            {qEntries.map(({ action, q }) => {
              const isBest = tiedActions.includes(action);
              const gap = qMax - q;
              const pct =
                qMax - qMin < 1e-12 ? 100 : Math.max(8, ((q - qMin) / qSpan) * 100);
              return (
                <div
                  key={action}
                  className={[
                    "rounded-lg border px-2.5 py-2",
                    isBest
                      ? hasTie
                        ? "border-violet-400/35 bg-violet-500/10"
                        : "border-sky-400/35 bg-sky-500/10"
                      : "border-[#232c3d] bg-[#161d29]",
                  ].join(" ")}
                >
                  <div className="flex items-center justify-between text-xs">
                    <span className="inline-flex items-center gap-1.5 font-medium text-[#e8edf5]">
                      <span className="font-mono text-sm leading-none">
                        {ACTION_ARROWS[action]}
                      </span>
                      {action}
                      {isBest && (
                        <span
                          className={[
                            "rounded px-1 py-0.5 text-[9px] font-semibold uppercase tracking-wide",
                            hasTie
                              ? "bg-violet-500/25 text-violet-200"
                              : "bg-sky-500/25 text-sky-200",
                          ].join(" ")}
                        >
                          {hasTie ? "tied" : "best"}
                        </span>
                      )}
                    </span>
                    <span className="font-mono tabular-nums text-[#e8edf5]">
                      {formatValue(q, 4)}
                    </span>
                  </div>
                  <div className="mt-1.5 flex items-center gap-2">
                    <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-[#0b0e14]">
                      <div
                        className={[
                          "h-full rounded-full transition-all duration-200",
                          isBest
                            ? hasTie
                              ? "bg-violet-400"
                              : "bg-sky-400"
                            : "bg-slate-600",
                        ].join(" ")}
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                    <span className="w-[62px] text-right font-mono text-[10px] tabular-nums text-[#69778f]">
                      {gap < 1e-9 ? "0.0000" : `−${gap.toFixed(4)}`}
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Stochastic transitions P(s'|s,a) */}
      {!isTerminal && transitions && (
        <div className="mt-4 border-t border-[#232c3d] pt-3.5">
          <div className="mb-2 flex items-center justify-between">
            <span className="inline-flex items-center gap-1.5 text-xs font-medium text-[#e8edf5]">
              <Shuffle className="h-3.5 w-3.5 text-emerald-400" />
              Transitions P(s&prime; | s, a)
            </span>
            <span className="font-mono text-[10px] text-[#69778f]">
              70% / 10%
            </span>
          </div>

          <div className="mb-2 grid grid-cols-4 gap-1">
            {MOVEMENT_ACTIONS.map((a) => (
              <button
                key={a}
                type="button"
                onClick={() => setActiveTransAction(a)}
                className={[
                  "rounded-md border px-1.5 py-1 font-mono text-[11px] transition-colors",
                  selectedTransKey === a
                    ? "border-sky-400/50 bg-sky-500/15 text-sky-200"
                    : "border-[#232c3d] bg-[#161d29] text-[#9aa7bd] hover:text-[#e8edf5]",
                ].join(" ")}
              >
                {ACTION_ARROWS[a]} {a[0]}
              </button>
            ))}
          </div>

          <div className="flex flex-wrap gap-1.5">
            {transEntries.map((entry) => {
              const isSelf =
                entry.row === cell.row && entry.col === cell.col;
              return (
                <span
                  key={`${entry.row}-${entry.col}`}
                  className="inline-flex items-center gap-1 rounded-md border border-[#232c3d] bg-[#161d29] px-2 py-1 font-mono text-[11px] text-[#e8edf5]"
                >
                  <span className="text-[#9aa7bd]">
                    ({entry.row},{entry.col})
                    {isSelf ? " wall" : ""}
                  </span>
                  <span className="font-semibold text-emerald-300">
                    {Math.round(entry.probability * 100)}%
                  </span>
                </span>
              );
            })}
          </div>
        </div>
      )}
    </aside>
  );
}
