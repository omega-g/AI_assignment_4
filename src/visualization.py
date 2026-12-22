"""Publication-grade SVG visualizations for the 5x5 grid-world MDP results.

Generates self-contained vector SVG files using only the Python standard library,
so all figures render sharply at any zoom level and require no external packages.
"""

import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from config import (
    ACTION_ARROWS,
    EXIT_ACTION,
    GRID_COLS,
    GRID_ROWS,
    TERMINAL_R1,
    TERMINAL_R2,
    State,
)


# ---------------------------------------------------------------------------
# Color utilities
# ---------------------------------------------------------------------------

def _hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _rgb_to_hex(rgb: Tuple[int, int, int]) -> str:
    return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"


def _lerp_color(c1: str, c2: str, t: float) -> str:
    t = max(0.0, min(1.0, t))
    r1, g1, b1 = _hex_to_rgb(c1)
    r2, g2, b2 = _hex_to_rgb(c2)
    return _rgb_to_hex((
        int(round(r1 + (r2 - r1) * t)),
        int(round(g1 + (g2 - g1) * t)),
        int(round(b1 + (b2 - b1) * t)),
    ))


def _value_color(val: float, vmin: float, vmax: float) -> str:
    """Diverging-to-sequential blue-white-teal/amber palette for values."""
    if vmax <= vmin:
        return "#eef2f6"
    t = (val - vmin) / (vmax - vmin)
    if t < 0.35:
        return _lerp_color("#dbeafe", "#bfdbfe", t / 0.35)
    elif t < 0.70:
        return _lerp_color("#bfdbfe", "#fef3c7", (t - 0.35) / 0.35)
    else:
        return _lerp_color("#fef3c7", "#a7f3d0", (t - 0.70) / 0.30)


def _reward_cell_color(val: float, is_terminal: bool) -> str:
    """Semantic background tint for the reward grid."""
    if is_terminal:
        return "#fde68a" if val >= 50 else "#fcd34d"
    if val >= 2:
        return "#bbf7d0"
    if val == 1:
        return "#dcfce7"
    if val == 0:
        return "#f1f5f9"
    if val == -1:
        return "#fee2e2"
    return "#fecaca"


def _policy_cell_color(action: str, is_terminal: bool, reward: float) -> str:
    """Subtle tint for policy arrows."""
    if is_terminal:
        return "#f59e0b"
    if reward >= 2:
        return "#ecfdf5"
    if reward == 1:
        return "#f0fdf4"
    if reward == 0:
        return "#f8fafc"
    if reward == -1:
        return "#fef2f2"
    return "#fee2e2"


def _diff_color(diff: float) -> str:
    if diff <= 1e-12:
        return "#dcfce7"
    if diff <= 1e-9:
        return "#bbf7d0"
    return "#fef08a"


def _escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _fmt_reward(val: float) -> str:
    if abs(val - round(val)) < 1e-9:
        return f"{int(round(val))}"
    return f"{val:.1f}"


# ---------------------------------------------------------------------------
# SVG primitive builders
# ---------------------------------------------------------------------------

def _svg_header(width: int, height: int) -> List[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" '
        f'font-family="Segoe UI, Inter, Arial, Helvetica, sans-serif">',
        f'<rect width="{width}" height="{height}" fill="#ffffff" rx="8"/>',
    ]


def _draw_arrow(cx: float, cy: float, action: str, size: float = 16.0, color: str = "#1e3a8a") -> str:
    """Draw a crisp geometric arrow centered at (cx, cy)."""
    dx, dy = {
        "Up": (0, -1),
        "Down": (0, 1),
        "Left": (-1, 0),
        "Right": (1, 0),
    }[action]

    x1 = cx - dx * size * 0.62
    y1 = cy - dy * size * 0.62
    x2 = cx + dx * size * 0.68
    y2 = cy + dy * size * 0.68

    # Perpendicular unit vector
    px, py = -dy, dx
    head_len = size * 0.50
    head_w = size * 0.36
    bx = x2 - dx * head_len
    by = y2 - dy * head_len

    p1 = f"{x2:.1f},{y2:.1f}"
    p2 = f"{bx + px * head_w:.1f},{by + py * head_w:.1f}"
    p3 = f"{bx - px * head_w:.1f},{by - py * head_w:.1f}"

    return (
        f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{bx:.1f}" y2="{by:.1f}" '
        f'stroke="{color}" stroke-width="3.2" stroke-linecap="round"/>'
        f'<polygon points="{p1} {p2} {p3}" fill="{color}"/>'
    )


