"""Plotly figures. Palette matches the README charts; text never uses the series color."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

BLUE, ORANGE, GRAY = "#257de0", "#f47230", "#b3b3b3"
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
ARM_COLOR = {"Mens E-Mail": BLUE, "Womens E-Mail": ORANGE}
FONT = dict(family="Source Sans Pro, Helvetica, Arial, sans-serif", size=13, color=TEXT)


def _layout(fig: go.Figure, height: int, **kw) -> go.Figure:
    fig.update_layout(height=height, margin=dict(l=70, r=20, t=40, b=10), font=FONT,
                      plot_bgcolor="white", paper_bgcolor="white", hoverlabel=dict(font_size=13),
                      legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, title=None, traceorder="normal"), **kw)
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=TEXT2, linecolor=GRID, tickfont=dict(color=TEXT2))
    fig.update_yaxes(gridcolor=GRID, linecolor=GRID, tickfont=dict(color=TEXT2))
    return fig


def naive_vs_incremental(nv: pd.DataFrame, metric: str, label: str, money: bool) -> go.Figure:
    d = nv[(nv["metric"] == metric) & (nv["arm"] != "Any E-Mail")]
    names = ["Mens email", "Womens email"]
    fmt = (lambda v: f"${v:,.0f}") if money else (lambda v: f"{v:,.0f}")
    fig = go.Figure()
    fig.add_bar(y=names, x=d["baseline_total"], orientation="h", name="Would have happened anyway",
                marker_color=GRAY, hovertemplate="%{y}<br>Baseline: %{customdata}<extra></extra>",
                customdata=[fmt(v) for v in d["baseline_total"]])
    fig.add_bar(y=names, x=d["incremental_total"], orientation="h", name="Caused by the email",
                marker_color=[ARM_COLOR[a] for a in d["arm"]],
                customdata=np.stack([[fmt(v) for v in d["incremental_total"]],
                                     [fmt(v) for v in d["incremental_lo"]],
                                     [fmt(v) for v in d["incremental_hi"]]], axis=-1),
                hovertemplate="%{y}<br>Incremental: %{customdata[0]}<br>95% CI %{customdata[1]} to "
                              "%{customdata[2]}<extra></extra>")
    for i, (_, r) in enumerate(d.iterrows()):
        fig.add_annotation(y=names[i], x=r["naive_total"], text=f"  {r['share_incremental']:.0%} incremental",
                           showarrow=False, xanchor="left", font=dict(color=TEXT, size=13))
    fig.update_layout(barmode="stack", bargap=0.45)
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(title=label, range=[0, d["naive_total"].max() * 1.35],
                     tickprefix="$" if money else "", separatethousands=True)
    return _layout(fig, 260, showlegend=True)


def forest(seg: pd.DataFrame, metric: str, levels: list[str]) -> go.Figure:
    """Dot-and-CI plot. Arms are offset vertically on a numeric axis so they never overlap."""
    fig = go.Figure()
    scale = 1 if metric == "spend" else 100
    unit = "$ per customer" if metric == "spend" else "percentage points"
    pos = {lvl: i for i, lvl in enumerate(levels)}
    for j, arm in enumerate(["Mens E-Mail", "Womens E-Mail"]):
        d = seg[seg["arm"] == arm].set_index("level").loc[levels].reset_index()
        sig = d["sig_bh_05"].astype(bool)
        y = [pos[lvl] + (j - 0.5) * 0.3 for lvl in d["level"]]
        name = arm.replace(" E-Mail", " email")
        fig.add_scatter(
            x=d["abs_lift"] * scale, y=y, mode="markers", name=name,
            marker=dict(size=11, color=[ARM_COLOR[arm] if s_ else "white" for s_ in sig],
                        line=dict(color=ARM_COLOR[arm], width=2)),
            error_x=dict(type="data", symmetric=False, array=(d["abs_hi"] - d["abs_lift"]) * scale,
                         arrayminus=(d["abs_lift"] - d["abs_lo"]) * scale, color=ARM_COLOR[arm], thickness=2, width=0),
            customdata=np.stack([d["level"], d["n_t"], d["n_c"], d["q_value_bh"]], axis=-1),
            hovertemplate="%{customdata[0]}<br>Lift: %{x:.2f}<br>n emailed %{customdata[1]:,}, "
                          "n control %{customdata[2]:,}<br>BH q-value %{customdata[3]:.3f}<extra>" + name + "</extra>",
        )
    fig.add_vline(x=0, line_color=TEXT2, line_width=1)
    fig.update_yaxes(tickvals=list(range(len(levels))), ticktext=levels, autorange="reversed",
                     range=[len(levels) - 0.5, -0.5], showgrid=False)
    fig.update_xaxes(title=f"Absolute lift vs no email ({unit}), 95% CI")
    return _layout(fig, 140 + 70 * len(levels))


def policy_bars(summ: pd.DataFrame, col: str, title: str) -> go.Figure:
    mean, lo, hi = summ[f"{col}_mean"], summ[f"{col}_p2.5"], summ[f"{col}_p97.5"]
    colors = [BLUE if p.startswith("Targeted") else GRAY for p in summ["policy"]]
    fig = go.Figure(go.Bar(
        y=summ["policy"], x=mean, orientation="h", marker_color=colors,
        error_x=dict(type="data", symmetric=False, array=hi - mean, arrayminus=mean - lo, color=TEXT2, thickness=1.5),
        text=[f"${m:,.0f}" for m in mean], textposition="inside", insidetextanchor="start",
        textfont=dict(color="white"),
        customdata=np.stack([lo, hi], axis=-1),
        hovertemplate="%{y}<br>Mean $%{x:,.0f}<br>Middle 95% of splits: $%{customdata[0]:,.0f} to "
                      "$%{customdata[1]:,.0f}<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(title=title, tickprefix="$", rangemode="tozero")
    return _layout(fig, 260, showlegend=False, bargap=0.4)


def split_histogram(diff: np.ndarray, label: str) -> go.Figure:
    fig = go.Figure(go.Histogram(x=diff, nbinsx=30, marker_color=BLUE, marker_line=dict(color="white", width=1),
                                 hovertemplate="Difference %{x}<br>%{y} splits<extra></extra>"))
    fig.add_vline(x=0, line_color=TEXT, line_width=1.5)
    fig.add_annotation(x=0, y=1.0, yref="paper", yanchor="bottom", text="no difference", showarrow=False,
                       font=dict(color=TEXT2, size=12))
    fig.update_xaxes(title=label, tickformat="$,.0f")
    fig.update_yaxes(title="Splits")
    return _layout(fig, 280, showlegend=False)


def mde_curve(shares: np.ndarray, mde: np.ndarray, chosen_share: float, chosen_mde: float,
              target: float, observed: float) -> go.Figure:
    fig = go.Figure()
    fig.add_scatter(x=shares * 100, y=mde * 100, mode="lines", line=dict(color=BLUE, width=2.5),
                    name="Detectable lift", hovertemplate="Holdout %{x:.1f}%<br>Detectable %{y:.2f}pp<extra></extra>")
    fig.add_hline(y=observed * 100, line=dict(color=TEXT2, dash="dash", width=1),
                  annotation_text="lift observed in this test", annotation_position="top right",
                  annotation_font_color=TEXT2)
    fig.add_hline(y=target * 100, line=dict(color=TEXT2, dash="dot", width=1),
                  annotation_text="your target", annotation_position="bottom right", annotation_font_color=TEXT2)
    fig.add_scatter(x=[chosen_share * 100], y=[chosen_mde * 100], mode="markers", name="Your design",
                    marker=dict(size=14, color=BLUE, line=dict(color=TEXT, width=2)),
                    hovertemplate="Your design<br>Holdout %{x:.1f}%<br>Detectable %{y:.2f}pp<extra></extra>")
    fig.update_xaxes(title="Holdout share of the send (%)")
    fig.update_yaxes(title=dict(text="Detectable lift (pp)", standoff=8), rangemode="tozero")
    fig = _layout(fig, 330, showlegend=False)
    fig.update_layout(margin=dict(l=90))
    return fig
