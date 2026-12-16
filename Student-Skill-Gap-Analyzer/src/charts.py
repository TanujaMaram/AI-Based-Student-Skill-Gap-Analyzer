"""Matplotlib visualizations styled with a clean blue and white theme."""

from __future__ import annotations

from io import BytesIO
from typing import Tuple

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.figure import Figure

# Blue & white dashboard palette
PRIMARY_BLUE = "#1D4ED8"
ACCENT_BLUE = "#3B82F6"
LIGHT_BLUE = "#93C5FD"
SOFT_BG_BLUE = "#DBEAFE"
TRACK_GRAY = "#E2E8F0"
DARK_TEXT = "#0F172A"
MUTED_TEXT = "#475569"
WHITE = "#FFFFFF"


def _apply_clean_axes(ax: plt.Axes) -> None:
    """Apply clean minimal styling to Matplotlib axes."""
    ax.set_facecolor(WHITE)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.tick_params(colors=DARK_TEXT, labelsize=9.5)


def create_match_donut_chart(match_score: float, readiness_score: float) -> Figure:
    """Create a crisp donut chart showing Skill Match % and Career Readiness."""
    fig = Figure(figsize=(5.2, 4.0), dpi=180, facecolor=WHITE)
    ax = fig.add_subplot(111)
    ax.set_facecolor(WHITE)

    matched_val = max(0.0, min(100.0, float(match_score)))
    remaining_val = max(0.0, 100.0 - matched_val)

    wedges, _ = ax.pie(
        [matched_val, remaining_val] if matched_val > 0 else [0.001, 99.999],
        startangle=90,
        counterclock=False,
        colors=[PRIMARY_BLUE, TRACK_GRAY],
        wedgeprops={"width": 0.30, "edgecolor": WHITE, "linewidth": 2.5},
    )
    if matched_val == 0:
        wedges[0].set_alpha(0.0)

    ax.text(
        0,
        0.10,
        f"{matched_val:.1f}%",
        ha="center",
        va="center",
        fontsize=24,
        fontweight="bold",
        color=PRIMARY_BLUE,
    )
    ax.text(
        0,
        -0.14,
        "Skill Match",
        ha="center",
        va="center",
        fontsize=10.5,
        fontweight="semibold",
        color=DARK_TEXT,
    )
    ax.text(
        0,
        -0.30,
        f"Readiness: {readiness_score:.1f}%",
        ha="center",
        va="center",
        fontsize=9.2,
        color=MUTED_TEXT,
    )

    ax.set_title(
        "Skill Match Overview",
        fontsize=12,
        fontweight="bold",
        color=DARK_TEXT,
        pad=10,
    )
    fig.tight_layout()
    return fig


def create_category_coverage_chart(category_df: pd.DataFrame) -> Figure:
    """Create a horizontal stacked bar chart of matched vs. missing skills per category."""
    fig = Figure(figsize=(6.4, 4.2), dpi=180, facecolor=WHITE)
    ax = fig.add_subplot(111)
    _apply_clean_axes(ax)

    if category_df.empty:
        ax.text(0.5, 0.5, "No category data available", ha="center", va="center", color=MUTED_TEXT)
        ax.axis("off")
        return fig

    plot_df = category_df.sort_values(by="coverage_pct", ascending=True).reset_index(drop=True)
    y_pos = range(len(plot_df))

    ax.barh(
        y_pos,
        plot_df["matched_skills"],
        color=PRIMARY_BLUE,
        height=0.58,
        label="Matched Skills",
    )
    ax.barh(
        y_pos,
        plot_df["missing_skills"],
        left=plot_df["matched_skills"],
        color=SOFT_BG_BLUE,
        edgecolor=LIGHT_BLUE,
        linewidth=1.0,
        height=0.58,
        label="Missing Skills",
    )

    for idx, row in plot_df.iterrows():
        total = int(row["required_skills"])
        matched = int(row["matched_skills"])
        ax.text(
            total + 0.12,
            idx,
            f"{matched}/{total} ({row['coverage_pct']:.0f}%)",
            va="center",
            ha="left",
            fontsize=8.8,
            color=DARK_TEXT,
            fontweight="medium",
        )

    ax.set_yticks(list(y_pos))
    ax.set_yticklabels(plot_df["category"], fontsize=9.2, color=DARK_TEXT)
    max_req = int(plot_df["required_skills"].max()) if not plot_df.empty else 5
    ax.set_xlim(0, max_req + 1.8)
    ax.set_xlabel("Number of Skills", fontsize=9.5, color=MUTED_TEXT)
    ax.set_title(
        "Skill Coverage by Category",
        fontsize=12,
        fontweight="bold",
        color=DARK_TEXT,
        pad=12,
    )
    ax.grid(axis="x", linestyle="--", alpha=0.35, color="#CBD5E1")
    ax.set_axisbelow(True)
    ax.legend(loc="lower right", frameon=True, facecolor=WHITE, edgecolor="#E2E8F0", fontsize=8.5)
    fig.tight_layout()
    return fig