def _draw_grid_panel(
    lines: List[str],
    x0: float,
    y0: float,
    cell_size: float,
    title: str,
    subtitle: str,
    cell_data: List[List[dict]],
    show_coords: bool = True,
) -> None:
    """Draw one 5x5 grid panel with title, optional axis indices, and rich cells."""
    grid_w = cell_size * GRID_COLS
    lines.append(
        f'<text x="{x0 + grid_w / 2:.1f}" y="{y0 - 26:.1f}" text-anchor="middle" '
        f'font-size="14" font-weight="700" fill="#0f172a">{_escape(title)}</text>'
    )
    if subtitle:
        lines.append(
            f'<text x="{x0 + grid_w / 2:.1f}" y="{y0 - 10:.1f}" text-anchor="middle" '
            f'font-size="11" fill="#64748b">{_escape(subtitle)}</text>'
        )

    if show_coords:
        for c in range(GRID_COLS):
            cx = x0 + (c + 0.5) * cell_size
            lines.append(
                f'<text x="{cx:.1f}" y="{y0 + cell_size * GRID_ROWS + 16:.1f}" '
                f'text-anchor="middle" font-size="10" fill="#64748b">c={c}</text>'
            )
        for r in range(GRID_ROWS):
            cy = y0 + (r + 0.5) * cell_size + 4
            lines.append(
                f'<text x="{x0 - 10:.1f}" y="{cy:.1f}" '
                f'text-anchor="end" font-size="10" fill="#64748b">r={r}</text>'
            )

    for r in range(GRID_ROWS):
        for c in range(GRID_COLS):
            info = cell_data[r][c]
            cx = x0 + c * cell_size
            cy = y0 + r * cell_size
            fill = info["fill"]
            stroke = info.get("stroke", "#cbd5e1")
            sw = info.get("stroke_width", 1.2)
            lines.append(
                f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cell_size:.1f}" height="{cell_size:.1f}" '
                f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}" rx="3"/>'
            )

            # Small corner badge (e.g., R1 / R2)
            badge = info.get("badge")
            if badge:
                badge_color = info.get("badge_color", "#78350f")
                lines.append(
                    f'<text x="{cx + 5:.1f}" y="{cy + 12:.1f}" font-size="9" '
                    f'font-weight="700" fill="{badge_color}">{_escape(badge)}</text>'
                )

            if info.get("arrow"):
                arrow_color = info.get("arrow_color", "#1e3a8a")
                offset_y = info.get("arrow_offset_y", 0.0)
                lines.append(
                    _draw_arrow(
                        cx + cell_size / 2,
                        cy + cell_size / 2 + offset_y,
                        info["arrow"],
                        size=cell_size * 0.27,
                        color=arrow_color,
                    )
                )

            text = info.get("text")
            if text is not None:
                text_color = info.get("text_color", "#0f172a")
                font_size = info.get("font_size", 13)
                font_weight = info.get("font_weight", "600")
                ty = info.get("text_y", cy + cell_size / 2 + font_size * 0.35)
                lines.append(
                    f'<text x="{cx + cell_size / 2:.1f}" y="{ty:.1f}" text-anchor="middle" '
                    f'font-size="{font_size}" font-weight="{font_weight}" fill="{text_color}">'
                    f'{_escape(text)}</text>'
                )

            subtext = info.get("subtext")
            if subtext is not None:
                sub_color = info.get("sub_color", "#475569")
                sub_size = info.get("sub_size", 9.5)
                lines.append(
                    f'<text x="{cx + cell_size / 2:.1f}" y="{cy + cell_size - 7:.1f}" '
                    f'text-anchor="middle" font-size="{sub_size}" fill="{sub_color}">'
                    f'{_escape(subtext)}</text>'
                )

    # Crisp outer border
    lines.append(
        f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{grid_w:.1f}" height="{cell_size * GRID_ROWS:.1f}" '
        f'fill="none" stroke="#334155" stroke-width="1.8" rx="3"/>'
    )


