"""Pure statistical helpers for two-arm lift estimates. No I/O."""
from __future__ import annotations

import numpy as np
from scipy import stats

Z95 = stats.norm.ppf(0.975)


def prop_lift(x_t: np.ndarray, x_c: np.ndarray) -> dict:
    """Lift for a binary outcome. Wald CI on the difference, delta-method CI on relative lift."""
    x_t, x_c = np.asarray(x_t, float), np.asarray(x_c, float)
    n_t, n_c = len(x_t), len(x_c)
    p_t, p_c = x_t.mean(), x_c.mean()
    diff = p_t - p_c
    se = np.sqrt(p_t * (1 - p_t) / n_t + p_c * (1 - p_c) / n_c)
    # pooled-SE z test for the p-value
    p_pool = (x_t.sum() + x_c.sum()) / (n_t + n_c)
    se_pool = np.sqrt(p_pool * (1 - p_pool) * (1 / n_t + 1 / n_c))
    z = diff / se_pool if se_pool > 0 else np.nan
    pval = 2 * stats.norm.sf(abs(z)) if se_pool > 0 else np.nan
    # relative lift via log ratio (delta method)
    if p_t > 0 and p_c > 0:
        se_log = np.sqrt((1 - p_t) / (n_t * p_t) + (1 - p_c) / (n_c * p_c))
        rr = p_t / p_c
        rel, rel_lo, rel_hi = rr - 1, rr * np.exp(-Z95 * se_log) - 1, rr * np.exp(Z95 * se_log) - 1
    else:
        rel = rel_lo = rel_hi = np.nan
    return dict(n_t=n_t, n_c=n_c, mean_t=p_t, mean_c=p_c, abs_lift=diff,
                abs_lo=diff - Z95 * se, abs_hi=diff + Z95 * se,
                rel_lift=rel, rel_lo=rel_lo, rel_hi=rel_hi, p_value=pval)


def bootstrap_mean_lift(y_t: np.ndarray, y_c: np.ndarray, n_boot: int = 2000,
                        seed: int = 0, chunk: int = 250) -> dict:
    """Percentile bootstrap CI for difference and ratio of means (continuous, zero-heavy outcome).
    p-value from Welch's t-test (n is large, CLT holds for the mean)."""
    y_t, y_c = np.asarray(y_t, float), np.asarray(y_c, float)
    n_t, n_c = len(y_t), len(y_c)
    rng = np.random.default_rng(seed)
    mt, mc = [], []
    for start in range(0, n_boot, chunk):
        b = min(chunk, n_boot - start)
        mt.append(y_t[rng.integers(0, n_t, (b, n_t))].mean(axis=1))
        mc.append(y_c[rng.integers(0, n_c, (b, n_c))].mean(axis=1))
    mt, mc = np.concatenate(mt), np.concatenate(mc)
    d = mt - mc
    with np.errstate(divide="ignore", invalid="ignore"):
        r = mt / mc - 1
    r = r[np.isfinite(r)]
    m_t, m_c = y_t.mean(), y_c.mean()
    pval = stats.ttest_ind(y_t, y_c, equal_var=False).pvalue
    return dict(n_t=n_t, n_c=n_c, mean_t=m_t, mean_c=m_c, abs_lift=m_t - m_c,
                abs_lo=np.percentile(d, 2.5), abs_hi=np.percentile(d, 97.5),
                rel_lift=(m_t / m_c - 1) if m_c > 0 else np.nan,
                rel_lo=np.percentile(r, 2.5) if len(r) else np.nan,
                rel_hi=np.percentile(r, 97.5) if len(r) else np.nan,
                p_value=pval)


def welch_lift(y_t: np.ndarray, y_c: np.ndarray) -> dict:
    """Fast analytic CI for a difference in means (used in segment loops)."""
    y_t, y_c = np.asarray(y_t, float), np.asarray(y_c, float)
    n_t, n_c = len(y_t), len(y_c)
    m_t, m_c = y_t.mean(), y_c.mean()
    se = np.sqrt(y_t.var(ddof=1) / n_t + y_c.var(ddof=1) / n_c)
    pval = stats.ttest_ind(y_t, y_c, equal_var=False).pvalue
    return dict(n_t=n_t, n_c=n_c, mean_t=m_t, mean_c=m_c, abs_lift=m_t - m_c,
                abs_lo=m_t - m_c - Z95 * se, abs_hi=m_t - m_c + Z95 * se,
                rel_lift=(m_t / m_c - 1) if m_c > 0 else np.nan,
                rel_lo=np.nan, rel_hi=np.nan, p_value=pval)


def srm_test(counts: list[int], expected_share: list[float] | None = None) -> tuple[float, float]:
    counts = np.asarray(counts, float)
    k = len(counts)
    share = np.full(k, 1 / k) if expected_share is None else np.asarray(expected_share)
    chi2, p = stats.chisquare(counts, counts.sum() * share)
    return float(chi2), float(p)


def smd(x_t: np.ndarray, x_c: np.ndarray) -> float:
    """Standardized mean difference (pooled SD)."""
    x_t, x_c = np.asarray(x_t, float), np.asarray(x_c, float)
    sd = np.sqrt((x_t.var(ddof=1) + x_c.var(ddof=1)) / 2)
    return float((x_t.mean() - x_c.mean()) / sd) if sd > 0 else 0.0
