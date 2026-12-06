"""Tier 2: next-test design. MDE by holdout share, cost of the holdout, simulation check of power.

Run after dbt build and tier1: uv run python -m analysis.tier2_power
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from analysis.data import CONTROL, OUT, load
from analysis.power_math import holdout_for_audience, mde_mean, mde_prop, z_total
from analysis.stats import prop_lift

ALPHA, POWER = 0.05, 0.80
Z = z_total(ALPHA, POWER)
HOLDOUT_SHARES = [0.025, 0.05, 0.10, 0.15, 0.20, 0.25, 0.333, 0.50]
TARGET_FRACTION = 0.5  # design to detect half the lift we just observed (next send may be weaker)
SEED = 7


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
        "control_spend_per_customer": float(c["spend"].mean()),
        "spend_sd_control": float(sd_c), "spend_sd_mens": float(sd_t),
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
    summary["holdout_needed_by_audience"] = {
        str(a): {"n_holdout": holdout_for_audience(p_conv, target, a),
                 "share": holdout_for_audience(p_conv, target, a) / a}
        for a in [64000, 250000, 1000000]
    }
    (OUT / "power_summary.json").write_text(json.dumps(summary, indent=2))
    print(grid.round(5).to_string(index=False))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