# ---------------------------------------------------------------------------
# Figure generators
# ---------------------------------------------------------------------------

def save_config_overview_svg(
    out_path: Path,
    config_name: str,
    r1: float,
    r2: float,
    gamma: float,
    reward_grid: List[List[float]],
    values_matrix: List[List[float]],
    policy_matrix: List[List[str]],
    vi_iters: int,
    algo_label: str = "Value Iteration",
    tied_matrix: Optional[List[List[List[str]]]] = None,
) -> None:
    """Create 3-panel SVG: (A) Reward Grid, (B) Value Function, (C) Optimal Policy."""
    cell = 58
    grid_w = cell * GRID_COLS
    gap = 46
    margin_x = 46
    margin_top = 92
    margin_bottom = 44
    width = margin_x * 2 + grid_w * 3 + gap * 2
    height = margin_top + grid_w + margin_bottom

    lines = _svg_header(width, height)

    # Main figure title
    lines.append(
        f'<text x="{width / 2:.1f}" y="28" text-anchor="middle" '
        f'font-size="18" font-weight="700" fill="#0f172a">'
        f'{_escape(config_name)}: R1 = {_fmt_reward(r1)}, R2 = {_fmt_reward(r2)}  '
        f'(γ = {gamma}, {algo_label})</text>'
    )
    lines.append(
        f'<text x="{width / 2:.1f}" y="47" text-anchor="middle" font-size="11.5" fill="#475569">'
        f'Converged in {vi_iters} iterations  |  Rewards collected when leaving a state  |  '
        f'Stochastic transitions: 70% intended, 10% each other direction</text>'
    )

    # Panel A: Reward Grid
    reward_cells = []
    for r in range(GRID_ROWS):
        row = []
        for c in range(GRID_COLS):
            is_t = (r, c) in (TERMINAL_R1, TERMINAL_R2)
            val = reward_grid[r][c]
            badge = "R1" if (r, c) == TERMINAL_R1 else ("R2" if (r, c) == TERMINAL_R2 else None)
            row.append({
                "fill": _reward_cell_color(val, is_t),
                "stroke": "#b45309" if is_t else "#cbd5e1",
                "stroke_width": 1.8 if is_t else 1.1,
                "badge": badge,
                "text": _fmt_reward(val),
                "text_color": "#78350f" if is_t else ("#166534" if val > 0 else ("#991b1b" if val < 0 else "#334155")),
                "font_size": 15,
                "font_weight": "700",
                "subtext": "TERM" if is_t else None,
                "sub_color": "#92400e",
                "sub_size": 8.5,
            })
        reward_cells.append(row)

    _draw_grid_panel(
        lines,
        x0=margin_x,
        y0=margin_top,
        cell_size=cell,
        title="(A) Reward Grid R(s)",
        subtitle="Leaving-state rewards",
        cell_data=reward_cells,
    )

    # Panel B: State-Value Function V*(s)
    flat_vals = [values_matrix[r][c] for r in range(GRID_ROWS) for c in range(GRID_COLS)]
    vmin, vmax = min(flat_vals), max(flat_vals)
    val_cells = []
    for r in range(GRID_ROWS):
        row = []
        for c in range(GRID_COLS):
            is_t = (r, c) in (TERMINAL_R1, TERMINAL_R2)
            v = values_matrix[r][c]
            badge = "R1" if (r, c) == TERMINAL_R1 else ("R2" if (r, c) == TERMINAL_R2 else None)
            row.append({
                "fill": "#fde68a" if is_t else _value_color(v, vmin, vmax),
                "stroke": "#b45309" if is_t else "#cbd5e1",
                "stroke_width": 1.8 if is_t else 1.1,
                "badge": badge,
                "text": f"{v:.2f}",
                "text_color": "#78350f" if is_t else "#0f172a",
                "font_size": 12.2,
                "font_weight": "700" if is_t else "600",
                "subtext": "FIXED" if is_t else None,
                "sub_color": "#92400e",
                "sub_size": 8.0,
            })
        val_cells.append(row)

    _draw_grid_panel(
        lines,
        x0=margin_x + grid_w + gap,
        y0=margin_top,
        cell_size=cell,
        title="(B) Optimal Values V*(s)",
        subtitle=f"Range: [{vmin:.2f}, {vmax:.2f}]",
        cell_data=val_cells,
    )

    # Panel C: Optimal Policy
    pol_cells = []
    for r in range(GRID_ROWS):
        row = []
        for c in range(GRID_COLS):
            is_t = (r, c) in (TERMINAL_R1, TERMINAL_R2)
            act = policy_matrix[r][c]
            rew = reward_grid[r][c]
            badge = "R1" if (r, c) == TERMINAL_R1 else ("R2" if (r, c) == TERMINAL_R2 else None)
            if is_t:
                row.append({
                    "fill": "#f59e0b",
                    "stroke": "#b45309",
                    "stroke_width": 1.8,
                    "badge": badge,
                    "badge_color": "#ffffff",
                    "text": "EXIT",
                    "text_color": "#ffffff",
                    "font_size": 13,
                    "font_weight": "800",
                })
            else:
                has_tie = tied_matrix is not None and len(tied_matrix[r][c]) > 1
                row.append({
                    "fill": _policy_cell_color(act, False, rew),
                    "stroke": "#7c3aed" if has_tie else "#cbd5e1",
                    "stroke_width": 1.8 if has_tie else 1.1,
                    "arrow": act,
                    "arrow_color": "#1e3a8a",
                    "arrow_offset_y": -4.0 if has_tie else 0.0,
                    "subtext": "TIE" if has_tie else _fmt_reward(rew),
                    "sub_color": "#6d28d9" if has_tie else "#64748b",
                    "sub_size": 8.0,
                })
        pol_cells.append(row)

    _draw_grid_panel(
        lines,
        x0=margin_x + (grid_w + gap) * 2,
        y0=margin_top,
        cell_size=cell,
        title="(C) Optimal Policy π*(s)",
        subtitle="Arrows = best action; bottom = R(s)",
        cell_data=pol_cells,
    )

    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")


