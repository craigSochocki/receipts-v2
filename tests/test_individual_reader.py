from datetime import date
from itertools import islice
from pathlib import Path

import pytest

from fec.files import FILES
from fec.individual_reader import read_contributions, to_contribution

ROOT = Path(__file__).parent.parent
def contribution_fields() -> list[str]:
    line = (
        "C90017492|N|Q3||202610159908867458|10|IND|HULL, MEGAN|PIEDMONT|CA|"
        "946113815|NOT EMPLOYED|NOT EMPLOYED|09182026|500||16888296|2023051|||"
        "4111020261657238228"
    )
    return line.split("|")


def test_contribution_reader_maps_the_money_facts() -> None:
    contribution = to_contribution(contribution_fields())
    assert contribution.committee_id.value == "C90017492"
    assert contribution.contributor_name == "HULL, MEGAN"
    assert contribution.state == "CA"
    assert contribution.transaction_type == "10"
    assert contribution.date == date(2026, 9, 18)
    assert contribution.amount_cents == 50000
    assert contribution.other_id is None
    assert contribution.memo_entry is False


def test_contribution_reader_reads_an_earmark_other_id() -> None:
    fields = contribution_fields()
    fields[15] = "C00000059"
    fields[19] = "EARMARKED FOR X"
    contribution = to_contribution(fields)
    assert contribution.other_id is not None
    assert contribution.other_id.value == "C00000059"
    assert contribution.memo_text == "EARMARKED FOR X"


@pytest.mark.local_pin
def test_contribution_reader_streams_the_real_pin() -> None:
    pin = ROOT / FILES["indiv"].pinned_path(2026)
    first_thousand = list(islice(read_contributions(pin), 1000))
    assert len(first_thousand) == 1000
    assert all(c.sub_id > 0 for c in first_thousand)
