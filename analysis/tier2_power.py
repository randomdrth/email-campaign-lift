"""Tier 2: next-test design. MDE by holdout share, cost of the holdout, simulation check of power.

Run after dbt build and tier1: uv run python -m analysis.tier2_power
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from scipy import stats

from analysis.data import CONTROL, OUT, load
from analysis.stats import prop_lift

ALPHA, POWER = 0.05, 0.80
Z = stats.norm.ppf(1 - ALPHA / 2) + stats.norm.ppf(POWER)
HOLDOUT_SHARES = [0.025, 0.05, 0.10, 0.15, 0.20, 0.25, 0.333, 0.50]
TARGET_FRACTION = 0.5  # design to detect half the lift we just observed (next send may be weaker)
SEED = 7


def mde_prop(p_c: float, n_c: int, n_t: int) -> float:
    """Smallest absolute lift detectable at ALPHA/POWER (unpooled variance, fixed-point solve)."""
    d = Z * np.sqrt(2 * p_c * (1 - p_c) / min(n_c, n_t))
    for _ in range(50):
        p_t = min(p_c + d, 1 - 1e-9)
        d = Z * np.sqrt(p_c * (1 - p_c) / n_c + p_t * (1 - p_t) / n_t)
    return float(d)


def mde_mean(sd_c: float, sd_t: float, n_c: int, n_t: int) -> float:
    return float(Z * np.sqrt(sd_c**2 / n_c + sd_t**2 / n_t))


def n_holdout_needed(p_c: float, lift: float, n_t: int) -> float:
    """Holdout size needed to detect `lift` given a treated group of size n_t. inf if impossible."""
    p_t = p_c + lift
    var_t = p_t * (1 - p_t) / n_t
    room = (lift / Z) ** 2 - var_t
    return float(p_c * (1 - p_c) / room) if room > 0 else float("inf")


def simulated_power(ctrl: np.ndarray, trt: np.ndarray, n_c: int, n_t: int, reps: int = 2000) -> float:
    """Resample customers from the observed arms at the proposed sizes and count significant tests."""
    rng = np.random.default_rng(SEED)
    hits = 0
    for _ in range(reps):
        c = ctrl[rng.integers(0, len(ctrl), n_c)]
        t = trt[rng.integers(0, len(trt), n_t)]
        hits += prop_lift(t, c)["p_value"] < ALPHA
    return hits / reps


def main(audience: int = 64000) -> None:
    df = load()
    c = df[df["arm"] == CONTROL]
    t = df[df["arm"] == "Mens E-Mail"]
    p_conv, p_visit = c["conversion"].mean(), c["visit"].mean()
    sd_c, sd_t = c["spend"].std(), t["spend"].std()
    obs_conv = t["conversion"].mean() - p_conv
    obs_visit = t["visit"].mean() - p_visit
    obs_spend = t["spend"].mean() - c["spend"].mean()

    rows = []
    for h in HOLDOUT_SHARES:
        n_h = int(round(audience * h)); n_t = audience - n_h
        m_conv = mde_prop(p_conv, n_h, n_t)
        rows.append({
            "holdout_share": h, "n_holdout": n_h, "n_emailed": n_t,
            "mde_conversion_abs": m_conv, "mde_conversion_rel": m_conv / p_conv,
            "mde_conversion_vs_observed": m_conv / obs_conv,
            "mde_visit_abs": mde_prop(p_visit, n_h, n_t),
            "mde_spend_per_customer": mde_mean(sd_c, sd_t, n_h, n_t),
            "forgone_revenue_usd": n_h * obs_spend,  # holdout customers who did not get the lift
        })
    grid = pd.DataFrame(rows)
    grid.to_csv(OUT / "power_grid.csv", index=False)

    target = TARGET_FRACTION * obs_conv
    ok = grid[grid["mde_conversion_abs"] <= target]
    rec = ok.iloc[0] if len(ok) else grid.iloc[-1]
    n_h, n_t = int(rec["n_holdout"]), int(rec["n_emailed"])
    # power to detect the full observed lift and the half-size target at the recommended split
    sim_full = simulated_power(c["conversion"].to_numpy(), t["conversion"].to_numpy(), n_h, n_t)
    # half-size effect: thin out treated conversions to the target rate
    rng = np.random.default_rng(SEED)
    t_half = t["conversion"].to_numpy().copy()
    ones = np.flatnonzero(t_half == 1)
    keep_rate = (p_conv + target) / t_half.mean()
    t_half[ones[rng.random(len(ones)) > keep_rate]] = 0
    sim_half = simulated_power(c["conversion"].to_numpy(), t_half, n_h, n_t)

    summary = {
        "audience": audience, "alpha": ALPHA, "power": POWER,
        "control_conversion_rate": p_conv, "control_visit_rate": p_visit,
        "observed_mens_conversion_lift": obs_conv, "observed_mens_visit_lift": obs_visit,
        "observed_mens_spend_lift": obs_spend,
        "target_mde_conversion_abs": target,
        "recommended_holdout_share": float(rec["holdout_share"]),
        "recommended_n_holdout": n_h, "recommended_n_emailed": n_t,
        "recommended_mde_conversion_abs": float(rec["mde_conversion_abs"]),
        "recommended_mde_conversion_rel": float(rec["mde_conversion_rel"]),
        "recommended_mde_spend_per_customer": float(rec["mde_spend_per_customer"]),
        "recommended_forgone_revenue_usd": float(rec["forgone_revenue_usd"]),
        "simulated_power_full_observed_lift": sim_full,
        "simulated_power_half_observed_lift": sim_half,
    }
    # holdout needed for the half-size lift at larger list sizes (rest of the list emailed)
    summary["holdout_needed_by_audience"] = {}
    for a in [64000, 250000, 1000000]:
        n_h = n_holdout_needed(p_conv, target, a)
        for _ in range(20):  # emailed group = audience minus holdout
            n_h = n_holdout_needed(p_conv, target, a - min(n_h, a - 1))
        summary["holdout_needed_by_audience"][str(a)] = {"n_holdout": n_h, "share": n_h / a}
    (OUT / "power_summary.json").write_text(json.dumps(summary, indent=2))
    print(grid.round(5).to_string(index=False))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