def save_vi_vs_pi_svg(
    out_path: Path,
    config_name: str,
    r1: float,
    r2: float,
    reward_grid: List[List[float]],
    initial_pi_policy: List[List[str]],
    vi_policy: List[List[str]],
    pi_policy: List[List[str]],
    vi_values: List[List[float]],
    pi_values: List[List[float]],
    seed: int,
    vi_iters: int,
    pi_iters: int,
    pi_eval_sweeps: int,
) -> None:
    """Create 4-panel SVG comparing Value Iteration vs Policy Iteration."""
    cell = 49
    grid_w = cell * GRID_COLS
    gap = 32
    margin_x = 38
    margin_top = 88
    margin_bottom = 42
    width = margin_x * 2 + grid_w * 4 + gap * 3
    height = margin_top + grid_w + margin_bottom

    lines = _svg_header(width, height)
    lines.append(
        f'<text x="{width / 2:.1f}" y="27" text-anchor="middle" '
        f'font-size="17" font-weight="700" fill="#0f172a">'
        f'{_escape(config_name)}: Value Iteration vs. Policy Iteration '
        f'(R1 = {_fmt_reward(r1)}, R2 = {_fmt_reward(r2)})</text>'
    )

    max_diff = max(
        abs(vi_values[r][c] - pi_values[r][c])
        for r in range(GRID_ROWS) for c in range(GRID_COLS)
    )
    lines.append(
        f'<text x="{width / 2:.1f}" y="46" text-anchor="middle" font-size="11" fill="#475569">'
        f'PI Seed = {seed}  |  VI: {vi_iters} iterations  |  '
        f'PI: {pi_iters} policy improvements ({pi_eval_sweeps} total eval sweeps)  |  '
        f'max |V_VI - V_PI| = {max_diff:.2e}</text>'
    )

    def build_pol_cells(pol_mat: List[List[str]], arrow_color: str, fill_override: Optional[str] = None):
        rows = []
        for r in range(GRID_ROWS):
            row = []
            for c in range(GRID_COLS):
                is_t = (r, c) in (TERMINAL_R1, TERMINAL_R2)
                act = pol_mat[r][c]
                if is_t:
                    row.append({
                        "fill": "#f59e0b",
                        "stroke": "#b45309",
                        "stroke_width": 1.6,
                        "text": "EXIT",
                        "text_color": "#ffffff",
                        "font_size": 11.5,
                        "font_weight": "800",
                    })
                else:
                    row.append({
                        "fill": fill_override if fill_override else _policy_cell_color(act, False, reward_grid[r][c]),
                        "arrow": act,
                        "arrow_color": arrow_color,
                    })
            rows.append(row)
        return rows

    _draw_grid_panel(
        lines, margin_x, margin_top, cell,
        "1. Initial Random Policy", f"PI start (seed={seed})",
        build_pol_cells(initial_pi_policy, "#64748b", fill_override="#f8fafc"),
    )
    _draw_grid_panel(
        lines, margin_x + (grid_w + gap), margin_top, cell,
        "2. VI Optimal Policy", f"{vi_iters} value sweeps",
        build_pol_cells(vi_policy, "#1e3a8a"),
    )
    _draw_grid_panel(
        lines, margin_x + (grid_w + gap) * 2, margin_top, cell,
        "3. PI Optimal Policy", f"{pi_iters} policy steps",
        build_pol_cells(pi_policy, "#0f766e"),
    )

    diff_cells = []
    for r in range(GRID_ROWS):
        row = []
        for c in range(GRID_COLS):
            d = abs(vi_values[r][c] - pi_values[r][c])
            is_t = (r, c) in (TERMINAL_R1, TERMINAL_R2)
            row.append({
                "fill": "#fde68a" if is_t else _diff_color(d),
                "stroke": "#b45309" if is_t else "#cbd5e1",
                "stroke_width": 1.6 if is_t else 1.0,
                "text": "0.0" if d == 0.0 else f"{d:.1e}",
                "text_color": "#14532d" if not is_t else "#78350f",
                "font_size": 9.8,
                "font_weight": "600",
            })
        diff_cells.append(row)

    _draw_grid_panel(
        lines, margin_x + (grid_w + gap) * 3, margin_top, cell,
        "4. |V_VI(s) - V_PI(s)|", f"max = {max_diff:.2e}",
        diff_cells,
    )

    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")


