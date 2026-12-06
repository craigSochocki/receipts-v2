import pytest

from fec.candidate import State


def test_a_filed_code_names_its_state():
    assert State.from_filing("MI") is State.MICHIGAN
    assert State.from_filing("US") is State.UNITED_STATES


def test_a_blank_filing_is_no_state_stated():
    assert State.from_filing("") is State.UNKNOWN


def test_an_unrecognized_filing_folds_into_unknown():
    assert State.from_filing("ZZ") is State.UNKNOWN


def test_from_code_is_strict():
    assert State.from_code("TX") is State.TEXAS
    with pytest.raises(ValueError):
        State.from_code("ZZ")
