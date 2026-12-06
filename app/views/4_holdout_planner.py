"""Holdout planner: size the next test. Defaults reproduce the README recommendation."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import streamlit as st  # noqa: E402

from analysis.power_math import holdout_for_audience, mde_mean, mde_prop  # noqa: E402
from app.lib import charts, data  # noqa: E402
from app.lib.ui import answer  # noqa: E402

P = data.power()
VR = data.variance_reduction()
p_conv, p_visit = P["control_conversion_rate"], P["control_visit_rate"]
obs_conv, obs_spend = P["observed_mens_conversion_lift"], P["observed_mens_spend_lift"]

st.caption("Question 4 of 4")
st.title("How should the next campaign be measured?")
answer(f"Keep a {P['recommended_holdout_share']:.0%} no-email holdout. On a {P['audience']:,}-customer send it "
       f"detects a {P['recommended_mde_conversion_abs'] * 100:.2f}pp conversion lift, under half of what this test "
       f"saw, and gives up about {data.usd_k(P['recommended_forgone_revenue_usd'])} in revenue over two weeks.")
st.markdown(
    "Use the planner to size a holdout for your own send. Baselines come from this test's no-email group "
    f"({p_conv:.2%} conversion, {p_visit:.1%} visits). The defaults are my recommendation: a 10% holdout of "
    "64,000 customers, sized to detect half the conversion lift this test observed."
)

with st.container(border=True):
    c1, c2, c3 = st.columns(3)
    audience = c1.number_input("Customers in the send", min_value=5_000, max_value=10_000_000,
                               value=P["audience"], step=1_000, key="pl_audience", format="%d")
    share = c1.slider("Holdout share (%)", 1.0, 50.0, P["recommended_holdout_share"] * 100, 0.5,
                      key="pl_share") / 100
    c1.caption(f"Send size: {int(audience):,} customers")
    target_frac = c2.slider("Target: detect this share of the observed lift (%)", 20, 100, 50, 5,
                            key="pl_target") / 100
    power = c2.select_slider("Power", [0.70, 0.80, 0.90, 0.95], value=0.80, key="pl_power")
    alpha = c3.select_slider("Significance level (alpha)", [0.01, 0.05, 0.10], value=0.05, key="pl_alpha")
    vr = c3.slider("Variance reduction from pre-period covariates (%)", 0.0, 60.0, 0.0, 0.5, key="pl_vr",
                   help=f"CUPED or regression adjustment. This dataset's covariates give about "
                        f"{VR['variance_reduction_used']:.1%} for conversion, so the default is 0. A pre-period "
                        f"version of the outcome with correlation r gives about r squared.") / 100

n_h = int(round(audience * share))
n_t = int(audience - n_h)
target = target_frac * obs_conv
mde_c = mde_prop(p_conv, n_h, n_t, alpha, power, vr)
mde_v = mde_prop(p_visit, n_h, n_t, alpha, power, vr)
mde_s = mde_mean(P["spend_sd_control"], P["spend_sd_mens"], n_h, n_t, alpha, power, vr)
need = holdout_for_audience(p_conv, target, audience, alpha, power, vr)
ok = mde_c <= target

st.subheader(f"{n_h:,} held out, {n_t:,} emailed")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Detectable conversion lift", f"{mde_c * 100:.2f}pp", border=True,
          help=f"{mde_c / p_conv:.0%} relative to baseline. Target is {target * 100:.2f}pp.")
m2.metric("Detectable visit lift", f"{mde_v * 100:.2f}pp", border=True,
          help=f"{mde_v / p_visit:.0%} relative to the {p_visit:.1%} baseline visit rate.")
m3.metric("Detectable spend lift", data.usd(mde_s, 2), border=True, help="Per customer, 2-week window.")
m4.metric("Revenue given up", data.usd(n_h * obs_spend), border=True,
          help="Held-out customers times the observed Mens email lift per customer, over the 2-week window.")

if ok:
    st.success(f"This design can detect the target ({target * 100:.2f}pp) with {power:.0%} power.")
else:
    st.warning(f"This design cannot reliably detect the target ({target * 100:.2f}pp). Increase the holdout.")
if np.isfinite(need):
    st.markdown(f"Smallest holdout that detects the target: **{need:,.0f} customers ({need / audience:.1%} "
                f"of the send)**. This number barely moves with list size, so the share shrinks as lists grow.")
else:
    st.markdown("The target cannot be detected at this list size, even with a 50/50 split.")

shares = np.linspace(0.01, 0.5, 99)
curve = np.array([mde_prop(p_conv, max(int(audience * s), 1), int(audience - audience * s), alpha, power, vr)
                  for s in shares])
st.plotly_chart(charts.mde_curve(shares, curve, share, mde_c, target, obs_conv), config={"displayModeBar": False})
st.caption("Two-sided test of two proportions, unpooled variance. Planner assumes the next send behaves like "
           "this one: same baseline rates and the Mens email.")