def save_all_policies_grid_svg(out_path: Path, configs_data: List[dict]) -> None:
    """Create a 2x2 overview comparing optimal policies for all 4 configurations."""
    cell = 52
    grid_w = cell * GRID_COLS
    col_gap = 78
    row_gap = 82
    margin_x = 58
    margin_top = 92
    margin_bottom = 44
    width = margin_x * 2 + grid_w * 2 + col_gap
    height = margin_top + grid_w * 2 + row_gap + margin_bottom

    lines = _svg_header(width, height)
    lines.append(
        f'<text x="{width / 2:.1f}" y="28" text-anchor="middle" '
        f'font-size="18" font-weight="700" fill="#0f172a">'
        f'Optimal Policies Across All Four Reward Configurations (γ = 0.95)</text>'
    )
    lines.append(
        f'<text x="{width / 2:.1f}" y="47" text-anchor="middle" font-size="11.5" fill="#475569">'
        f'Comparison of how terminal rewards R1 (top-left) and R2 (top-right) reshape optimal navigation</text>'
    )

    for idx, cfg in enumerate(configs_data):
        gr = idx // 2
        gc = idx % 2
        x0 = margin_x + gc * (grid_w + col_gap)
        y0 = margin_top + gr * (grid_w + row_gap)
        rew = cfg["reward_grid"]
        pol = cfg["value_iteration"]["policy"]
        vals = cfg["value_iteration"]["values"]

        cells = []
        for r in range(GRID_ROWS):
            row = []
            for c in range(GRID_COLS):
                is_t = (r, c) in (TERMINAL_R1, TERMINAL_R2)
                if is_t:
                    lbl = f"R1={_fmt_reward(cfg['r1'])}" if (r, c) == TERMINAL_R1 else f"R2={_fmt_reward(cfg['r2'])}"
                    row.append({
                        "fill": "#f59e0b",
                        "stroke": "#b45309",
                        "stroke_width": 1.8,
                        "badge": lbl,
                        "badge_color": "#ffffff",
                        "text": "EXIT",
                        "text_color": "#ffffff",
                        "font_size": 12.2,
                        "font_weight": "800",
                        "text_y": y0 + r * cell + cell / 2 + 8,
                    })
                else:
                    row.append({
                        "fill": _policy_cell_color(pol[r][c], False, rew[r][c]),
                        "arrow": pol[r][c],
                        "arrow_color": "#1e3a8a",
                        "arrow_offset_y": -4.0,
                        "subtext": f"{vals[r][c]:.1f}",
                        "sub_color": "#475569",
                        "sub_size": 8.4,
                    })
            cells.append(row)

        _draw_grid_panel(
            lines,
            x0=x0,
            y0=y0,
            cell_size=cell,
            title=f"{cfg['name']}: R1 = {_fmt_reward(cfg['r1'])}, R2 = {_fmt_reward(cfg['r2'])}",
            subtitle=f"R2 − R1 = {_fmt_reward(cfg['r2'] - cfg['r1'])}  |  Ratio R2/R1 = {cfg['r2']/cfg['r1']:.2f}  |  VI iters = {cfg['value_iteration']['iterations']}",
            cell_data=cells,
        )

    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")


