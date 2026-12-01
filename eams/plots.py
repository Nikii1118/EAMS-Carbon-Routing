"""Figures for the paper. Static matplotlib (PDF + PNG), one axis per chart,
fixed categorical colour order (colour follows the policy, never its rank),
thin marks, recessive grid, legend whenever >= 2 series."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

# Policy colours: colour follows the policy, never its rank. Six distinct hues.
PALETTE = ["#2a78d6", "#eb6834", "#008300", "#1baf7a", "#eda100", "#e87ba4"]
POLICY_ORDER = ["Latency-only", "Carbon-only", "Static-best", "EAMS-greedy", "EAMS", "Oracle"]
# Distinct line styles so near-overlapping policies stay separable.
POLICY_LS = {
    "Latency-only": "-", "Carbon-only": "--", "Static-best": ":",
    "EAMS-greedy": "-.", "EAMS": "-", "Oracle": (0, (3, 1, 1, 1)),
}
# Ten clearly-distinct categorical colours for the ten cloud regions.
REGION_PALETTE = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd",
                  "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf"]
INK, MUTED, GRID = "#1f1f1e", "#6b6a64", "#e4e3dd"


def colour(name: str) -> str:
    if name in POLICY_ORDER:
        return PALETTE[POLICY_ORDER.index(name)]
    return PALETTE[hash(name) % len(PALETTE)]


def linestyle(name: str):
    return POLICY_LS.get(name, "-")


def _lw(name: str) -> float:
    return 2.2 if name == "EAMS" else 1.5


def _style(ax, xlabel, ylabel, title=None):
    ax.set_xlabel(xlabel, color=INK)
    ax.set_ylabel(ylabel, color=INK)
    if title:
        ax.set_title(title, color=INK, loc="left", fontsize=10)
    ax.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=8)


def _save(fig, out: Path, stem: str):
    out.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(out / f"{stem}.{ext}", dpi=200)
    plt.close(fig)


def cumulative_carbon(traces: dict[str, pd.DataFrame], out: Path):
    fig, ax = plt.subplots(figsize=(5.2, 3.0))
    for name, df in traces.items():
        ax.plot(df.index, df["carbon_g"].cumsum() / 1000, lw=_lw(name), ls=linestyle(name),
                color=colour(name), label=name)
    _style(ax, "Time (UTC)", "Cumulative carbon (kg CO$_2$e)")
    ax.legend(frameon=False, fontsize=8)
    fig.autofmt_xdate()
    _save(fig, out, "fig_cumulative_carbon")


def latency_cdf(cdfs: dict[str, np.ndarray], grid: np.ndarray, slos: list[float], out: Path):
    fig, ax = plt.subplots(figsize=(5.2, 3.0))
    for name, cdf in cdfs.items():
        ax.plot(grid, cdf, lw=_lw(name), ls=linestyle(name), color=colour(name), label=name)
    for s in sorted(set(slos)):
        ax.axvline(s, color=MUTED, lw=0.8, ls="--")
        ax.text(s, 0.02, f" SLO {s:.0f} ms", color=MUTED, fontsize=7, rotation=90, va="bottom")
    ax.set_ylim(0, 1.01)
    _style(ax, "End-to-end latency (ms)", "CDF of requests")
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    _save(fig, out, "fig_latency_cdf")


def p95_timeseries(traces: dict[str, pd.DataFrame], out: Path, days: int = 7):
    fig, ax = plt.subplots(figsize=(5.2, 3.0))
    for name, df in traces.items():
        d = df.iloc[: int(days * 24 * 60 / ((df.index[1] - df.index[0]).seconds / 60))]
        ax.plot(d.index, d["p95_ms"], lw=_lw(name) * 0.7, ls=linestyle(name), color=colour(name), label=name)
    _style(ax, "Time (UTC)", "p95 latency per epoch (ms)")
    ax.legend(frameon=False, fontsize=8, ncol=2)
    fig.autofmt_xdate()
    _save(fig, out, "fig_p95_per_epoch")


def region_shares(df: pd.DataFrame, regions: list[str], out: Path, name: str, days: int = 7):
    d = df.iloc[: int(days * 24 * 60 / ((df.index[1] - df.index[0]).seconds / 60))]
    fig, ax = plt.subplots(figsize=(5.2, 3.4))
    ys = [d[f"share_{r}"].to_numpy() for r in regions]
    ax.stackplot(d.index, ys, labels=regions, colors=REGION_PALETTE[: len(regions)], edgecolor="white", linewidth=0.4)
    ax.set_ylim(0, 1)
    _style(ax, "Time (UTC)", f"Share of traffic ({name})")
    ax.legend(frameon=False, fontsize=7, ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    fig.autofmt_xdate()
    _save(fig, out, f"fig_region_share_{name.replace(' ', '_')}")


def pareto(points: pd.DataFrame, baselines: pd.DataFrame, out: Path):
    fig, ax = plt.subplots(figsize=(5.2, 3.2))
    p = points.sort_values("p95_mean_ms")
    ax.plot(p["p95_mean_ms"], p["carbon_reduction_pct"], "-o", ms=4, lw=1.4, color=colour("EAMS"),
            label="EAMS (latency-weight sweep)")
    for name, row in baselines.iterrows():
        ax.plot(row["p95_mean_ms"], row["carbon_reduction_pct"], "s", ms=7, color=colour(name), label=name)
    _style(ax, "Mean per-epoch p95 latency (ms)", "Carbon reduction vs Latency-only (%)")
    ax.legend(frameon=False, fontsize=7)
    _save(fig, out, "fig_pareto")


def ablation(tab: pd.DataFrame, out: Path):
    fig, ax = plt.subplots(figsize=(5.2, 3.0))
    t = tab.sort_values("carbon_reduction_pct")
    ax.barh(t.index, t["carbon_reduction_pct"], color=colour("EAMS"), height=0.6)
    for i, (v, ch) in enumerate(zip(t["carbon_reduction_pct"], t["churn_pct"])):
        ax.text(v, i, f"  {v:.1f}%  (churn {ch:.2f}%/epoch)", va="center", fontsize=7, color=INK)
    ax.set_xlim(0, max(t["carbon_reduction_pct"].max() * 1.45, 1))
    _style(ax, "Carbon reduction vs Latency-only (%)", "")
    _save(fig, out, "fig_ablation")


def robustness(df: pd.DataFrame, out: Path):
    """One compact 2x2 panel: the carbon-stability knob, plus EAMS carbon and
    SLO safety under signal lag, signal noise, and capacity headroom."""
    CARB, SLO = colour("EAMS"), "#d62728"
    fig, axes = plt.subplots(2, 2, figsize=(7.0, 5.3))

    def _m(ax, xlabel, ylabel, title, ycolor=INK):
        ax.set_xlabel(xlabel, color=INK, fontsize=9)
        ax.set_ylabel(ylabel, color=ycolor, fontsize=9)
        ax.set_title(title, loc="left", fontsize=9, color=INK)
        ax.grid(True, color=GRID, linewidth=0.6)
        ax.set_axisbelow(True)
        ax.spines["top"].set_visible(False)
        for s in ("left", "bottom", "right"):
            ax.spines[s].set_color(MUTED)
        ax.tick_params(colors=MUTED, labelsize=8)

    # (a) carbon-stability knob: carbon reduction vs route changes, sweeping e_h and eta.
    # Draw eta first, hysteresis (open markers) on top so neither hides the other.
    ax = axes[0, 0]
    for param, col, mk, lab in [
            ("switch_penalty", colour("Latency-only"), "s", r"switch penalty $\eta$"),
            ("hysteresis_rel", colour("EAMS"), "o", r"hysteresis $\epsilon_h$")]:
        d = df[df["param"] == param].sort_values("route_changes")
        ax.plot(d["route_changes"], d["carbon_reduction_pct"], marker=mk, lw=1.5, ms=6, color=col,
                label=lab, mfc=("white" if param == "hysteresis_rel" else col),
                mew=1.4, zorder=(3 if param == "hysteresis_rel" else 2))
    _m(ax, "Route changes over the window", "Carbon reduction (%)", "(a) Carbon–stability knob")
    ax.legend(frameon=False, fontsize=7)

    # (b)-(d) carbon reduction (left) and SLO violations (right) vs operating condition.
    # Enforce a minimum y-span so near-flat (robust) curves read as flat, not noisy.
    for param, title, xlabel, ax in [
            ("observation_lag_hours", "(b) Signal lag", "Observation lag (h)", axes[0, 1]),
            ("observation_noise_rel", "(c) Signal noise", "Carbon noise (rel.)", axes[1, 0]),
            ("rho_max", "(d) Capacity headroom", r"$\rho_{\max}$", axes[1, 1])]:
        d = df[df["param"] == param].sort_values("value")
        ax.plot(d["value"], d["carbon_reduction_pct"], "o-", lw=1.6, ms=5, color=CARB)
        _m(ax, xlabel, "Carbon reduction (%)", title, ycolor=CARB)
        cv = d["carbon_reduction_pct"]
        mid, half = (cv.max() + cv.min()) / 2, max(12.5, (cv.max() - cv.min()) / 2 + 2)
        ax.set_ylim(mid - half, mid + half)
        ax2 = ax.twinx()
        ax2.plot(d["value"], d["slo_viol_epoch_pct"], "s--", lw=1.4, ms=4, color=SLO)
        ax2.set_ylabel("SLO viol. epoch (%)", color=SLO, fontsize=9)
        ax2.tick_params(colors=SLO, labelsize=8)
        ax2.set_ylim(-0.1, max(1.5, float(d["slo_viol_epoch_pct"].max()) * 1.3))
        ax2.spines["top"].set_visible(False)
        ax2.spines["right"].set_color(SLO)

    fig.tight_layout()
    _save(fig, out, "fig_robustness")


def scalability(df: pd.DataFrame, out: Path):
    fig, ax = plt.subplots(figsize=(5.2, 3.0))
    for i, (R, g) in enumerate(df.groupby("regions")):
        ax.plot(g["services"], g["solve_ms"], "-o", ms=4, lw=1.4, color=PALETTE[i], label=f"{R} regions")
    ax.set_xscale("log")
    ax.set_yscale("log")
    _style(ax, "Number of services |S|", "LP solve time (ms)")
    ax.legend(frameon=False, fontsize=8)
    _save(fig, out, "fig_scalability")
