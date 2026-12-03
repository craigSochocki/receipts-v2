import pytest

from fec.candidate import CandidateId, Office


@pytest.mark.parametrize("good", ["H0AL01055", "S2MI00123", "P00001099"])
def test_candidate_id_accepts_both_shapes(good):
    assert CandidateId(good).value == good


@pytest.mark.parametrize("bad", ["H0AL0105", "H0AL010555", "X0AL01055", "C00797670", ""])
def test_candidate_id_rejects_other_shapes(bad):
    with pytest.raises(ValueError):
        CandidateId(bad)


def test_office_maps_a_known_code():
    assert Office.from_code("S") is Office.SENATE


def test_office_raises_on_an_unseen_code():
    # Office has no UNKNOWN member: the file always states one.
    with pytest.raises(ValueError):
        Office.from_code("")
