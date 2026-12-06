-- Sample ratio mismatch: arms were designed as equal thirds. Fail if the chi-square statistic
-- exceeds 13.82 (df = 2, p < 0.001), which would mean assignment or logging is broken.
with counts as (
    select arm, count(*) as n from {{ ref('fct_campaign_outcomes') }} group by arm
),
stat as (
    select sum(power(n - expected, 2) / expected) as chi2, count(*) as k
    from counts, (select count(*) / 3.0 as expected from {{ ref('fct_campaign_outcomes') }})
)
select * from stat where chi2 > 13.82 or k <> 3
