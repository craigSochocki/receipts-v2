import duckdb

con = duckdb.connect("pipeline/.build/receipts.duckdb", read_only=True)
g = "member_total_gap"
con.sql(f"""select count(*) committees,
  count(*) filter (where gap_cents = 0) exact,
  count(*) filter (where gap_cents != 0 and has_summary) off,
  count(*) filter (where not has_summary and itemized_from_rows_cents is not null) rows_no_summary,
  count(*) filter (where not has_summary and itemized_from_rows_cents is null) nothing_filed,
  count(*) filter (where gap_cents > 0) rows_above, count(*) filter (where gap_cents < 0) rows_below
from {g}""").show()
con.sql(f"""select sum(itemized_from_rows_cents)/100 rows_dollars, sum(itemized_from_summary_cents)/100 summary_dollars,
  sum(gap_cents)/100 net_gap_dollars, sum(abs(gap_cents))/100 abs_gap_dollars,
  median(abs(gap_cents)/100) median_abs_gap, quantile_cont(abs(gap_cents)/100, 0.9) p90_abs_gap
from {g} where has_summary""").show()
con.sql(f"""select round(100.0 * abs(gap_cents) / nullif(itemized_from_summary_cents, 0)) pct_bucket, count(*)
from {g} where has_summary and gap_cents != 0 group by 1 order by 1 limit 30""").show(max_rows=40)
con.sql(f"""select g.committee_id, c.name, g.candidate_id, g.itemized_from_rows_cents/100 rows_d, g.itemized_from_summary_cents/100 summary_d,
  g.gap_cents/100 gap_d, g.coverage_end_date, (select max(contribution_date) from stg_fec__individual_contributions i where i.committee_id = g.committee_id) last_row_date
from {g} g left join stg_fec__committees c using (committee_id)
where has_summary order by abs(gap_cents) desc limit 15""").show(max_width=300)
con.sql(f"""select g.committee_id, c.name, g.itemized_from_rows_cents/100 rows_d, g.itemized_from_summary_cents/100 summary_d, g.gap_cents/100 gap_d
from {g} g left join stg_fec__committees c using (committee_id)
where has_summary and gap_cents != 0 and itemized_from_summary_cents > 100000 order by abs(gap_cents) asc limit 10""").show(max_width=300)
con.sql(f"""select date_trunc('month', coverage_end_date) cvg_end_month, count(*), count(*) filter (where gap_cents != 0) off
from {g} where has_summary group by 1 order by 1""").show(max_rows=30)
con.sql(f"""select count(*) rows_after_summary_date, sum(i.amount_cents)/100 dollars
from stg_fec__individual_contributions i join {g} g using (committee_id)
where not i.is_memo and g.has_summary and i.contribution_date > g.coverage_end_date""").show()
