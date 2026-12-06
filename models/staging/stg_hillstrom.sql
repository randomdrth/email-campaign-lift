-- One row per customer from the raw MineThatData file. Types, names, and bucket definitions live here only.
-- The raw file has no customer key; row order is preserved on read, so row_number() is stable for a given file.
with raw as (
    select * from read_csv_auto('{{ env_var("HILLSTROM_CSV", "data/hillstrom.csv") }}', header = true)
)
select
    row_number() over ()                       as customer_id,
    cast(segment as varchar)                   as arm,
    cast(recency as integer)                   as recency,
    cast(history_segment as varchar)           as history_segment,
    cast(history as double)                    as history,
    cast(mens as integer)                      as mens,
    cast(womens as integer)                    as womens,
    cast(zip_code as varchar)                  as zip_code,
    cast(newbie as integer)                    as newbie,
    cast(channel as varchar)                   as channel,
    cast(visit as integer)                     as visit,
    cast(conversion as integer)                as conversion,
    cast(spend as double)                      as spend
from raw
