{#- Each donor's bloc: the bloc whose PACs got most of their PAC money this cycle. A donor whose PACs are all too
    small or too loosely linked to sit in a bloc is in Other PACs. -#}
{{ config(materialized='table') }}

with by_bloc as (
    select gifts.donor_key, blocs.bloc_number, any_value(blocs.bloc_name) as bloc_name,
        sum(gifts.amount_cents) as amount_cents
    from {{ ref('int_donor_pac_gifts') }} as gifts
    left join {{ ref('int_pac_blocs') }} as blocs using (pac_id)
    group by gifts.donor_key, blocs.bloc_number
)

select donor_key,
    coalesce(arg_max(bloc_name, amount_cents) filter (where bloc_number is not null), 'Other PACs') as bloc_name
from by_bloc
group by donor_key
