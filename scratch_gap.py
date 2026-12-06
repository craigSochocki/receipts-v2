import os

import duckdb

RAW = os.environ["RECEIPTS_RAW_DIR"] + "/2026"
INDIV_COLUMNS = [
    "CMTE_ID", "AMNDT_IND", "RPT_TP", "TRANSACTION_PGI", "IMAGE_NUM", "TRANSACTION_TP", "ENTITY_TP", "NAME",
    "CITY", "STATE", "ZIP_CODE", "EMPLOYER", "OCCUPATION", "TRANSACTION_DT", "TRANSACTION_AMT", "OTHER_ID",
    "TRAN_ID", "FILE_NUM", "MEMO_CD", "MEMO_TEXT", "SUB_ID",
]
SHOW = dict(max_width=400, max_rows=300)

con = duckdb.connect()
con.sql("attach 'pipeline/.build/receipts.duckdb' as b (read_only)")
con.sql("create table f as select * from b.member_total_gap where gap_cents > 0")
names = ", ".join(f"'{c}'" for c in INDV_COLUMNS) if False else ", ".join(f"'{c}'" for c in INDIV_COLUMNS)
con.sql(f"""
create table r as
select CMTE_ID committee_id, TRANSACTION_TP tt, RPT_TP rpt, TRANSACTION_PGI pgi, AMNDT_IND amnd,
    FILE_NUM::bigint file_num, IMAGE_NUM image, TRAN_ID tran_id, SUB_ID sub_id, NAME name, ZIP_CODE zip,
    OTHER_ID other_id, MEMO_TEXT memo_text, coalesce(MEMO_CD = 'X', false) is_memo,
    cast(strptime(nullif(TRANSACTION_DT, ''), '%m%d%Y') as date) dt,
    cast(cast(nullif(TRANSACTION_AMT, '') as decimal(14, 2)) * 100 as bigint) cents
from read_csv('{RAW}/indiv/itcont.txt', delim='|', header=false, quote='', escape='', all_varchar=true, names=[{names}])
where CMTE_ID in (select committee_id from f)
""")
con.sql("create table g as select * from r where tt in ('15', '15E') and not is_memo")


import json
import time
import urllib.request

def cents(value):
    return round(float(value or 0) * 100)

def reports(committee_id):
    url = (f"https://api.open.fec.gov/v1/committee/{committee_id}/reports/"
           f"?cycle=2026&per_page=100&sort=coverage_end_date&api_key=DEMO_KEY")
    for attempt in range(2):
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                return json.load(response)["results"]
        except Exception as error:
            print("api error", committee_id, error)
            time.sleep(20)
    return []

rows = []
DONE = {"C00917062","C00917617","C00914143","C00932830","C00846089","C00945931","C00903062","C00912212","C00915991","C00923441"}
for (committee_id,) in con.sql("select committee_id from f order by gap_cents desc").fetchall():
    if committee_id in DONE:
        continue
    for rep in reports(committee_id):
        rows.append((
            committee_id, rep.get("report_type"), rep.get("report_year"), int(rep.get("file_number") or 0),
            rep.get("amendment_indicator"), bool(rep.get("most_recent")), bool(rep.get("is_amended")),
            rep.get("coverage_start_date", "")[:10], rep.get("coverage_end_date", "")[:10],
            cents(rep.get("individual_itemized_contributions_period")),
            cents(rep.get("individual_itemized_contributions_ytd")),
            cents(rep.get("individual_unitemized_contributions_period")),
        ))
    time.sleep(4)
con.sql("""create table api (committee_id varchar, rpt varchar, yr int, file_num bigint, amnd varchar,
    most_recent boolean, is_amended boolean, cs varchar, ce varchar, item_period bigint, item_ytd bigint, unitem_period bigint)""")
con.executemany("insert into api values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
print("api reports fetched:", len(rows))

print("== H. every report FEC lists, with the rows we hold for that filing")
con.sql("""
with by_file as (select committee_id, file_num, sum(cents) cents, count(*) n from g group by all)
select api.committee_id, api.rpt, api.cs, api.ce, api.file_num, api.amnd, api.most_recent, api.is_amended,
    api.item_period / 100 report_itemized, by_file.cents / 100 rows_for_this_filing,
    (coalesce(by_file.cents, 0) - api.item_period) / 100 rows_minus_report, api.unitem_period / 100 report_unitemized
from api left join by_file using (committee_id, file_num)
order by api.committee_id, api.ce, api.file_num
""").show(**SHOW)

print("== K. rows behind three mismatched reports")
con.sql("""
select committee_id, rpt, file_num, pgi, tt, name, dt, cents / 100 dollars, left(coalesce(memo_text, ''), 50) memo_text
from r where not is_memo and tt in ('15', '15E') and (
    (committee_id = 'C00914143' and file_num = 1995606)
    or (committee_id = 'C00846089' and file_num = 1966358)
    or (committee_id = 'C00912212' and file_num in (1984891, 1994744)))
order by committee_id, file_num, dt
""").show(**SHOW)
print("== L. C00945931 Q2 and C00932830 Q1: rows by election and size")
con.sql("""
select committee_id, file_num, pgi, cents / 100 dollars, count(*) n
from g where (committee_id = 'C00945931' and file_num = 1997543) or (committee_id = 'C00932830' and file_num = 1987428)
group by all having cents >= 300000 order by 1, 2, 3, 4
""").show(**SHOW)
