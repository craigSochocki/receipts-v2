from fec.candidate import Party
from fec.summary_reader import to_summary

FIELDS = [
    "S6TX00388", "PAXTON, WARREN KENNETH JR.", "C", "2", "REP",
    "22327473.92", "853632.5", "17543065.62", "5419.73", "0",
    "4784408.3", "0", "0",
] + [""] * 17


def test_summary_maps_the_campaigns_own_totals() -> None:
    summary = to_summary(FIELDS)
    assert summary.candidate_id.value == "S6TX00388"
    assert summary.name == "PAXTON, WARREN KENNETH JR."
    assert summary.party is Party.REPUBLICAN
    assert summary.receipts_cents == 2232747392
    assert summary.disbursements_cents == 1754306562
    assert summary.cash_on_hand_cents == 478440830
    assert summary.debts_cents == 0


def test_summary_tolerates_blank_amounts() -> None:
    fields = list(FIELDS)
    fields[5] = ""
    assert to_summary(fields).receipts_cents == 0
