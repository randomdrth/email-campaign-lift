import numpy as np
import pytest

from analysis import data as D
from analysis import tier1
from analysis.stats import prop_lift, srm_test
from tests.conftest import dbt_build
from tests.synthetic import make


def test_prop_lift_recovers_known_effect(df):
    t, c = df[df.arm == "Mens E-Mail"], df[df.arm == "No E-Mail"]
    r = prop_lift(t.visit, c.visit)
    assert r["abs_lo"] < 0.08 < r["abs_hi"]


def test_validation_passes_and_catches_bad_spend(df):
    assert tier1.validate(df)["passed"]
    bad = df.copy()
    bad.loc[bad.index[bad.conversion == 0][0], "spend"] = 10.0
    out = tier1.validate(bad)
    assert out["spend_pos_without_conversion"] == 1 and not out["passed"]


def test_srm_flags_imbalance():
    assert srm_test([1000, 1000, 1000])[1] > 0.5
    assert srm_test([1000, 1000, 1200])[1] < 0.001


def test_naive_overstates_when_baseline_positive(df):
    ov = tier1.overall_lift(df)
    nv = tier1.naive_vs_incremental(df, ov)
    row = nv[(nv.arm == "Mens E-Mail") & (nv.metric == "visit")].iloc[0]
    assert np.isclose(row.naive_total, row.baseline_total + row.incremental_total)
    assert row.overstatement_x > 1


def test_blanket_policy_matches_overall_lift(df):
    ev = tier1.evaluate_policy(df, tier1.POLICY_DIMS, "Mens E-Mail")
    ov = tier1.overall_lift(df)
    overall = ov[(ov.arm == "Mens E-Mail") & (ov.metric == "visit")].abs_lift.iloc[0]
    # cell-weighted estimate equals overall difference up to small allocation noise
    assert abs(ev["inc_visit_per_1k_customers"] / 1000 - overall) < 0.01
    assert ev["send_share"] == 1.0


def test_dbt_srm_test_fails_on_imbalanced_assignment(tmp_path):
    bad = make(seed=2)
    drop = bad.index[bad.segment == "No E-Mail"][:1500]  # raw schema uses "segment"
    bad.drop(drop).to_csv(tmp_path / "bad.csv", index=False)
    res = dbt_build(tmp_path / "bad.csv", tmp_path / "bad.duckdb")
    assert res.returncode != 0 and "assert_no_sample_ratio_mismatch" in res.stdout


def test_dbt_mart_matches_python_lift(df, synthetic_warehouse):
    import duckdb
    with duckdb.connect(str(synthetic_warehouse), read_only=True) as con:
        mart = con.execute("select * from mart_lift_by_segment where dimension = 'overall'").df()
    ov = tier1.overall_lift(df)
    for arm in ["Mens E-Mail", "Womens E-Mail"]:
        for m in ["visit", "conversion", "spend"]:
            py = ov[(ov.arm == arm) & (ov.metric == m)].abs_lift.iloc[0]
            sql = mart[mart.arm == arm][f"{m}_lift"].iloc[0]
            assert np.isclose(py, sql)


def test_cuped_recovers_known_variance_reduction():
    from analysis.variance_reduction import cuped, unadjusted
    rng = np.random.default_rng(0)
    n = 40000
    x = rng.normal(size=n)
    t = rng.integers(0, 2, n)
    y = 0.7 * x + rng.normal(scale=np.sqrt(1 - 0.49), size=n) + 0.05 * t
    _, se_u = unadjusted(y, t)
    est, se_c, _ = cuped(y, t, x)
    assert abs((1 - (se_c / se_u) ** 2) - 0.49) < 0.02  # CUPED variance reduction = corr^2
    assert abs(est - 0.05) < 4 * se_c                    # and stays unbiased


def test_lin_regression_unbiased_on_synthetic(df):
    from analysis.variance_reduction import run
    res = run(df)
    r = res[(res.arm == "Mens E-Mail") & (res.metric == "visit") & (res.method == "regression_lin")].iloc[0]
    assert r.ci_lo < 0.08 < r.ci_hi
