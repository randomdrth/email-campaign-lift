-- Customer-grain fact table: assignment, pre-period attributes, segment buckets, 2-week outcomes.
select
    customer_id,
    arm,
    arm <> 'No E-Mail'                                   as is_emailed,
    recency,
    history_segment,
    history,
    mens,
    womens,
    zip_code,
    newbie,
    channel,
    case when recency <= 3 then '01-03' when recency <= 6 then '04-06'
         when recency <= 9 then '07-09' else '10-12' end as recency_bucket,
    case when history_segment like '1)%' then '1: $0-100'
         when history_segment like '2)%' then '2: $100-200'
         when history_segment like '3)%' then '3: $200-350'
         when history_segment like '4)%' then '4: $350-500'
         else '5: $500+' end                             as history_tier,
    case when mens = 1 and womens = 1 then 'Both'
         when mens = 1 then 'Mens only'
         when womens = 1 then 'Womens only'
         else 'Neither' end                              as purchase_category,
    case when newbie = 1 then 'New' else 'Existing' end  as newbie_label,
    visit,
    conversion,
    spend
from {{ ref('stg_hillstrom') }}
