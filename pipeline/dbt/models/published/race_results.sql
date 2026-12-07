-- Call the Map's House and Senate results, each candidate with the FEC candidate it matches.
-- candidate_id is null when the matcher found no sure match; race_results_unmatched_winners lists the winners.
select
    matches.race_id,
    matches.chamber,
    matches.state,
    matches.district,
    matches.ballot_name,
    matches.party,
    matches.votes,
    cast(matches.share_pct as decimal(5, 2)) as share_pct,
    matches.outcome,
    matches.status,
    matches.reason,
    cast(nullif(races.called_utc, '') as timestamp) as called_utc,
    matches.candidate_id,
    matches.match_route,
    races.source,
    races.source_url
from {{ ref('int_result_matches') }} as matches
join {{ ref('stg_callthemap__races') }} as races using (race_id, ballot_name)
