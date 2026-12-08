-- Lists amendment votes whose amendment Congress.gov's records didn't name, in the nightly log. Never blocks:
-- the vote still counts, and its card falls back to what the vote file prints.
{{ config(severity = 'warn') }}
select congress, bill_type, bill_number, vote_chamber, vote_amendment
from {{ ref('stg_congressgov__amendments') }}
where amendment_number is null