def save_convergence_svg(out_path: Path, configs_data: List[dict], theta: float) -> None:
    """Create side-by-side convergence plot (VI delta curve & PI summary bars)."""
    width, height = 980, 410
    lines = _svg_header(width, height)

    lines.append(
        f'<text x="{width / 2:.1f}" y="28" text-anchor="middle" '
        f'font-size="18" font-weight="700" fill="#0f172a">'
        f'Convergence Behavior: Value Iteration vs. Policy Iteration</text>'
    )
    lines.append(
        f'<text x="{width / 2:.1f}" y="47" text-anchor="middle" font-size="11.5" fill="#475569">'
        f'Stopping threshold θ = {theta:.0e}  |  Discount factor γ = 0.95</text>'
    )

    # ---------------- Left panel: VI log10(delta) vs iteration ----------------
    px, py, pw, ph = 78, 86, 465, 255
    colors = ["#1d4ed8", "#059669", "#d97706", "#dc2626"]
    max_iter = max(cfg["value_iteration"]["iterations"] for cfg in configs_data)
    y_min_log, y_max_log = -11.0, 2.5

    lines.append(
        f'<text x="{px + pw / 2:.1f}" y="{py - 16:.1f}" text-anchor="middle" '
        f'font-size="13.5" font-weight="700" fill="#0f172a">'
        f'(A) Value Iteration: max |Vₖ₊₁(s) − Vₖ(s)| (log₁₀ scale)</text>'
    )
    lines.append(f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="#f8fafc" stroke="#cbd5e1"/>')

    # Horizontal gridlines
    for exp in range(-10, 3, 2):
        yt = py + (y_max_log - exp) / (y_max_log - y_min_log) * ph
        lines.append(
            f'<line x1="{px}" y1="{yt:.1f}" x2="{px + pw}" y2="{yt:.1f}" '
            f'stroke="#e2e8f0" stroke-width="1"/>'
        )
        lines.append(
            f'<text x="{px - 8}" y="{yt + 4:.1f}" text-anchor="end" '
            f'font-size="10" fill="#475569">10^{exp}</text>'
        )

    # Threshold line theta = 1e-10
    theta_log = math.log10(theta)
    y_theta = py + (y_max_log - theta_log) / (y_max_log - y_min_log) * ph
    lines.append(
        f'<line x1="{px}" y1="{y_theta:.1f}" x2="{px + pw}" y2="{y_theta:.1f}" '
        f'stroke="#475569" stroke-width="1.3" stroke-dasharray="5,4"/>'
    )
    lines.append(
        f'<text x="{px + pw - 6}" y="{y_theta - 5:.1f}" text-anchor="end" '
        f'font-size="9.5" font-weight="600" fill="#334155">θ = {theta:.0e}</text>'
    )

    # Vertical gridlines
    step = 100 if max_iter > 350 else 50
    for it in range(0, max_iter + 1, step):
        xt = px + (it / max_iter) * pw
        lines.append(
            f'<line x1="{xt:.1f}" y1="{py}" x2="{xt:.1f}" y2="{py + ph}" '
            f'stroke="#e2e8f0" stroke-width="1"/>'
        )
        lines.append(
            f'<text x="{xt:.1f}" y="{py + ph + 16}" text-anchor="middle" '
            f'font-size="10" fill="#475569">{it}</text>'
        )

    lines.append(
        f'<text x="{px + pw / 2:.1f}" y="{py + ph + 34}" text-anchor="middle" '
        f'font-size="11" font-weight="600" fill="#334155">Iteration k</text>'
    )

    # Plot curves (subsample smoothly if > 250 points)
    for idx, cfg in enumerate(configs_data):
        hist = cfg["value_iteration"]["delta_history"]
        n = len(hist)
        stride = max(1, n // 160)
        indices = list(range(0, n, stride))
        if indices[-1] != n - 1:
            indices.append(n - 1)

        pts = []
        for i in indices:
            d = max(hist[i], 10 ** y_min_log)
            dl = max(y_min_log, min(y_max_log, math.log10(d)))
            xt = px + ((i + 1) / max_iter) * pw
            yt = py + (y_max_log - dl) / (y_max_log - y_min_log) * ph
            pts.append(f"{xt:.1f},{yt:.1f}")
        lines.append(
            f'<polyline fill="none" stroke="{colors[idx]}" stroke-width="2.1" '
            f'points="{" ".join(pts)}"/>'
        )

    # Legend inside top-right of panel A
    lx, ly = px + pw - 190, py + 12
    lines.append(
        f'<rect x="{lx}" y="{ly}" width="180" height="82" fill="#ffffff" '
        f'fill-opacity="0.92" stroke="#cbd5e1" rx="4"/>'
    )
    for idx, cfg in enumerate(configs_data):
        yy = ly + 18 + idx * 18
        lines.append(
            f'<line x1="{lx + 10}" y1="{yy - 4}" x2="{lx + 28}" y2="{yy - 4}" '
            f'stroke="{colors[idx]}" stroke-width="2.5"/>'
        )
        lines.append(
            f'<text x="{lx + 34}" y="{yy}" font-size="10" fill="#1e293b">'
            f'C{cfg["config_id"]}: ({_fmt_reward(cfg["r1"])}, {_fmt_reward(cfg["r2"])}) — '
            f'{cfg["value_iteration"]["iterations"]} it.</text>'
        )

    # ---------------- Right panel: Total Sweeps Bar Comparison ----------------
    bx, by, bw, bh = 602, 86, 336, 255
    lines.append(
        f'<text x="{bx + bw / 2:.1f}" y="{by - 16:.1f}" text-anchor="middle" '
        f'font-size="13.5" font-weight="700" fill="#0f172a">'
        f'(B) Total Bellman Sweeps: VI vs. PI</text>'
    )
    lines.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="#f8fafc" stroke="#cbd5e1"/>')

    vi_sweeps = [cfg["value_iteration"]["iterations"] for cfg in configs_data]
    pi_sweeps = [cfg["policy_iteration"]["total_eval_sweeps"] for cfg in configs_data]
    pi_outer = [cfg["policy_iteration"]["iterations"] for cfg in configs_data]
    max_sw = max(max(vi_sweeps), max(pi_sweeps)) * 1.22

    # Horizontal gridlines
    tick_step = 200 if max_sw > 700 else 100
    val_tick = 0
    while val_tick <= max_sw:
        yt = by + bh - (val_tick / max_sw) * bh
        lines.append(
            f'<line x1="{bx}" y1="{yt:.1f}" x2="{bx + bw}" y2="{yt:.1f}" '
            f'stroke="#e2e8f0" stroke-width="1"/>'
        )
        lines.append(
            f'<text x="{bx - 7}" y="{yt + 4:.1f}" text-anchor="end" '
            f'font-size="10" fill="#475569">{val_tick}</text>'
        )
        val_tick += tick_step

    group_w = bw / len(configs_data)
    bar_w = group_w * 0.31
    for i, cfg in enumerate(configs_data):
        cx = bx + (i + 0.5) * group_w
        h_vi = (vi_sweeps[i] / max_sw) * bh
        h_pi = (pi_sweeps[i] / max_sw) * bh

        lines.append(
            f'<rect x="{cx - bar_w - 2:.1f}" y="{by + bh - h_vi:.1f}" '
            f'width="{bar_w:.1f}" height="{h_vi:.1f}" fill="#1d4ed8" rx="2"/>'
        )
        lines.append(
            f'<text x="{cx - bar_w / 2 - 2:.1f}" y="{by + bh - h_vi - 5:.1f}" '
            f'text-anchor="middle" font-size="9.5" font-weight="600" fill="#1e3a8a">{vi_sweeps[i]}</text>'
        )

        lines.append(
            f'<rect x="{cx + 2:.1f}" y="{by + bh - h_pi:.1f}" '
            f'width="{bar_w:.1f}" height="{h_pi:.1f}" fill="#0f766e" rx="2"/>'
        )
        lines.append(
            f'<text x="{cx + bar_w / 2 + 2:.1f}" y="{by + bh - h_pi - 5:.1f}" '
            f'text-anchor="middle" font-size="9.5" font-weight="600" fill="#115e59">{pi_sweeps[i]}</text>'
        )

        lines.append(
            f'<text x="{cx:.1f}" y="{by + bh + 16}" text-anchor="middle" '
            f'font-size="10" font-weight="600" fill="#334155">C{cfg["config_id"]}</text>'
        )
        lines.append(
            f'<text x="{cx:.1f}" y="{by + bh + 29}" text-anchor="middle" '
            f'font-size="9" fill="#64748b">({pi_outer[i]} PI steps)</text>'
        )

    # Bar legend
    blx, bly = bx + 12, by + 10
    lines.append(
        f'<rect x="{blx}" y="{bly}" width="182" height="44" fill="#ffffff" '
        f'fill-opacity="0.92" stroke="#cbd5e1" rx="4"/>'
    )
    lines.append(f'<rect x="{blx + 10}" y="{bly + 9}" width="12" height="10" fill="#1d4ed8" rx="1"/>')
    lines.append(f'<text x="{blx + 28}" y="{bly + 18}" font-size="10" fill="#1e293b">VI Bellman optimality sweeps</text>')
    lines.append(f'<rect x="{blx + 10}" y="{bly + 26}" width="12" height="10" fill="#0f766e" rx="1"/>')
    lines.append(f'<text x="{blx + 28}" y="{bly + 35}" font-size="10" fill="#1e293b">PI total evaluation sweeps</text>')

    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")


def generate_all_visualizations(results: dict, output_dir: Path) -> List[Path]:
    """Generate all SVG figures from computed experiment results."""
    output_dir.mkdir(parents=True, exist_ok=True)
    generated: List[Path] = []

    configs = results["configurations"]
    gamma = results["gamma"]
    theta = results["theta"]
    seed = results["random_seed"]

    for cfg in configs:
        cid = cfg["config_id"]
        vi = cfg["value_iteration"]
        pi = cfg["policy_iteration"]

        p_overview = output_dir / f"config{cid}_overview.svg"
        save_config_overview_svg(
            out_path=p_overview,
            config_name=cfg["name"],
            r1=cfg["r1"],
            r2=cfg["r2"],
            gamma=gamma,
            reward_grid=cfg["reward_grid"],
            values_matrix=vi["values"],
            policy_matrix=vi["policy"],
            vi_iters=vi["iterations"],
            algo_label="Value Iteration",
            tied_matrix=vi["tied_actions"],
        )
        generated.append(p_overview)

        p_cmp = output_dir / f"config{cid}_vi_vs_pi.svg"
        save_vi_vs_pi_svg(
            out_path=p_cmp,
            config_name=cfg["name"],
            r1=cfg["r1"],
            r2=cfg["r2"],
            reward_grid=cfg["reward_grid"],
            initial_pi_policy=pi["initial_policy"],
            vi_policy=vi["policy"],
            pi_policy=pi["policy"],
            vi_values=vi["values"],
            pi_values=pi["values"],
            seed=seed,
            vi_iters=vi["iterations"],
            pi_iters=pi["iterations"],
            pi_eval_sweeps=pi["total_eval_sweeps"],
        )
        generated.append(p_cmp)

    p_all = output_dir / "all_policies_comparison.svg"
    save_all_policies_grid_svg(p_all, configs)
    generated.append(p_all)

    p_conv = output_dir / "convergence_analysis.svg"
    save_convergence_svg(p_conv, configs, theta=theta)
    generated.append(p_conv)

    return generated
