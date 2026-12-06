"""Read-only access to the committed pipeline outputs (analysis/output). No raw data, no DuckDB."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "analysis" / "output"
REPO_URL = "https://github.com/randomdrth/email-campaign-lift"

ARMS = ["Mens E-Mail", "Womens E-Mail"]
ARM_LABEL = {"Mens E-Mail": "Mens email", "Womens E-Mail": "Womens email", "Any E-Mail": "Both emails"}
METRIC_LABEL = {"visit": "Site visits", "conversion": "Orders", "spend": "Revenue"}
RATE_LABEL = {"visit": "Visit rate", "conversion": "Conversion rate", "spend": "Spend per customer"}
DIM_LABEL = {
    "purchase_category": "Prior purchase category",
    "recency_bucket": "Recency (months since last purchase)",
    "history_tier": "Prior-year spend tier",
    "channel": "Prior purchase channel",
    "newbie_label": "New customer (past 12 months)",
}
POLICY_ORDER = ["Blanket Mens", "Targeted (by spend)", "Targeted (by visits)", "Blanket Womens"]


@st.cache_data
def csv(name: str) -> pd.DataFrame:
    return pd.read_csv(OUT / name)


@st.cache_data
def js(name: str) -> dict:
    return json.loads((OUT / name).read_text())


def naive() -> pd.DataFrame:
    return csv("naive_vs_incremental.csv")


def overall() -> pd.DataFrame:
    return csv("overall_lift.csv")


def segments() -> pd.DataFrame:
    return csv("segment_lift.csv")


def heterogeneity() -> pd.DataFrame:
    return csv("heterogeneity_tests.csv")


def policy_summary() -> pd.DataFrame:
    return csv("policy_cv_summary.csv").set_index("policy").loc[POLICY_ORDER].reset_index()


def policy_splits() -> pd.DataFrame:
    return csv("policy_cv_splits.csv")


def policy_cells() -> pd.DataFrame:
    return csv("policy_cells.csv")


def power() -> dict:
    return js("power_summary.json")


def variance_reduction() -> dict:
    return js("variance_reduction_summary.json")


def validation() -> dict:
    return js("validation.json")


# ---- headline numbers, computed from the tables so the app cannot drift from the README ----
def headline() -> dict:
    nv = naive().set_index(["arm", "metric"])
    ov = overall().set_index(["arm", "metric"])
    both, mens = nv.loc[("Any E-Mail", "spend")], nv.loc[("Mens E-Mail", "spend")]
    return {
        "naive_revenue": float(both["naive_total"]),
        "incremental_revenue": float(both["incremental_total"]),
        "incremental_lo": float(both["incremental_lo"]),
        "incremental_hi": float(both["incremental_hi"]),
        "overstatement": float(both["overstatement_x"]),
        "mens_overstatement": float(mens["overstatement_x"]),
        "mens_spend_per_1k": float(ov.loc[("Mens E-Mail", "spend"), "abs_lift"] * 1000),
        "mens_visits_per_1k": float(ov.loc[("Mens E-Mail", "visit"), "abs_lift"] * 1000),
        "mens_orders_per_1k": float(ov.loc[("Mens E-Mail", "conversion"), "abs_lift"] * 1000),
        "n_customers": int(validation()["n_rows"]),
    }


def story() -> dict:
    """Numbers quoted in the narrative text, all read from pipeline outputs."""
    nv = naive().set_index(["arm", "metric"])
    seg = segments()
    pc = seg[(seg["dimension"] == "purchase_category") & (seg["metric"] == "visit")].set_index(["level", "arm"])
    sp = policy_splits()
    col = "inc_spend_per_1k_sends"
    base = sp[sp["policy"] == "Blanket Mens"].set_index("split")[col]
    tgt = sp[sp["policy"] == "Targeted (by spend)"].set_index("split")[col]
    p = power()
    vr = variance_reduction()["variance_reduction"]
    return {
        "share_incremental_spend": float(nv.loc[("Any E-Mail", "spend"), "share_incremental"]),
        "womens_to_mens_only_visit": float(pc.loc[("Mens only", "Womens E-Mail"), "abs_lift"]),
        "mens_to_mens_only_visit": float(pc.loc[("Mens only", "Mens E-Mail"), "abs_lift"]),
        "targeted_win_rate": float((tgt > base).mean()),
        "holdout_share": float(p["recommended_holdout_share"]),
        "holdout_mde": float(p["recommended_mde_conversion_abs"]),
        "max_variance_reduction": float(max(v for d in vr.values() for v in d.values())),
    }


# ---- formatting ----
def usd(x: float, decimals: int = 0) -> str:
    return f"{'-' if x < 0 else ''}${abs(x):,.{decimals}f}"


def usd_k(x: float) -> str:
    return f"{'-' if x < 0 else ''}${abs(x) / 1000:,.1f}K"


def pp(x: float, decimals: int = 1) -> str:
    return f"{x * 100:+.{decimals}f}pp"


def pct(x: float, decimals: int = 0) -> str:
    return f"{x * 100:+.{decimals}f}%"


def fmt_lift(metric: str, x: float) -> str:
    return usd(x, 2) if metric == "spend" else pp(x, 2 if metric == "conversion" else 1)


def pval(x: float) -> str:
    return "< 0.001" if x < 0.001 else f"= {x:.3f}"
