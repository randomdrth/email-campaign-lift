"""Streamlit app: every page runs, every selector combination works, defaults match the pipeline."""
import json
from pathlib import Path

import pytest

st_testing = pytest.importorskip("streamlit.testing.v1")
AppTest = st_testing.AppTest

ROOT = Path(__file__).resolve().parents[1]
PAGES = ROOT / "app" / "views"
OUT = ROOT / "analysis" / "output"
pytestmark = pytest.mark.skipif(not (OUT / "power_summary.json").exists(), reason="pipeline outputs missing")


def run(path: Path) -> AppTest:
    at = AppTest.from_file(str(path), default_timeout=60).run()
    assert not at.exception, [e.value for e in at.exception]
    return at


@pytest.mark.parametrize("page", sorted(p.name for p in PAGES.glob("*.py")))
def test_page_runs(page):
    run(PAGES / page)


def test_entrypoint_runs():
    run(ROOT / "app" / "streamlit_app.py")


def test_overview_headline_matches_pipeline():
    at = run(PAGES / "1_overview.py")
    nv = {(r["arm"], r["metric"]): r for r in __import__("pandas").read_csv(OUT / "naive_vs_incremental.csv").to_dict("records")}
    both = nv[("Any E-Mail", "spend")]
    values = {m.label: m.value for m in at.metric}
    assert values["Naive revenue credit"] == f"${both['naive_total'] / 1000:,.1f}K"
    assert values["Incremental revenue"] == f"${both['incremental_total'] / 1000:,.1f}K"
    assert values["Naive overstates by"] == f"{both['overstatement_x']:.1f}x"
    for metric in ["visit", "conversion", "spend"]:
        at.button_group(key="ov_metric").set_value(metric).run()
        assert not at.exception


def test_segments_every_dimension_and_metric():
    at = run(PAGES / "2_segments.py")
    dims = ["purchase_category", "recency_bucket", "history_tier", "channel", "newbie_label"]
    for dim in dims:  # raw values; AppTest lists options by their display labels
        at.selectbox(key="seg_dim").set_value(dim).run()
        for metric in ["visit", "conversion", "spend"]:
            at.button_group(key="seg_metric").set_value(metric).run()
            assert not at.exception, (dim, metric)


def test_targeting_every_policy_and_basis():
    at = run(PAGES / "3_targeting.py")
    for basis in ["customers", "sends"]:
        at.button_group(key="pol_basis").set_value(basis).run()
        for pol in at.selectbox(key="pol_pick").options:
            at.selectbox(key="pol_pick").set_value(pol).run()
            assert not at.exception, (basis, pol)


def test_planner_defaults_reproduce_readme():
    p = json.loads((OUT / "power_summary.json").read_text())
    at = run(PAGES / "4_holdout_planner.py")
    values = {m.label: m.value for m in at.metric}
    assert values["Detectable conversion lift"] == f"{p['recommended_mde_conversion_abs'] * 100:.2f}pp"
    assert values["Revenue given up"] == f"${p['recommended_forgone_revenue_usd']:,.0f}"
    need = p["holdout_needed_by_audience"]["64000"]["n_holdout"]
    assert any(f"{need:,.0f} customers" in md.value for md in at.markdown)


def test_planner_extremes():
    at = run(PAGES / "4_holdout_planner.py")
    at.number_input(key="pl_audience").set_value(5_000).run()
    at.slider(key="pl_share").set_value(1.0).run()
    at.slider(key="pl_vr").set_value(60.0).run()
    at.select_slider(key="pl_power").set_value(0.95).run()
    at.select_slider(key="pl_alpha").set_value(0.01).run()
    assert not at.exception
    at.number_input(key="pl_audience").set_value(10_000_000).run()
    at.slider(key="pl_share").set_value(50.0).run()
    assert not at.exception


def test_money_format_puts_sign_first():
    import sys
    sys.path.insert(0, str(ROOT))
    from app.lib import data
    assert data.usd(-6.2) == "-$6" and data.usd(1234.5, 2) == "$1,234.50" and data.usd_k(-1500) == "-$1.5K"


def test_every_question_page_opens_with_an_answer():
    for page in ["2_segments.py", "3_targeting.py", "4_holdout_planner.py"]:
        at = run(PAGES / page)
        assert at.info and at.info[0].value.startswith("**Answer.**"), page
    at = run(PAGES / "1_overview.py")
    assert any(i.value.startswith("**Bottom line.**") for i in at.info)
