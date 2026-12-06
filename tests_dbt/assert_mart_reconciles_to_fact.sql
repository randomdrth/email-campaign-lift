-- Every dimension's segment rows must add back to the overall row (no customers dropped or double counted).
with seg as (
    select dimension, arm, sum(n_treated) as n_t, sum(n_control) as n_c,
           sum(spend_incremental_total) as inc
    from {{ ref('mart_lift_by_segment') }}
    where dimension <> 'overall'
    group by 1, 2
),
ov as (
    select arm, n_treated as n_t, n_control as n_c from {{ ref('mart_lift_by_segment') }}
    where dimension = 'overall'
)
select seg.* from seg join ov using (arm)
where seg.n_t <> ov.n_t or seg.n_c <> ov.n_c
