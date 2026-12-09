-- Each member's position on each roll call the swipe rule counts (rules/models/votes/roll_call_kinds.sql). Other
-- roll calls are left out: a Speaker election prints a name as the position. The position is read to four words;
-- a word that is none of them stays null and fails the build's not_null check, so a new wording is seen, never
-- guessed. A position with no Bioguide ID is left out: assert_vote_members_on_crosswalk blocks the build for any
-- unless it is a member-elect never sworn in (rules/seeds/members_never_sworn.csv), who has no record to show.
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
inner join {{ ref('roll_call_kinds') }} as kinds using (chamber, congress, session, roll_number)
where kinds.swipe_kind is not null and positions.bioguide_id is not null
