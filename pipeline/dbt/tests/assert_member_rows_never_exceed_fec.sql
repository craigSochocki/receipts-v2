-- Publish-blocking check 1: no House committee's itemized gifts, summed from the filed rows, exceed FEC's
-- committee summary figure. Rows can fall short while FEC's bulk file catches up with the summary, but they
-- can never honestly add up to more, so an overcount means a double count. Rows with no summary row also fail.
select *
from {{ ref('member_total_gap') }}
where gap_cents > 0
    or (itemized_from_rows_cents is not null and not has_summary)
