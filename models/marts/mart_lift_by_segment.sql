-- Reporting mart: lift of each email vs the no-email control, overall and by segment level.
-- Normal-approximation 95% CIs (unpooled SE). The Python analysis adds bootstrap CIs for spend
-- and multiple-testing correction; this table is what a dashboard or weekly report reads.
{% set dims = ['recency_bucket', 'history_tier', 'purchase_category', 'channel', 'newbie_label'] %}

with long as (
    select 'overall' as dimension, 'all' as level, arm, visit, conversion, spend
    from {{ ref('fct_campaign_outcomes') }}
    {% for d in dims %}
    union all
    select '{{ d }}', cast({{ d }} as varchar), arm, visit, conversion, spend
    from {{ ref('fct_campaign_outcomes') }}
    {% endfor %}
),

by_arm as (
    select
        dimension, level, arm,
        count(*)                    as n,
        avg(visit)                  as visit_rate,
        avg(conversion)             as conversion_rate,
        avg(spend)                  as spend_per_customer,
        var_samp(spend)             as spend_var
    from long
    group by 1, 2, 3
),

paired as (
    select
        t.dimension, t.level, t.arm,
        t.n as n_treated, c.n as n_control,
        t.visit_rate, c.visit_rate as visit_rate_control,
        t.conversion_rate, c.conversion_rate as conversion_rate_control,
        t.spend_per_customer, c.spend_per_customer as spend_per_customer_control,
        sqrt(t.visit_rate * (1 - t.visit_rate) / t.n + c.visit_rate * (1 - c.visit_rate) / c.n) as visit_se,
        sqrt(t.conversion_rate * (1 - t.conversion_rate) / t.n
             + c.conversion_rate * (1 - c.conversion_rate) / c.n)                                as conversion_se,
        sqrt(t.spend_var / t.n + c.spend_var / c.n)                                              as spend_se
    from by_arm t
    join by_arm c
      on t.dimension = c.dimension and t.level = c.level and c.arm = 'No E-Mail'
    where t.arm <> 'No E-Mail'
)

select
    dimension, level, arm, n_treated, n_control,
    {% for m, base in [('visit', 'visit_rate'), ('conversion', 'conversion_rate'), ('spend', 'spend_per_customer')] %}
    {{ base }}, {{ base }}_control,
    {{ base }} - {{ base }}_control                               as {{ m }}_lift,
    {{ base }} - {{ base }}_control - 1.959964 * {{ m }}_se       as {{ m }}_lift_lo,
    {{ base }} - {{ base }}_control + 1.959964 * {{ m }}_se       as {{ m }}_lift_hi,
    case when {{ base }}_control > 0 then {{ base }} / {{ base }}_control - 1 end as {{ m }}_rel_lift,
    ({{ base }} - {{ base }}_control) * n_treated                 as {{ m }}_incremental_total,
    {{ base }} * n_treated                                        as {{ m }}_naive_total{{ "," if not loop.last }}
    {% endfor %}
from paired
order by dimension, level, arm
