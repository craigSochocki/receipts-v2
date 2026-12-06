from fec.candidate import Party


def test_from_filing_reads_the_named_parties():
    assert Party.from_filing("DEM") is Party.DEMOCRATIC
    assert Party.from_filing("DFL") is Party.DEMOCRATIC_FARMER_LABOR


def test_from_filing_reads_a_blank_as_no_party_stated():
    assert Party.from_filing("") is Party.UNKNOWN


def test_from_filing_folds_an_unlisted_code_to_other():
    assert Party.from_filing("NPA") is Party.OTHER
    assert Party.from_filing("W") is Party.OTHER
