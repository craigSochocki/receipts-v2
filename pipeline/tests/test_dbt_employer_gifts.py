"""Individual gifts summed by employer: the ask box's stand-in for single gifts (live-layer plan choice 2)."""

from pathlib import Path

import pytest
from dbt_runner import build, copy_fixtures, query

pytestmark = pytest.mark.dbt


def append_gift(raw: Path, employer: str, amount: str, source_id: str, memo: str = "") -> None:
    indiv = raw / "2026" / "indiv" / "itcont.txt"
    fields = indiv.read_text().splitlines()[0].split("|")
    fields[11], fields[14], fields[18], fields[20] = employer, amount, memo, source_id
    with indiv.open("a") as file:
        file.write("|".join(fields) + "\n")


@pytest.fixture(scope="module")
def employer_world(tmp_path_factory):
    work = tmp_path_factory.mktemp("employer_gifts")
    raw = copy_fixtures(work)
    append_gift(raw, "  placeholder employer ", "100", "4000000000000000101")
    append_gift(raw, "", "40", "4000000000000000102")
    append_gift(raw, "SECOND PLACEHOLDER EMPLOYER", "60", "4000000000000000103")
    append_gift(raw, "SECOND PLACEHOLDER EMPLOYER", "999", "4000000000000000104", memo="X")
    result = build(raw, work)
    assert result.returncode == 0, result.stdout
    return work


def test_each_candidates_employers_add_up_to_the_itemized_rows(employer_world):
    by_employer = query(
        employer_world,
        "select candidate_id, sum(amount_cents) from employer_gifts group by all order by all",
    )
    from_rows = query(
        employer_world,
        "select candidate_id, sum(itemized_from_rows_cents) from member_total_gap"
        " where itemized_from_rows_cents is not null group by all order by all",
    )
    assert by_employer == from_rows


def test_employers_are_trimmed_and_upper_cased_and_blank_is_null(employer_world):
    rows = dict(
        query(
            employer_world,
            "select employer, amount_cents from employer_gifts where candidate_id = 'H6XX01001'",
        )
    )
    assert rows == {"PLACEHOLDER EMPLOYER": 250050 + 30000 + 10000, None: 4000, "SECOND PLACEHOLDER EMPLOYER": 6000}


def test_memo_rows_and_refunds_are_left_out(employer_world):
    [(count,)] = query(
        employer_world,
        "select contribution_count from employer_gifts"
        " where candidate_id = 'H6XX01001' and employer = 'PLACEHOLDER EMPLOYER'",
    )
    assert count == 3
