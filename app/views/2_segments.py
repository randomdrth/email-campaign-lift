"""Segments: lift by segment level, plus whether lift actually differs across levels."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from app.lib import charts, data  # noqa: E402
from app.lib.ui import answer  # noqa: E402

st.caption("Question 2 of 4")
st.title("Does the email work differently for different customers?")
_s = data.story()
answer("Mostly no. Both emails lift visits in every segment, but only prior purchase category changes how much. "
       f"For customers who only buy mens items, the Womens email adds {data.pp(_s['womens_to_mens_only_visit'])} in "
       f"visits, against {data.pp(_s['mens_to_mens_only_visit'])} from the Mens email.")
st.markdown("Two different questions: **does the email work in this segment?** (each dot vs zero) and "
            "**does it work differently across segments?** (the interaction test on the right). "
            "Only the second one justifies targeting.")

seg_all = data.segments()
het = data.heterogeneity()

c1, c2 = st.columns([2, 1])
dim = c1.selectbox("Segment by", list(data.DIM_LABEL), format_func=data.DIM_LABEL.get, key="seg_dim")
metric = c2.segmented_control("Outcome", ["visit", "conversion", "spend"], default="visit", required=True,
                              format_func=data.RATE_LABEL.get, key="seg_metric")

seg = seg_all[(seg_all["dimension"] == dim) & (seg_all["metric"] == metric)]
levels = sorted(seg["level"].unique())

left, right = st.columns([2, 1], gap="large")
with left:
    st.plotly_chart(charts.forest(seg, metric, levels), config={"displayModeBar": False})
    st.caption("Filled dot: significant after Benjamini-Hochberg correction across all segment tests for this "
               "outcome (q < 0.05). Hollow dot: not significant. Bars are 95% CIs.")
with right:
    st.subheader("Does lift differ across these levels?")
    for arm in data.ARMS:
        r = het[(het["arm"] == arm) & (het["dimension"] == dim) & (het["metric"] == metric)].iloc[0]
        differs = r["q_value_bh"] < 0.05
        with st.container(border=True):
            st.markdown(f"**{data.ARM_LABEL[arm]}**")
            st.badge("Yes, lift differs" if differs else "No evidence it differs",
                     color="blue" if differs else "gray")
            st.caption(f"Wald chi-square {r['wald_chi2']:.1f} on {int(r['df'])} df, p {data.pval(r['p_value'])}, "
                       f"BH q {data.pval(r['q_value_bh'])}")
    st.caption("Interaction test from OLS with robust SEs, corrected across all 30 dimension x email x outcome "
               "tests. Only prior purchase category clears correction, on visits.")

with st.expander("Numbers behind the chart"):
    tbl = seg.assign(Email=seg["arm"].map(data.ARM_LABEL))
    tbl = pd.DataFrame({
        "Level": tbl["level"], "Email": tbl["Email"],
        "Lift": [data.fmt_lift(metric, v) for v in tbl["abs_lift"]],
        "95% CI": [f"{data.fmt_lift(metric, a)} to {data.fmt_lift(metric, b)}" for a, b in zip(tbl["abs_lo"], tbl["abs_hi"])],
        "n emailed": tbl["n_t"], "n control": tbl["n_c"],
        "p": tbl["p_value"].map(lambda v: data.pval(v).lstrip("= ")),
        "BH q": tbl["q_value_bh"].map(lambda v: data.pval(v).lstrip("= ")),
    })
    st.dataframe(tbl, hide_index=True)

st.markdown("Next: **Targeting** asks whether these differences are big enough to act on.")
