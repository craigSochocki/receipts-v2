{#- Craig's clean rule (Congress plan choices 3 to 7), two marks per member per Congress:
    Clean reads the current term, from the election that won it; Career Clean reads every FEC cycle loaded.
    A mark breaks on any dollar kept from a corporate PAC or AIPAC (its checks and the earmarks it passes on),
    and on outside spending for the member or against their strongest opponent, by anyone but a party committee.
    A gift the member's committee refunded in full is excused. Party spending shows and never counts. -#}
{%- set rule -%}
Not clean if the member kept any money from a corporate PAC or AIPAC, including AIPAC earmarks, or if anyone but a party committee spent money for them or against their strongest opponent. A gift refunded in full doesn't count; party spending is shown but doesn't count.
{%- endset -%}
{%- set current_cycle = var('cycle') -%}
with seats_held as (
    select seats.*, {{ as_of() }} as today
    from {{ ref('seats') }} as seats
    where seats.candidate_id is not null
),

roster_terms as (
    select
        seats_held.congress,
        seats_held.candidate_id,
        terms.fec_candidate_ids,
        terms.term_start
    from seats_held
    join {{ ref('stg_legislators__terms') }} as terms
        on terms.bioguide_id = seats_held.bioguide_id
        and terms.chamber = seats_held.chamber
        and terms.state = seats_held.state
        and terms.term_start <= case seats_held.congress
            when 119 then least(seats_held.today, date '2027-01-02') else seats_held.today end
    where seats_held.basis in ('sworn', 'carried_over')
    qualify row_number() over (partition by seats_held.congress, seats_held.candidate_id order by terms.term_start desc) = 1
),

members as (
    -- A term's money starts with the election that won it, held in the even year it starts or the year before.
    -- A winner not yet sworn in was elected this cycle.
    select
        seats_held.congress,
        seats_held.candidate_id,
        coalesce(
            (select list(distinct fec_id) from (
                select unnest(terms.fec_candidate_ids) as fec_id
                from {{ ref('stg_legislators__terms') }} as terms
                where terms.bioguide_id = seats_held.bioguide_id
            )),
            [seats_held.candidate_id]
        ) as fec_ids,
        coalesce(
            year(roster_terms.term_start) - year(roster_terms.term_start) % 2, {{ current_cycle }}
        ) as first_cycle
    from seats_held
    left join roster_terms using (congress, candidate_id)
),

windows as (
    select congress, candidate_id, 'current' as mark_kind, (first_cycle - 1) || '-' || {{ current_cycle }} as years,
        first_cycle, unnest(fec_ids) as fec_id
    from members
    union all
    select congress, candidate_id, 'career', 'career', 0, unnest(fec_ids)
    from members
),

committee_candidates as (
    -- Which candidate a campaign committee raised for, cycle by cycle.
    select distinct committee_id, candidate_id, cycle
    from {{ ref('stg_fec__committees') }}
    where candidate_id is not null and committee_type in ('H', 'S', 'P')
    union
    select committee_id, candidate_id, cycle
    from {{ ref('stg_fec__linkages') }}
    where designation <> 'J'
),

tracked_committees as (
    select committee_id, key from {{ ref('named_committees') }} where key in ('aipac', 'udp')
),

donor_blocs as (
    -- A donor's bloc by its latest committee filing. AIPAC is named; a corporate PAC is any PAC a
    -- corporation sponsors, read from the same codes as the corporate PAC bloc rule.
    select committee_id, 'aipac' as bloc from tracked_committees where key = 'aipac'
    union all
    select committee_id, 'corporate_pac'
    from (
        select * from {{ ref('stg_fec__committees') }}
        qualify row_number() over (partition by committee_id order by cycle desc) = 1
    ) as latest
    where committee_type in (select code from {{ ref('corporate_pac_codes') }} where field = 'committee_type')
        and organization_type in (select code from {{ ref('corporate_pac_codes') }} where field = 'organization_type')
        and committee_id not in (select committee_id from tracked_committees)
),

pac_gifts as (
    -- Checks and in-kind gifts (24K, 24Z) as the PAC filed them. A negative row is the PAC recording the
    -- money coming back. Earmarks a conduit passed on are the donors' money, not the conduit's, and are left out.
    select 'pas2' as source_file, source_id, candidate_id as fec_id, cycle, committee_id as donor_committee_id,
        amount_cents
    from {{ ref('stg_fec__committee_contributions') }}
    where transaction_type in ('24K', '24Z')
        and not is_memo
        and coalesce(memo_text, '') not ilike '%earmark%'
),

aipac_earmarks as (
    -- Gifts AIPAC passed on, as the member's committee filed them (15E naming AIPAC).
    select 'indiv' as source_file, earmarks.source_id, committee_candidates.candidate_id as fec_id, earmarks.cycle,
        earmarks.other_id as donor_committee_id, earmarks.amount_cents
    from {{ ref('stg_fec__individual_contributions') }} as earmarks
    join committee_candidates using (committee_id, cycle)
    where earmarks.transaction_type = '15E'
        and earmarks.other_id in (select committee_id from tracked_committees where key = 'aipac')
),

refunds_sent as (
    -- The member's committee sending money back to a PAC (22Z). A negative row voids an earlier refund.
    select 'oth' as source_file, refunds.source_id, committee_candidates.candidate_id as fec_id, refunds.cycle,
        refunds.refunded_committee_id as donor_committee_id, refunds.amount_cents
    from {{ ref('stg_fec__committee_refunds') }} as refunds
    join committee_candidates using (committee_id, cycle)
    where refunds.refunded_committee_id is not null
),

donor_money as (
    select *,
        greatest(amount_cents, 0) as gift_cents,
        greatest(-amount_cents, 0) as returned_by_donor_cents,
        0 as refunded_by_member_cents
    from (select * from pac_gifts union all select * from aipac_earmarks)
    union all
    select *, 0, 0, amount_cents
    from refunds_sent
),

member_money as (
    -- A committee tied to two of a member's FEC IDs would bring its rows twice; each filed row counts once.
    select members_ids.congress, members_ids.candidate_id, donor_money.*
    from (select distinct congress, candidate_id, fec_id from windows) as members_ids
    join donor_money on donor_money.fec_id = members_ids.fec_id
    qualify row_number() over (
        partition by members_ids.congress, members_ids.candidate_id, donor_money.source_file, donor_money.source_id
    ) = 1
),

per_donor_cycle as (
    -- Both sides often file the same refund, so the larger of the two counts, never their sum.
    select
        member_money.congress, member_money.candidate_id, member_money.donor_committee_id, donor_blocs.bloc,
        member_money.cycle,
        sum(member_money.gift_cents) as gift_cents,
        greatest(sum(member_money.returned_by_donor_cents), sum(member_money.refunded_by_member_cents), 0)
            as refund_cents
    from member_money
    join donor_blocs on donor_blocs.committee_id = member_money.donor_committee_id
    group by all
),

per_donor as (
    -- A donor's refunds pay back its oldest gifts first, so a refund in the window of a gift from before it
    -- doesn't excuse a gift the member kept in the window.
    select
        windows.congress, windows.candidate_id, windows.mark_kind, gifts.donor_committee_id, gifts.bloc,
        coalesce(sum(gifts.gift_cents) filter (where gifts.cycle >= windows.first_cycle), 0) as gift_cents,
        greatest(
            coalesce(sum(gifts.refund_cents) filter (where gifts.cycle >= windows.first_cycle), 0)
                - greatest(
                    coalesce(sum(gifts.gift_cents - gifts.refund_cents) filter (where gifts.cycle < windows.first_cycle), 0),
                    0
                ),
            0
        ) as refund_cents
    from (select distinct congress, candidate_id, mark_kind, first_cycle from windows) as windows
    join per_donor_cycle as gifts using (congress, candidate_id)
    group by all
),

gift_totals as (
    select
        congress, candidate_id, mark_kind,
        sum(greatest(gift_cents - refund_cents, 0)) filter (where bloc = 'corporate_pac') as corporate_pac_kept_cents,
        sum(greatest(gift_cents - refund_cents, 0)) filter (where bloc = 'aipac') as aipac_kept_cents,
        sum(least(gift_cents, refund_cents)) as refunded_cents
    from per_donor
    group by all
),

spending as (
    select
        outside.*,
        coalesce(
            outside.spender_committee_id in (select committee_id from tracked_committees where key = 'udp'), false
        ) as by_udp
    from {{ ref('outside_spending') }} as outside
),

ballots as (
    select race_id, ballot_name, candidate_id, votes from {{ ref('race_results') }}
),

strongest_opponents as (
    -- results.benefit's rule: spending against a candidate helps the other candidate with the most votes in
    -- that race. Only this cycle's general election results are loaded, so only that spending is credited.
    select target.candidate_id as target_id, opponent.candidate_id as credited_id
    from ballots as target
    join ballots as opponent on opponent.race_id = target.race_id and opponent.ballot_name <> target.ballot_name
    where target.candidate_id is not null
    qualify row_number() over (
        partition by target.race_id, target.candidate_id
        order by opponent.votes desc, coalesce(opponent.candidate_id, '') desc
    ) = 1
),

spending_for as (
    select candidate_id as fec_id, cycle, spender_is_party, by_udp, 'for' as aim, amount_cents
    from spending
    where stance = 'support'
    union all
    select opponents.credited_id, spending.cycle, spending.spender_is_party, spending.by_udp, 'against_opponent',
        spending.amount_cents
    from spending
    join strongest_opponents as opponents on opponents.target_id = spending.candidate_id
    where spending.stance = 'oppose'
        and spending.cycle = {{ current_cycle }}
        and coalesce(spending.election, 'other') in ('general', 'other')
        and opponents.credited_id is not null
),

spending_totals as (
    select
        windows.congress, windows.candidate_id, windows.mark_kind,
        sum(amount_cents) filter (where aim = 'for' and by_udp) as udp_for_cents,
        sum(amount_cents) filter (where aim = 'for' and not spender_is_party and not by_udp) as outside_for_cents,
        sum(amount_cents) filter (where aim = 'against_opponent' and not spender_is_party)
            as outside_against_opponents_cents,
        sum(amount_cents) filter (where spender_is_party) as party_outside_cents
    from windows
    join spending_for on spending_for.fec_id = windows.fec_id and spending_for.cycle >= windows.first_cycle
    group by all
),

money_seen as (
    -- Any money on file in the window: the FEC's own receipts summary this cycle, a gift itemized to the member,
    -- or outside spending that helped them.
    select distinct windows.congress, windows.candidate_id, windows.mark_kind
    from windows
    join (
        select candidate_id as fec_id, cycle from {{ ref('stg_fec__candidate_summaries') }}
        where total_receipts_cents > 0
        union all
        select candidate_id, {{ current_cycle }} from {{ ref('contributions') }} where amount_cents > 0
        union all
        select fec_id, cycle from donor_money where gift_cents > 0
        union all
        select fec_id, cycle from spending_for
    ) as money on money.fec_id = windows.fec_id and money.cycle >= windows.first_cycle
),

totals as (
    select
        windows.congress, windows.candidate_id, windows.mark_kind, windows.years,
        coalesce(gift_totals.corporate_pac_kept_cents, 0) as corporate_pac_kept_cents,
        coalesce(gift_totals.aipac_kept_cents, 0) as aipac_kept_cents,
        coalesce(gift_totals.refunded_cents, 0) as refunded_cents,
        coalesce(spending_totals.udp_for_cents, 0) as udp_for_cents,
        coalesce(spending_totals.outside_for_cents, 0) as outside_for_cents,
        coalesce(spending_totals.outside_against_opponents_cents, 0) as outside_against_opponents_cents,
        coalesce(spending_totals.party_outside_cents, 0) as party_outside_cents,
        money_seen.candidate_id is not null as has_money
    from (select distinct congress, candidate_id, mark_kind, years from windows) as windows
    left join gift_totals using (congress, candidate_id, mark_kind)
    left join spending_totals using (congress, candidate_id, mark_kind)
    left join money_seen using (congress, candidate_id, mark_kind)
),

reasoned as (
    select
        *,
        concat_ws(', ',
            case when corporate_pac_kept_cents > 0 then 'corporate_pac' end,
            case when aipac_kept_cents > 0 then 'aipac' end,
            case when udp_for_cents > 0 then 'udp' end,
            case when outside_for_cents > 0 then 'outside_for' end,
            case when outside_against_opponents_cents > 0 then 'outside_against_opponent' end
        ) as reasons
    from totals
)

select
    cast(congress as bigint) as congress,
    candidate_id,
    mark_kind,
    years,
    corporate_pac_kept_cents,
    aipac_kept_cents,
    refunded_cents,
    udp_for_cents,
    outside_for_cents,
    outside_against_opponents_cents,
    party_outside_cents,
    case when reasons <> '' then 'not_clean' when has_money then 'clean' else 'no_money' end as mark,
    nullif(reasons, '') as reasons,
    '{{ rule | replace("'", "''") }}' as rule
from reasoned
