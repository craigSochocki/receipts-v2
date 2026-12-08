-- The House's weekly floor schedule as posted, each item with the saved copy it was read from.
select
    'H' as chamber,
    cast(congress as bigint) as congress,
    week_date,
    item_id,
    category,
    legis_num,
    bill_key,
    floor_text,
    added_at,
    removed_at,
    source_url,
    saved_sha256
from {{ ref('stg_house__floor_schedule') }}
