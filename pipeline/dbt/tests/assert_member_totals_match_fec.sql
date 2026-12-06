-- Publish-blocking check 1: every House committee's itemized individual money, summed from the
-- filed rows, equals FEC's committee summary figure. Rows with no summary row also fail.
select *
from {{ ref('member_total_gap') }}
where gap_cents != 0
    or (itemized_from_rows_cents is not null and not has_summary)
