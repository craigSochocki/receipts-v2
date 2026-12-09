## Published tables, a preview

### candidates
4,125 rows. Columns: candidate_id VARCHAR, office VARCHAR, filed_name VARCHAR, display_name VARCHAR, party VARCHAR, state VARCHAR, district VARCHAR, is_incumbent BOOLEAN

| candidate_id | office | filed_name | display_name | party | state | district | is_incumbent |
| --- | --- | --- | --- | --- | --- | --- | --- |
| H0AL01055 | H | CARL, JERRY LEE, JR | Jerry Lee Carl Jr. | REP | AL | 01 | False |
| H0AL07086 | H | SEWELL, TERRI A. | Terri A. Sewell | DEM | AL | 07 | True |
| H0AR01083 | H | CRAWFORD, ERIC ALAN RICK | Eric Alan Rick Crawford | REP | AR | 01 | True |

### committees
4,290 rows. Columns: candidate_id VARCHAR, office VARCHAR, committee_id VARCHAR, designation VARCHAR, has_other_candidate_ids BOOLEAN

| candidate_id | office | committee_id | designation | has_other_candidate_ids |
| --- | --- | --- | --- | --- |
| H0AZ02216 | H | C00939009 | P | False |
| H0CA35146 | H | C00730812 | P | False |
| H0FL03175 | H | C00730895 | P | False |

### contributions
9,525,063 rows. Columns: source_id VARCHAR, source_file VARCHAR, candidate_id VARCHAR, office VARCHAR, committee_id VARCHAR, donor_kind VARCHAR, donor_committee_id VARCHAR, contributor_name VARCHAR, city VARCHAR, employer VARCHAR, contribution_date DATE, amount_cents BIGINT, is_memo BOOLEAN, image_number VARCHAR, file_number VARCHAR

| source_id | source_file | candidate_id | office | committee_id | donor_kind | donor_committee_id | contributor_name | city | employer | contribution_date | amount_cents | is_memo | image_number | file_number |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 4080520261555596610 | indiv | H2TX31044 | H | C00371203 | individual |  | MILLER, JEFF | MILTON | BALLARD PARTNERS | 2026-06-15 | 100000 | False | 202607159875692175 | 1995634 |
| 4081020261570669161 | indiv | H6NJ07250 | H | C00909580 | individual |  | GARNER, ELIZABETH | MONTCLAIR | KNI HEALTH CONSULTANTS | 2026-06-15 | 10000 | False | 202607159875692280 | 1995636 |
| 4081020261570669171 | indiv | H6NJ07250 | H | C00909580 | individual |  | GOODMAN, SUSAN | NEW PROVIDENCE | NOT EMPLOYED | 2026-06-15 | 1000 | False | 202607159875692284 | 1995636 |

### candidate_totals
4,125 rows. Columns: candidate_id VARCHAR, office VARCHAR, individual_itemized_cents BIGINT, individual_unitemized_cents BIGINT, fec_summary_status VARCHAR, committee_contributions_cents BIGINT, as_of DATE, rows_thru DATE

| candidate_id | office | individual_itemized_cents | individual_unitemized_cents | fec_summary_status | committee_contributions_cents | as_of | rows_thru |
| --- | --- | --- | --- | --- | --- | --- | --- |
| H2MI10150 | H | 1212500 | 2208850 | behind | 22850000 | 2025-12-23 | 2026-09-28 |
| H8PA07200 | H | 59636800 | 9713426 | behind | 56857800 | 2026-11-23 | 2026-10-06 |
| H2OH01194 | H | 313304900 | 35519794 | behind | 114202200 | 2026-11-23 | 2026-10-14 |

### donor_blocs
1,811 rows. Columns: donor_committee_id VARCHAR, bloc VARCHAR, rule VARCHAR

| donor_committee_id | bloc | rule |
| --- | --- | --- |
| C00797670 | aipac | listed as AIPAC in named_committees |
| C00000059 | corporate_pac | PAC sponsored by a corporation |
| C00002790 | corporate_pac | PAC sponsored by a corporation |

### candidate_bloc_money
1,077 rows. Columns: candidate_id VARCHAR, office VARCHAR, bloc VARCHAR, rule VARCHAR, amount_cents BIGINT, contribution_count BIGINT

| candidate_id | office | bloc | rule | amount_cents | contribution_count |
| --- | --- | --- | --- | --- | --- |
| S6VA00093 | S | corporate_pac | PAC sponsored by a corporation | 134295000 | 628 |
| H6NY03247 | H | corporate_pac | PAC sponsored by a corporation | 61800000 | 311 |
| H0TX13228 | H | corporate_pac | PAC sponsored by a corporation | 22950000 | 84 |

