select
    CMTE_ID as committee_id,
    {{ to_cents('INDV_ITEM_CONTB') }} as individual_itemized_cents,
    {{ to_date('CVG_END_DT', '%m/%d/%Y') }} as coverage_end_date,
    'committee_summary' as source_file
from {{ raw_fec_csv('committee_summary', 'committee_summary_' ~ var('cycle') ~ '.csv') }}
