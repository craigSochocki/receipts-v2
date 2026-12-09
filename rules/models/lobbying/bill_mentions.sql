-- Which filings name which bills (votes plan choice 7, Craig: "Numbers plus exact short titles"). Every match shows the
-- rule that made it, number or short_title, so a wrong one can be disputed. Each filing is read in the Congress its
-- year falls in (2025 and 2026 are the 119th; a Congress starts in the odd year).
--
-- number: a printed bill number in an activity's description ("H.R. 1234", "H. R. 1234", "HR1234", "S. 56",
--   "H.J.Res. 7"), read to a bill key like roll_call_kinds does. A bare S counts only when capital, and not after a
--   dot or a letter, so "U.S. 2025" is not S. 2025. A list ("H.R. 1 and 2") yields only its first number.
-- short_title: the bill's exact short title, up to case and punctuation, whole words, three words at least.
--
-- Only bills the vote record holds (stg_govinfo__bills) are kept: a mention of any other bill has no vote to rank.
-- Overrides for a wrong or missed match are not built yet.
with activities as (
    select
        filing_uuid,
        description,
        (filing_year - 1789) // 2 + 1 as congress,
        ' ' || trim(regexp_replace(lower(description), '[^a-z0-9]+', ' ', 'g')) || ' ' as spoken
    from {{ ref('stg_lda__activities') }}
    where description is not null
),

known as (
    select
        congress::varchar || '-' || bill_type || '-' || bill_number::varchar as bill_key,
        congress,
        ' ' || trim(regexp_replace(lower(short_title), '[^a-z0-9]+', ' ', 'g')) || ' ' as spoken_title,
        array_length(string_split(trim(regexp_replace(lower(short_title), '[^a-z0-9]+', ' ', 'g')), ' ')) as words
    from {{ ref('stg_govinfo__bills') }}
),

printed as (
    select distinct filing_uuid, congress, printed
    from (
        select
            filing_uuid,
            congress,
            unnest(regexp_extract_all(
                description,
                '(?:^|[^A-Za-z0-9.])((?i:H\.?\s?CON\.?\s?RES|H\.?\s?J\.?\s?RES|H\.?\s?RES|H\.?\s?R|S\.?\s?CON\.?\s?RES|S\.?\s?J\.?\s?RES|S\.?\s?RES)|S)\.?\s?[0-9]{1,5}\b',
                0
            )) as printed
        from activities
    )
),

by_number as (
    select distinct filing_uuid, {{ bill_key('congress', "regexp_replace(printed, '^[^A-Za-z]', '')") }} as bill_key
    from printed
),

by_title as (
    select distinct activities.filing_uuid, known.bill_key
    from activities
    inner join known
        on activities.congress = known.congress
        and known.words >= 3
        and contains(activities.spoken, known.spoken_title)
),

found as (
    select filing_uuid, bill_key, 'number' as matched_by
    from by_number
    where bill_key in (select bill_key from known)
    union all
    select filing_uuid, bill_key, 'short_title' as matched_by
    from by_title
    where (filing_uuid, bill_key) not in (select (filing_uuid, bill_key) from by_number)
)

select filing_uuid, bill_key, matched_by from found
