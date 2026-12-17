-- One file per member in the seats table: profiles/<candidate_id>.json, shaped like model.screens.ProfileScreen
-- (docs/superpowers/specs/2026-12-15-member-profile-design.md, slice 1). Who funds the member, biggest first, and
-- under each funder the member's votes on the bills that funder lobbied on, beside what the same funder gave the
-- member's challenger. A lobbying filing never says for or against, so no row says which way a funder wanted.
with as_of as (
    select {{ as_of() }} as today
),

members as (
    select distinct on (candidate_id) candidate_id, bioguide_id, chamber, state, district, senate_class
    from {{ ref('seats') }}
    where candidate_id is not null
    order by candidate_id, congress desc
),

-- The general election falls on the Tuesday after the first Monday of November: Nov 2 to Nov 8.
election_years as (
    select year, make_date(year, 11, 2) + cast((9 - isodow(make_date(year, 11, 2))) % 7 as integer) as election_day
    from as_of, range(year(as_of.today), year(as_of.today) + 7) as years(year)
),

-- A House seat is on the ballot every even year; a Senate class every six years (class 1 in 2024, 2 in 2026, 3 in
-- 2028). The member's next election is the first one whose day has not passed.
next_elections as (
    select members.candidate_id, min(election_years.year) as year
    from members, election_years, as_of
    where election_years.election_day >= as_of.today
        and case members.chamber
            when 'H' then election_years.year % 2 = 0
            else (election_years.year - 2 * members.senate_class) % 6 = 0
        end
    group by members.candidate_id
),

-- A challenger has filed for the member's seat in that next election. With several, the one who raised the most.
challengers as (
    select
        members.candidate_id,
        candidates.candidate_id as challenger_id,
        coalesce(names.display_name, candidates.name) as display_name,
        candidates.party,
        totals.individual_itemized_cents + totals.committee_contributions_cents as raised_cents,
        row_number() over (
            partition by members.candidate_id
            order by totals.individual_itemized_cents + totals.committee_contributions_cents desc nulls last,
                candidates.candidate_id
        ) as place,
        count(*) over (partition by members.candidate_id) as filed
    from members
    inner join next_elections using (candidate_id)
    inner join {{ ref('stg_fec__candidates') }} as candidates
        on candidates.office = members.chamber
        and candidates.office_state = members.state
        and (members.chamber = 'S' or candidates.district = members.district)
        and candidates.election_year = next_elections.year
        and candidates.candidate_id <> members.candidate_id
    left join {{ ref('int_candidate_display_names') }} as names on names.candidate_id = candidates.candidate_id
    left join {{ ref('candidate_totals') }} as totals on totals.candidate_id = candidates.candidate_id
    where {{ current_cycle('candidates') }}
),

-- What each committee gave each candidate: memos left out, refunds netted, as on the member page. Gifts donors
-- earmarked through a committee count as that committee's, the way the clean rule counts AIPAC's (Craig, Dec 16,
-- 2026: "Count earmarks"), except those passed on by ActBlue and WinRed, which only process donors' payments. A
-- committee's own filing of an earmark it passed on is left out, so no gift counts twice.
earmark_platforms as (
    select committee_id from {{ ref('named_committees') }} where key in ('actblue', 'winred')
),

