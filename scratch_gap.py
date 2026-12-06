import duckdb

con = duckdb.connect()
con.sql("attach 'pipeline/.build/receipts.duckdb' as b (read_only)")
print("== candidates by FEC summary status")
con.sql("select fec_summary_status, count(*) candidates from b.house_candidate_totals group by 1 order by 2 desc").show()
print("== committees by gap direction")
con.sql("""
select case when itemized_from_rows_cents is not null and not has_summary then 'rows, no summary'
    when gap_cents > 0 then 'rows above' when gap_cents < 0 then 'rows below' else 'equal' end k, count(*) committees
from b.member_total_gap group by 1 order by 2 desc
""").show()
