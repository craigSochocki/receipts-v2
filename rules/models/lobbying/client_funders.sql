-- Which lobbying clients are funders (votes plan choice 8, Craig: "Client's PAC backed them"): a client whose name is
-- the sponsoring organization FEC records for a PAC (the committee master's connected organization), where that PAC
-- gave to a candidate or spent outside money. A match is up to case and punctuation, never fuzzier. The name ties
-- lobbying to money by a filed field, not by a guess.
--
-- A client with rows in seeds/lobbying_client_overrides.csv uses only those rows (matched_by override): an override
-- names the committee a client's name does not match, or replaces a wrong match. Each row carries its reason and who
-- approved it. The PAC test counts any contribution to a candidate and any independent expenditure the PAC filed; it
-- does not yet ask whether the money went for a member or against a member's strongest opponent.
with committees as (
    select
        committee_id,
        trim(regexp_replace(lower(connected_org_name), '[^a-z0-9]+', ' ', 'g')) as sponsor
    from (
        select * from {{ ref('stg_fec__committees') }}
        qualify row_number() over (partition by committee_id order by cycle desc) = 1
    )
    where connected_org_name is not null
),

active as (
    select committee_id from {{ ref('stg_fec__committee_contributions') }}
    where candidate_id is not null and not is_memo
    union
    select spender_committee_id from {{ ref('stg_fec__independent_expenditures') }}
),

clients as (
    select distinct
        client_name,
        trim(regexp_replace(lower(client_name), '[^a-z0-9]+', ' ', 'g')) as spoken
    from {{ ref('stg_lda__activities') }}
),

overridden as (
    select client_name, committee_id, 'override' as matched_by
    from {{ ref('lobbying_client_overrides') }}
),

by_sponsor as (
    select clients.client_name, committees.committee_id, 'connected_org' as matched_by
    from clients
    inner join committees on clients.spoken = committees.sponsor
    where committees.committee_id in (select committee_id from active)
        and clients.client_name not in (select client_name from overridden)
)

select client_name, committee_id, matched_by from overridden
union all
select client_name, committee_id, matched_by from by_sponsor