funder_rows as (
    select
        contributions.candidate_id,
        contributions.donor_committee_id,
        contributions.contributor_name,
        contributions.source_id,
        contributions.contribution_date,
        contributions.amount_cents,
        contributions.image_number,
        -- A conduit's own check passes on donors' gifts it doesn't itemize (macro conduit_committee_ids).
        contributions.donor_committee_id in {{ receipts_rules.conduit_committee_ids() }} as earmarked,
        contributions.donor_committee_id in {{ receipts_rules.conduit_committee_ids() }} as conduit_check,
        cast(null as varchar) as donor_key
    from {{ ref('contributions') }} as contributions
    where contributions.donor_committee_id is not null
        and not contributions.is_memo
        and contributions.source_id not in (
            select source_id from {{ ref('stg_fec__committee_contributions') }} as filed
            where {{ current_cycle('filed') }} and coalesce(filed.memo_text, '') ilike '%earmark%'
        )
    union all
    select
        contributions.candidate_id,
        earmarks.other_id,
        conduits.name,
        contributions.source_id,
        contributions.contribution_date,
        contributions.amount_cents,
        contributions.image_number,
        true,
        false,
        {{ donor_key('earmarks.contributor_name', 'earmarks.zip_code') }}
    from {{ ref('contributions') }} as contributions
    join {{ ref('stg_fec__individual_contributions') }} as earmarks
        on earmarks.source_id = contributions.source_id and {{ current_cycle('earmarks') }}
    left join {{ ref('stg_fec__committees') }} as conduits
        on conduits.committee_id = earmarks.other_id and {{ current_cycle('conduits') }}
    where contributions.donor_kind = 'individual'
        and earmarks.transaction_type = '15E'
        and earmarks.other_id is not null
        and earmarks.other_id not in (select committee_id from earmark_platforms)
),

committee_gifts as (
    select
        candidate_id,
        donor_committee_id as committee_id,
        any_value(coalesce(contributor_name, 'Name not filed') order by earmarked, contribution_date desc nulls last)
            as name,
        sum(amount_cents) as amount_cents,
        count(*) as gift_count,
        list({
            'source_id': source_id, 'contribution_date': contribution_date,
            'amount_cents': amount_cents, 'image_number': image_number, 'earmarked': earmarked
        } order by contribution_date desc nulls last, source_id) as gifts
    from funder_rows
    group by candidate_id, donor_committee_id
),

-- Where a conduit's money came from: each donor it passed on sits in the donor bloc that got most of their PAC money
-- this cycle (int_donor_blocs). Its own checks name no donors (Craig, Dec 17, 2026: "Name it, show bloc split").
conduit_blocs as (
    select candidate_id, committee_id, cast(sum(donors) as integer) as donor_count,
        list({'name': bloc_name, 'amount_cents': amount_cents, 'donors': donors}
            order by amount_cents desc, bloc_name) as donor_blocs
    from (
        select
            funder_rows.candidate_id,
            funder_rows.donor_committee_id as committee_id,
            case when funder_rows.conduit_check then 'Donors not named in filings'
                else coalesce(blocs.bloc_name, 'No PACs') end as bloc_name,
            cast(sum(funder_rows.amount_cents) as bigint) as amount_cents,
            cast(count(distinct funder_rows.donor_key) as integer) as donors
        from funder_rows
        left join {{ ref('int_donor_blocs') }} as blocs using (donor_key)
        where funder_rows.donor_committee_id in {{ receipts_rules.conduit_committee_ids() }}
        group by all
    )
    group by candidate_id, committee_id
),

filing_urls as (
    select distinct filing_uuid, filing_document_url from {{ ref('stg_lda__activities') }}
),

lobbied_with_filings as (
    select
        lobbied.committee_id,
        lobbied.bill_key,
        list(distinct filing_urls.filing_document_url order by filing_urls.filing_document_url) as filings
    from (
        select committee_id, bill_key, unnest(filing_uuids) as filing_uuid from {{ ref('bill_lobbying') }}
    ) as lobbied
    inner join filing_urls using (filing_uuid)
    group by lobbied.committee_id, lobbied.bill_key
),

-- Votes on the bill itself; amendment votes are left out, since a funder lobbied on the bill, not the amendment.
member_bill_votes as (
    select
        members.candidate_id,
        roll_calls.bill_key,
        list({
            'roll': votes.congress || '-' || votes.session || '-' || votes.chamber || '-' || votes.roll_number,
            'vote_date': roll_calls.vote_date,
            'question': roll_calls.question,
            'position': votes.position,
            'source_url': roll_calls.source_url
        } order by roll_calls.vote_date desc, votes.session desc, votes.roll_number desc) as votes
    from members
    inner join {{ ref('votes') }} as votes on votes.bioguide_id = members.bioguide_id
    inner join {{ ref('roll_calls') }} as roll_calls
        on roll_calls.chamber = votes.chamber and roll_calls.congress = votes.congress
        and roll_calls.session = votes.session and roll_calls.roll_number = votes.roll_number
    where roll_calls.swipe_kind in ('passage', 'concur', 'conference_report', 'veto_override')
        and roll_calls.bill_key is not null
    group by members.candidate_id, roll_calls.bill_key
),