### outside_spending
981,066 rows. Columns: cycle BIGINT, spender_committee_id VARCHAR, spender_is_party BOOLEAN, candidate_id VARCHAR, stance VARCHAR, election VARCHAR, amount_cents BIGINT, expenditure_date DATE, file_number VARCHAR, transaction_id VARCHAR, image_number VARCHAR, source_id VARCHAR, source_file VARCHAR

| cycle | spender_committee_id | spender_is_party | candidate_id | stance | election | amount_cents | expenditure_date | file_number | transaction_id | image_number | source_id | source_file |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1980 | C00109603 | False | S4ID00026 | oppose |  | 287400 | 1979-08-29 |  |  | 80031514522 | 3062020110012856332 | pas2 |
| 1980 | C00109603 | False | S4ID00026 | oppose |  | 118500 | 1979-08-28 |  |  | 80031514522 | 3062020110012877285 | pas2 |
| 1980 | C00110064 | False | S4ID00026 | oppose |  | 97500 | 1979-06-30 |  |  | 79031412950 | 3062020110012847801 | pas2 |

### race_results
1,805 rows. Columns: race_id VARCHAR, chamber VARCHAR, state VARCHAR, district VARCHAR, ballot_name VARCHAR, party VARCHAR, votes BIGINT, share_pct DECIMAL(5,2), outcome VARCHAR, status VARCHAR, reason VARCHAR, called_utc TIMESTAMP, candidate_id VARCHAR, match_route VARCHAR, source VARCHAR, source_url VARCHAR

| race_id | chamber | state | district | ballot_name | party | votes | share_pct | outcome | status | reason | called_utc | candidate_id | match_route | source | source_url |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AK-AL | H | AK | 00 | Nick Begich III | REP | 136402 | 47.60 | won | final |  |  | H2AK01083 | scored | civicAPI | https://civicapi.org/race/86915 |
| AK-AL | H | AK | 00 | Bill Hill | OTH | 119899 | 41.84 | lost | final |  |  | H6AK01092 | exact | civicAPI | https://civicapi.org/race/86915 |
| AK-AL | H | AK | 00 | Eric Hafner | DEM | 22734 | 7.93 | lost | final |  |  | H4AK00164 | exact | civicAPI | https://civicapi.org/race/86915 |

### seats
1,070 rows. Columns: congress BIGINT, chamber VARCHAR, state VARCHAR, district VARCHAR, senate_class BIGINT, bioguide_id VARCHAR, candidate_id VARCHAR, name VARCHAR, party VARCHAR, caucus VARCHAR, basis VARCHAR, reason VARCHAR, race_id VARCHAR

| congress | chamber | state | district | senate_class | bioguide_id | candidate_id | name | party | caucus | basis | reason | race_id |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 119 | H | AK | 00 |  | B001323 | H2AK01083 | Nicholas J. Begich III | Republican |  | sworn |  |  |
| 119 | H | AL | 01 |  | M001212 | H8AL02171 | Barry Moore | Republican |  | sworn |  |  |
| 119 | H | AL | 02 |  | F000481 | H4AL02170 | Shomari Figures | Democrat |  | sworn |  |  |

### member_marks
2,122 rows. Columns: congress BIGINT, candidate_id VARCHAR, mark_kind VARCHAR, years VARCHAR, corporate_pac_kept_cents BIGINT, aipac_kept_cents BIGINT, refunded_cents BIGINT, udp_for_cents BIGINT, outside_for_cents BIGINT, outside_against_opponents_cents BIGINT, party_outside_cents BIGINT, mark VARCHAR, reasons VARCHAR, rule VARCHAR

| congress | candidate_id | mark_kind | years | corporate_pac_kept_cents | aipac_kept_cents | refunded_cents | udp_for_cents | outside_for_cents | outside_against_opponents_cents | party_outside_cents | mark | reasons | rule |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 120 | S6OR00110 | career | career | 682898300 | 4325000 | 21231500 | 0 | 34856100 | 0 | 6200 | not_clean | corporate_pac, aipac, outside_for | Not clean if the member kept any money from a corporate PAC… |
| 120 | H6WA09025 | career | career | 490920500 | 51181400 | 14515000 | 0 | 9144400 | 0 | 0 | not_clean | corporate_pac, aipac, outside_for | Not clean if the member kept any money from a corporate PAC… |
| 120 | H0KY05015 | career | career | 472968200 | 2840000 | 13825000 | 0 | 2723500 | 0 | 0 | not_clean | corporate_pac, aipac, outside_for | Not clean if the member kept any money from a corporate PAC… |

### employer_gifts
551,204 rows. Columns: candidate_id VARCHAR, office VARCHAR, employer VARCHAR, amount_cents BIGINT, contribution_count BIGINT, rows_thru DATE

