"""The blind review queue: proposals wait with who spoke hidden, and only approved calls publish."""

import csv
import json
from pathlib import Path

import pytest
from dbt_runner import FIXTURES, build, copy_project, copy_rules, query

pytestmark = pytest.mark.dbt

PROPOSAL_COLUMNS = [
    "item_id",
    "item_kind",
    "source_name",
    "said_on",
    "exact_text",
    "source_url",
    "bill_key",
    "bill_title",
    "bill_summary",
    "proposed_side",
    "match_type",
    "statement_kind",
    "reasoning",
    "redact",
    "proposed_on",
]
DECISION_COLUMNS = [
    "item_id",
    "item_kind",
    "proposed_bill_key",
    "proposed_side",
    "match_type",
    "decision",
    "reason",
    "decided_on",
]

# Placeholder proposals: invented people, groups and bills, for the tests only.
STATEMENT = {
    "item_id": "statement:placeholder-1",
    "item_kind": "statement",
    "source_name": "campaign site",
    "said_on": "2026-03-02",
    "exact_text": "Jane Placeholder (D-MI) said: I will vote for the Placeholder Act. Democrats agree.",
    "source_url": "https://janeplaceholder.example/issues",
    "bill_key": "119-hr-9999",
    "bill_title": "Placeholder Act of 2026",
    "bill_summary": "Placeholder summary.",
    "proposed_side": "for",
    "match_type": "named_the_bill",
    "statement_kind": "promise",
    "reasoning": "Jane Placeholder names the bill and says she will vote for it.",
    "redact": "Jane Placeholder|Placeholder, Jane",
    "proposed_on": "2026-12-01",
}
LETTER = {
    "item_id": "funder_letter:placeholder-2",
    "item_kind": "funder_letter",
    "source_name": "Placeholder Trade Group",
    "said_on": "2026-02-10",
    "exact_text": "The Placeholder Trade Group urges you to oppose H.R. 9999.",
    "source_url": "https://placeholdertrade.example/letters/hr9999",
    "bill_key": "119-hr-9999",
    "bill_title": "Placeholder Act of 2026",
    "bill_summary": "Placeholder summary.",
    "proposed_side": "against",
    "match_type": "named_the_bill",
    "statement_kind": "",
    "reasoning": "The letter names H.R. 9999 and asks members to oppose it.",
    "redact": "",
    "proposed_on": "2026-12-02",
}


def write_csv(path: Path, columns: list[str], rows: list[dict]) -> None:
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def decision(item: dict, call: str, reason: str, **changes: str) -> dict:
    row = {
        "item_id": item["item_id"],
        "item_kind": item["item_kind"],
        "proposed_bill_key": item["bill_key"],
        "proposed_side": item["proposed_side"],
        "match_type": item["match_type"],
        "decision": call,
        "reason": reason,
        "decided_on": "2026-12-08",
    }
    return {**row, **changes}


# The tables these tests read; each build makes only these and what feeds them.
READS = ("+review_screen", "+reviewed_matches", "+review_routing")


def build_with(tmp_path: Path, proposals: list[dict], decisions: list[dict]) -> Path:
    rules = copy_rules(tmp_path)
    write_csv(rules / "seeds" / "review_proposals.csv", PROPOSAL_COLUMNS, proposals)
    write_csv(rules / "seeds" / "review_decisions.csv", DECISION_COLUMNS, decisions)
    result = build(FIXTURES, tmp_path, project=copy_project(tmp_path, rules), select=READS)
    assert result.returncode == 0, result.stdout
    return tmp_path


def queue(work: Path) -> dict:
    [(body,)] = query(work, "select body from review_screen where path = 'review.json'")
    return json.loads(body)


def published_item_ids(work: Path) -> set[str]:
    return {row[0] for row in query(work, "select item_id from reviewed_matches")}


