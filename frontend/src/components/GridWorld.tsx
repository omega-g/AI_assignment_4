"use client";

import { useMemo } from "react";
import type { ActionName, SelectedCell } from "@/lib/types";
import {
  ACTION_ARROWS,
  formatReward,
  formatValue,
  getCellSurfaceStyle,
  isTerminalCoord,
} from "@/lib/format";

interface GridWorldProps {
  rewardGrid: number[][];
  values: number[][];
  policy: ActionName[][];
  tiedActions?: ActionName[][][];
  selectedCell: SelectedCell | null;
  onSelectCell: (cell: SelectedCell) => void;
  valueHeatMode?: boolean;
  compact?: boolean;
  subtitle?: string;
}

export default function GridWorld({
  rewardGrid,
  values,
  policy,
  tiedActions,
  selectedCell,
  onSelectCell,
  valueHeatMode = false,
  compact = false,
  subtitle,
}: GridWorldProps) {
  const { vmin, vmax } = useMemo(() => {
    let min = Infinity;
    let max = -Infinity;
    for (const row of values) {
      for (const v of row) {
        if (v < min) min = v;
        if (v > max) max = v;
      }
    }
    return { vmin: min, vmax: max };
  }, [values]);

  return (
    <div className="w-full">
      {subtitle && (
        <div className="mb-2.5 flex items-center justify-between text-xs text-[#9aa7bd]">
          <span>{subtitle}</span>
          <span className="font-mono text-[11px] text-[#69778f]">
            V range: [{formatValue(vmin, 2)}, {formatValue(vmax, 2)}]
          </span>
        </div>
      )}

      {/* Column axis labels */}
      <div className="grid grid-cols-[24px_repeat(5,minmax(0,1fr))] gap-1.5 sm:gap-2">
        <div />
        {[0, 1, 2, 3, 4].map((c) => (
          <div
            key={`col-${c}`}
            className="text-center font-mono text-[10px] tracking-wide text-[#69778f]"
          >
            c={c}
          </div>
        ))}
      </div>

      {/* 5x5 grid rows */}
      <div className="mt-1 space-y-1.5 sm:space-y-2">
        {[0, 1, 2, 3, 4].map((r) => (
          <div
            key={`row-${r}`}
            className="grid grid-cols-[24px_repeat(5,minmax(0,1fr))] items-stretch gap-1.5 sm:gap-2"
          >
            <div className="flex items-center justify-end pr-1 font-mono text-[10px] text-[#69778f]">
              r={r}
            </div>

            {[0, 1, 2, 3, 4].map((c) => {
              const terminalLabel = isTerminalCoord(r, c);
              const isTerminal = terminalLabel !== null;
              const reward = rewardGrid[r][c];
              const value = values[r][c];
              const action = policy[r][c];
              const ties = tiedActions?.[r]?.[c] ?? [];
              const hasTie = !isTerminal && ties.length > 1;
              const isSelected =
                selectedCell?.row === r && selectedCell?.col === c;
              const style = getCellSurfaceStyle(
                reward,
                isTerminal,
                value,
                vmin,
                vmax,
                valueHeatMode
              );

              return (
                <button
                  key={`${r}-${c}`}
                  type="button"
                  onClick={() => onSelectCell({ row: r, col: c })}
                  style={style}
                  className={[
                    "group relative flex w-full flex-col justify-between rounded-lg border text-left transition-all duration-150 focus:outline-none",
                    compact
                      ? "aspect-square min-h-[70px] p-1.5 sm:min-h-[82px] sm:p-2"
                      : "aspect-square min-h-[86px] p-2 sm:min-h-[104px] sm:p-2.5",
                    isSelected
                      ? "ring-2 ring-sky-400/90 ring-offset-2 ring-offset-[#11161f] z-10 scale-[1.015]"
                      : "hover:brightness-125 hover:border-slate-400/50",
                  ].join(" ")}
                  aria-label={`State (${r},${c}) reward ${reward}, value ${formatValue(value, 2)}, action ${action}`}
                >
                  {/* Top row: Reward badge (separate from value) + optional tie/terminal label */}
                  <div className="flex items-center justify-between gap-1">
                    <span
                      className={[
                        "rounded px-1.5 py-0.5 font-mono text-[10px] font-medium leading-none",
                        isTerminal
                          ? "bg-amber-500/25 text-amber-200 border border-amber-400/40"
                          : reward > 0
                          ? "bg-emerald-500/15 text-emerald-300"
                          : reward < 0
                          ? "bg-rose-500/15 text-rose-300"
                          : "bg-slate-400/15 text-slate-300",
                      ].join(" ")}
                    >
                      {isTerminal ? terminalLabel : `R ${formatReward(reward)}`}
                    </span>
                    {hasTie && (
                      <span
                        title={`Tied optimal actions: ${ties.join(", ")}`}
                        className="rounded bg-violet-500/20 px-1 py-0.5 font-mono text-[9px] font-semibold leading-none text-violet-300 border border-violet-400/30"
                      >
                        TIE
                      </span>
                    )}
                  </div>

                  {/* Center: Optimal Policy Action */}
                  <div className="flex flex-1 items-center justify-center py-0.5">
                    {isTerminal ? (
                      <span
                        className={[
                          "rounded-md border border-amber-400/50 bg-amber-500/25 font-mono font-bold tracking-wider text-amber-100",
                          compact
                            ? "px-1.5 py-0.5 text-[11px]"
                            : "px-2 py-0.5 text-xs sm:text-sm",
                        ].join(" ")}
                      >
                        EXIT
                      </span>
                    ) : (
                      <span
                        className={[
                          "font-semibold leading-none transition-transform duration-150 group-hover:scale-110",
                          hasTie ? "text-violet-300" : "text-sky-200",
                          compact
                            ? "text-xl sm:text-2xl"
                            : "text-2xl sm:text-[32px]",
                        ].join(" ")}
                        title={
                          hasTie
                            ? `Optimal (tied): ${ties.join(" / ")}`
                            : `Optimal action: ${action}`
                        }
                      >
                        {ACTION_ARROWS[action]}
                      </span>
                    )}
                  </div>

                  {/* Bottom row: State Value V(s) clearly separated */}
                  <div className="flex items-baseline justify-between gap-1 border-t border-white/[0.06] pt-1">
                    <span className="font-mono text-[9px] uppercase tracking-wider text-[#69778f]">
                      V
                    </span>
                    <span
                      className={[
                        "font-mono font-semibold tabular-nums leading-none",
                        isTerminal
                          ? "text-amber-100"
                          : "text-[#e8edf5]",
                        compact ? "text-[11px]" : "text-xs sm:text-[13px]",
                      ].join(" ")}
                    >
                      {formatValue(value, 2)}
                    </span>
                  </div>
                </button>
              );
            })}
          </div>
        ))}
      </div>

      {/* Subtle legend */}
      <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1.5 border-t border-[#232c3d] pt-2.5 text-[11px] text-[#9aa7bd]">
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-sm border border-emerald-400/40 bg-emerald-500/20" />
          Positive R (+1, +2)
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-sm border border-slate-400/30 bg-slate-400/15" />
          Zero R (0)
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-sm border border-rose-400/40 bg-rose-500/20" />
          Negative R (−1, −2)
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-sm border border-amber-400/60 bg-amber-500/30" />
          Terminal (EXIT)
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="rounded bg-violet-500/20 px-1 py-0.5 font-mono text-[9px] text-violet-300 border border-violet-400/30">
            TIE
          </span>
          Equal optimal Q
        </span>
      </div>
    </div>
  );
}