funder_bills as (
    select
        gifts.candidate_id,
        gifts.committee_id,
        count(distinct lobbied_with_filings.bill_key) as lobbied_bill_count,
        coalesce(list({
            'bill_key': lobbied_with_filings.bill_key,
            'title': coalesce(details.short_title, details.title, lobbied_with_filings.bill_key),
            'congressgov_url': details.congressgov_url,
            'filings': lobbied_with_filings.filings,
            'votes': member_bill_votes.votes
        } order by member_bill_votes.votes[1].vote_date desc, lobbied_with_filings.bill_key)
            filter (where member_bill_votes.votes is not null), []) as bills
    from committee_gifts as gifts
    inner join lobbied_with_filings using (committee_id)
    left join member_bill_votes
        on member_bill_votes.candidate_id = gifts.candidate_id
        and member_bill_votes.bill_key = lobbied_with_filings.bill_key
    left join {{ ref('bill_details') }} as details on details.bill_key = lobbied_with_filings.bill_key
    group by gifts.candidate_id, gifts.committee_id
),

funders as (
    select
        members.candidate_id,
        list({
            'committee_id': gifts.committee_id,
            'name': gifts.name,
            'amount_cents': gifts.amount_cents,
            'gift_count': gifts.gift_count,
            'gifts': gifts.gifts,
            'challenger_amount_cents': challenger_gifts.amount_cents,
            'lobbied_bill_count': coalesce(funder_bills.lobbied_bill_count, 0),
            'bills': coalesce(funder_bills.bills, []),
            'donor_count': conduit_blocs.donor_count,
            'donor_blocs': coalesce(conduit_blocs.donor_blocs, [])
        } order by gifts.amount_cents desc, gifts.name, gifts.committee_id) as funders
    from members
    inner join committee_gifts as gifts using (candidate_id)
    left join challengers on challengers.candidate_id = members.candidate_id and challengers.place = 1
    left join committee_gifts as challenger_gifts
        on challenger_gifts.candidate_id = challengers.challenger_id
        and challenger_gifts.committee_id = gifts.committee_id
        and challenger_gifts.amount_cents > 0
    left join funder_bills
        on funder_bills.candidate_id = gifts.candidate_id and funder_bills.committee_id = gifts.committee_id
    left join conduit_blocs
        on conduit_blocs.candidate_id = gifts.candidate_id and conduit_blocs.committee_id = gifts.committee_id
    where gifts.amount_cents > 0
    group by members.candidate_id
),

-- The written summary, only the sentences whose every claim still holds tonight (profile_summary_claims).
summaries as (
    select candidate_id, max(written_on) as written_on, list({'text': text, 'claims': claims} order by sentence_no)
        as sentences
    from (
        select candidate_id, sentence_no, any_value(text) as text, any_value(written_on) as written_on,
            list({'fact_id': fact_id, 'text': chip_text, 'detail': detail, 'link': link} order by place) as claims
        from {{ ref('profile_summary_claims') }}
        where sentence_holds
        group by candidate_id, sentence_no
    )
    group by candidate_id
),

-- Where the member's roll call votes place them from left (-1) to right (+1): Voteview's DW-NOMINATE first dimension,
-- from the newest Congress Voteview has scored them in, in the chamber they sit in now (summaries v2, part 2).
-- Pro-Israel PACs box (Craig, Dec 16, 2026: "Own box", "Self-described, each named"): every PAC on the list that
-- gave or spent in the window the member's Clean mark reads, each its own row, and AIPAC's PAC always, even at $0,
-- so every member can be compared on the same line.
money_window as (
    select candidate_id, congress, years
    from {{ ref('clean_marks') }}
    where mark_kind = 'current' and mark <> 'no_money'
    qualify row_number() over (partition by candidate_id order by congress desc) = 1
),