def test_an_empty_queue_publishes_an_empty_list(tmp_path):
    assert queue(build_with(tmp_path, [], [])) == {
        "schema": "review/1",
        "filed_thru": None,
        "items": [],
    }


def test_the_reviewer_never_sees_who_spoke(tmp_path):
    work = build_with(tmp_path, [STATEMENT], [])
    [item] = queue(work)["items"]
    assert (
        item["exact_text"]
        == "[the speaker] said: I will vote for the Placeholder Act. [party] agree."
    )
    assert item["reasoning"] == "[the speaker] names the bill and says she will vote for it."
    assert item["source_url"] is None


def test_a_funder_keeps_its_name_and_link(tmp_path):
    work = build_with(tmp_path, [LETTER], [])
    [item] = queue(work)["items"]
    assert item["source_name"] == "Placeholder Trade Group"
    assert item["exact_text"] == LETTER["exact_text"]
    assert item["source_url"] == LETTER["source_url"]


def test_an_approved_call_publishes_with_its_reason_and_leaves_the_queue(tmp_path):
    work = build_with(
        tmp_path, [LETTER], [decision(LETTER, "approved", "Names the bill; asks for a No.")]
    )
    assert query(work, "select item_id, side, reason from reviewed_matches") == [
        (LETTER["item_id"], "against", "Names the bill; asks for a No.")
    ]
    assert queue(work)["items"] == []


def test_an_undecided_proposal_never_publishes(tmp_path):
    work = build_with(tmp_path, [LETTER, STATEMENT], [])
    assert published_item_ids(work) == set()
    assert {item["item_id"] for item in queue(work)["items"]} == {
        LETTER["item_id"],
        STATEMENT["item_id"],
    }


def test_a_rejected_call_stays_out_of_both(tmp_path):
    work = build_with(tmp_path, [LETTER], [decision(LETTER, "rejected", "Issue only, no bill.")])
    assert published_item_ids(work) == set()
    assert queue(work)["items"] == []


def test_a_changed_proposal_goes_back_to_the_queue(tmp_path):
    changed = {**LETTER, "proposed_side": "for"}
    work = build_with(tmp_path, [changed], [decision(LETTER, "approved", "Asks for a No.")])
    assert published_item_ids(work) == set()
    assert [item["item_id"] for item in queue(work)["items"]] == [LETTER["item_id"]]


def test_a_one_read_promise_waits_behind_everything_else(tmp_path):
    one_read = {
        **STATEMENT,
        "item_id": "statement:placeholder-0:no-bill-one-read",
        "bill_key": "",
        "bill_title": "",
        "bill_summary": "",
        "proposed_side": "",
        "match_type": "no_bill_one_read",
        "proposed_on": "2026-11-01",
    }
    work = build_with(tmp_path, [one_read, LETTER, STATEMENT], [])
    assert [item["item_id"] for item in queue(work)["items"]] == [
        STATEMENT["item_id"],
        LETTER["item_id"],
        one_read["item_id"],
    ]


def test_promises_and_stated_positions_publish_apart(tmp_path):
    position = {**STATEMENT, "item_id": "statement:placeholder-3", "statement_kind": "position"}
    calls = [decision(item, "approved", "") for item in (STATEMENT, position, LETTER)]
    work = build_with(tmp_path, [STATEMENT, position, LETTER], calls)
    assert sorted(query(work, "select item_id, statement_kind from reviewed_matches")) == [
        (LETTER["item_id"], None),
        (STATEMENT["item_id"], "promise"),
        (position["item_id"], "position"),
    ]


def test_the_reviewer_never_sees_the_label(tmp_path):
    [item] = queue(build_with(tmp_path, [STATEMENT], []))["items"]
    assert "statement_kind" not in item


def test_relabeling_a_statement_keeps_its_call(tmp_path):
    relabeled = {**STATEMENT, "statement_kind": "position"}
    work = build_with(tmp_path, [relabeled], [decision(STATEMENT, "approved", "")])
    assert published_item_ids(work) == {STATEMENT["item_id"]}


