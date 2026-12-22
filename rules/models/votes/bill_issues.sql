-- The issue dial each rated bill answers to (VERDICT.md, "The dials"): one of health, guns, immigration, economy or
-- democracy, or null when no dial covers it and it counts at weight 1. One bill, one dial.
--
-- Guns comes first, from the word list below, because the Congressional Research Service's policy areas have no guns
-- category (Craig, Dec 22, 2026). It reads the bill's titles and the summary's first sentence, which are what the
-- visitor's card shows. The full summary is left out: a long defense or budget bill can mention ammunition in one
-- section without being about guns. Words match whole, in any letter case.
-- Every other bill goes by its one CRS policy area. An area listed under no dial stays null.
with words as (
    select unnest([
        'gun', 'guns', 'handgun', 'handguns', 'shotgun', 'shotguns', 'machinegun', 'machineguns', 'firearm', 'firearms',
        'ammunition', 'rifle', 'rifles', 'pistol', 'pistols', 'silencer', 'silencers', 'concealed carry',
        'second amendment', '2nd amendment'
    ]) as word
),

areas as (
    select * from (values
        ('Health', 'health'),
        ('Immigration', 'immigration'),
        ('Taxation', 'economy'),
        ('Economics and Public Finance', 'economy'),
        ('Finance and Financial Sector', 'economy'),
        ('Commerce', 'economy'),
        ('Labor and Employment', 'economy'),
        ('Foreign Trade and International Finance', 'economy'),
        ('Government Operations and Politics', 'democracy'),
        ('Congress', 'democracy'),
        ('Civil Rights and Liberties, Minority Issues', 'democracy'),
        ('Law', 'democracy')
    ) as listed(policy_area, issue)
),

gun_bills as (
    select distinct details.bill_key
    from {{ ref('bill_details') }} as details
    inner join words on regexp_matches(
        concat_ws(' ', details.title, details.short_title, details.summary_first_sentence),
        '\b' || words.word || '\b', 'i'
    )
)

select
    details.bill_key,
    details.policy_area,
    case when gun_bills.bill_key is not null then 'guns' else areas.issue end as issue
from {{ ref('bill_details') }} as details
left join gun_bills using (bill_key)
left join areas using (policy_area)
