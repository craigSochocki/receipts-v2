-- Every campaign's own totals, cycle by cycle, for every office: weball for the closed cycles (from 1980) and webl,
-- the House and Senate file, for the current one. Both share one layout. Amounts are the two-year period's.
with all_offices as (
    select
        CAND_ID as candidate_id,
        CAND_NAME as name,
        {{ to_cents('TTL_RECEIPTS') }} as total_receipts_cents,
        {{ to_cents('TTL_INDIV_CONTRIB') }} as individual_contributions_cents,
        {{ to_cents('OTHER_POL_CMTE_CONTRIB') }} as committee_contributions_cents,
        {{ to_cents('POL_PTY_CONTRIB') }} as party_contributions_cents,
        {{ to_cents('CAND_CONTRIB') }} as candidate_contributions_cents,
        {{ to_date('CVG_END_DT', '%m/%d/%Y') }} as coverage_end_date,
        {{ file_cycle() }} as cycle,
        'weball' as source_file
    from {{ raw_fec_file('weball', 'weball*.txt', [
        'CAND_ID', 'CAND_NAME', 'CAND_ICI', 'PTY_CD', 'CAND_PTY_AFFILIATION', 'TTL_RECEIPTS',
        'TRANS_FROM_AUTH', 'TTL_DISB', 'TRANS_TO_AUTH', 'COH_BOP', 'COH_COP', 'CAND_CONTRIB',
        'CAND_LOANS', 'OTHER_LOANS', 'CAND_LOAN_REPAY', 'OTHER_LOAN_REPAY', 'DEBTS_OWED_BY',
        'TTL_INDIV_CONTRIB', 'CAND_OFFICE_ST', 'CAND_OFFICE_DISTRICT', 'SPEC_ELECTION',
        'PRIM_ELECTION', 'RUN_ELECTION', 'GEN_ELECTION', 'GEN_ELECTION_PRECENT',
        'OTHER_POL_CMTE_CONTRIB', 'POL_PTY_CONTRIB', 'CVG_END_DT', 'INDIV_REFUNDS', 'CMTE_REFUNDS',
    ]) }}
)

select * from all_offices where cycle < {{ var('cycle') }}
union all
select
    CAND_ID,
    CAND_NAME,
    {{ to_cents('TTL_RECEIPTS') }},
    {{ to_cents('TTL_INDIV_CONTRIB') }},
    {{ to_cents('OTHER_POL_CMTE_CONTRIB') }},
    {{ to_cents('POL_PTY_CONTRIB') }},
    {{ to_cents('CAND_CONTRIB') }},
    {{ to_date('CVG_END_DT', '%m/%d/%Y') }},
    {{ file_cycle() }},
    'webl'
from {{ raw_fec_file('webl', 'webl' ~ (var('cycle') % 100) ~ '.txt', [
    'CAND_ID', 'CAND_NAME', 'CAND_ICI', 'PTY_CD', 'CAND_PTY_AFFILIATION', 'TTL_RECEIPTS',
    'TRANS_FROM_AUTH', 'TTL_DISB', 'TRANS_TO_AUTH', 'COH_BOP', 'COH_COP', 'CAND_CONTRIB',
    'CAND_LOANS', 'OTHER_LOANS', 'CAND_LOAN_REPAY', 'OTHER_LOAN_REPAY', 'DEBTS_OWED_BY',
    'TTL_INDIV_CONTRIB', 'CAND_OFFICE_ST', 'CAND_OFFICE_DISTRICT', 'SPEC_ELECTION',
    'PRIM_ELECTION', 'RUN_ELECTION', 'GEN_ELECTION', 'GEN_ELECTION_PRECENT',
    'OTHER_POL_CMTE_CONTRIB', 'POL_PTY_CONTRIB', 'CVG_END_DT', 'INDIV_REFUNDS', 'CMTE_REFUNDS',
]) }}
