select
    CMTE_ID as committee_id,
    CMTE_NM as name,
    CMTE_TP as committee_type,
    CMTE_DSGN as designation,
    ORG_TP as organization_type,
    nullif(CONNECTED_ORG_NM, '') as connected_org_name,
    nullif(CAND_ID, '') as candidate_id,
    {{ file_cycle() }} as cycle,
    'cm' as source_file
from {{ raw_fec_file('cm', 'cm.txt', [
    'CMTE_ID', 'CMTE_NM', 'TRES_NM', 'CMTE_ST1', 'CMTE_ST2', 'CMTE_CITY', 'CMTE_ST', 'CMTE_ZIP',
    'CMTE_DSGN', 'CMTE_TP', 'CMTE_PTY_AFFILIATION', 'CMTE_FILING_FREQ', 'ORG_TP',
    'CONNECTED_ORG_NM', 'CAND_ID',
]) }}
