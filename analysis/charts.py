"""Charts for the README. Run after tier1: uv run python -m analysis.charts"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from analysis.data import CHARTS, OUT, SEGMENT_DIMS

# Reference palette (dataviz skill): fixed slots, text never in series color.
BLUE, ORANGE, GRAY = "#257de0", "#f47230", "#b3b3b3"
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
ARM_COLOR = {"Mens E-Mail": BLUE, "Womens E-Mail": ORANGE}

plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": TEXT2, "xtick.color": TEXT2,
    "ytick.color": TEXT2, "axes.titlecolor": TEXT, "axes.titlesize": 11, "axes.titleweight": "bold",
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.8, "axes.axisbelow": True, "figure.dpi": 150, "savefig.bbox": "tight",
    "legend.frameon": False,
})

METRIC_LABEL = {"visit": "Site visits", "conversion": "Orders", "spend": "Revenue ($)"}


def chart_naive_vs_incremental():
    nv = pd.read_csv(OUT / "naive_vs_incremental.csv")
    nv = nv[nv["arm"] != "Any E-Mail"]
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.4))
    for ax, m in zip(axes, ["visit", "conversion", "spend"]):
        d = nv[nv["metric"] == m].reset_index(drop=True)
        y = np.arange(len(d))
        ax.barh(y, d["baseline_total"], color=GRAY, height=0.55, label="Would have happened anyway")
        ax.barh(y, d["incremental_total"], left=d["baseline_total"] + d["naive_total"] * 0.004,
                color=[ARM_COLOR[a] for a in d["arm"]], height=0.55, label="Caused by email")
        for i, r in d.iterrows():
            ax.text(r["naive_total"] * 1.02, i, f"{r['share_incremental']:.0%} incremental",
                    va="center", color=TEXT, fontsize=9)
        ax.set_yticks(y, [a.replace(" E-Mail", " email") for a in d["arm"]])
        ax.invert_yaxis()
        ax.set_xlim(0, d["naive_total"].max() * 1.55)
        ax.set_title(METRIC_LABEL[m], loc="left")
        ax.grid(axis="y", visible=False)
        fmt = (lambda v, _: f"${v/1000:.0f}K") if m == "spend" else (lambda v, _: f"{v:,.0f}")
        ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(fmt))
    handles = [plt.Rectangle((0, 0), 1, 1, color=GRAY), plt.Rectangle((0, 0), 1, 1, color=BLUE),
               plt.Rectangle((0, 0), 1, 1, color=ORANGE)]
    fig.legend(handles, ["Baseline (control rate x emailed customers)", "Incremental, Mens email",
                         "Incremental, Womens email"], loc="lower center", ncol=3,
               bbox_to_anchor=(0.5, -0.06), labelcolor=TEXT2)
    fig.suptitle("Naive attribution credits email with everything emailed customers did",
                 x=0.01, ha="left", fontsize=12, fontweight="bold", color=TEXT)
    fig.tight_layout()
    fig.savefig(CHARTS / "1_naive_vs_incremental.png")
    plt.close(fig)


def chart_overall_lift():
    ov = pd.read_csv(OUT / "overall_lift.csv")
    ov = ov[ov["arm"] != "Any E-Mail"]
    fig, ax = plt.subplots(figsize=(7, 3))
    metrics = ["visit", "conversion", "spend"]
    for j, arm in enumerate(["Mens E-Mail", "Womens E-Mail"]):
        d = ov[ov["arm"] == arm].set_index("metric").loc[metrics]
        y = np.arange(len(metrics)) + (j - 0.5) * 0.28
        ax.errorbar(d["rel_lift"] * 100, y, xerr=[(d["rel_lift"] - d["rel_lo"]) * 100,
                    (d["rel_hi"] - d["rel_lift"]) * 100], fmt="o", ms=7, color=ARM_COLOR[arm],
                    elinewidth=2, capsize=0, label=arm.replace(" E-Mail", " email"),
                    markeredgecolor="white", markeredgewidth=1.5)
        for yy, (_, r) in zip(y, d.iterrows()):
            ax.text(r["rel_hi"] * 100 + 4, yy, f"+{r['rel_lift']:.0%}", va="center", color=TEXT, fontsize=9)
    ax.axvline(0, color=TEXT2, lw=1)
    ax.set_yticks(range(3), ["Visit rate", "Conversion rate", "Spend per customer"])
    ax.invert_yaxis()
    ax.set_xlabel("Relative lift vs no-email control (%), 95% CI")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2)
    ax.set_title("Both emails lift every outcome; Mens beats Womens on all three", loc="left")
    fig.savefig(CHARTS / "2_overall_lift.png")
    plt.close(fig)


def chart_segment_lift(metric: str = "spend"):
    sg = pd.read_csv(OUT / "segment_lift.csv")
    sg = sg[sg["metric"] == metric]
    dims = list(SEGMENT_DIMS)
    labels, ys, y = [], [], 0
    fig, ax = plt.subplots(figsize=(8, 7.5))
    for dim in dims:
        d = sg[sg["dimension"] == dim]
        levels = sorted(d["level"].unique())
        ax.text(-0.02, y - 0.6, SEGMENT_DIMS[dim], transform=ax.get_yaxis_transform(), ha="right",
                fontweight="bold", color=TEXT, fontsize=9)
        for lvl in levels:
            for j, arm in enumerate(["Mens E-Mail", "Womens E-Mail"]):
                r = d[(d["level"] == lvl) & (d["arm"] == arm)].iloc[0]
                yy = y + (j - 0.5) * 0.32
                sig = r["sig_bh_05"]
                ax.plot([r["abs_lo"], r["abs_hi"]], [yy, yy], color=ARM_COLOR[arm], lw=2)
                ax.plot(r["abs_lift"], yy, "o", ms=7, markeredgecolor=ARM_COLOR[arm],
                        markerfacecolor=ARM_COLOR[arm] if sig else "white", markeredgewidth=1.5)
            labels.append(lvl); ys.append(y); y += 1
        y += 0.9
    ax.axvline(0, color=TEXT2, lw=1)
    ax.set_yticks(ys, labels)
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    unit = "$ per customer" if metric == "spend" else "percentage points"
    ax.set_xlabel(f"Absolute lift vs control ({unit}), 95% CI")
    if metric != "spend":
        ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v*100:.0f}"))
    h = [plt.Line2D([], [], marker="o", color=BLUE, ms=7, lw=2, label="Mens email"),
         plt.Line2D([], [], marker="o", color=ORANGE, ms=7, lw=2, label="Womens email"),
         plt.Line2D([], [], marker="o", color=TEXT2, ms=7, lw=0, markerfacecolor="white",
                    label="Hollow = not significant after BH-FDR (q >= 0.05)")]
    ax.legend(handles=h, loc="upper center", bbox_to_anchor=(0.35, -0.08), ncol=3, fontsize=8.5)
    ax.set_title(f"{METRIC_LABEL[metric].split(' (')[0]} lift by segment", loc="left", x=-0.3)
    fig.savefig(CHARTS / f"3_segment_lift_{metric}.png")
    plt.close(fig)


def chart_policy():
    s = pd.read_csv(OUT / "policy_cv_summary.csv")
    order = ["Blanket Womens", "Blanket Mens", "Targeted (by visits)", "Targeted (by spend)"]
    s = s.set_index("policy").loc[order]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3), sharey=True)
    for ax, (col, title) in zip(axes, [("inc_spend_per_1k_customers", "Incremental $ per 1,000 customers"),
                                       ("inc_spend_per_1k_sends", "Incremental $ per 1,000 emails sent")]):
        mean, lo, hi = s[f"{col}_mean"], s[f"{col}_p2.5"], s[f"{col}_p97.5"]
        y = np.arange(len(order))
        colors = [GRAY, GRAY, BLUE, BLUE]  # blanket sends vs targeted policies
        ax.barh(y, mean, color=colors, height=0.5)
        ax.errorbar(mean, y, xerr=[mean - lo, hi - mean], fmt="none", ecolor=TEXT2, elinewidth=1.2)
        for yy, (m, h) in enumerate(zip(mean, hi)):
            ax.text(h + abs(hi.max()) * 0.03, yy, f"${m:,.0f}", va="center", color=TEXT, fontsize=9)
        ax.set_yticks(y, order)
        ax.invert_yaxis()
        ax.set_xlim(0, hi.max() * 1.25)
        ax.set_title(title, loc="left")
        ax.grid(axis="y", visible=False)
    fig.text(0.01, -0.04, "Out-of-sample: policy learned on a random half, scored on the other half, "
             "200 splits. Bars = mean, whiskers = 2.5th-97.5th percentile across splits.",
             color=TEXT2, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(CHARTS / "4_policy_value.png")
    plt.close(fig)




def chart_power():
    import json
    g = pd.read_csv(OUT / "power_grid.csv")
    s = json.loads((OUT / "power_summary.json").read_text())
    fig, ax = plt.subplots(figsize=(7, 3.2))
    x = g["holdout_share"] * 100
    ax.plot(x, g["mde_conversion_abs"] * 100, color=BLUE, lw=2, marker="o", ms=6,
            markeredgecolor="white", markeredgewidth=1.5)
    ax.axhline(s["observed_mens_conversion_lift"] * 100, color=TEXT2, lw=1, ls="--")
    ax.axhline(s["target_mde_conversion_abs"] * 100, color=TEXT2, lw=1, ls=":")
    ax.text(x.max(), s["observed_mens_conversion_lift"] * 100, " observed lift", va="bottom",
            ha="right", color=TEXT2, fontsize=8.5)
    ax.text(x.max(), s["target_mde_conversion_abs"] * 100, " design target (half)", va="bottom",
            ha="right", color=TEXT2, fontsize=8.5)
    rec = s["recommended_holdout_share"] * 100
    ax.plot(rec, s["recommended_mde_conversion_abs"] * 100, "o", ms=10, color=BLUE,
            markeredgecolor=TEXT, markeredgewidth=1.5, zorder=5)
    ax.annotate(f"Recommended: {rec:.0f}% holdout", (rec, s["recommended_mde_conversion_abs"] * 100),
                xytext=(10, 18), textcoords="offset points", color=TEXT, fontsize=9)
    ax.set_xlabel(f"Holdout share of a {s['audience']:,}-customer send (%)")
    ax.set_ylabel("Detectable conversion lift (pp)")
    ax.set_ylim(0, None)
    ax.set_title("Minimum detectable conversion lift by holdout size (80% power, alpha 0.05)", loc="left")
    fig.savefig(CHARTS / "5_power_mde.png")
    plt.close(fig)


def main():
    CHARTS.mkdir(exist_ok=True)
    chart_naive_vs_incremental()
    chart_overall_lift()
    chart_segment_lift("spend")
    chart_segment_lift("visit")
    chart_policy()
    if (OUT / "power_grid.csv").exists():
        chart_power()
    print("Charts written to", CHARTS)


if __name__ == "__main__":
    main()
