-- Winners in Call the Map's file that no FEC candidate matched: their money can't be shown yet.
select race_id, ballot_name, party, status
from {{ ref('race_results') }}
where outcome = 'won' and candidate_id is null
