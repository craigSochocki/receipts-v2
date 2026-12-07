"""One-off check for Craig: does any Clean or Career Clean money reach candidates only through the individual file?

Reads, for one cycle: cm, ccl, pas2, and two extracts of indiv made by the workflow:
earmarks.txt (rows naming another committee, other than ActBlue and WinRed, or naming AIPAC in the memo)
and entities.txt (totals by recipient committee for rows whose donor is not an individual).
"""

import sys

import duckdb

AIPAC, UDP = "C00797670", "C00799031"
cycle, folder, seeds = sys.argv[1], sys.argv[2], sys.argv[3]
db = duckdb.connect()

INDIV = ["CMTE_ID", "AMNDT_IND", "RPT_TP", "PGI", "IMAGE_NUM", "TP", "ENTITY_TP", "NAME", "CITY", "STATE", "ZIP",
         "EMPLOYER", "OCCUPATION", "DT", "AMT", "OTHER_ID", "TRAN_ID", "FILE_NUM", "MEMO_CD", "MEMO_TEXT", "SUB_ID"]
PAS2 = INDIV[:16] + ["CAND_ID"] + INDIV[16:]
CCL = ["CAND_ID", "CAND_YR", "FEC_YR", "CMTE_ID", "CMTE_TP", "CMTE_DSGN", "LINKAGE_ID"]
CM = ["CMTE_ID", "CMTE_NM", "TRES_NM", "ST1", "ST2", "CITY", "ST", "ZIP", "DSGN", "CMTE_TP", "PTY", "FREQ", "ORG_TP",
      "CONNECTED_ORG_NM", "CAND_ID"]


def load(name, path, columns):
    cols = ", ".join(f"'{c}': 'VARCHAR'" for c in columns)
    db.execute(f"create table {name} as select * from read_csv('{path}', delim='|', header=false, quote='',"
               f" escape='', columns={{{cols}}})")


load("cm", f"{folder}/cm.txt", CM)
load("ccl", f"{folder}/ccl.txt", CCL)
load("pas2", f"{folder}/itpas2.txt", PAS2)
load("earmarks", f"{folder}/earmarks.txt", INDIV)
db.execute(f"create table entities as select * from read_csv('{folder}/entities.txt', delim='|', header=false,"
           " columns={'CMTE_ID': 'VARCHAR', 'ENTITY_TP': 'VARCHAR', 'TP': 'VARCHAR', 'N': 'BIGINT', 'AMT': 'DOUBLE'})")
db.execute(f"create table codes as select * from read_csv('{seeds}/corporate_pac_codes.csv', header=true)")
db.execute("""create table owners as
    select CMTE_ID, min(CAND_ID) as CAND_ID from ccl where left(CAND_ID, 1) in ('H', 'S') group by CMTE_ID""")
db.execute("""create table corporate as select CMTE_ID from cm
    where CMTE_TP in (select code from codes where field = 'committee_type')
      and ORG_TP in (select code from codes where field = 'organization_type')""")


def show(title, sql):
    print(f"\n## {cycle}: {title}")
    rel = db.sql(sql)
    print("\t".join(rel.columns))
    for row in rel.fetchall():
        print("\t".join("" if v is None else str(v) for v in row))


def dollars(expr):
    return f"round(sum(cast({expr} as double)), 2)"


# 1. AIPAC as filed by AIPAC in pas2 (what the rule reads), by candidate, earmarks apart from its own gifts.
db.execute(f"""create table aipac_pas2 as
    select coalesce(o.CAND_ID, p.CAND_ID) as cand, p.TP, p.MEMO_CD,
           upper(p.MEMO_TEXT) like '%EARMARK%' as earmark, cast(p.AMT as double) as amt
    from pas2 p left join owners o on o.CMTE_ID = p.OTHER_ID
    where p.CMTE_ID = '{AIPAC}'""")
show("AIPAC rows in pas2, by kind", f"""
    select TP, MEMO_CD, earmark, count(*) as rows, {dollars('amt')} as dollars, count(distinct cand) as candidates
    from aipac_pas2 group by all order by dollars desc""")

# 2. The recipients' side: individual-file rows earmarked through AIPAC (OTHER_ID is AIPAC, or memo names it).
db.execute(f"""create table aipac_indiv as
    select o.CAND_ID as cand, e.CMTE_ID, e.TP, e.MEMO_CD, e.MEMO_TEXT, cast(e.AMT as double) as amt,
           e.OTHER_ID = '{AIPAC}' as by_id
    from earmarks e left join owners o on o.CMTE_ID = e.CMTE_ID
    where e.CMTE_ID <> '{AIPAC}'
      and (e.OTHER_ID = '{AIPAC}' or upper(e.MEMO_TEXT) like '%AIPAC%' or upper(e.MEMO_TEXT) like '%AMERICAN ISRAEL%')""")
