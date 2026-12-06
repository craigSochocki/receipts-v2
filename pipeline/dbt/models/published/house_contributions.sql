with individual_rows as (
    select
        contributions.source_id,
        contributions.source_file,
        committees.candidate_id,
        contributions.committee_id,
        'individual' as donor_kind,
        cast(null as varchar) as donor_committee_id,
        contributions.contributor_name,
        contributions.employer,
        contributions.contribution_date,
        contributions.amount_cents,
        contributions.is_memo,
        contributions.image_number
    from {{ ref('stg_fec__individual_contributions') }} as contributions
    inner join {{ ref('house_committees') }} as committees using (committee_id)
),

-- 24K is a direct contribution and 24Z an in-kind one; pas2's other transaction types are not gifts to the campaign.
committee_rows as (
    select
        contributions.source_id,
        contributions.source_file,
        contributions.candidate_id,
        contributions.other_id as committee_id,
        'committee' as donor_kind,
        contributions.committee_id as donor_committee_id,
        donors.name as contributor_name,
        cast(null as varchar) as employer,
        contributions.contribution_date,
        contributions.amount_cents,
        contributions.is_memo,
        contributions.image_number
    from {{ ref('stg_fec__committee_contributions') }} as contributions
    left join {{ ref('stg_fec__committees') }} as donors
        on donors.committee_id = contributions.committee_id
    where contributions.transaction_type in ('24K', '24Z')
        and contributions.candidate_id in (select candidate_id from {{ ref('house_committees') }})
)

select * from individual_rows
union all
select * from committee_rows
