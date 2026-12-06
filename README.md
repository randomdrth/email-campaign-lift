# Email Campaign Lift: Naive vs Incremental Impact

**Readout for Lifecycle Marketing.** Randomized email test, 64,000 customers, 2-week outcome window ([Hillstrom MineThatData](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html)). Customers were split evenly into Mens email, Womens email, and no email.

## Headline

**Email drove $25.5K of incremental revenue, not the $53.3K that naive reporting credits. The best send policy is the simple one: Mens email to everyone, and never the Womens email to customers who only buy mens items.**

## 1. Naive reporting roughly doubles email's credit

Naive attribution counts every visit, order, and dollar from emailed customers. Incremental attribution subtracts what the randomized no-email group did anyway.

![Naive vs incremental](charts/1_naive_vs_incremental.png)

| | Naive credit | Incremental (95% CI) | Naive overstates by |
|---|---|---|---|
| Mens email, revenue | $30,312 | $16,403 ($10,216 to $22,211) | 1.8x |
| Womens email, revenue | $23,038 | $9,077 ($3,294 to $14,658) | 2.5x |
| Both emails, revenue | $53,350 | $25,480 ($15,897 to $34,577) | 2.1x |
| Both emails, site visits | 7,132 | 2,599 (2,367 to 2,832) | 2.7x |

Visits are the most inflated: most emailed customers who visited would have visited without the email.

## 2. Both emails work; Mens works better

Lift vs the no-email group (control: 10.6% visit, 0.57% conversion, $0.65 spend per customer).

| | Visit rate | Conversion rate | Spend per customer |
|---|---|---|---|
| Mens email | +7.7pp (+72%) | +0.68pp (+119%) | +$0.77 ($0.48 to $1.04) |
| Womens email | +4.5pp (+43%) | +0.31pp (+54%) | +$0.42 ($0.15 to $0.69) |

All six lifts have p < 0.002. Per 1,000 customers emailed, the Mens email adds about 77 visits, 7 orders, and $770 in revenue.

## 3. Lift is broad, with one real exception

Visit lift is positive in every segment for both emails (34 of 34 segment-by-email tests significant after BH-FDR correction; spend lift: 22 of 34). But "significant in every segment" only says email works everywhere. To check whether lift actually **differs** between segments, I ran interaction tests. One dimension clears correction: prior purchase category.

![Visit lift by segment](charts/3_segment_lift_visit.png)

- **Womens email to mens-only buyers: +1.1pp visits** (CI 0.2 to 2.0), vs +6.9pp from the Mens email. No detectable effect on their conversion or spend.
- **Womens-only buyers respond the same to either email** (+7.4pp vs +7.1pp visits, $0.63 vs $0.62 spend).
- **Customers who bought both categories respond most to the Mens email** (+13.4pp visits, +$1.83 spend).
- **Recency, spend tier, channel, and new vs existing customer** show no lift differences after correction.

## 4. Targeting recommendation: do not over-segment

I compared four policies. Each targeted policy picks Mens, Womens, or no email for 12 cells (purchase category x recency). To avoid grading a policy on the data that built it, each policy was learned on a random half of customers and scored on the other half, repeated over 200 splits.

![Policy value](charts/4_policy_value.png)

| Policy (out of sample) | Incremental $ per 1,000 sends | Beats blanket Mens |
|---|---|---|
| Blanket Mens email | $746 | - |
| Targeted, chosen on spend | $740 | 56% of splits |
| Targeted, chosen on visits | $716 | 28% of splits |
| Blanket Womens email | $403 | 2.5% of splits |

Cell-level targeting does not beat a blanket Mens send. It picks up noise: with orders at about 1% of customers, cell-level spend estimates are too unstable to act on.

**Recommendation:**
1. Send the Mens email to everyone.
2. Never send the Womens email to mens-only buyers.
3. For womens-only buyers either email works, so creative can rotate there without losing lift.
4. Do not suppress any segment: the Mens email lifts visits significantly in every segment tested.

## 5. Next test: keep a 10% holdout

![Holdout power](charts/5_power_mde.png)

- **Design:** Mens email to everyone, with a persistent 10% no-email holdout (6,400 of 64,000).
- **Sensitivity:** at 80% power and alpha 0.05, this detects a conversion lift of 0.29pp, under half the lift observed here. A future send may be weaker than this one, so the test is sized for half. Resampling real customers at this split gives 84% power for the half-size lift.
- **Cost:** about $4.9K of revenue not earned from held-out customers over the 2-week window, at the observed lift.
- **At scale:** the holdout needed is about 4,000 customers regardless of list size. On a 1M-customer list that is 0.4%.

### Does pre-period adjustment shrink the holdout? Not with this data.