pro_israel as (
    select
        money_window.candidate_id,
        any_value(money_window.years) as years,
        list({
            'key': pacs.key,
            'name': pacs.name,
            'source_url': pacs.source_url,
            'kept_cents': coalesce(money.kept_cents, 0),
            'helped_cents': coalesce(money.helped_cents, 0),
            'against_cents': coalesce(money.against_cents, 0)
        } order by greatest(
            coalesce(money.kept_cents, 0) + coalesce(money.helped_cents, 0), coalesce(money.against_cents, 0)
        ) desc, pacs.name) as pacs
    from money_window
    cross join {{ ref('pro_israel_pacs') }} as pacs
    left join {{ ref('pro_israel_money') }} as money
        on money.candidate_id = money_window.candidate_id
        and money.congress = money_window.congress
        and money.committee_id = pacs.committee_id
    where money.committee_id is not null or pacs.key = 'aipac_pac'
    group by money_window.candidate_id
),

-- The all-cycles side of the money switch (Craig, Dec 16, 2026: "Switch plus race bars"): one bar per cycle with
-- each campaign's own reported contributions, and the committees that gave across every race, biggest first.
career_races as (
    select
        candidate_id,
        cast(sum(contributions_cents) as bigint) as contributions_cents,
        min(cycle) as first_cycle,
        max(cycle) as last_cycle,
        list({
            'cycle': cycle, 'contributions_cents': contributions_cents, 'campaigns': campaigns
        } order by cycle) as races
    from (
        select
            candidate_id, cycle,
            cast(sum(contributions_cents) as bigint) as contributions_cents,
            list({
                'fec_id': fec_id, 'office': office, 'contributions_cents': contributions_cents,
                'individual_cents': individual_cents, 'committee_cents': committee_cents, 'party_cents': party_cents,
                'own_cents': own_cents, 'total_receipts_cents': total_receipts_cents, 'coverage_end_date': coverage_end_date
            } order by fec_id) as campaigns
        from {{ ref('career_money') }}
        group by candidate_id, cycle
    )
    group by candidate_id
),

lifetime_funders as (
    select
        candidate_id,
        count(*) as funder_count,
        list({
            'committee_id': committee_id, 'name': name, 'amount_cents': amount_cents, 'gift_count': gift_count,
            'first_cycle': first_cycle, 'last_cycle': last_cycle, 'gifts': gifts
        } order by amount_cents desc, committee_id)[1:{{ var('career_funders_shown', 25) }}] as funders
    from {{ ref('career_funders') }}
    group by candidate_id
),

left_right as (
    select members.candidate_id, voteview.congress, voteview.chamber, voteview.party, round(voteview.nominate_dim1, 3) as score
    from members
    inner join {{ ref('stg_voteview__members') }} as voteview
        on voteview.bioguide_id = members.bioguide_id
        and voteview.chamber = case members.chamber when 'H' then 'House' else 'Senate' end
    where voteview.nominate_dim1 is not null
    qualify row_number() over (partition by members.candidate_id order by voteview.congress desc) = 1
),

-- Where the member's party sits on the same line, that chamber and Congress: its median (the party middle) and its
-- 10th to 90th percentile (where most of the party sits). Independents and minor parties get no band.
party_spread as (
    select congress, chamber, party,
        round(quantile_cont(nominate_dim1, 0.5), 3) as middle,
        round(quantile_cont(nominate_dim1, 0.1), 3) as low,
        round(quantile_cont(nominate_dim1, 0.9), 3) as high
    from {{ ref('stg_voteview__members') }}
    where nominate_dim1 is not null and party in ('DEM', 'REP')
    group by all
),

-- The year the member's first term in the chamber they sit in now began (congress-legislators).
chamber_since as (
    select members.candidate_id, min(year(terms.term_start)) as since
    from members
    inner join {{ ref('stg_legislators__terms') }} as terms
        on terms.bioguide_id = members.bioguide_id and terms.chamber = members.chamber
    group by all
),

