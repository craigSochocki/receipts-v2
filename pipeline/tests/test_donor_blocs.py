from fec.donor_blocs import OTHER, Anchor, Link, bloc_names, blocs_of


def triangle(a: str, b: str, c: str) -> list[Link]:
    return [Link(a, b, 40, 50, 50), Link(a, c, 40, 50, 50), Link(b, c, 40, 50, 50)]


def two_groups() -> list[Link]:
    # Two tight triangles joined by one thin link.
    return [*triangle("C1", "C2", "C3"), *triangle("C7", "C8", "C9"), Link("C3", "C7", 10, 50, 50)]


def test_pacs_that_share_donors_land_in_one_bloc():
    blocs = blocs_of(two_groups())
    assert blocs["C1"] == blocs["C2"] == blocs["C3"]
    assert blocs["C7"] == blocs["C8"] == blocs["C9"]
    assert blocs["C1"] != blocs["C7"]


def test_the_same_links_make_the_same_blocs_in_any_order():
    assert blocs_of(two_groups()) == blocs_of(list(reversed(two_groups())))


def test_link_weight_discounts_big_pacs():
    assert Link("C1", "C2", 10, 100, 100).weight == 0.1
    assert Link("C1", "C2", 10, 25, 4).weight == 1.0


def test_a_bloc_takes_its_first_listed_anchor():
    blocs = blocs_of(two_groups())
    anchors = [Anchor("C9", "Ninth"), Anchor("C2", "Second"), Anchor("C1", "First")]
    names = bloc_names(blocs, anchors)
    assert names[blocs["C1"]] == "Second"
    assert names[blocs["C7"]] == "Ninth"


def test_a_bloc_with_no_anchor_is_other():
    blocs = blocs_of(two_groups())
    names = bloc_names(blocs, [Anchor("C1", "First"), Anchor("C404", "Not linked")])
    assert names[blocs["C7"]] == OTHER


def test_no_links_no_blocs():
    assert blocs_of([]) == {}
