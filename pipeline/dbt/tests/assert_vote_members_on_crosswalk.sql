-- Blocking: every member on a roll call must be on the congress-legislators crosswalk, or their vote can't
-- reach their record. Names the roll call and the ID as filed, so the gap can be found in the vote file.
select chamber, congress, session, roll_number, member_id
from {{ ref('int_vote_positions') }}
where bioguide_id is null
