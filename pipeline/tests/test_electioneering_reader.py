from datetime import date

from fec.electioneering_reader import to_communication

ROW = {
    "CANDIDATE_ID": "S6IA00314",
    "CANDIDATE_NAME": "ARENHOLZ, ASHLEY HINSON",
    "CANDIDATE_OFFICE": "S",
    "CANDIDATE_STATE": "IA",
    "CANDIDATE_DISTRICT": "00",
    "COMMITTEE_ID": "C30003628",
    "COMMITTEE_NAME": "ALLIANCE FOR A BETTER FUTURE INC",
    "SB_IMAGE_NUM": "202609189904413874",
    "PAYEE_NAME": "ASCENT MEDIA LLC",
    "PAYEE_STREET": "1001 CONNECTICUT AVE NW STE 206",
    "PAYEE_CITY": "WASHINGTON",
    "PAYEE_STATE": "DC",
    "DISBURSEMENT_DESCRIPTION": "MEDIA PRODUCTION",
    "DISBURSEMENT_DATE": "18-SEP-26",
    "COMMUNICATION_DATE": "19-SEP-26",
    "PUBLIC_DISBURSEMENT_DATE": "19-SEP-26",
    "REPORTED_DISBURSEMENT_AMOUNT": "833.33",
    "NUMBER_OF_CANDIDATES": "1",
    "CALCULATED_CANDIDATE_SHARE": "833.33",
}


def test_communication_maps_the_candidate_share() -> None:
    communication = to_communication(ROW)
    assert communication.committee_id.value == "C30003628"
    assert communication.candidate_id.value == "S6IA00314"
    assert communication.share_cents == 83333
    assert communication.date == date(2026, 9, 19)


def test_communication_tolerates_a_row_with_no_candidate_id() -> None:
    row = {**ROW, "CANDIDATE_ID": ""}
    assert to_communication(row).candidate_id is None
