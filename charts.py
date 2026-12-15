"""charts.py -- matplotlib figures in the app palette (no Streamlit imports)."""
import numpy as np
from matplotlib.figure import Figure

MAUVE, PLUM, PLUM_DARK = "#6F3B57", "#4A2539", "#2B1420"
MAUVE_L = "#D9BCCB"
INK, BG, GRID = "#2B1B25", "#F8F0F3", "#E3CFD9"


def _style(ax):
    ax.set_facecolor(BG)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=INK, labelsize=9)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def compare_chart(rows):
    """rows: list of dict(label, unit, intake, model, rni, lo, hi). One small panel per nutrient."""
    fig = Figure(figsize=(12, 3.2), facecolor=BG)
    axes = fig.subplots(1, len(rows))
    axes = np.atleast_1d(axes)
    for ax, r in zip(axes, rows):
        ax.set_facecolor(BG)
        xs = [0, 1, 2]
        vals = [r["intake"], r["rni"], r["model"]]
        cols = [MAUVE_L, MAUVE, PLUM_DARK]
        ax.bar(xs, vals, color=cols, width=0.62)
        ax.errorbar([1], [r["rni"]], yerr=[[r["rni"] - r["lo"]], [r["hi"] - r["rni"]]], color=INK, capsize=5, lw=1.4)
        top = max(vals + [r["hi"]]) * 1.22
        for x, v in zip(xs, vals):
            y = max(v, r["hi"]) if x == 1 else v          
            ax.text(x, y + top * 0.02, f"{v:,.0f}", ha="center", va="bottom", fontsize=9, color=INK, fontweight="bold")
        ax.set_ylim(0, top)
        ax.set_xticks(xs, ["Your\nintake", "Malaysian\nRNI target", "AI model\n(reference)"], fontsize=8, color=INK)
        ax.set_title(f"{r['label']} ({r['unit']})", fontsize=11, color=MAUVE, fontweight="bold")
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(axis="y", left=False, labelleft=False)
    fig.tight_layout()
    return fig


def contrib_chart(names, vals, title, top=10, xlabel=None):
    """Horizontal bars: dark mauve = pushes the estimate up, light mauve = pushes it down. Values written on the bars."""
    vals = np.asarray(vals, dtype=float)
    order = np.argsort(np.abs(vals))[::-1][:top][::-1]
    fig = Figure(figsize=(6.4, 4.4), facecolor=BG)
    ax = fig.subplots()
    _style(ax)
    v = vals[order]
    ax.barh([names[i] for i in order], v, color=[MAUVE if x > 0 else MAUVE_L for x in v], height=0.66)
    span = max(np.abs(v).max(), 1e-9)
    for y, x in enumerate(v):
        ax.text(x + (span * 0.02 if x >= 0 else -span * 0.02), y, f"{x:+,.0f}" if abs(x) >= 1 else f"{x:+.1f}",
                va="center", ha="left" if x >= 0 else "right", fontsize=8, color=INK)
    lo, hi = min(v.min(), 0), max(v.max(), 0)
    pad = (hi - lo) * 0.18 or 1
    ax.set_xlim(lo - pad, hi + pad)
    ax.axvline(0, color=PLUM_DARK, lw=1)
    ax.set_title(title, fontsize=11, color=MAUVE, fontweight="bold", loc="left")
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=9, color=INK)
    fig.tight_layout()
    return fig


def breakdown_chart(by_group):
    """Where the calories in the 24-h recall come from."""
    items = sorted(((k, v) for k, v in by_group.items() if v > 0), key=lambda kv: kv[1])
    fig = Figure(figsize=(6.2, 3.4), facecolor=BG)
    ax = fig.subplots()
    _style(ax)
    shades = [MAUVE, PLUM_DARK, "#B07C97", PLUM, MAUVE_L, "#8F4E72"]
    ax.barh([k for k, _ in items], [v for _, v in items], color=[shades[i % len(shades)] for i in range(len(items))], height=0.66)
    for i, (_, v) in enumerate(items):
        ax.text(v, i, f" {v:,.0f}", va="center", fontsize=8.5, color=INK)
    ax.set_xlabel("kcal from your 24-hour recall", fontsize=9, color=INK)
    ax.set_xlim(0, max(v for _, v in items) * 1.15 if items else 1)
    fig.tight_layout()
    return fig
