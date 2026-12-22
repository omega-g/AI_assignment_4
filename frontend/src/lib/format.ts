import type { ActionName, MovementAction } from "./types";

export const ACTION_ARROWS: Record<ActionName, string> = {
  Up: "↑",
  Down: "↓",
  Right: "→",
  Left: "←",
  Exit: "EXIT",
};

export const MOVEMENT_ACTIONS: MovementAction[] = ["Up", "Down", "Right", "Left"];

export function isTerminalCoord(row: number, col: number): "R1" | "R2" | null {
  if (row === 0 && col === 0) return "R1";
  if (row === 0 && col === 4) return "R2";
  return null;
}

export function formatReward(val: number): string {
  if (Math.abs(val - Math.round(val)) < 1e-9) {
    const rounded = Math.round(val);
    return rounded > 0 ? `+${rounded}` : `${rounded}`;
  }
  return val > 0 ? `+${val.toFixed(1)}` : val.toFixed(1);
}

export function formatRewardPlain(val: number): string {
  if (Math.abs(val - Math.round(val)) < 1e-9) return String(Math.round(val));
  return val.toFixed(1);
}

export function formatValue(val: number, decimals = 2): string {
  if (!Number.isFinite(val)) return "—";
  return val.toFixed(decimals);
}

export function formatSci(val: number | null | undefined, digits = 2): string {
  if (val === null || val === undefined || !Number.isFinite(val)) return "—";
  if (val === 0) return "0.00";
  if (val >= 0.01 && val < 1000) return val.toFixed(4);
  return val.toExponential(digits);
}

/**
 * Restrained dark-theme background color for cells based on reward category
 * (or optional subtle value-heatmap blend).
 */
export function getCellSurfaceStyle(
  reward: number,
  isTerminal: boolean,
  value: number,
  vmin: number,
  vmax: number,
  valueHeatMode: boolean
): { backgroundColor: string; borderColor: string } {
  if (isTerminal) {
    return {
      backgroundColor: "rgba(217, 119, 6, 0.22)",
      borderColor: "rgba(245, 158, 11, 0.55)",
    };
  }

  if (valueHeatMode && vmax > vmin) {
    const t = Math.max(0, Math.min(1, (value - vmin) / (vmax - vmin)));
    // Muted deep slate -> cool teal-blue -> soft emerald
    const r = Math.round(20 + t * 20);
    const g = Math.round(27 + t * 68);
    const b = Math.round(40 + t * 52);
    return {
      backgroundColor: `rgb(${r}, ${g}, ${b})`,
      borderColor: `rgba(94, 234, 212, ${0.14 + t * 0.24})`,
    };
  }

  if (reward >= 2) {
    return {
      backgroundColor: "rgba(16, 185, 129, 0.16)",
      borderColor: "rgba(52, 211, 153, 0.30)",
    };
  }
  if (reward > 0) {
    return {
      backgroundColor: "rgba(16, 185, 129, 0.09)",
      borderColor: "rgba(52, 211, 153, 0.20)",
    };
  }
  if (reward === 0) {
    return {
      backgroundColor: "rgba(148, 163, 184, 0.06)",
      borderColor: "rgba(148, 163, 184, 0.18)",
    };
  }
  if (reward <= -2) {
    return {
      backgroundColor: "rgba(244, 63, 94, 0.17)",
      borderColor: "rgba(251, 113, 133, 0.30)",
    };
  }
  return {
    backgroundColor: "rgba(244, 63, 94, 0.10)",
    borderColor: "rgba(251, 113, 133, 0.21)",
  };
}
