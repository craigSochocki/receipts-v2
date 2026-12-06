from datetime import date
from itertools import islice
from pathlib import Path

import pytest

from fec.files import FILES
from fec.operating_reader import read_operating_expenditures, to_operating_expenditure

ROOT = Path(__file__).parent.parent
def operating_fields() -> list[str]:
    line = (
        "C00418103|N|2025|M2|202502209753496748|21B|F3X|SB|BANK OF AMERICA|"
        "WILMINGTON|DE|19886|01/31/2025|54.67||"
        "CREDIT CARD PAYMENT (SEE ATTACHED MEMOS)|||||ORG|4022020251177632030|"
        "1877505|SB21B.7331||"
    )
    return line.split("|")


def test_operating_reader_maps_the_money_facts() -> None:
    expenditure = to_operating_expenditure(operating_fields())
    assert expenditure.committee_id.value == "C00418103"
    assert expenditure.payee_name == "BANK OF AMERICA"
    assert expenditure.purpose == "CREDIT CARD PAYMENT (SEE ATTACHED MEMOS)"
    assert expenditure.date == date(2025, 1, 31)
    assert expenditure.amount_cents == 5467
    assert expenditure.memo_entry is False


@pytest.mark.local_pin
def test_operating_reader_streams_the_real_pin() -> None:
    pin = ROOT / FILES["oppexp"].pinned_path(2026)
    first_thousand = list(islice(read_operating_expenditures(pin), 1000))
    assert len(first_thousand) == 1000
    assert all(e.sub_id > 0 for e in first_thousand)