show("individual-file rows earmarked through AIPAC, as recipients reported them", f"""
    select TP, by_id, MEMO_CD, count(*) as rows, {dollars('amt')} as dollars, count(distinct cand) as candidates,
           count(*) filter (where cand is null) as rows_no_candidate
    from aipac_indiv group by all order by dollars desc""")
show("AIPAC's own individual-file rows (gifts it took in as conduit)", f"""
    select TP, OTHER_ID is not null as names_recipient, count(*) as rows, {dollars('AMT')} as dollars
    from earmarks where CMTE_ID = '{AIPAC}' group by all order by dollars desc""")

# 3. Per candidate: pas2 earmarks vs recipient-reported earmarks.
db.execute("""create table compare as
    with p as (select cand, count(*) as pas2_rows, sum(amt) as pas2_dollars from aipac_pas2
               where earmark and cand is not null group by cand),
         i as (select cand, count(*) as indiv_rows, sum(amt) as indiv_dollars from aipac_indiv
               where cand is not null and MEMO_CD is distinct from 'X' group by cand)
    select coalesce(p.cand, i.cand) as cand, pas2_rows, round(pas2_dollars, 2) as pas2_dollars,
           indiv_rows, round(indiv_dollars, 2) as indiv_dollars
    from p full join i using (cand)""")
show("per-candidate totals", """
    select count(*) as candidates,
           count(*) filter (where pas2_rows is not null and indiv_rows is not null) as both,
           count(*) filter (where pas2_rows is null) as only_indiv,
           count(*) filter (where indiv_rows is null) as only_pas2,
           round(sum(pas2_dollars), 2) as pas2_dollars, round(sum(indiv_dollars), 2) as indiv_dollars
    from compare""")
show("candidates found only in the individual file", """
    select cand, indiv_rows, indiv_dollars from compare where pas2_rows is null order by indiv_dollars desc""")
show("candidates whose two sides differ by more than $1,000", """
    select * from compare where pas2_rows is not null and indiv_rows is not null
      and abs(pas2_dollars - indiv_dollars) > 1000 order by abs(pas2_dollars - indiv_dollars) desc limit 25""")

# 4. Other conduits: earmarked rows to candidates through any committee but ActBlue and WinRed.
show("conduits in the individual file (to candidate committees), with their own pas2 filings", f"""
    with e as (select e.OTHER_ID as conduit, count(*) as rows, sum(cast(e.AMT as double)) as amt,
                      count(distinct o.CAND_ID) as candidates
               from earmarks e join owners o on o.CMTE_ID = e.CMTE_ID
               where e.OTHER_ID is not null and e.CMTE_ID <> e.OTHER_ID group by e.OTHER_ID),
         p as (select CMTE_ID as conduit, count(*) as pas2_rows, sum(cast(AMT as double)) as pas2_amt
               from pas2 group by CMTE_ID)
    select e.conduit, cm.CMTE_NM, cm.CMTE_TP, cm.ORG_TP, e.conduit in (select CMTE_ID from corporate) as corporate_pac,
           e.conduit in ('{AIPAC}', '{UDP}') as named_bloc, e.rows, round(e.amt, 2) as dollars, e.candidates,
           p.pas2_rows, round(p.pas2_amt, 2) as pas2_dollars
    from e left join cm on cm.CMTE_ID = e.conduit left join p using (conduit)
    order by corporate_pac desc, named_bloc desc, e.amt desc limit 60""")
show("corporate-PAC or named-bloc conduits whose earmarks appear only in the individual file", f"""
    with e as (select e.OTHER_ID as conduit, sum(cast(e.AMT as double)) as amt, count(*) as rows
               from earmarks e join owners o on o.CMTE_ID = e.CMTE_ID
               where e.OTHER_ID is not null and e.CMTE_ID <> e.OTHER_ID group by e.OTHER_ID)
    select e.conduit, cm.CMTE_NM, e.rows, round(e.amt, 2) as dollars
    from e left join cm on cm.CMTE_ID = e.conduit
    where (e.conduit in (select CMTE_ID from corporate) or e.conduit in ('{AIPAC}', '{UDP}'))
      and e.conduit not in (select CMTE_ID from pas2)""")

# 5. Non-individual donors in the individual file, to candidate committees.
show("non-individual donors in the individual file, to candidate committees", """
    select ENTITY_TP, TP, sum(N) as rows, round(sum(AMT), 2) as dollars, count(distinct o.CAND_ID) as candidates
    from entities join owners o using (CMTE_ID) group by all order by dollars desc limit 30""")
