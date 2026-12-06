import pytest

from fec.candidate import Candidate, CandidateId, Office, Party, State


def candidate_named(name: str) -> Candidate:
    return Candidate(
        id=CandidateId("H0AL01055"),
        name=name,
        office=Office.HOUSE,
        state=State.ALABAMA,
        district="01",
        party=Party.REPUBLICAN,
        election_year=2026,
    )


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


@pytest.mark.parametrize("filed, shown", [
    # Natural order and ordinary casing.
    ("TALARICO, JAMES", "James Talarico"),
    ("EL-SAYED, ABDUL", "Abdul El-Sayed"),
    ("MCCARTHY, KEVIN", "Kevin McCarthy"),
    ("VAN HOLLEN, CHRIS", "Chris Van Hollen"),
    ("JOHN ARMENIAN", "John Armenian"),
    ("", ""),
    # A suffix moves to the end from wherever the form put it.
    ("PAXTON, WARREN KENNETH JR.", "Warren Kenneth Paxton Jr."),
    ("CARL, JERRY LEE, JR", "Jerry Lee Carl Jr."),
    ("CLEAVER II, EMANUEL", "Emanuel Cleaver II"),
    ("GRAVES, SAMUEL B. JR.", "Samuel B. Graves Jr."),
    # A bare V is a middle initial, not a suffix.
    ("IRWIN, JACQUI V", "Jacqui V Irwin"),
    # The common name, when the filing itself carries it.
    ("HOFFMAN, FRANCIS X \"FRANK\"", "Frank Hoffman"),
    ("FOSTER, G. WILLIAM (BILL)", "Bill Foster"),
    ("SCHLOSSBERG, JOHN (JACK) BOUVIER KENNE", "Jack Schlossberg"),
    ("MUNOZ, CHARLES MICHAEL (MIKE MUNOZ)", "Mike Munoz"),
    ("GRIFFITH, H MORGAN", "Morgan Griffith"),
    # Parenthesized initials and credentials are not nicknames.
    ("FORD, JAMES (J.D.) DAVID", "James David Ford"),
    ("MONTANEZ BERRIOS (DMB), DELIRIS", "Deliris Montanez Berrios"),
    # Titles and credentials as filed are dropped.
    ("SCALISE, STEVE MR", "Steve Scalise"),
    ("CORNYN, JOHN SEN", "John Cornyn"),
    ("WALBERG, TIMOTHY L REP", "Timothy L Walberg"),
    ("WATERS, MAXINE MS", "Maxine Waters"),
    ("DUNN, NEAL PATRICK MD, FACS", "Neal Patrick Dunn"),
    ("WENDELIN, STEVEN COMMANDER USN, (RET)", "Steven Wendelin"),
    ("PIERCE, MICHAEL DAVID LTC (RET.)", "Michael David Pierce"),
    # A token the form repeated shows once.
    ("GUTHRIE, S. BRETT BRETT HON.", "Brett Guthrie"),
    ("BARTON, KEITH GEORGE KEITH", "Keith George Barton"),
    ("NNABU EZE, NNABU EZE", "Nnabu Eze"),
    # The messiest real filing: nickname, stray digits, courtesy title.
    ("BROWN, KENNETH (KEN) H 584882 MR.", "Ken Brown"),
])
def test_display_name(filed, shown):
    assert candidate_named(filed).display_name == shown
