-- Statements on saved campaign pages that name a bill by its number (step 5 plan, Task 14): the ones a
-- promise finder reads first, since a specific promise names a bill and a side. Finding the number is a
-- published rule; whether the statement is a promise, which Congress's bill it means and which side it
-- takes are read later and go to the blind review queue. One row per statement and number named.
with named as (
    select
        statement_id,
        candidate_id,
        site,
        page_url,
        exact_text,
        page_sha256,
        saved_at,
        -- The character before must not be a letter or a dot, so "U.S. 2026" is not read as a Senate bill.
        unnest(regexp_extract_all(
            exact_text, '(?:^|[^.[:alnum:]])((?:H\.\s?R\.|H\.R|HR|S\.)\s?[0-9]{1,5})\b', 1
        )) as number_as_written
    from {{ ref('stg_live__campaign_statements') }}
)

select distinct
    statement_id,
    candidate_id,
    site,
    page_url,
    exact_text,
    page_sha256,
    saved_at,
    number_as_written,
    case when number_as_written like 'S%' then 's' else 'hr' end as bill_type,
    cast(regexp_extract(number_as_written, '([0-9]+)$', 1) as integer) as bill_number
from named