I tested two variance-reduction estimators: CUPED on prior-year spend, and a regression adjustment (Lin 2013, all pre-period covariates, robust SEs).

| Mens email | Variance reduction, CUPED | Variance reduction, regression |
|---|---|---|
| Visits | 0.4% | 3.0% |
| Conversion | 0.1% | 0.2% |
| Spend | 0.04% | 0.6% |

- **Why so small:** CUPED cuts variance by the squared correlation between the covariate and the outcome. Prior-year spend correlates only 0.02 to 0.07 with 2-week outcomes, so there is little to remove.
- **Effect on the holdout:** for the conversion test, the holdout needed goes from about 4,300 to 4,290 customers. The 10% recommendation stands.
- **Robustness:** adjusted lift estimates match the unadjusted ones to within 1%, so the readout above does not depend on the estimator.
- **What would help:** a pre-period version of the same metric, such as site visits or orders in the 4 weeks before the send. Halving the holdout needs a covariate with correlation of about 0.71 with the outcome. This dataset does not record that history.

## What I did not do, and why

- **Uplift model and Qini curve (planned as Tier 3).** Skipped on purpose. The interaction tests found one real heterogeneity dimension, and the simple cell policy already failed to beat blanket send out of sample. A customer-level uplift model would mostly fit noise here.
- **Send costs and unsubscribes.** Not in the data. With a real cost per send or unsubscribe rate, the "never suppress" conclusion should be re-checked.

---

## Methods

| Step | Approach |
|---|---|
| Validation | Row count, nulls, allowed values, spend > 0 only when converted, sample ratio mismatch (chi-square, 3 arms, p = 0.90) |
| Balance | Covariate means by arm, standardized mean differences (max abs 0.014), chi-square / ANOVA across arms |
| Binary outcomes | Difference in proportions with Wald 95% CI; relative lift via log-ratio delta method |
| Spend | Percentile bootstrap (2,000 resamples) for absolute and relative lift; Welch t-test p-value |
| Segments | 5 dimensions, 17 levels, 2 emails: 34 tests per metric. Benjamini-Hochberg FDR within each metric (Holm also reported) |
| Heterogeneity | OLS `outcome ~ treated * segment`, HC1 robust SEs, Wald test on interaction terms, BH across all 30 tests |
| Policy | Per-cell argmax of estimated lift, 50/50 split stratified by arm, 200 repeats; value scored on the held-out half (valid because assignment is randomized with equal probability) |
| Variance reduction | CUPED (theta pooled across arms, X = prior-year spend) and Lin regression adjustment with centered covariates and treatment interactions, HC1 SEs; reduction = 1 - (SE_adj / SE_unadj)^2 |
| Power | Analytic MDE for two proportions (unpooled variance) across holdout shares; simulation check by resampling observed customers |

## Pipeline

```
data/hillstrom.csv (raw, gitignored)
  -> dbt: stg_hillstrom -> fct_campaign_outcomes -> mart_lift_by_segment   (25 data tests)
  -> analysis/tier1.py        validation, balance, lift, naive vs incremental, segments, policy
  -> analysis/tier2_power.py  holdout sizing
  -> analysis/variance_reduction.py  CUPED and regression adjustment
  -> analysis/charts.py       charts/
  -> app/                     Streamlit dashboard over the same output tables
```

Segment definitions live only in dbt. Python reads the fact table, so the mart and the analysis cannot drift apart (a test checks they agree).

**dbt data tests** include: unique customer keys, allowed values on every flag, spend > 0 if and only if converted, no sample ratio mismatch (fails the build if chi-square > 13.82, p < 0.001), and segment rows reconciling to the overall total.

### Reproduce

```bash
uv sync
# download the raw file (plain http; the site's https certificate is invalid)
curl -o data/hillstrom.csv http://www.minethatdata.com/Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv
make all     # dbt build + analysis + charts
make test    # pytest: pipeline tests on synthetic data + Streamlit app tests
make app     # interactive dashboard at localhost:8501
```

All analysis tables are in `analysis/output/`. Random seeds are fixed.

### Layout

```
models/        dbt staging and marts (+ schema tests)
tests_dbt/     dbt singular and generic tests
analysis/      Python analysis; output/ holds result tables
charts/        README charts
app/           Streamlit dashboard (reads analysis/output only; own requirements.txt for deployment)
tests/         pytest, synthetic data generator
```

### Limitations

- One campaign, 2008 retail apparel, 2-week window. Long-run effects (fatigue, unsubscribes, later purchases) are not measured.
- Spend is heavy-tailed and driven by about 1% of customers, so spend CIs are wide. Visit and conversion results are more precise.
- The raw file has no customer key; `customer_id` is the row order of the file.
