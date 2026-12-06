from datetime import date

from fec.committee_transaction_reader import to_committee_transaction


def committee_transaction_fields() -> list[str]:
    line = (
        "C00394957|A|Q1|G2024|202504229756374830|11J|ORG|"
        "SAN MANUEL BAND OF MISSION INDIANS|LOS ANGELES|CA|900713301|||10212024|"
        "1000||SA.4437763.24.133|1889937|X|"
        "TRANSFER FROM SLF - JOINT FUNDRAISING COMMITTEE|4042420251186576441"
    )
    return line.split("|")


def test_committee_transaction_reader_maps_the_money_facts() -> None:
    transaction = to_committee_transaction(committee_transaction_fields())
    assert transaction.committee_id.value == "C00394957"
    assert transaction.name == "SAN MANUEL BAND OF MISSION INDIANS"
    assert transaction.transaction_type == "11J"
    assert transaction.date == date(2024, 10, 21)
    assert transaction.amount_cents == 100000
    assert transaction.memo_entry is True
