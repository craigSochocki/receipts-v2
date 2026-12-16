{#- Voteview's member scores, one row per member per chamber per Congress, this Congress and the last (ideology.voteview).
    nominate_dim1 is DW-NOMINATE's first dimension: -1 is the far left of Congress, +1 the far right. Party codes are
    Voteview's own: 100 Democrat, 200 Republican, anything else another party or an independent. -#}
select
    cast(congress as integer) as congress,
    chamber,
    nullif(bioguide_id, '') as bioguide_id,
    bioname,
    state_abbrev as state,
    cast(party_code as integer) as party_code,
    case cast(party_code as integer) when 100 then 'DEM' when 200 then 'REP' else 'OTHER' end as party,
    cast(nullif(nominate_dim1, '') as double) as nominate_dim1,
    'voteview' as source_file
from read_csv(
    '{{ env_var("RECEIPTS_RAW_DIR") }}/{{ var("cycle") }}/voteview/HS*_members.csv',
    header = true,
    all_varchar = true,
    union_by_name = true
)
where chamber in ('House', 'Senate')
