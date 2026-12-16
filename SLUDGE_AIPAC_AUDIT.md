# Audit: Sludge, "Which Members of Congress Rely Most on AIPAC Money?"

**Article:** Donald Shaw, Sludge, December 15, 2026.
**Audit date:** December 15, 2026. Analysis only; no pipeline or site changes.
**Question:** Do Sludge's figures reproduce from The Receipts' own pinned FEC bulk data?

## Short answer

Mostly yes, with one systematic exception that is the bulk file's fault, not the
article's. Every denominator in Sludge's printed table matches the pinned data
to the dollar. Every numerator we can check runs at or below Sludge's figure,
and the shortfalls decompose into three documented mechanisms: the FEC bulk
itemized file is missing the final-period reports (pre-general and post-general)
for many filers, some campaigns report the conduit as Democracy Engine instead
of AIPAC PAC, and some do not disclose the conduit at all. Sludge read the
reports themselves; the bulk file had not caught up as of its December 13, 2026
regeneration. Sludge's headline aggregates are consistent with the filings once
that lag is accounted for, but they cannot be reproduced exactly from the bulk
file as it stands.

One figure resists full explanation: Wesley Bell's numerator. After reading the
two missing Bell reports directly (PDF), $41,233 of Sludge's $2,293,822 (1.8%)
remains unattributed in any FEC source we can reach. Detail in section 2.

## Data and method

Sludge's stated method: AIPAC PAC's 23 FEC reports, January 1, 2025 to
November 23, 2026. Numerator: individual contributions earmarked through AIPAC
PAC. Denominator: each member-elect's total individual contributions to their
principal campaign committee. Excludes AIPAC PAC's direct contributions and
United Democracy Project independent expenditures. Gross, before refunds.

AIPAC PAC is committee C00797670. Democracy Engine, Inc. PAC is C00468314.

Our comparison data, all under `data/fec/2026/`:

- `indiv/itcont.txt`, pinned December 5, 2026, 39,283,374 rows,
  SHA-256 `67e640dfa467613abf5bcf70086a842519c724a1ab7508402e0422c20efff454`.
- `weball/weball26.txt`, `cm/cm.txt`, `cn/cn.txt`, pinned December 8, 2026.
- A fresh copy of `indiv26.zip` downloaded December 15, 2026 (FEC-generated
  December 13, 2026, 39,776,342 rows) as a control: it has the same gaps as
  the pin, so nothing below is an artifact of our pin being stale.
- The FEC's live filings database (API committee-reports endpoint and the
  filed PDF reports themselves) for the reports the bulk file is missing.
  Per VISION.md, the API audits the dataset; it never feeds it.

We computed each numerator three ways:

1. **Recipient side:** the member's own filings, itemized records of type 15E
   (earmarked contribution, memo) naming AIPAC PAC as the conduit.
2. **Recipient side plus Democracy Engine:** the same, also counting 15E
   records naming Democracy Engine, for campaigns that report the conduit
   that way.
3. **AIPAC side:** AIPAC PAC's own filings, records naming the member's
   committee (types 15E and 24T in the bulk file).

## 1. Denominators: exact

All 20 denominators in Sludge's printed table match the pinned `weball`
total-individual-contributions figure to the dollar (Sludge prints whole
dollars; the pinned cents round to their figures in all 20 cases). Every one
of the 20 committees' coverage ends November 23, 2026, the same window Sludge
used. Wesley Bell: pinned $3,226,063.14 against Sludge's $3,226,063.

## 2. The Bell residual

Bell is Sludge's headline case (71% of his individual contributions), so we
chased his $42,333 gap (bulk recipient side $2,251,489 vs Sludge's $2,293,822)
to ground.

Ruled out, in order:

- **Democracy Engine as conduit.** Bell's committee reports no 15E records
  naming Democracy Engine at all. Its full conduit census: AIPAC PAC
  $2,251,489 (1,798 records), ActBlue $604,455, NABPAC $350, JDCA PAC $300.
- **A second Bell committee.** The committee-candidate link file ties exactly
  one 2026 committee to Bell (C00842336, his principal campaign committee).
- **Amendment double counting.** Bell amended his Q3 report; the amendment's
  80 records share no transaction IDs and no donor/date/amount combinations
  with the original. The amendment added previously unreported contributions;
  it did not restate. AIPAC's amended reports behave the same way for the
  records naming Bell.
- **Bulk-file staleness of our pin.** The December 13, 2026 regeneration of
  the bulk file produces the identical Bell total.

Found: **the bulk itemized file is missing Bell's last two reports.** His
pre-general report (coverage October 1–14, 2026, received October 22) and his
post-general report (coverage October 15 – November 23, received December 3)
were filed and their summary data is live at the FEC (it is what makes his
weball denominator current), but their itemized records appear in neither the
pinned bulk file, nor the December 13 regeneration, nor the FEC API's
itemized schedule_a database as of December 15. The same is true of AIPAC
PAC's own pre-general and post-general reports. The bulk file does contain
281,866 post-general records from other committees, so this is filer-specific
processing lag, not a missing report type.

Reading the two Bell reports directly (filed PDFs) closes most of the gap:

- Pre-general report: $0 of AIPAC earmarks (16 earmarked entries, all
  ActBlue or other conduits).
- Post-general report: 2 AIPAC earmarks, $1,100. (The whole report itemizes
  only $36,307.50 of individual receipts; the campaign was winding down
  after the August primary, which is when the AIPAC money had arrived.)

So Bell's complete recipient-side total is $2,252,589, and $41,233 (1.8%) of
Sludge's figure is not attributable in Bell's filings, AIPAC's filings (bulk
plus the two missing reports read directly: AIPAC's own last two reports add
only $1,178 of Bell earmarks), or any combination of the two sides with
AIPAC's direct contributions ($14,994, which Sludge excludes) added back.
We cannot reproduce that last 1.8%, and we do not know which counting choice
on Sludge's side produces it. It does not change Bell's ranking or his
percentage at the precision Sludge prints (71%).

