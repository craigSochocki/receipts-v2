-- Each member's position on every roll call (bills remodel step 3, BILLS_MODEL.md): the swipe rule no longer
-- shapes this table; screens that show counted votes filter on roll_calls.swipe_kind at read time. The
-- position is read to four words; a word that is none of them stays null, which is a position only where the
-- filed value is not a position at all (a Speaker election prints a name):
-- assert_vote_positions_recognized blocks the build for a null position on any other roll call, naming the
-- wording, so a new wording is seen, never guessed. A position with no Bioguide ID is left out:
-- assert_vote_members_on_crosswalk blocks the build for any unless it is a member-elect never sworn in
-- (rules/seeds/members_never_sworn.csv), who has no record to show.
select
    positions.chamber,
    cast(positions.congress as bigint) as congress,
    cast(positions.session as bigint) as session,
    cast(positions.roll_number as bigint) as roll_number,
    positions.member_id,
    positions.bioguide_id,
    positions.party,
    positions.state,
    case
        when positions.position in ('Yea', 'Aye', 'Guilty') then 'yes'
        when positions.position in ('Nay', 'No', 'Not Guilty') then 'no'
        when positions.position like 'Present%' then 'present'
        when positions.position = 'Not Voting' then 'not_voting'
    end as position,
    positions.position as position_as_filed
from {{ ref('int_vote_positions') }} as positions
where positions.bioguide_id is not null
