-- Warn only: a purchase without a recorded site visit is possible (phone orders), but worth knowing.
{{ config(severity = 'warn') }}
select * from {{ ref('fct_campaign_outcomes') }} where conversion = 1 and visit = 0