def test_a_statement_without_a_label_fails_the_build(tmp_path):
    unlabeled = {**STATEMENT, "statement_kind": ""}
    rules = copy_rules(tmp_path)
    write_csv(rules / "seeds" / "review_proposals.csv", PROPOSAL_COLUMNS, [unlabeled])
    write_csv(rules / "seeds" / "review_decisions.csv", DECISION_COLUMNS, [])
    result = build(FIXTURES, tmp_path, project=copy_project(tmp_path, rules))
    assert result.returncode != 0


def test_an_approval_with_no_reason_publishes(tmp_path):
    work = build_with(tmp_path, [LETTER], [decision(LETTER, "approved", "")])
    assert query(work, "select item_id, basis, reason from reviewed_matches") == [
        (LETTER["item_id"], "reviewed", None)
    ]


# Spot checks (Craig, Dec 15, 2026: "Check a sample first" and "Low only + spot check"). Placeholder
# promises that name no bill, which two reads agreed on: confident items.
def confident(n: int, night: str = "2026-12-20") -> list[dict]:
    return [
        {
            **STATEMENT,
            "item_id": f"statement:placeholder-{night}-{i}:no-bill",
            "bill_key": "",
            "bill_title": "",
            "bill_summary": "",
            "proposed_side": "",
            "match_type": "no_bill_named",
            "proposed_on": night,
        }
        for i in range(n)
    ]


def routes(work: Path) -> dict[str, str]:
    return dict(query(work, "select item_id, route from review_routing"))


def test_only_a_spot_check_of_confident_items_waits_in_the_queue(tmp_path):
    items = confident(40)
    work = build_with(tmp_path, items, [])
    queued = {item["item_id"] for item in queue(work)["items"]}
    held = {item_id for item_id, route in routes(work).items() if route == "held"}
    assert 1 <= len(queued) < 10
    assert queued | held == {item["item_id"] for item in items}
    assert published_item_ids(work) == set()


def test_the_first_night_checks_one_in_five(tmp_path):
    work = build_with(tmp_path, confident(200, night="2026-12-14"), [])
    assert 25 <= len(queue(work)["items"]) <= 55


def test_a_night_with_one_confident_item_still_checks_it(tmp_path):
    work = build_with(tmp_path, confident(1), [])
    assert len(queue(work)["items"]) == 1


def test_low_confidence_items_always_wait(tmp_path):
    one_read = {
        **confident(1)[0],
        "item_id": "statement:placeholder-one-read",
        "match_type": "no_bill_one_read",
    }
    work = build_with(tmp_path, [one_read, STATEMENT], [])
    assert {item["item_id"] for item in queue(work)["items"]} == {
        one_read["item_id"],
        STATEMENT["item_id"],
    }


def test_when_every_spot_check_is_approved_the_rest_skip_review(tmp_path):
    items = confident(40)
    checks = [item for item in queue(build_with(tmp_path / "first", items, []))["items"]]
    by_id = {item["item_id"]: item for item in items}
    work = build_with(
        tmp_path / "second", items, [decision(by_id[c["item_id"]], "approved", "") for c in checks]
    )
    assert queue(work)["items"] == []
    assert published_item_ids(work) == set(by_id)
    skipped = query(
        work, "select count(*) from reviewed_matches where basis = 'two AI reads agreed'"
    )
    assert skipped == [(40 - len(checks),)]


def test_one_rejection_sends_the_rest_to_the_queue(tmp_path):
    items = confident(40)
    checks = [item for item in queue(build_with(tmp_path / "first", items, []))["items"]]
    by_id = {item["item_id"]: item for item in items}
    calls = [decision(by_id[checks[0]["item_id"]], "rejected", "")]
    work = build_with(tmp_path / "second", items, calls)
    assert len(queue(work)["items"]) == 39
    assert published_item_ids(work) == set()
