with individual_rows as (
    select
        contributions.source_id,
        contributions.source_file,
        committees.candidate_id,
        committees.office,
        contributions.committee_id,
        'individual' as donor_kind,
        cast(null as varchar) as donor_committee_id,
        contributions.contributor_name,
        nullif(contributions.city, '') as city,
        contributions.employer,
        contributions.contribution_date,
        contributions.amount_cents,
        contributions.is_memo,
        contributions.image_number,
        contributions.file_number
    from {{ ref('stg_fec__individual_contributions') }} as contributions
    inner join {{ ref('committees') }} as committees using (committee_id)
    where {{ current_cycle('contributions') }}
),

-- pas2 names the candidate ID the filer wrote down, which may be one of several IDs for the same person.
candidate_owners as (
    select candidate_id, min(owner_candidate_id) as owner_candidate_id, max(office) as office
    from {{ ref('int_linkages') }}
    group by candidate_id
),

-- 24K is a direct contribution and 24Z an in-kind one; pas2's other transaction types are not gifts to the campaign.
committee_rows as (
    select
        contributions.source_id,
        contributions.source_file,
        owners.owner_candidate_id as candidate_id,
        owners.office,
        contributions.other_id as committee_id,
        'committee' as donor_kind,
        contributions.committee_id as donor_committee_id,
        donors.name as contributor_name,
        cast(null as varchar) as city,
        cast(null as varchar) as employer,
        contributions.contribution_date,
        contributions.amount_cents,
        contributions.is_memo,
        contributions.image_number,
        contributions.file_number
    from {{ ref('stg_fec__committee_contributions') }} as contributions
    inner join candidate_owners as owners using (candidate_id)
    left join {{ ref('stg_fec__committees') }} as donors
        on donors.committee_id = contributions.committee_id and {{ current_cycle('donors') }}
    where {{ current_cycle('contributions') }}
        and contributions.transaction_type in ('24K', '24Z')
),

-- A candidate committee's refund to a PAC (FEC's 22Z), shown beside the gift it returns as money going back out.
refund_rows as (
    select
        refunds.source_id,
        refunds.source_file,
        committees.candidate_id,
        committees.office,
        refunds.committee_id,
        'refund' as donor_kind,
        refunds.refunded_committee_id as donor_committee_id,
        donors.name as contributor_name,
        cast(null as varchar) as city,
        cast(null as varchar) as employer,
        refunds.refund_date as contribution_date,
        -refunds.amount_cents as amount_cents,
        refunds.is_memo,
        refunds.image_number,
        refunds.file_number
    from {{ ref('stg_fec__committee_refunds') }} as refunds
    inner join {{ ref('committees') }} as committees using (committee_id)
    left join {{ ref('stg_fec__committees') }} as donors
        on donors.committee_id = refunds.refunded_committee_id and {{ current_cycle('donors') }}
    where {{ current_cycle('refunds') }}
)

select * from individual_rows
union all
select * from committee_rows
union all
select * from refund_rows
