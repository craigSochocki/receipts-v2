select
    CAND_ID as candidate_id,
    {{ to_cents('TTL_RECEIPTS') }} as total_receipts_cents,
    {{ to_cents('TTL_INDIV_CONTRIB') }} as individual_contributions_cents,
    {{ to_date('CVG_END_DT', '%m/%d/%Y') }} as coverage_end_date,
    {{ file_cycle() }} as cycle,
    'webl' as source_file
from {{ raw_fec_file('webl', 'webl' ~ (var('cycle') % 100) ~ '.txt', [
    'CAND_ID', 'CAND_NAME', 'CAND_ICI', 'PTY_CD', 'CAND_PTY_AFFILIATION', 'TTL_RECEIPTS',
    'TRANS_FROM_AUTH', 'TTL_DISB', 'TRANS_TO_AUTH', 'COH_BOP', 'COH_COP', 'CAND_CONTRIB',
    'CAND_LOANS', 'OTHER_LOANS', 'CAND_LOAN_REPAY', 'OTHER_LOAN_REPAY', 'DEBTS_OWED_BY',
    'TTL_INDIV_CONTRIB', 'CAND_OFFICE_ST', 'CAND_OFFICE_DISTRICT', 'SPEC_ELECTION',
    'PRIM_ELECTION', 'RUN_ELECTION', 'GEN_ELECTION', 'GEN_ELECTION_PRECENT',
    'OTHER_POL_CMTE_CONTRIB', 'POL_PTY_CONTRIB', 'CVG_END_DT', 'INDIV_REFUNDS', 'CMTE_REFUNDS',
]) }}
