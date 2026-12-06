"""Pure power / MDE math. No I/O and no DuckDB import, so the Streamlit app can use it directly.

`variance_reduction` (0 to <1) scales both arms' variance by (1 - vr), which is what CUPED or
regression adjustment buys. Required sample size scales by the same factor.
"""
from __future__ import annotations

import numpy as np
from scipy import stats


def z_total(alpha: float = 0.05, power: float = 0.80) -> float:
    return float(stats.norm.ppf(1 - alpha / 2) + stats.norm.ppf(power))


def mde_prop(p_c: float, n_c: int, n_t: int, alpha: float = 0.05, power: float = 0.80,
             variance_reduction: float = 0.0) -> float:
    """Smallest absolute lift in a proportion detectable at alpha/power (unpooled variance)."""
    z, k = z_total(alpha, power), 1 - variance_reduction
    d = z * np.sqrt(k * 2 * p_c * (1 - p_c) / min(n_c, n_t))
    for _ in range(50):
        p_t = min(p_c + d, 1 - 1e-9)
        d = z * np.sqrt(k * (p_c * (1 - p_c) / n_c + p_t * (1 - p_t) / n_t))
    return float(d)


def mde_mean(sd_c: float, sd_t: float, n_c: int, n_t: int, alpha: float = 0.05,
             power: float = 0.80, variance_reduction: float = 0.0) -> float:
    k = 1 - variance_reduction
    return float(z_total(alpha, power) * np.sqrt(k * (sd_c**2 / n_c + sd_t**2 / n_t)))


def n_holdout_needed(p_c: float, lift: float, n_t: int, alpha: float = 0.05, power: float = 0.80,
                     variance_reduction: float = 0.0) -> float:
    """Holdout size needed to detect `lift` given a treated group of size n_t. inf if impossible."""
    z, k = z_total(alpha, power), 1 - variance_reduction
    p_t = p_c + lift
    room = (lift / z) ** 2 - k * p_t * (1 - p_t) / n_t
    return float(k * p_c * (1 - p_c) / room) if room > 0 else float("inf")


def holdout_for_audience(p_c: float, lift: float, audience: int, alpha: float = 0.05,
                         power: float = 0.80, variance_reduction: float = 0.0) -> float:
    """Holdout needed when everyone not held out is emailed (fixed-point on n_t = audience - n_h)."""
    n_h = n_holdout_needed(p_c, lift, audience, alpha, power, variance_reduction)
    for _ in range(30):
        if not np.isfinite(n_h) or n_h >= audience:
            return float("inf")
        n_h = n_holdout_needed(p_c, lift, audience - n_h, alpha, power, variance_reduction)
    return float(n_h)
