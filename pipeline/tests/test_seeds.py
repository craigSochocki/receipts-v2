import pytest

from fec.candidate_money import AIPAC, UDP
from fec.committee import (
    CORPORATE_PAC_ORGANIZATION_TYPES,
    CORPORATE_PAC_TYPES,
    CommitteeId,
    CommitteeType,
    OrganizationType,
)
from fec.seeds import named_committee_id, only_committee_for


def test_named_committees_come_from_the_seed():
    assert named_committee_id("aipac") == "C00797670"
    assert named_committee_id("udp") == "C00799031"
    assert (AIPAC, UDP) == (CommitteeId("C00797670"), CommitteeId("C00799031"))


def test_unknown_key_fails_loudly():
    with pytest.raises(KeyError):
        named_committee_id("nope")


def test_a_key_listed_twice_fails_loudly():
    rows = [{"key": "aipac", "committee_id": "C00000001"}, {"key": "aipac", "committee_id": "C00000002"}]
    with pytest.raises(ValueError):
        only_committee_for(rows, "aipac")


def test_corporate_pac_codes_match_the_old_rule():
    assert CORPORATE_PAC_TYPES == {
        CommitteeType.PAC_QUALIFIED,
        CommitteeType.PAC_NONQUALIFIED,
        CommitteeType.HYBRID_PAC_QUALIFIED,
        CommitteeType.HYBRID_PAC_NONQUALIFIED,
    }
    assert CORPORATE_PAC_ORGANIZATION_TYPES == {
        OrganizationType.CORPORATION,
        OrganizationType.CORPORATION_WITHOUT_CAPITAL_STOCK,
    }
