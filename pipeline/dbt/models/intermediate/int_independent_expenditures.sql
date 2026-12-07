-- Each spender's expenditures as last amended. An amendment refiles its whole report and names the filing it
-- amends (previous_file_number), so every filing traces back to the original report that starts its chain, and
-- only the latest filing in each chain counts. Transaction IDs restart in each new report, so they identify a row
-- only within its chain.
with recursive filings as (
    select distinct file_number, previous_file_number
    from {{ ref('stg_fec__independent_expenditures') }}
),

chains (file_number, original_file_number) as (
    select file_number, file_number
    from filings
    where previous_file_number is null
        or previous_file_number not in (select file_number from filings)
    union
    select filings.file_number, chains.original_file_number
    from filings
    inner join chains on filings.previous_file_number = chains.file_number
),

latest_filings as (
    select max(cast(file_number as bigint)) as file_number
    from chains
    group by original_file_number
)

select expenditures.*
from {{ ref('stg_fec__independent_expenditures') }} as expenditures
where cast(expenditures.file_number as bigint) in (select file_number from latest_filings)
