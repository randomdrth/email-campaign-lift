"""Targeting: out-of-sample policy comparison."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from app.lib import charts, data  # noqa: E402
from app.lib.ui import answer  # noqa: E402

st.caption("Question 3 of 4")
st.title("Should we target, and who should get which email?")
answer(f"No. A policy that picks the email by segment beat sending everyone the Mens email in "
       f"{data.story()['targeted_win_rate']:.0%} of out-of-sample splits, a coin flip. Send the Mens email to "
       "everyone, and never send the Womens email to mens-only buyers.")
st.markdown(
    "Each targeted policy picks Mens, Womens, or no email for 12 cells (purchase category x recency). "
    "To avoid grading a policy on the data that built it, each one was **learned on a random half of "
    "customers and scored on the other half**, repeated over 200 splits."
)

summ = data.policy_summary()
splits = data.policy_splits()

basis = st.segmented_control(
    "Per", ["customers", "sends"], default="sends", required=True,
    format_func=lambda b: "1,000 customers" if b == "customers" else "1,000 emails sent", key="pol_basis")
col = f"inc_spend_per_1k_{basis}"
st.plotly_chart(charts.policy_bars(summ, col, f"Incremental revenue per 1,000 {basis}"),
                config={"displayModeBar": False})
st.caption("Bars: mean across splits. Whiskers: middle 95% of splits.")

st.header("Head to head against blanket Mens")
pol = st.selectbox("Policy", ["Targeted (by spend)", "Targeted (by visits)", "Blanket Womens"], key="pol_pick")
base = splits[splits["policy"] == "Blanket Mens"].set_index("split")[col]
cur = splits[splits["policy"] == pol].set_index("split")[col]
diff = (cur - base).to_numpy()
win = float((diff > 0).mean())
c1, c2 = st.columns([1, 2], gap="large")
c1.metric("Beats blanket Mens", f"{win:.0%} of splits", border=True, help=f"Share of the 200 splits where {pol} earned more.")
c1.metric("Average difference", data.usd(diff.mean()), border=True, help=f"Per 1,000 {basis}, {pol} minus blanket Mens.")
c2.plotly_chart(charts.split_histogram(diff, f"{pol} minus blanket Mens, $ per 1,000 {basis}"),
                config={"displayModeBar": False})

st.subheader("Why targeting fails here")
st.markdown(
    "Orders come from about 1% of customers, so spend estimates for a single segment cell are noisy. A policy "
    "built on those estimates mostly chases noise. Two simple rules hold up instead:\n\n"
    "- **No segment should be suppressed.** The Mens email lifts visits significantly in every segment tested.\n"
    "- **Womens-only buyers respond the same to either email**, so creative can rotate there without losing lift."
)

with st.expander("Cell-level estimates (full data, in-sample)"):
    st.caption("These are the estimates a targeted policy would act on. They are in-sample, which is why the "
               "out-of-sample comparison above is the one to trust.")
    cells = data.policy_cells()
    st.dataframe(pd.DataFrame({
        "Purchase category": cells["purchase_category"], "Recency": cells["recency_bucket"],
        "Customers": cells["n_customers"],
        "Mens visit lift": cells["mens_visit_lift"].map(lambda v: data.pp(v)),
        "Womens visit lift": cells["womens_visit_lift"].map(lambda v: data.pp(v)),
        "Mens spend lift": cells["mens_spend_lift"].map(lambda v: data.usd(v, 2)),
        "Womens spend lift": cells["womens_spend_lift"].map(lambda v: data.usd(v, 2)),
        "Pick (by visits)": cells["policy_by_visits"].map(lambda a: a.replace(" E-Mail", "")),
        "Pick (by spend)": cells["policy_by_spend"].map(lambda a: a.replace(" E-Mail", "")),
    }), hide_index=True)

st.markdown("Next: **Holdout planner** sizes the test that keeps this answer honest on the next send.")