| candidate_id | office | employer | amount_cents | contribution_count | rows_thru |
| --- | --- | --- | --- | --- | --- |
| S6NC00415 | S | TCCW INC | 4600 | 6 | 2026-06-25 |
| S6TX00511 | S | CHRISTUS HEALTH | 63700 | 14 | 2026-06-15 |
| H6MT01152 | H | HOWARD HUEBNER | 8000 | 6 | 2026-06-19 |

### roll_calls
9,022 rows. Columns: chamber VARCHAR, congress BIGINT, session BIGINT, roll_number BIGINT, vote_date DATE, question VARCHAR, result VARCHAR, swipe_kind VARCHAR, bill_key VARCHAR, document VARCHAR, title VARCHAR, amendment_number VARCHAR, amendment_purpose VARCHAR, yea BIGINT, nay BIGINT, present BIGINT, not_voting BIGINT, source_url VARCHAR

| chamber | congress | session | roll_number | vote_date | question | result | swipe_kind | bill_key | document | title | amendment_number | amendment_purpose | yea | nay | present | not_voting | source_url |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H | 115 | 1 | 1 | 2017-01-03 | Call by States | Passed |  |  | QUORUM |  |  |  | 0 | 0 | 434 | 1 | https://clerk.house.gov/evs/2017/roll001.xml |
| H | 115 | 1 | 2 | 2017-01-03 | Election of the Speaker | Ryan (WI) |  |  |  |  |  |  |  |  |  |  | https://clerk.house.gov/evs/2017/roll002.xml |
| H | 115 | 1 | 3 | 2017-01-03 | Table Motion to Refer | Passed |  | 115-hres-5 | H RES 5 | Adopting rules for the One Hundred Fifteenth Congress |  |  | 228 | 184 | 0 | 21 | https://clerk.house.gov/evs/2017/roll003.xml |

### votes
1,550,665 rows. Columns: chamber VARCHAR, congress BIGINT, session BIGINT, roll_number BIGINT, member_id VARCHAR, bioguide_id VARCHAR, party VARCHAR, state VARCHAR, position VARCHAR, position_as_filed VARCHAR

| chamber | congress | session | roll_number | member_id | bioguide_id | party | state | position | position_as_filed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H | 116 | 1 | 76 | S001211 | S001211 | D | AZ | yes | Yea |
| H | 116 | 1 | 76 | S001212 | S001212 | R | MN | yes | Yea |
| H | 116 | 1 | 76 | S001196 | S001196 | R | NY | yes | Yea |

### bills
20,371 rows. Columns: bill_key VARCHAR, congress BIGINT, bill_type VARCHAR, bill_number BIGINT, title VARCHAR, short_title VARCHAR, summary_text VARCHAR, summary_first_sentence VARCHAR, policy_area VARCHAR, sponsor_bioguide_id VARCHAR, cosponsor_count BIGINT, introduced_on DATE, latest_action_on DATE, latest_action VARCHAR, congressgov_url VARCHAR, source_url VARCHAR

| bill_key | congress | bill_type | bill_number | title | short_title | summary_text | summary_first_sentence | policy_area | sponsor_bioguide_id | cosponsor_count | introduced_on | latest_action_on | latest_action | congressgov_url | source_url |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 119-hconres-1 | 119 | hconres | 1 | Regarding consent to assemble outside the seat of governmen… |  | This concurrent resolution authorizes Congress to assemble … | This concurrent resolution authorizes Congress to assemble … | Congress | F000470 | 0 | 2025-01-03 | 2025-01-06 | Received in the Senate. | https://www.congress.gov/bill/119th-congress/house-concurre… | https://www.govinfo.go
| 119-hconres-10 | 119 | hconres | 10 | Emergency Border Control Resolution | Emergency Border Control Resolution | Emergency Border Control Resolution  This concurrent resolu… | This concurrent resolution establishes the congressional bu… | Economics and Public Finance | H001052 | 10 | 2025-02-10 | 2025-02-10 | Referred to the House Committee on the Budget. | https://www.congress.gov/bill/119
| 119-hconres-100 | 119 | hconres | 100 | Directing the President, pursuant to section 5(c) of the Wa… |  | This concurrent resolution directs the President to remove … | This concurrent resolution directs the President to remove … | International Affairs | F000477 | 0 | 2026-05-13 | 2026-05-13 | Referred to the House Committee on Foreign Affairs. | https://www.congress.gov/bill/119th-congre

##[group]Run python3 -c "import duckdb; duckdb.connect('pipeline/.build/receipts.duckdb', read_only=True).sql('select * from forecast_start_check').show(max_rows=100)"
