select
    CAND_ID as candidate_id,
    cast(CAND_ELECTION_YR as integer) as candidate_election_year,
    cast(FEC_ELECTION_YR as integer) as fec_election_year,
    CMTE_ID as committee_id,
    CMTE_TP as committee_type,
    CMTE_DSGN as designation,
    LINKAGE_ID as linkage_id,
    {{ file_cycle() }} as cycle,
    'ccl' as source_file
from {{ raw_fec_file('ccl', 'ccl.txt', [
    'CAND_ID', 'CAND_ELECTION_YR', 'FEC_ELECTION_YR', 'CMTE_ID', 'CMTE_TP', 'CMTE_DSGN', 'LINKAGE_ID',
]) }}
