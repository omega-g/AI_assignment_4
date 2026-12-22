"use client";

import { CheckCircle2 } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ActionName, SolveResponse } from "@/lib/types";
import { ACTION_ARROWS, formatSci, isTerminalCoord } from "@/lib/format";

interface PolicyComparisonPanelProps {
  data: SolveResponse;
}

function MiniPolicyMatrix({
  title,
  subtitle,
  matrix,
  accentClass,
}: {
  title: string;
  subtitle: string;
  matrix: ActionName[][];
  accentClass: string;
}) {
  return (
    <div className="rounded-xl border border-[#232c3d] bg-[#11161f] p-3.5">
      <div className="mb-2.5">
        <h4 className="text-xs font-semibold text-[#e8edf5]">{title}</h4>
        <p className="text-[11px] text-[#69778f]">{subtitle}</p>
      </div>
      <div className="grid grid-cols-5 gap-1">
        {matrix.map((row, r) =>
          row.map((act, c) => {
            const isTerm = isTerminalCoord(r, c) !== null;
            return (
              <div
                key={`${r}-${c}`}
                className={[
                  "flex aspect-square items-center justify-center rounded border font-mono text-sm font-semibold",
                  isTerm
                    ? "border-amber-400/50 bg-amber-500/20 text-[10px] text-amber-100"
                    : `border-[#232c3d] bg-[#161d29] ${accentClass}`,
                ].join(" ")}
                title={`(${r},${c}): ${act}`}
              >
                {isTerm ? "EXIT" : ACTION_ARROWS[act]}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}

export default function PolicyComparisonPanel({
  data,
}: PolicyComparisonPanelProps) {
  const pi = data.policy_iteration;
  const cmp = data.comparison;
  if (!pi || !cmp) {
    return (
      <div className="rounded-xl border border-[#232c3d] bg-[#11161f] p-6 text-center text-sm text-[#9aa7bd]">
        Policy Iteration data is not available for this response.
      </div>
    );
  }

  const barData = pi.step_history.map((st) => ({
    step: `Iter ${st.iteration}`,
    sweeps: st.eval_sweeps,
    changed: st.actions_changed,
  }));

  return (
    <div className="space-y-4">
      {/* Verification summary strip */}
      <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
        <div className="rounded-lg border border-[#232c3d] bg-[#11161f] px-3.5 py-2.5">
          <div className="text-[10px] uppercase tracking-wider text-[#69778f]">
            PI Seed (Random Init)
          </div>
          <div className="mt-1 font-mono text-lg font-semibold text-[#e8edf5]">
            {pi.seed}
          </div>
        </div>
        <div className="rounded-lg border border-[#232c3d] bg-[#11161f] px-3.5 py-2.5">
          <div className="text-[10px] uppercase tracking-wider text-[#69778f]">
            PI Policy Updates
          </div>
          <div className="mt-1 font-mono text-lg font-semibold text-teal-300">
            {pi.iterations}
            <span className="ml-1.5 text-[11px] font-normal text-[#69778f]">
              ({pi.total_eval_sweeps} sweeps)
            </span>
          </div>
        </div>
        <div className="rounded-lg border border-[#232c3d] bg-[#11161f] px-3.5 py-2.5">
          <div className="text-[10px] uppercase tracking-wider text-[#69778f]">
            max |V_VI − V_PI|
          </div>
          <div className="mt-1 font-mono text-lg font-semibold text-emerald-300">
            {formatSci(cmp.max_value_diff, 2)}
          </div>
        </div>
        <div className="rounded-lg border border-[#232c3d] bg-[#11161f] px-3.5 py-2.5">
          <div className="text-[10px] uppercase tracking-wider text-[#69778f]">
            Policy Agreement
          </div>
          <div className="mt-1.5">
            <span className="inline-flex items-center gap-1 rounded-full border border-emerald-400/40 bg-emerald-500/15 px-2.5 py-0.5 text-xs font-medium text-emerald-300">
              <CheckCircle2 className="h-3 w-3" />
              {cmp.exact_policy_match ? "Exact Match" : "Tie Equivalent"}
            </span>
          </div>
        </div>
      </div>

      {/* 3 mini policy matrices */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <MiniPolicyMatrix
          title="1. Initial Random Policy"
          subtitle={`PI starting policy (seed = ${pi.seed})`}
          matrix={pi.initial_policy}
          accentClass="text-[#9aa7bd]"
        />
        <MiniPolicyMatrix
          title="2. Value Iteration Policy"
          subtitle={`${data.value_iteration.iterations} Bellman optimality iterations`}
          matrix={data.value_iteration.policy}
          accentClass="text-sky-300"
        />
        <MiniPolicyMatrix
          title="3. Policy Iteration Policy"
          subtitle={`${pi.iterations} outer policy improvements`}
          matrix={pi.policy}
          accentClass="text-teal-300"
        />
      </div>

      {/* PI evaluation sweeps chart & step table */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="rounded-xl border border-[#232c3d] bg-[#11161f] p-4">
          <h4 className="mb-1 text-xs font-semibold text-[#e8edf5]">
            Policy Evaluation Sweeps per Outer Iteration
          </h4>
          <p className="mb-3 text-[11px] text-[#69778f]">
            VI total iterations: {data.value_iteration.iterations} vs PI total eval sweeps:{" "}
            {pi.total_eval_sweeps}
          </p>
          <div className="h-[210px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={barData} margin={{ top: 8, right: 12, bottom: 4, left: -12 }}>
                <CartesianGrid stroke="#1e2736" strokeDasharray="3 3" />
                <XAxis dataKey="step" stroke="#69778f" fontSize={11} tickLine={false} />
                <YAxis stroke="#69778f" fontSize={10} tickLine={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0b0e14",
                    borderColor: "#323f56",
                    borderRadius: 8,
                    fontSize: 11,
                  }}
                />
                <Bar
                  dataKey="sweeps"
                  name="Eval Sweeps"
                  fill="#2dd4bf"
                  radius={[4, 4, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-[#232c3d] bg-[#11161f] p-4">
          <h4 className="mb-3 text-xs font-semibold text-[#e8edf5]">
            Policy Iteration Step Log
          </h4>
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-xs">
              <thead>
                <tr className="border-b border-[#232c3d] text-left text-[10px] uppercase tracking-wider text-[#69778f]">
                  <th className="py-2 pr-3">Iter</th>
                  <th className="py-2 pr-3">Eval Sweeps</th>
                  <th className="py-2 pr-3">Final Δ</th>
                  <th className="py-2 pr-3">Changed</th>
                  <th className="py-2">Stable</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1b2332] font-mono tabular-nums">
                {pi.step_history.map((st) => (
                  <tr key={st.iteration}>
                    <td className="py-2 pr-3 text-[#e8edf5]">{st.iteration}</td>
                    <td className="py-2 pr-3 text-teal-300">{st.eval_sweeps}</td>
                    <td className="py-2 pr-3 text-[#9aa7bd]">
                      {st.eval_final_delta.toExponential(2)}
                    </td>
                    <td className="py-2 pr-3 text-[#e8edf5]">
                      {st.actions_changed}
                    </td>
                    <td className="py-2">
                      {st.policy_stable ? (
                        <span className="rounded-full border border-emerald-400/40 bg-emerald-500/15 px-2 py-0.5 font-sans text-[10px] font-medium text-emerald-300">
                          Yes
                        </span>
                      ) : (
                        <span className="text-[11px] text-[#69778f]">No</span>
                      )}
                    </td>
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
