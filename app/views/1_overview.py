"""Overview: headline, naive vs incremental, overall lift."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from app.lib import charts, data  # noqa: E402

h = data.headline()
st.title("Email campaign lift")
st.markdown(
    f"Randomized email test, {h['n_customers']:,} customers split evenly into Mens email, Womens email, "
    "and no email. Outcomes measured over 2 weeks."
)
st.subheader(
    f"Email drove {data.usd_k(h['incremental_revenue'])} of incremental revenue, not the "
    f"{data.usd_k(h['naive_revenue'])} naive reporting credits."
)
st.markdown("The best send policy is the simple one: **Mens email to everyone**, and **never the Womens email "
            "to customers who only buy mens items**.")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Naive revenue credit", data.usd_k(h["naive_revenue"]), border=True,
          help="Every dollar spent by emailed customers in the 2 weeks after the send.")
c2.metric("Incremental revenue", data.usd_k(h["incremental_revenue"]), border=True,
          help=f"Emailed minus no-email baseline. 95% CI {data.usd_k(h['incremental_lo'])} to "
               f"{data.usd_k(h['incremental_hi'])}.")
c3.metric("Naive overstates by", f"{h['overstatement']:.1f}x", border=True,
          help="Naive credit divided by incremental revenue, both emails combined.")
c4.metric("Mens email, per 1,000 sent", data.usd(h["mens_spend_per_1k"]), border=True,
          help=f"About {h['mens_visits_per_1k']:.0f} extra visits and {h['mens_orders_per_1k']:.0f} extra orders "
               "per 1,000 customers emailed.")

st.divider()
st.header("Naive attribution credits email with everything emailed customers did")
st.caption("Gray is what the no-email group did anyway, scaled to the emailed group. Only the colored part "
           "was caused by the email.")
metric = st.segmented_control("Outcome", ["spend", "visit", "conversion"], default="spend", required=True,
                              format_func=data.METRIC_LABEL.get, key="ov_metric")
label = {"spend": "Revenue over 2 weeks", "visit": "Site visits", "conversion": "Orders"}[metric]
st.plotly_chart(charts.naive_vs_incremental(data.naive(), metric, label, money=metric == "spend"),
                config={"displayModeBar": False})

st.header("Both emails work; Mens works better")
ov = data.overall()
ov = ov[ov["arm"] != "Any E-Mail"]
rows = []
for arm in data.ARMS:
    r = {"Email": data.ARM_LABEL[arm]}
    for m in ["visit", "conversion", "spend"]:
        x = ov[(ov["arm"] == arm) & (ov["metric"] == m)].iloc[0]
        r[data.RATE_LABEL[m]] = (f"{data.fmt_lift(m, x['abs_lift'])} ({data.pct(x['rel_lift'])}), "
                                 f"95% CI {data.fmt_lift(m, x['abs_lo'])} to {data.fmt_lift(m, x['abs_hi'])}")
    rows.append(r)
st.dataframe(pd.DataFrame(rows), hide_index=True)
ctrl = ov.drop_duplicates("metric").set_index("metric")["mean_c"]
st.caption(f"No-email baseline: {ctrl['visit']:.1%} visit rate, {ctrl['conversion']:.2%} conversion, "
           f"{data.usd(ctrl['spend'], 2)} spend per customer. All six lifts have p < 0.002.")
