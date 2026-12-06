"""Overview: why I built this, what I asked, how I answered it, what I found."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from app.lib import charts, data  # noqa: E402
from app.lib.ui import answer  # noqa: E402

h = data.headline()
s = data.story()

st.title("Did the email work, or did it just get the credit?")
st.markdown(f"A measurement project on a randomized email test: {h['n_customers']:,} customers, three groups, "
            "two weeks of outcomes.")
st.info(f"**Short version.** The email caused {data.usd_k(h['incremental_revenue'])} of revenue, not the "
        f"{data.usd_k(h['naive_revenue'])} naive reporting credits it with. Sending everyone the Mens email works "
        f"as well as targeting by segment, and a {s['holdout_share']:.0%} holdout is enough to keep measuring it.")

st.header("Why I built this")
st.markdown(
    "During my internship at Hack The Box, I analyzed our marketing team's email campaigns. One question stayed "
    "with me after it ended: did a campaign change what people did, or did it just reach people who would have "
    "acted anyway?\n\n"
    "So I picked it up on my own, using a public randomized test where the causal answer is knowable. I worked the "
    "measurement problem end to end: what the email caused, who it worked for, and how to set up the next test so "
    "the answer stays honest. The question behind every lifecycle send isn't who responded. It's who "
    "responded because of it."
)

st.header("What I set out to answer")
st.markdown(
    "1. **How much of the revenue credited to email did the email actually cause?** Answered on this page.\n"
    "2. **Does the email work differently for different customers?** See **Segments**.\n"
    "3. **Should we target, and who should get which email?** See **Targeting**.\n"
    "4. **How should the next campaign be measured?** See **Holdout planner**."
)

st.header("How I approached it")
st.markdown(
    f"I used the Hillstrom MineThatData test, a public dataset where {h['n_customers']:,} customers were randomly "
    "assigned to a Mens email, a Womens email, or no email. Randomization is what makes the question answerable. "
    "The no-email group shows what customers would have done anyway, so the gap between groups is what the email "
    "caused.\n\n"
    "Before trusting any number, I checked that the randomization held: group sizes match an even three-way split, "
    "and customer profiles are balanced across groups. Four rules shaped the rest of the analysis:"
)
st.markdown(
    "- **Compare against the holdout**, never against emailed customers alone.\n"
    "- **Correct for multiple testing** when slicing by segment, and test whether lift actually *differs* "
    "between segments, not just whether it is positive in each.\n"
    "- **Score any targeting policy on customers it was not built on.**\n"
    "- **Size the next test before running it.**"
)
st.caption("Everything runs as a reproducible pipeline: dbt models with data tests, then Python analysis. "
           "This app reads the pipeline's output tables directly, so every number here matches the repo.")

st.divider()
st.header("What I found")
st.subheader(
    f"Email drove {data.usd_k(h['incremental_revenue'])} of incremental revenue, not the "
    f"{data.usd_k(h['naive_revenue'])} naive reporting credits."
)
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

st.markdown(
    f"1. **Naive reporting overstates email revenue {h['overstatement']:.1f}x.** Only "
    f"{s['share_incremental_spend']:.0%} of what emailed customers spent was caused by the email. The rest would "
    "have happened anyway.\n"
    "2. **The email works broadly, with one real exception.** Lift is positive across segments, but only prior "
    "purchase category changes how much. For customers who only buy mens items, the Womens email adds "
    f"{data.pp(s['womens_to_mens_only_visit'])} in visits. The Mens email adds "
    f"{data.pp(s['mens_to_mens_only_visit'])}.\n"
    "3. **Targeting does not beat sending everyone the Mens email.** A segment-level policy beat the blanket send "
    f"in {s['targeted_win_rate']:.0%} of out-of-sample splits. That is a coin flip.\n"
    f"4. **A {s['holdout_share']:.0%} holdout is enough for the next send.** It detects a conversion lift of "
    f"{s['holdout_mde'] * 100:.2f}pp, under half of what this test observed."
)

st.info("**Recommendation:** send the Mens email to everyone, never send the Womens email to mens-only buyers, "
        f"and keep a {s['holdout_share']:.0%} no-email holdout on every send.")

st.header("What surprised me")
st.markdown(
    "I expected targeting to win. That was the original plan for this project: find the segments, assign each one "
    "its best email, and show the gain over a blanket send. Once I scored policies on customers they were not "
    "built on, the gain disappeared. The segment-level estimates were mostly noise, and a policy built on noise "
    "does not beat a simple rule.\n\n"
    "I also hoped variance reduction (CUPED) would shrink the holdout. It cut variance by at most "
    f"{s['max_variance_reduction']:.0%}, because prior-year spend says little about what a customer does in a "
    "two-week window. Both results changed my recommendation, and I think they are the most useful part of the "
    "project."
)

st.divider()
st.caption("Question 1 of 4")
st.header("How much did the email actually cause?")
st.markdown("Naive attribution credits the email with everything emailed customers did. Gray is what the no-email "
            "group did anyway, scaled to the emailed group. Only the colored part was caused by the email.")
metric = st.segmented_control("Outcome", ["spend", "visit", "conversion"], default="spend", required=True,
                              format_func=data.METRIC_LABEL.get, key="ov_metric")
label = {"spend": "Revenue over 2 weeks", "visit": "Site visits", "conversion": "Orders"}[metric]
st.plotly_chart(charts.naive_vs_incremental(data.naive(), metric, label, money=metric == "spend"),
                config={"displayModeBar": False})

st.subheader("Both emails work; Mens works better")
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
st.markdown("Next: **Segments** asks whether the email works differently for different customers.")
