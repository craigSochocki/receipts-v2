-- The evidence ledger: every filed gift to a candidate, one page per filing and up to 1,000 rows,
-- ordered by source_id. A filing never changes once filed (an amendment is a new filing number),
-- so a page's bytes stay the same night after night and the snapshot stores it once.
-- Shaped like model.screens.LedgerPage. City is shown; ZIP and state are left out (Craig, Dec 6).
with blocs as (
    select donor_committee_id, list(bloc order by bloc) as blocs
    from {{ ref('donor_blocs') }}
    group by donor_committee_id
),

numbered as (
    select
        contributions.*,
        coalesce(blocs.blocs, []) as blocs,
        row_number() over (
            partition by candidate_id, committee_id, file_number
            order by length(source_id), source_id
        ) as position
    from {{ ref('house_contributions') }} as contributions
    left join blocs using (donor_committee_id)
),

paged as (
    select *, (position - 1) // 1000 + 1 as page
    from numbered
)

select
    'ledger/' || candidate_id || '/' || committee_id || '-' || file_number || '-' || page || '.json' as path,
    to_json({
        'schema': 'ledger/1',
        'candidate_id': candidate_id,
        'committee_id': committee_id,
        'file_number': file_number,
        'page': page,
        'filed_thru': max(contribution_date),
        'rows': list({
            'source_id': source_id,
            'source_file': source_file,
            'image_number': image_number,
            'file_number': file_number,
            'contributor_name': contributor_name,
            'city': city,
            'employer': employer,
            'contribution_date': contribution_date,
            'amount_cents': amount_cents,
            'is_memo': is_memo,
            'donor_committee_id': donor_committee_id,
            'blocs': blocs
        } order by position)
    }) as body,
    candidate_id,
    committee_id,
    file_number,
    page,
    count(*) as row_count
from paged
group by candidate_id, committee_id, file_number, page
