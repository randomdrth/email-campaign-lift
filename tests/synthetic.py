"""Synthetic stand-in with the Hillstrom schema and KNOWN effects. For tests only, never for results."""
import numpy as np
import pandas as pd

HIST = ["1) $0 - $100", "2) $100 - $200", "3) $200 - $350", "4) $350 - $500",
        "5) $500 - $750", "6) $750 - $1,000", "7) $1,000 +"]


def make(n: int = 30000, seed: int = 1, visit_lift=(0.0, 0.08, 0.04), base_visit=0.10) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    arm_idx = rng.integers(0, 3, n)
    arms = np.array(["No E-Mail", "Mens E-Mail", "Womens E-Mail"])[arm_idx]
    mens = rng.integers(0, 2, n)
    womens = np.where(mens == 0, 1, rng.integers(0, 2, n))
    hs = rng.integers(0, 7, n)
    p_visit = base_visit + np.array(visit_lift)[arm_idx]
    visit = (rng.random(n) < p_visit).astype(int)
    conversion = visit * (rng.random(n) < 0.06).astype(int)
    spend = np.where(conversion == 1, rng.gamma(2.0, 60.0, n), 0.0).round(2)
    return pd.DataFrame({
        "recency": rng.integers(1, 13, n), "history_segment": np.array(HIST)[hs],
        "history": (hs * 120 + rng.random(n) * 100).round(2), "mens": mens, "womens": womens,
        "zip_code": rng.choice(["Urban", "Surburban", "Rural"], n), "newbie": rng.integers(0, 2, n),
        "channel": rng.choice(["Phone", "Web", "Multichannel"], n), "segment": arms,
        "visit": visit, "conversion": conversion, "spend": spend,
    })
