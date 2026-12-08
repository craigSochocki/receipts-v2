-- Every member's position on each roll call fetched, both chambers, joined to their Bioguide ID through the
-- congress-legislators crosswalk: the House files carry the Bioguide ID, the Senate files the Senate's LIS ID.
-- Never by name. A position whose ID the crosswalk lacks keeps a null bioguide_id, and a blocking check names it.
with crosswalk as (
    select distinct bioguide_id, lis_id from {{ ref('stg_legislators__terms') }}
),

positions as (
    select chamber, congress, session, roll_number, member_id, party, state, position
    from {{ ref('stg_house__positions') }}
    union all
    select chamber, congress, session, roll_number, member_id, party, state, position
    from {{ ref('stg_senate__positions') }}
)

select
    positions.*,
    coalesce(house_members.bioguide_id, senators.bioguide_id) as bioguide_id
from positions
left join crosswalk as house_members
    on positions.chamber = 'H' and positions.member_id = house_members.bioguide_id
left join crosswalk as senators
    on positions.chamber = 'S' and positions.member_id = senators.lis_id
