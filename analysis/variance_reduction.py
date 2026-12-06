"""Variance reduction with pre-period covariates.

Two estimators per email x metric, compared with the unadjusted difference in means:
  * CUPED: Y_adj = Y - theta * (X - mean(X)), X = prior-year spend (`history`), theta pooled across arms.
    This is the textbook one-covariate version. Hillstrom has no pre-period visits or orders,
    so for visit and conversion `history` is a proxy, not the same metric measured earlier.
  * Regression adjustment (Lin 2013): Y ~ T + Xc + T:Xc with all pre-period covariates centered,
    HC1 robust SEs. Consistent under randomization even if the linear model is wrong.

Variance reduction = 1 - (SE_adj / SE_unadj)^2. Required sample size scales by the same factor,
so it maps directly onto holdout size.

Run after dbt build: uv run python -m analysis.variance_reduction
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import statsmodels.api as sm

from analysis.data import CONTROL, METRICS, OUT, TREATMENTS, load
from analysis.stats import Z95


def covariate_matrix(df: pd.DataFrame) -> pd.DataFrame:
    X = pd.DataFrame({
        "history": df["history"],
        "log_history": np.log1p(df["history"]),
        "recency": df["recency"],
        "mens": df["mens"],
        "womens": df["womens"],
        "newbie": df["newbie"],
    }, index=df.index)
    X = X.join(pd.get_dummies(df["zip_code"], prefix="zip", drop_first=True, dtype=float))
    X = X.join(pd.get_dummies(df["channel"], prefix="ch", drop_first=True, dtype=float))
    X = X.join(pd.get_dummies(df["recency_bucket"], prefix="rb", drop_first=True, dtype=float))
    return X.astype(float)


def unadjusted(y: np.ndarray, t: np.ndarray) -> tuple[float, float]:
    y1, y0 = y[t == 1], y[t == 0]
    est = y1.mean() - y0.mean()
    se = np.sqrt(y1.var(ddof=1) / len(y1) + y0.var(ddof=1) / len(y0))
    return float(est), float(se)


def cuped(y: np.ndarray, t: np.ndarray, x: np.ndarray) -> tuple[float, float, float]:
    theta = np.cov(y, x, ddof=1)[0, 1] / x.var(ddof=1)
    est, se = unadjusted(y - theta * (x - x.mean()), t)
    return est, se, float(theta)


def lin_regression(y: np.ndarray, t: np.ndarray, X: pd.DataFrame) -> tuple[float, float]:
    Xc = X - X.mean()
    inter = Xc.mul(t, axis=0).add_prefix("t_x_")
    design = sm.add_constant(pd.concat([pd.Series(t, index=X.index, name="treated"), Xc, inter], axis=1))
    fit = sm.OLS(y, design).fit(cov_type="HC1")
    return float(fit.params["treated"]), float(fit.bse["treated"])


def run(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for arm in TREATMENTS:
        sub = df[df["arm"].isin([arm, CONTROL])].reset_index(drop=True)
        t = (sub["arm"] == arm).to_numpy().astype(int)
        X = covariate_matrix(sub)
        for m in METRICS:
            y = sub[m].to_numpy(float)
            est_u, se_u = unadjusted(y, t)
            est_c, se_c, theta = cuped(y, t, sub["history"].to_numpy(float))
            est_r, se_r = lin_regression(y, t, X)
            for method, est, se in [("unadjusted", est_u, se_u), ("cuped_history", est_c, se_c),
                                    ("regression_lin", est_r, se_r)]:
                rows.append({"arm": arm, "metric": m, "method": method, "estimate": est, "se": se,
                             "ci_lo": est - Z95 * se, "ci_hi": est + Z95 * se,
                             "variance_reduction": 1 - (se / se_u) ** 2,
                             "theta": theta if method == "cuped_history" else np.nan})
    return pd.DataFrame(rows)


def main() -> None:
    df = load()
    res = run(df)
    res.to_csv(OUT / "variance_reduction.csv", index=False)
    piv = res.pivot_table(index=["arm", "metric"], columns="method", values="variance_reduction")
    print(res.round(5).to_string(index=False))
    print(piv.round(4))
    corr = {m: float(np.corrcoef(df[m], df["history"])[0, 1]) for m in METRICS}
    # Holdout implication: required n scales by (1 - variance reduction). Use the Mens email,
    # conversion metric, best estimator, against the unadjusted holdout from tier2_power.
    power = json.loads((OUT / "power_summary.json").read_text())
    base_n = power["holdout_needed_by_audience"]["64000"]["n_holdout"]
    vr_conv = float(piv.loc[("Mens E-Mail", "conversion")].drop("unadjusted").max())
    summary = {
        "variance_reduction": {f"{arm}|{m}": {k: float(v) for k, v in row.items() if k != "unadjusted"}
                               for (arm, m), row in piv.iterrows()},
        "corr_with_prior_year_spend": corr,
        "holdout_needed_unadjusted": base_n,
        "holdout_needed_adjusted": base_n * (1 - vr_conv),
        "variance_reduction_used": vr_conv,
        "corr_needed_to_halve_holdout": float(np.sqrt(0.5)),
    }
    (OUT / "variance_reduction_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
