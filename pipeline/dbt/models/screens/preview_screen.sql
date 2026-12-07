-- preview.json, shaped like model.screens.PreviewScreen: a hidden page for Craig to check the incoming
-- Congress step as it is built. Results are Call the Map's as published, before any hand call.
with races as (
    select
        race_id,
        case office when 'House' then 'H' else 'S' end as chamber,
        any_value(title) as title,
        any_value(status) as status,
        nullif(any_value(reason), '') as reason,
        any_value(ballot_name) filter (where outcome = 'won') as winner,
        any_value(party) filter (where outcome = 'won') as party
    from {{ ref('stg_callthemap__races') }}
    where office in ('House', 'Senate')
    group by race_id, office
),

race_counts as (
    select list({
        'chamber': chamber, 'races': races, 'decided': decided, 'still_open': races - decided
    } order by chamber) as race_counts
    from (
        select chamber, count(*) as races, count(*) filter (where winner is not null) as decided
        from races
        group by chamber
    )
),

race_lines as (
    select list({
        'race_id': race_id, 'chamber': chamber, 'title': title, 'status': status, 'reason': reason,
        'winner': winner, 'party': party
    } order by chamber desc, race_id) as races
    from races
),

roster as (
    select list({'chamber': chamber, 'party': party, 'members': members} order by chamber, members desc, party)
        as roster
    from (
        select chamber, party, count(*) as members
        from {{ ref('stg_legislators__terms') }}
        where term_start <= current_date and term_end > current_date
        group by chamber, party
    )
),

-- PAC types are the committee types the corporate PAC rule reads: N, Q, V and W. Party committees and other
-- candidates' committees are left out of pac_cents.
pac_gifts as (
    select
        contributions.candidate_id,
        cast(sum(contributions.amount_cents) as bigint) as pac_cents,
        cast(sum(contributions.amount_cents) filter (where blocs.bloc is not null) as bigint) as corporate_pac_cents
    from {{ ref('contributions') }} as contributions
    inner join {{ ref('stg_fec__committees') }} as donors
        on donors.committee_id = contributions.donor_committee_id and {{ current_cycle('donors') }}
    left join {{ ref('donor_blocs') }} as blocs
        on blocs.donor_committee_id = contributions.donor_committee_id and blocs.bloc = 'corporate_pac'
    where contributions.donor_kind = 'committee'
        and not contributions.is_memo
        and contributions.office = 'S'
        and donors.committee_type in (
            select code from {{ ref('corporate_pac_codes') }} where field = 'committee_type'
        )
    group by contributions.candidate_id
),

senators_serving as (
    select distinct terms.party, unnest(terms.fec_candidate_ids) as candidate_id
    from {{ ref('stg_legislators__terms') }} as terms
    where terms.chamber = 'S' and terms.term_start <= current_date and terms.term_end > current_date
),

senator_money as (
    select
        candidates.candidate_id,
        candidates.display_name,
        candidates.state,
        serving.party,
        -- Null only when neither kind of gift is filed, as on the member page.
        case
            when totals.individual_itemized_cents is null and totals.committee_contributions_cents is null then null
            else coalesce(totals.individual_itemized_cents, 0) + coalesce(totals.committee_contributions_cents, 0)
        end as raised_cents,
        coalesce(pac_gifts.pac_cents, 0) as pac_cents,
        coalesce(pac_gifts.corporate_pac_cents, 0) as corporate_pac_cents,
        totals.rows_thru
    from senators_serving as serving
    inner join {{ ref('candidates') }} as candidates using (candidate_id)
    left join {{ ref('candidate_totals') }} as totals using (candidate_id)
    left join pac_gifts using (candidate_id)
    where candidates.office = 'S'
),

senators as (
    select list({
        'candidate_id': candidate_id, 'display_name': display_name, 'state': state, 'party': party,
        'raised_cents': raised_cents, 'pac_cents': pac_cents, 'corporate_pac_cents': corporate_pac_cents
    } order by pac_cents / nullif(raised_cents, 0) desc nulls last, raised_cents desc nulls last, candidate_id)
        as senators,
        max(rows_thru) as filed_thru
    from senator_money
)

select
    'preview.json' as path,
    to_json({
        'schema': 'preview/1',
        'filed_thru': senators.filed_thru,
        'race_counts': coalesce(race_counts.race_counts, []),
        'races': coalesce(race_lines.races, []),
        'roster': coalesce(roster.roster, []),
        'roster_as_of': current_date,
        'senators': coalesce(senators.senators, [])
    }) as body
from race_counts, race_lines, roster, senators
