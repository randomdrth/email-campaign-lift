-- Spend must be positive exactly when the customer converted.
select * from {{ ref('fct_campaign_outcomes') }}
where (spend > 0 and conversion = 0) or (conversion = 1 and spend <= 0) or spend < 0
