{#- Call the Map's general election results: one row per candidate per race, every office, as published. -#}
select
    race_id,
    state,
    office,
    title,
    status,
    outcome,
    reason,
    candidate as ballot_name,
    party,
    votes,
    share_pct,
    total_votes,
    called_utc,
    count_updated_utc,
    source,
    source_url,
    'callthemap' as source_file
from {{ raw_fec_csv('callthemap', 'races.csv') }}
