{#- Pairs of PACs that share donors, for fec.donor_blocs. A PAC needs 50 donors to count; a donor counts toward
    links if they gave to 2 to 40 counted PACs (one gives no link, more than 40 reads as a bulk giver); a link
    needs 10 shared donors. -#}
{{ config(materialized='table') }}

with pacs as (
    select pac_id, count(*) as donors from {{ ref('int_donor_pac_gifts') }}
    group by pac_id having count(*) >= 50
),

counted as (
    select gifts.donor_key, gifts.pac_id
    from {{ ref('int_donor_pac_gifts') }} as gifts
    inner join pacs using (pac_id)
    qualify count(*) over (partition by gifts.donor_key) between 2 and 40
)

select a.pac_id as pac_a, b.pac_id as pac_b, count(*) as shared_donors, pacs_a.donors as donors_a,
    pacs_b.donors as donors_b
from counted as a
inner join counted as b on b.donor_key = a.donor_key and a.pac_id < b.pac_id
inner join pacs as pacs_a on pacs_a.pac_id = a.pac_id
inner join pacs as pacs_b on pacs_b.pac_id = b.pac_id
group by a.pac_id, b.pac_id, pacs_a.donors, pacs_b.donors
having count(*) >= 10
