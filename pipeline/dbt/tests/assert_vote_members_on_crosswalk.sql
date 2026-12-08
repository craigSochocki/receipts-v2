-- Blocking: every member on a roll call must be on the congress-legislators crosswalk, or their vote can't
-- reach their record. Names the roll call and the ID as filed, so the gap can be found in the vote file.
-- A member-elect who died before being sworn in can sit on a first roll call as Not Voting without ever having
-- served; each one is listed by name and reason in rules/seeds/members_never_sworn.csv.
select chamber, congress, session, roll_number, member_id
from {{ ref('int_vote_positions') }}
where bioguide_id is null
    and not (
        position = 'Not Voting'
        and member_id in (select bioguide_id from {{ ref('members_never_sworn') }})
    )
