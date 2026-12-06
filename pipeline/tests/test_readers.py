from datetime import date

from fec.candidate import Office, Party
from fec.candidate_reader import to_candidate
from fec.committee import CommitteeType, OrganizationType
from fec.committee_reader import read_committees, to_committee
from fec.linkage import Designation
from fec.linkage_reader import to_linkage
from fec.transaction import TransactionKind
from fec.transaction_reader import to_transaction


def row(size: int, values: dict) -> list:
    fields = [""] * size
    for index, value in values.items():
        fields[index] = value
    return fields


def test_committee_reader_reads_type_and_organization_from_their_columns():
    committee = to_committee(row(15, {0: "C00000001", 1: "TEST PAC", 9: "Q", 12: "W"}))
    assert committee.name == "TEST PAC"
    assert committee.committee_type is CommitteeType.PAC_QUALIFIED
    assert committee.organization_type is OrganizationType.CORPORATION_WITHOUT_CAPITAL_STOCK


def test_committee_reader_maps_blank_codes_to_unknown():
    committee = to_committee(row(15, {0: "C00000001", 1: "TEST"}))
    assert committee.committee_type is CommitteeType.UNKNOWN
    assert committee.organization_type is OrganizationType.UNKNOWN


def test_candidate_reader_takes_office_from_its_own_column():
    # A House ID on a Senate row: the office column, not the ID,
    # says which office the candidate seeks.
    candidate = to_candidate(
        row(7, {0: "H0AL01055", 1: "DOE, JANE", 2: "DEM", 3: "2026", 4: "AL", 5: "S", 6: "00"})
    )
    assert candidate.office is Office.SENATE
    assert candidate.district == "00"
    assert candidate.party is Party.DEMOCRATIC
    assert candidate.election_year == 2026


def test_candidate_reader_folds_an_unlisted_party_code_to_other():
    candidate = to_candidate(
        row(7, {0: "H0AL01055", 1: "DOE, JANE", 2: "NPA", 3: "2026", 4: "AL", 5: "H", 6: "01"})
    )
    assert candidate.party is Party.OTHER


def test_linkage_reader_turns_a_committee_id_in_the_candidate_column_into_none():
    linkage = to_linkage(row(7, {0: "C00778159", 1: "2026", 3: "C00778159", 5: "U", 6: "123"}))
    assert linkage.candidate_id is None
    assert linkage.designation is Designation.UNAUTHORIZED
    assert linkage.linkage_id == 123


def test_linkage_reader_maps_a_blank_designation_to_unknown():
    linkage = to_linkage(row(7, {0: "H0AL01055", 1: "2026", 3: "C00000001", 6: "1"}))
    assert linkage.designation is Designation.UNKNOWN


def test_transaction_reader_parses_amounts_to_exact_cents():
    transaction = to_transaction(
        row(22, {0: "C00000001", 5: "24K", 13: "11032026", 14: "100.50", 16: "H0AL01055",
                 19: "X", 20: "MEMO TEXT", 21: "999"})
    )
    assert transaction.amount_cents == 10050
    assert transaction.date == date(2026, 11, 3)
    assert transaction.kind is TransactionKind.CONTRIBUTION
    assert transaction.memo_entry is True
    assert transaction.sub_id == 999


def test_transaction_reader_keeps_negative_amounts_and_blank_fields():
    transaction = to_transaction(row(22, {0: "C00000001", 5: "24K", 14: "-25.00", 21: "1"}))
    assert transaction.amount_cents == -2500
    assert transaction.date is None
    assert transaction.candidate_id is None
    assert transaction.memo_entry is False


def test_read_committees_reads_a_pipe_delimited_file(tmp_path):
    path = tmp_path / "cm.txt"
    first = row(15, {0: "C00000001", 1: "FIRST", 9: "Q", 12: "C"})
    second = row(15, {0: "C00000002", 1: "SECOND", 9: "O", 12: ""})
    path.write_text("|".join(first) + "\n" + "|".join(second) + "\n")
    committees = read_committees(path)
    assert [c.name for c in committees] == ["FIRST", "SECOND"]
    assert committees[1].committee_type is CommitteeType.SUPER_PAC
