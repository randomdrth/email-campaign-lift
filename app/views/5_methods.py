"""Methods and limitations."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from app.lib import data  # noqa: E402

v = data.validation()
st.title("Methods")
st.markdown(f"Code, data tests, and full readout: [{data.REPO_URL}]({data.REPO_URL})")

st.subheader("Data")
st.markdown(
    f"Hillstrom MineThatData email test: {v['n_rows']:,} customers, randomized into Mens email "
    f"({v['arm_counts']['Mens E-Mail']:,}), Womens email ({v['arm_counts']['Womens E-Mail']:,}), and no email "
    f"({v['arm_counts']['No E-Mail']:,}). Sample ratio check p = {v['srm_p_value']:.2f}. Outcomes: site visit, "
    "conversion, and spend over 2 weeks."
)
st.subheader("Pipeline")
st.markdown(
    "Raw CSV, then dbt (staging, customer-level fact table, segment lift mart, 25 data tests), then Python "
    "analysis, then these tables. The app reads only the committed output tables, so it shows exactly what "
    "the pipeline produced."
)
st.subheader("Estimates")
st.markdown("""
| Step | Approach |
|---|---|
| Binary outcomes | Difference in proportions, Wald 95% CI; relative lift via log-ratio delta method |
| Spend | Percentile bootstrap (2,000 resamples); Welch t-test p-value |
| Naive vs incremental | Naive = all activity of emailed customers. Incremental = emailed minus no-email rate, times emailed customers |
| Segments | 34 tests per outcome, Benjamini-Hochberg FDR within each outcome |
| Heterogeneity | OLS outcome ~ treated x segment, HC1 robust SEs, Wald test on interactions, BH across 30 tests |
| Targeting | Per-cell best arm, learned on a random half, scored on the other half, 200 splits |
| Holdout sizing | Analytic MDE for two proportions, checked by resampling real customers |
| Variance reduction | CUPED on prior-year spend and Lin regression adjustment; both under 3%, so not used for sizing |
""")
st.subheader("Limitations")
st.markdown(
    "- One campaign, 2008 retail apparel, 2-week window. Long-run effects such as fatigue and unsubscribes "
    "are not measured.\n"
    "- Spend is driven by about 1% of customers, so spend CIs are wide.\n"
    "- No send costs in the data, so the 'never suppress' conclusion assumes sends are nearly free."
)
