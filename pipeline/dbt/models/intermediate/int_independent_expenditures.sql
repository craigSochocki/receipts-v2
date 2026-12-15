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
),

current_rows as (
    select expenditures.*
    from {{ ref('stg_fec__independent_expenditures') }} as expenditures
    where cast(expenditures.file_number as bigint) in (select file_number from latest_filings)
),

-- A row that names no candidate ID is placed when exactly one of this cycle's House or Senate candidates runs in
-- the race the spender filed (office, state, and district for the House) under the same last name, with the same
-- first initial when both names give one. Anything less sure stays unplaced and is listed in
-- outside_spending_unplaced.
candidate_last_names as (
    select
        candidate_id,
        office,
        office_state,
        try_cast(district as integer) as district,
        regexp_replace(upper(split_part(name, ',', 1)), '[^A-Z]', '', 'g') as last_name,
        nullif(left(regexp_replace(upper(split_part(name, ',', 2)), '[^A-Z]', '', 'g'), 1), '') as first_initial
    from {{ ref('stg_fec__candidates') }}
    where office in ('H', 'S')
),

unnamed as (
    select
        file_number,
        transaction_id,
        target_office,
        target_state,
        try_cast(target_district as integer) as target_district,
        regexp_replace(
            upper(
                case
                    when contains(target_name, ',') then split_part(target_name, ',', 1)
                    else regexp_extract(target_name, '(\S+)$')
                end
            ),
            '[^A-Z]', '', 'g'
        ) as target_last_name,
        nullif(
            left(
                regexp_replace(
                    upper(
                        case
                            when contains(target_name, ',') then split_part(target_name, ',', 2)
                            when contains(trim(target_name), ' ') then split_part(trim(target_name), ' ', 1)
                        end
                    ),
                    '[^A-Z]', '', 'g'
                ),
                1
            ),
            ''
        ) as target_first_initial
    from current_rows
    where candidate_id is null and target_office in ('H', 'S') and target_name is not null
),

placements as (
    select unnamed.file_number, unnamed.transaction_id, min(candidates.candidate_id) as candidate_id
    from unnamed
    inner join candidate_last_names as candidates
        on candidates.office = unnamed.target_office
        and candidates.office_state = unnamed.target_state
        and (unnamed.target_office = 'S' or candidates.district = unnamed.target_district)
        and candidates.last_name = unnamed.target_last_name
        and unnamed.target_last_name <> ''
        and (
            candidates.first_initial is null
            or unnamed.target_first_initial is null
            or candidates.first_initial = unnamed.target_first_initial
        )
    group by unnamed.file_number, unnamed.transaction_id
    having count(distinct candidates.candidate_id) = 1
)

select
    current_rows.* exclude (candidate_id),
    coalesce(current_rows.candidate_id, placements.candidate_id) as candidate_id,
    case
        when current_rows.candidate_id is not null then 'filed'
        when placements.candidate_id is not null then 'name and race'
    end as candidate_matched_by
from current_rows
left join placements
    on placements.file_number = current_rows.file_number
    and placements.transaction_id = current_rows.transaction_id
