-- Publish-blocking check 3: a donor sits in two blocs only when that pair of blocs is listed,
-- with a reason, in rules/seeds/bloc_overlaps_allowed.csv.
with donor_bloc_pairs as (
    select
        first.donor_committee_id,
        least(first.bloc, second.bloc) as bloc_a,
        greatest(first.bloc, second.bloc) as bloc_b
    from {{ ref('donor_blocs') }} as first
    inner join {{ ref('donor_blocs') }} as second
        on first.donor_committee_id = second.donor_committee_id
        and first.bloc < second.bloc
)

select pairs.*
from donor_bloc_pairs as pairs
left join {{ ref('bloc_overlaps_allowed') }} as allowed
    on allowed.bloc_a = pairs.bloc_a and allowed.bloc_b = pairs.bloc_b
    or allowed.bloc_a = pairs.bloc_b and allowed.bloc_b = pairs.bloc_a
where allowed.bloc_a is null
