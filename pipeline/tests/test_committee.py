import pytest

from fec.committee import Committee, CommitteeId, CommitteeType, OrganizationType


def committee(type_code: str, org_code: str) -> Committee:
    return Committee(
        id=CommitteeId("C00000001"),
        name="TEST COMMITTEE",
        committee_type=CommitteeType.from_code(type_code),
        organization_type=OrganizationType.from_code(org_code),
    )


def test_committee_id_accepts_c_plus_eight_digits():
    assert CommitteeId("C00797670").value == "C00797670"


@pytest.mark.parametrize("bad", ["C0797670", "C007976700", "H00797670", "c00797670", ""])
def test_committee_id_rejects_other_shapes(bad):
    with pytest.raises(ValueError):
        CommitteeId(bad)


def test_committee_type_maps_a_known_code():
    assert CommitteeType.from_code("O") is CommitteeType.SUPER_PAC


def test_committee_type_maps_blank_to_unknown():
    assert CommitteeType.from_code("") is CommitteeType.UNKNOWN


def test_committee_type_raises_on_an_unseen_code():
    with pytest.raises(ValueError):
        CommitteeType.from_code("Z")


def test_organization_type_maps_corporation_without_capital_stock():
    assert OrganizationType.from_code("W") is OrganizationType.CORPORATION_WITHOUT_CAPITAL_STOCK


def test_organization_type_maps_blank_to_unknown():
    assert OrganizationType.from_code("") is OrganizationType.UNKNOWN


def test_organization_type_raises_on_an_unseen_code():
    with pytest.raises(ValueError):
        OrganizationType.from_code("H")


def test_is_super_pac_only_for_type_o():
    assert committee("O", "").is_super_pac()
    assert not committee("Q", "C").is_super_pac()


def test_is_corporate_pac_needs_a_pac_type_and_a_corporate_sponsor():
    assert committee("Q", "C").is_corporate_pac()
    assert committee("N", "W").is_corporate_pac()
    assert committee("W", "C").is_corporate_pac()
    assert not committee("Q", "L").is_corporate_pac()
    assert not committee("Q", "T").is_corporate_pac()


def test_is_corporate_pac_rejects_corporate_codes_on_non_pacs():
    # The Pennsylvania Democratic Party case: a corporation code
    # on a party committee does not make it a corporate PAC.
    assert not committee("X", "C").is_corporate_pac()
    assert not committee("H", "C").is_corporate_pac()