-- Outside spending (outside_money), in the same window as the pro-Israel box and over every cycle.
outside as (
    select money_window.candidate_id,
        any_value(money.for_cents) filter (where money.mark_kind = 'current') as campaign_for_cents,
        any_value(money.against_cents) filter (where money.mark_kind = 'current') as campaign_against_cents,
        any_value(money.for_cents) filter (where money.mark_kind = 'career') as all_for_cents,
        any_value(money.against_cents) filter (where money.mark_kind = 'career') as all_against_cents
    from money_window
    inner join {{ ref('outside_money') }} as money
        on money.candidate_id = money_window.candidate_id and money.congress = money_window.congress
    group by all
)

select
    'profiles/' || members.candidate_id || '.json' as path,
    to_json({
        'schema': 'profile/1',
        'candidate_id': members.candidate_id,
        'display_name': candidates.display_name,
        'party': candidates.party,
        'state': members.state,
        'district': members.district,
        'bioguide_id': members.bioguide_id,
        'chamber_since': chamber_since.since,
        'is_incumbent': coalesce(candidates.is_incumbent, false),
        'filed_thru': totals.rows_thru,
        'lobbying_retrieved_on': (select max(retrieved_on) from {{ ref('stg_lda__activities') }}),
        'challenger': case when challengers.challenger_id is not null then {
            'candidate_id': challengers.challenger_id,
            'display_name': challengers.display_name,
            'party': challengers.party,
            'raised_cents': challengers.raised_cents
        } end,
        'other_challengers': coalesce(challengers.filed - 1, 0),
        'funders': coalesce(funders.funders, []),
        'summary': case when summaries.candidate_id is not null then {
            'written_on': summaries.written_on,
            'basis': 'two AI reads agreed',
            'sentences': summaries.sentences
        } end,
        'left_right': case when left_right.candidate_id is not null then {
            'score': left_right.score,
            'congress': left_right.congress,
            'chamber': left_right.chamber,
            'party': left_right.party,
            'party_middle': party_spread.middle,
            'party_low': party_spread.low,
            'party_high': party_spread.high
        } end,
        'pro_israel': case when pro_israel.candidate_id is not null then {
            'years': pro_israel.years,
            'pacs': pro_israel.pacs
        } end,
        'outside': case when outside.candidate_id is not null then {
            'campaign_for_cents': coalesce(outside.campaign_for_cents, 0),
            'campaign_against_cents': coalesce(outside.campaign_against_cents, 0),
            'all_for_cents': coalesce(outside.all_for_cents, 0),
            'all_against_cents': coalesce(outside.all_against_cents, 0)
        } end,
        'all_cycles': case when career_races.candidate_id is not null or lifetime_funders.candidate_id is not null then {
            'contributions_cents': career_races.contributions_cents,
            'first_cycle': career_races.first_cycle,
            'last_cycle': career_races.last_cycle,
            'races': coalesce(career_races.races, []),
            'funder_count': coalesce(lifetime_funders.funder_count, 0),
            'funders': coalesce(lifetime_funders.funders, [])
        } end
    }) as body
from members
left join {{ ref('candidates') }} as candidates using (candidate_id)
left join {{ ref('candidate_totals') }} as totals using (candidate_id)
left join challengers on challengers.candidate_id = members.candidate_id and challengers.place = 1
left join funders on funders.candidate_id = members.candidate_id
left join summaries on summaries.candidate_id = members.candidate_id
left join left_right on left_right.candidate_id = members.candidate_id
left join party_spread
    on party_spread.congress = left_right.congress
    and party_spread.chamber = left_right.chamber
    and party_spread.party = left_right.party
left join chamber_since on chamber_since.candidate_id = members.candidate_id
left join outside on outside.candidate_id = members.candidate_id
left join pro_israel on pro_israel.candidate_id = members.candidate_id
left join career_races on career_races.candidate_id = members.candidate_id
left join lifetime_funders on lifetime_funders.candidate_id = members.candidate_id
