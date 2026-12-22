"use client";

import { useState } from "react";
import { SlidersHorizontal } from "lucide-react";
import type { PredefinedConfig } from "@/lib/types";
import { formatRewardPlain } from "@/lib/format";

interface ConfigSelectorProps {
  configs: PredefinedConfig[];
  activeR1: number;
  activeR2: number;
  loading: boolean;
  onSelect: (r1: number, r2: number) => void;
}

export default function ConfigSelector({
  configs,
  activeR1,
  activeR2,
  loading,
  onSelect,
}: ConfigSelectorProps) {
  const [customR1, setCustomR1] = useState(formatRewardPlain(activeR1));
  const [customR2, setCustomR2] = useState(formatRewardPlain(activeR2));
  const [error, setError] = useState<string | null>(null);

  const handleApplyCustom = (e: React.FormEvent) => {
    e.preventDefault();
    const r1 = Number(customR1);
    const r2 = Number(customR2);
    if (!Number.isFinite(r1) || !Number.isFinite(r2)) {
      setError("Enter valid numbers for R1 and R2.");
      return;
    }
    if (Math.abs(r1) > 1_000_000 || Math.abs(r2) > 1_000_000) {
      setError("Values must be between -1,000,000 and 1,000,000.");
      return;
    }
    setError(null);
    onSelect(r1, r2);
  };

  const isCustomActive = !configs.some(
    (c) => c.r1 === activeR1 && c.r2 === activeR2
  );

  return (
    <section className="rounded-xl border border-[#232c3d] bg-[#11161f] p-3.5 sm:p-4">
      <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        {/* Predefined 4 configurations */}
        <div className="flex flex-wrap items-center gap-2">
          <span className="mr-1 inline-flex items-center gap-1.5 text-xs font-medium text-[#9aa7bd]">
            <SlidersHorizontal className="h-3.5 w-3.5 text-sky-400" />
            Config
          </span>
          {configs.map((cfg) => {
            const active = cfg.r1 === activeR1 && cfg.r2 === activeR2;
            return (
              <button
                key={cfg.config_id}
                type="button"
                disabled={loading}
                onClick={() => {
                  setError(null);
                  onSelect(cfg.r1, cfg.r2);
                }}
                className={[
                  "rounded-lg border px-3 py-1.5 text-left transition-all duration-150 disabled:opacity-60",
                  active
                    ? "border-sky-400/60 bg-sky-500/15 text-[#e8edf5]"
                    : "border-[#232c3d] bg-[#161d29] text-[#9aa7bd] hover:border-[#323f56] hover:text-[#e8edf5]",
                ].join(" ")}
              >
                <div className="flex items-center gap-2">
                  <span className="text-[11px] font-semibold">
                    C{cfg.config_id}
                  </span>
                  <span className="font-mono text-[11px] tabular-nums opacity-90">
                    ({formatRewardPlain(cfg.r1)}, {formatRewardPlain(cfg.r2)})
                  </span>
                </div>
              </button>
            );
          })}
          {isCustomActive && (
            <span className="rounded-md border border-amber-400/40 bg-amber-500/10 px-2 py-1 font-mono text-[11px] text-amber-200">
              Custom ({formatRewardPlain(activeR1)}, {formatRewardPlain(activeR2)})
            </span>
          )}
        </div>

        {/* Custom R1 / R2 inputs */}
        <form
          onSubmit={handleApplyCustom}
          className="flex flex-wrap items-center gap-2 border-t border-[#232c3d] pt-2.5 lg:border-t-0 lg:border-l lg:pt-0 lg:pl-3.5"
        >
          <label className="inline-flex items-center gap-1.5 text-[11px] text-[#9aa7bd]">
            <span className="font-mono font-semibold text-amber-200">R1</span>
            <input
              type="number"
              step="any"
              value={customR1}
              onChange={(e) => setCustomR1(e.target.value)}
              className="w-20 rounded-md border border-[#232c3d] bg-[#0b0e14] px-2 py-1 font-mono text-xs text-[#e8edf5] focus:border-sky-400/70 focus:outline-none"
              aria-label="Custom R1 reward"
            />
          </label>
          <label className="inline-flex items-center gap-1.5 text-[11px] text-[#9aa7bd]">
            <span className="font-mono font-semibold text-amber-200">R2</span>
            <input
              type="number"
              step="any"
              value={customR2}
              onChange={(e) => setCustomR2(e.target.value)}
              className="w-20 rounded-md border border-[#232c3d] bg-[#0b0e14] px-2 py-1 font-mono text-xs text-[#e8edf5] focus:border-sky-400/70 focus:outline-none"
              aria-label="Custom R2 reward"
            />
          </label>
          <button
            type="submit"
            disabled={loading}
            className="rounded-md border border-[#323f56] bg-[#1c2535] px-3 py-1 text-xs font-medium text-[#e8edf5] transition-colors hover:border-sky-400/60 hover:bg-sky-500/20 disabled:opacity-50"
          >
            Apply
          </button>
        </form>
      </div>
      {error && (
        <p className="mt-2 text-xs text-rose-300">{error}</p>
      )}
    </section>
  );
}