def create_missing_priority_chart(missing_df: pd.DataFrame, max_items: int = 10) -> Figure:
    """Create a horizontal bar chart ranking missing skills by industry demand weight."""
    fig = Figure(figsize=(6.4, 4.3), dpi=180, facecolor=WHITE)
    ax = fig.add_subplot(111)
    _apply_clean_axes(ax)

    if missing_df.empty:
        ax.text(
            0.5,
            0.5,
            "All required skills matched!\nNo skill gaps remaining.",
            ha="center",
            va="center",
            fontsize=11.5,
            fontweight="bold",
            color=PRIMARY_BLUE,
        )
        ax.axis("off")
        fig.tight_layout()
        return fig

    plot_df = missing_df.head(max_items).iloc[::-1].reset_index(drop=True)
    color_map = {
        "Essential": "#1E3A8A",
        "Important": ACCENT_BLUE,
        "Recommended": LIGHT_BLUE,
    }
    colors = [color_map.get(imp, ACCENT_BLUE) for imp in plot_df["importance"]]
    y_pos = range(len(plot_df))

    ax.barh(y_pos, plot_df["demand_weight"], color=colors, height=0.60)
    for idx, row in plot_df.iterrows():
        ax.text(
            float(row["demand_weight"]) + 0.18,
            idx,
            f"{int(row['demand_weight'])}/10 · {row['importance']}",
            va="center",
            ha="left",
            fontsize=8.5,
            color=DARK_TEXT,
        )

    ax.set_yticks(list(y_pos))
    ax.set_yticklabels(plot_df["skill"], fontsize=9, color=DARK_TEXT)
    ax.set_xlim(0, 13.5)
    ax.set_xlabel("Industry Demand Weight (1–10)", fontsize=9.5, color=MUTED_TEXT)
    ax.set_title(
        "Top Missing Skills by Industry Priority",
        fontsize=12,
        fontweight="bold",
        color=DARK_TEXT,
        pad=12,
    )
    ax.grid(axis="x", linestyle="--", alpha=0.35, color="#CBD5E1")
    ax.set_axisbelow(True)

    legend_handles = [
        mpatches.Patch(color="#1E3A8A", label="Essential"),
        mpatches.Patch(color=ACCENT_BLUE, label="Important"),
        mpatches.Patch(color=LIGHT_BLUE, label="Recommended"),
    ]
    ax.legend(
        handles=legend_handles,
        loc="lower right",
        frameon=True,
        facecolor=WHITE,
        edgecolor="#E2E8F0",
        fontsize=8.2,
    )
    fig.tight_layout()
    return fig


def create_career_comparison_chart(
    comparison_df: pd.DataFrame,
    target_career: str,
) -> Figure:
    """Create a horizontal bar chart comparing readiness across all 6 careers."""
    fig = Figure(figsize=(6.8, 4.0), dpi=180, facecolor=WHITE)
    ax = fig.add_subplot(111)
    _apply_clean_axes(ax)

    if comparison_df.empty:
        ax.text(0.5, 0.5, "No career comparison data", ha="center", va="center", color=MUTED_TEXT)
        ax.axis("off")
        return fig

    plot_df = comparison_df.sort_values(by="readiness_score", ascending=True).reset_index(drop=True)
    y_pos = range(len(plot_df))
    colors = [
        PRIMARY_BLUE if career == target_career else "#93C5FD"
        for career in plot_df["career"]
    ]

    ax.barh(y_pos, plot_df["readiness_score"], color=colors, height=0.58)
    for idx, row in plot_df.iterrows():
        suffix = " (Selected)" if row["career"] == target_career else ""
        ax.text(
            float(row["readiness_score"]) + 1.5,
            idx,
            f"{row['readiness_score']:.1f}%{suffix}",
            va="center",
            ha="left",
            fontsize=8.8,
            fontweight="bold" if row["career"] == target_career else "normal",
            color=PRIMARY_BLUE if row["career"] == target_career else DARK_TEXT,
        )

    ax.set_yticks(list(y_pos))
    ax.set_yticklabels(plot_df["career"], fontsize=9.5, color=DARK_TEXT)
    ax.set_xlim(0, 122)
    ax.set_xlabel("Career Readiness Score (%)", fontsize=9.5, color=MUTED_TEXT)
    ax.set_title(
        "Cross-Career Fit Comparison (Scikit-learn Similarity + Match)",
        fontsize=11.5,
        fontweight="bold",
        color=DARK_TEXT,
        pad=12,
    )
    ax.grid(axis="x", linestyle="--", alpha=0.35, color="#CBD5E1")
    ax.set_axisbelow(True)
    fig.tight_layout()
    return fig


def figure_to_png_bytes(fig: Figure) -> bytes:
    """Serialize a Matplotlib Figure to PNG bytes."""
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor())
    buf.seek(0)
    return buf.getvalue()