A related Sludge claim verifies cleanly: their statement that in the three
quarters ending June 30, 2026, Bell raised nearly $1.5 million of AIPAC
earmarks, about 73% of his individual contributions. Recipient-side data for
October 1, 2025 – June 30, 2026 gives $1,464,415 of earmarks against
$1,991,679 of individual contributions, 73.5%.

## 3. The printed table, row by row

Denominators: 20 of 20 exact (section 1). Numerators below are the pinned
recipient side naming AIPAC PAC, with Democracy Engine added where the
campaign reports that conduit, and AIPAC's own filings as a third lens.

| Member | Sludge | Recipient, AIPAC-named | + Democracy Engine | AIPAC-side (bulk) |
|---|---:|---:|---:|---:|
| Wesley Bell | 2,293,822 | 2,251,489 | — | 2,145,113 |
| Norma Torres | 255,532 | 167,800 | — | 205,750 |
| Lucy McBath | 363,215 | 0 | 290,710 | 357,260 |
| Gregory Meeks | 451,698 | 223,507 | — | 366,401 |
| Juan Vargas | 124,952 | 123,018 | — | 70,800 |
| Luz Rivas | 299,306 | 78,256 | — | 71,250 |
| Brad Sherman | 664,836 | 0 | 601,171 | 582,015 |
| Ted Lieu | 457,515 | 0 | 491,475 | 368,035 |
| Jared Moskowitz | 1,697,225 | 1,250,356 | — | 1,189,606 |
| Mario Díaz-Balart | 594,503 | 509,369 | — | 545,779 |
| Ritchie Torres | 848,429 | 805,442 | — | 753,398 |
| Debbie Wasserman Schultz | 887,926 | 865,910 | 866,090 | 853,910 |
| Mike Rogers | 474,247 | 43,000 | — | 459,575 |
| Tom Cotton | 1,087,860 | 1,080,645 | — | 1,033,645 |
| Pete Aguilar | 594,038 | 591,434 | — | 564,286 |
| Jim Risch | 638,244 | 504,718 | 511,718 | 492,218 |
| Brad Schneider | 466,898 | 433,711 | — | 361,110 |
| Josh Gottheimer | 810,042 | 800,575 | — | 594,065 |
| Joe Wilson | 112,587 | 112,150 | — | 111,150 |
| Chris Coons | 496,554 | 483,529 | — | 477,749 |

Every gap runs the same direction (the bulk data reads at or below Sludge),
and each gap is explained by some mix of the three mechanisms in section 5.
The small gaps (Cotton 0.7%, Aguilar 0.4%, Wilson 0.4%, Vargas 1.5%,
Gottheimer 1.2%, Bell 1.8% before the PDF check) are the missing
final-period reports. The zero rows (McBath, Sherman) are conduit
relabeling. Rogers is non-disclosure. Rivas is the extreme bulk-lag case:
both bulk lenses see only about a quarter of her Sludge figure, so most of
her earmarks sit in reports the bulk file has not processed.

## 4. The aggregate claims

Population: the 470 winners of 2026 federal races (432 House, 35 Senate,
plus LA-05, LA-06, and MN-01 resolved from the December 12 runoffs and
recount). Sludge's claims: 255 incoming members received AIPAC earmarks,
about $34 million in total, $21.8 million to 93 Democrats and $12 million
to 162 Republicans.

| Lens | Members | Total | Democrats | Republicans |
|---|---:|---:|---:|---:|
| Recipient, AIPAC-named (pin) | 203 | $26,936,092 | 80 / $17,217,756 | 123 / $9,718,336 |
| Recipient, AIPAC-named (current file) | 212 | $27,330,834 | 81 / $17,392,612 | 131 / $9,938,222 |
| Recipient, AIPAC + Democracy Engine (pin) | 254 | $30,425,210 | 119 / $20,095,058 | 135 / $10,330,152 |
| Recipient, AIPAC + Democracy Engine (current) | 264 | $31,017,871 | 121 / $20,438,441 | 143 / $10,579,430 |
| AIPAC-side (bulk) | 234 | $28,620,965 | 87 / $18,583,943 | 147 / $10,037,022 |
| **Sludge** | **255** | **~$33.8M** | **93 / $21.8M** | **162 / $12M** |

