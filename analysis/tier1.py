"""Tier 1: validation, balance, overall lift, naive vs incremental, segment lift, targeting policy.

Run: uv run python -m analysis.tier1
Writes CSV/JSON tables to analysis/output/.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

from analysis.data import (ARMS, CONTROL, EXPECTED_COLS, METRICS, OUT, SEGMENT_DIMS,
                           TREATMENTS, load)
from analysis.stats import bootstrap_mean_lift, prop_lift, smd, srm_test, welch_lift

SEED = 20080320  # dataset release date, fixed for reproducibility


# 1. Load + validate ---------------------------------------------------------
def validate(df: pd.DataFrame) -> dict:
    missing_cols = [c for c in EXPECTED_COLS if c not in df.columns]
    counts = df["arm"].value_counts().reindex(ARMS).fillna(0).astype(int)
    chi2, p_srm = srm_test(counts.tolist())
    spend_pos = df["spend"] > 0
    checks = {
        "n_rows": int(len(df)),
        "missing_columns": missing_cols,
        "null_cells": {c: int(n) for c, n in df[EXPECTED_COLS].isna().sum().items() if n > 0},
        "unexpected_arms": sorted(set(df["arm"]) - set(ARMS)),
        "arm_counts": counts.to_dict(),
        "srm_chi2": chi2,
        "srm_p_value": p_srm,
        "srm_flag": bool(p_srm < 0.001),
        "spend_pos_without_conversion": int((spend_pos & (df["conversion"] == 0)).sum()),
        "conversion_with_zero_spend": int(((df["conversion"] == 1) & ~spend_pos).sum()),
        "conversion_without_visit": int(((df["conversion"] == 1) & (df["visit"] == 0)).sum()),
        "negative_spend": int((df["spend"] < 0).sum()),
        "binary_outcomes_ok": bool(df["visit"].isin([0, 1]).all() and df["conversion"].isin([0, 1]).all()),
        "mens_womens_neither": int(((df["mens"] == 0) & (df["womens"] == 0)).sum()),
        "duplicate_rows_excl_id": int(df[EXPECTED_COLS[1:]].duplicated().sum()),
    }
    hard_fail = (checks["missing_columns"] or checks["null_cells"] or checks["unexpected_arms"]
                 or checks["spend_pos_without_conversion"] or checks["negative_spend"]
                 or not checks["binary_outcomes_ok"])
    checks["passed"] = not hard_fail
    return checks


# 2. Randomization balance ---------------------------------------------------
def balance(df: pd.DataFrame) -> pd.DataFrame:
    covs = {
        "recency (months)": df["recency"],
        "history ($)": df["history"],
        "bought mens": df["mens"],
        "bought womens": df["womens"],
        "new customer": df["newbie"],
    }
    for lvl in sorted(df["zip_code"].unique()):
        covs[f"zip: {lvl}"] = (df["zip_code"] == lvl).astype(int)
    for lvl in sorted(df["channel"].unique()):
        covs[f"channel: {lvl}"] = (df["channel"] == lvl).astype(int)
    rows = []
    for name, x in covs.items():
        groups = [x[df["arm"] == a] for a in ARMS]
        row = {"covariate": name}
        for a, g in zip(ARMS, groups):
            row[a] = g.mean()
        for t in TREATMENTS:
            row[f"SMD {t.split()[0]} vs ctrl"] = smd(x[df["arm"] == t], x[df["arm"] == CONTROL])
        if x.nunique() <= 2:  # chi-square on 2x3 table
            p = stats.chi2_contingency(pd.crosstab(x, df["arm"]))[1]
        else:
            p = stats.f_oneway(*groups).pvalue
        row["p_value (3 arms)"] = p
        rows.append(row)
    return pd.DataFrame(rows)


# 3. Overall lift -----------------------------------------------------------
def lift_row(t: pd.DataFrame, c: pd.DataFrame, metric: str, bootstrap: bool = True) -> dict:
    if metric == "spend":
        return bootstrap_mean_lift(t[metric], c[metric], seed=SEED) if bootstrap else welch_lift(t[metric], c[metric])
    return prop_lift(t[metric], c[metric])


def overall_lift(df: pd.DataFrame) -> pd.DataFrame:
    c = df[df["arm"] == CONTROL]
    rows = []
    for arm in TREATMENTS + ["Any E-Mail"]:
        t = df[df["arm"] != CONTROL] if arm == "Any E-Mail" else df[df["arm"] == arm]
        for m in METRICS:
            rows.append({"arm": arm, "metric": m, **lift_row(t, c, m)})
    return pd.DataFrame(rows)


# 4. Naive vs incremental ----------------------------------------------------
def naive_vs_incremental(df: pd.DataFrame, overall: pd.DataFrame) -> pd.DataFrame:
    """Naive attribution credits the email with every visit/order/dollar from emailed customers.
    Incremental credits only the excess over the randomized no-email baseline."""
    rows = []
    for arm in TREATMENTS + ["Any E-Mail"]:
        n_t = int((df["arm"] != CONTROL).sum()) if arm == "Any E-Mail" else int((df["arm"] == arm).sum())
        for m in METRICS:
            r = overall[(overall["arm"] == arm) & (overall["metric"] == m)].iloc[0]
            naive = r["mean_t"] * n_t
            inc, lo, hi = r["abs_lift"] * n_t, r["abs_lo"] * n_t, r["abs_hi"] * n_t
            rows.append({
                "arm": arm, "metric": m, "n_emailed": n_t,
                "naive_total": naive, "baseline_total": r["mean_c"] * n_t,
                "incremental_total": inc, "incremental_lo": lo, "incremental_hi": hi,
                "share_incremental": inc / naive,
                "overstatement_x": naive / inc if inc > 0 else np.nan,
                "overstatement_x_range": (f"{naive / hi:.1f}-{naive / lo:.1f}" if lo > 0 else "unbounded"),
            })
    return pd.DataFrame(rows)


# 5. Segment lift with multiple-testing correction ---------------------------
def segment_lift(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for dim, label in SEGMENT_DIMS.items():
        for lvl, g in df.groupby(dim):
            c = g[g["arm"] == CONTROL]
            for arm in TREATMENTS:
                t = g[g["arm"] == arm]
                for m in METRICS:
                    r = lift_row(t, c, m, bootstrap=False)
                    rows.append({"dimension": dim, "dimension_label": label, "level": str(lvl),
                                 "arm": arm, "metric": m, **r})
    out = pd.DataFrame(rows)
    # BH-FDR within each metric family (all segment x arm tests for that metric)
    out["q_value_bh"] = np.nan
    out["p_holm"] = np.nan
    for m in METRICS:
        idx = out["metric"] == m
        out.loc[idx, "q_value_bh"] = multipletests(out.loc[idx, "p_value"], method="fdr_bh")[1]
        out.loc[idx, "p_holm"] = multipletests(out.loc[idx, "p_value"], method="holm")[1]
    out["sig_bh_05"] = out["q_value_bh"] < 0.05
    return out


def heterogeneity_tests(df: pd.DataFrame) -> pd.DataFrame:
    """Does lift differ across levels of a dimension? OLS interaction F-test (HC1 SEs)."""
    import statsmodels.formula.api as smf
    rows = []
    for arm in TREATMENTS:
        sub = df[df["arm"].isin([arm, CONTROL])].copy()
        sub["treated"] = (sub["arm"] == arm).astype(int)
        for dim in SEGMENT_DIMS:
            for m in METRICS:
                full = smf.ols(f"{m} ~ treated * C({dim})", data=sub).fit(cov_type="HC1", use_t=False)
                names = [n for n in full.params.index if n.startswith("treated:")]
                R = np.zeros((len(names), len(full.params)))
                for i, n in enumerate(names):
                    R[i, list(full.params.index).index(n)] = 1
                w = full.wald_test(R, scalar=True)
                rows.append({"arm": arm, "dimension": dim, "metric": m,
                             "wald_chi2": float(w.statistic), "df": len(names), "p_value": float(w.pvalue)})
    out = pd.DataFrame(rows)
    out["q_value_bh"] = multipletests(out["p_value"], method="fdr_bh")[1]
    return out


# 6. Targeting policy, evaluated out of sample -------------------------------
POLICY_DIMS = ["purchase_category", "recency_bucket"]


def _cell_means(df: pd.DataFrame, dims: list[str], metric: str) -> pd.DataFrame:
    return df.pivot_table(index=dims, columns="arm", values=metric, aggfunc="mean").reindex(columns=ARMS)


def learn_policy(train: pd.DataFrame, dims: list[str], objective: str) -> pd.Series:
    """Per cell, pick the arm with the highest mean objective (No E-Mail wins ties/negatives)."""
    cm = _cell_means(train, dims, objective)
    lift = cm[TREATMENTS].sub(cm[CONTROL], axis=0)
    best = lift.idxmax(axis=1)
    best[lift.max(axis=1) <= 0] = CONTROL
    return best.rename("arm")


def evaluate_policy(test: pd.DataFrame, dims: list[str], assign: pd.Series | str) -> dict:
    """Arms are randomized with equal probability, so a policy's value in a cell is the observed
    mean in the arm it picks. Returns incremental outcomes vs sending nothing."""
    out = {}
    sizes = test.groupby(dims).size()
    if isinstance(assign, str):
        assign = pd.Series(assign, index=sizes.index)
    assign = assign.reindex(sizes.index).fillna(CONTROL)
    send_share = (sizes[assign != CONTROL].sum()) / sizes.sum()
    out["send_share"] = float(send_share)
    for m in ["visit", "conversion", "spend"]:
        cm = _cell_means(test, dims, m)
        chosen = np.array([cm.loc[i, a] for i, a in assign.items()])
        inc = (chosen - cm[CONTROL].to_numpy()) @ sizes.to_numpy() / sizes.sum()
        out[f"inc_{m}_per_1k_customers"] = float(inc * 1000)
        out[f"inc_{m}_per_1k_sends"] = float(inc * 1000 / send_share) if send_share > 0 else np.nan
    return out


def policy_cv(df: pd.DataFrame, n_splits: int = 200, dims: list[str] = POLICY_DIMS) -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    rows = []
    for s in range(n_splits):
        # stratified 50/50 split by arm so each half stays balanced
        mask = np.zeros(len(df), bool)
        for a in ARMS:
            idx = np.flatnonzero(df["arm"].to_numpy() == a)
            mask[rng.choice(idx, len(idx) // 2, replace=False)] = True
        train, test = df[mask], df[~mask]
        policies = {
            "Blanket Mens": "Mens E-Mail",
            "Blanket Womens": "Womens E-Mail",
            "Targeted (by visits)": learn_policy(train, dims, "visit"),
            "Targeted (by spend)": learn_policy(train, dims, "spend"),
        }
        for name, pol in policies.items():
            rows.append({"split": s, "policy": name, **evaluate_policy(test, dims, pol)})
    return pd.DataFrame(rows)


def summarize_cv(cv: pd.DataFrame) -> pd.DataFrame:
    metrics = [c for c in cv.columns if c.startswith("inc_")] + ["send_share"]
    g = cv.groupby("policy")[metrics]
    summ = g.mean().add_suffix("_mean").join(g.quantile(0.025).add_suffix("_p2.5")).join(
        g.quantile(0.975).add_suffix("_p97.5"))
    base = cv[cv["policy"] == "Blanket Mens"].set_index("split")
    for pol in cv["policy"].unique():
        cur = cv[cv["policy"] == pol].set_index("split")
        summ.loc[pol, "win_rate_vs_mens_spend_per_1k_customers"] = float(
            (cur["inc_spend_per_1k_customers"] > base["inc_spend_per_1k_customers"]).mean())
        summ.loc[pol, "win_rate_vs_mens_spend_per_1k_sends"] = float(
            (cur["inc_spend_per_1k_sends"] > base["inc_spend_per_1k_sends"]).mean())
    return summ.reset_index()


def final_policy_table(df: pd.DataFrame, dims: list[str] = POLICY_DIMS) -> pd.DataFrame:
    """Full-data cell estimates with CIs, for the recommendation table (in-sample)."""
    rows = []
    for key, g in df.groupby(dims):
        key = key if isinstance(key, tuple) else (key,)
        c = g[g["arm"] == CONTROL]
        row = dict(zip(dims, key))
        row["n_customers"] = len(g)
        for arm in TREATMENTS:
            t = g[g["arm"] == arm]
            v, s = prop_lift(t["visit"], c["visit"]), welch_lift(t["spend"], c["spend"])
            short = arm.split()[0].lower()
            row.update({f"{short}_visit_lift": v["abs_lift"], f"{short}_visit_lo": v["abs_lo"],
                        f"{short}_visit_hi": v["abs_hi"], f"{short}_spend_lift": s["abs_lift"],
                        f"{short}_spend_lo": s["abs_lo"], f"{short}_spend_hi": s["abs_hi"]})
        rows.append(row)
    out = pd.DataFrame(rows)
    out["policy_by_visits"] = learn_policy(df, dims, "visit").to_numpy()
    out["policy_by_spend"] = learn_policy(df, dims, "spend").to_numpy()
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    df = load()
    checks = validate(df)
    (OUT / "validation.json").write_text(json.dumps(checks, indent=2, default=float))
    print(json.dumps(checks, indent=2, default=float))
    if not checks["passed"]:
        raise SystemExit("Validation failed; see analysis/output/validation.json")

    balance(df).to_csv(OUT / "balance.csv", index=False)
    overall = overall_lift(df)
    overall.to_csv(OUT / "overall_lift.csv", index=False)
    naive_vs_incremental(df, overall).to_csv(OUT / "naive_vs_incremental.csv", index=False)
    segment_lift(df).to_csv(OUT / "segment_lift.csv", index=False)
    heterogeneity_tests(df).to_csv(OUT / "heterogeneity_tests.csv", index=False)
    cv = policy_cv(df)
    cv.to_csv(OUT / "policy_cv_splits.csv", index=False)
    summarize_cv(cv).to_csv(OUT / "policy_cv_summary.csv", index=False)
    final_policy_table(df).to_csv(OUT / "policy_cells.csv", index=False)
    print("Wrote tables to", OUT)


if __name__ == "__main__":
    main()