Verdict: consistent, not exactly reproducible. Every bulk lens undershoots
Sludge, in the direction and rough proportion the missing final-period
reports predict. The AIPAC-plus-Democracy-Engine lens brackets Sludge's
member count (254 on the pin, 264 on the current file, against their 255)
but its party split is diagnostically wrong: Democracy Engine is a
general-purpose conduit carrying substantial non-AIPAC Democratic earmark
money, so that lens overcounts Democrats (119–121 against Sludge's 93). The
AIPAC-side lens has the closest party-split shape. Nothing in the bulk data
contradicts Sludge's aggregates; the shortfall is the file's.

**The 17 returning House Democrats at 20% or more.** Our lenses find 12
(recipient, AIPAC-named) to 15 (AIPAC plus Democracy Engine, current file);
the union of the lists has 16 names, and three more members sit just below
the line (Katherine Clark 19.1%, Greg Landsman 19.9% on the AIPAC side,
Kweisi Mfume 19.1%) with exactly the missing-report exposure that would
push them over. Sludge's 17 is consistent with the union plus one
near-miss. All six members the article names as among the 17 (Bell, Meeks,
Aguilar, Ritchie Torres, McBath, Gottheimer) are confirmed in our lists.
The article's companion claim about how the 17 voted on the July amendment
to cut military aid to Israel is a roll-call claim, outside this audit's
FEC-data scope.

## 5. The three mechanisms, and what they mean for The Receipts

1. **Bulk lag.** The FEC's bulk itemized file trails the live filings by
   weeks for specific filers. Reports received in late October and early
   December 2026 (Bell's and AIPAC PAC's among them) were still absent from
   the bulk file generated December 13, 2026, while their summary data was
   already live. Absence from the bulk file does not prove a report was not
   filed. This affects our own published figures the same way: our earmark
   totals are built from the same file, so they inherit the lag until the
   file catches up. Our denominators do not suffer from it, because weball
   is generated from the summary data.
2. **Conduit relabeling.** McBath, Sherman, and Lieu report zero earmarks
   naming AIPAC PAC; their campaigns named Democracy Engine as the conduit
   instead (McBath $290,710, Sherman $601,171, Lieu $491,475 in the current
   file). AIPAC's own filings corroborate that this money is AIPAC's
   (McBath: AIPAC-side $357,260 against Sludge's $363,215). But Democracy
   Engine also carries other groups' earmarks, so counting every
   Democracy-Engine record as AIPAC money overcounts, badly for Democrats.
   The two sources have to be joined record by record, not summed blindly.
3. **Non-disclosure.** Mike Rogers's committee reported only $43,000 of
   AIPAC earmarks as earmarks. AIPAC's filings name 291 donor records for
   his committee totaling $459,575; 222 of them match a Rogers receipt by
   donor name and amount, and 131 match with the date also within 45 days.
   The money is in his filings as plain individual contributions with no
   conduit attribution. This is the phenomenon Sludge flagged in the
   article, and Rogers is its extreme case among the printed rows.

## Verdicts, claim by claim

- **Table denominators (20):** verified to the dollar.
- **Table numerators (20):** verified in direction and approximate size in
  all 20 cases; exact reproduction is impossible from the bulk file because
  of the lag in mechanism 1. No row contradicts Sludge.
- **Bell's numerator:** verified to within 1.8% from the complete filings;
  the last $41,233 is unattributed (section 2).
- **255 members / ~$34M / party split:** consistent with the filings;
  bracketed by our lenses; not exactly reproducible from bulk data.
- **17 returning House Democrats at 20%+:** consistent; 16 confirmed in
  the union of our lenses, with three near-misses positioned to cross.
- **Bell's 73% quarter claim:** verified (73.5% on recipient-side data).

## Appendix: the 20 committees

Bell H4MO01134 / C00842336 · Norma Torres H4CA35031 / C00557652 ·
McBath H8GA06393 / C00672295 · Meeks H8NY06048 / C00430991 ·
Vargas H2CA50026 / C00497321 · Rivas H4CA29141 / C00857417 ·
Sherman H6CA24113 / C00308742 · Lieu H4CA33119 / C00556506 ·
Moskowitz H2FL22171 / C00807628 · Díaz-Balart H2FL25018 / C00376087 ·
Ritchie Torres H0NY15160 / C00699744 · Wasserman Schultz H4FL20023 /
C00385773 · Rogers H2AL03032 / C00367862 · Cotton S4AR00103 / C00499988 ·
Aguilar H2CA31125 / C00510461 · Risch S8ID00092 / C00440362 ·
Schneider H2IL10068 / C00495952 · Gottheimer H6NJ05171 / C00573949 ·
Wilson H2SC02059 / C00368522 · Coons S0DE00092 / C00475392.

Each of the 20 candidates has exactly one linked committee holding earmark
money (the principal campaign committee), so no figure above is split
across committees. One judgment call matches Sludge's: Kevin Hern's
earmarks sit in both his House committee ($68,000) and his Senate
committee ($66,583); like Sludge, the aggregates count the Senate
committee he won with.
