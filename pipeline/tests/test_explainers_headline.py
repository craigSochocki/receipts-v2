"""Consequence headlines: eligibility, the prompt suffix, the gates, and the route."""

import json
from datetime import date
from pathlib import Path

from explainers import batch, generate, headline, queue
from explainers.prompt import Bill

FIXTURES = Path(__file__).parent / "fixtures" / "explainers"
HJRES130_SOURCE = (FIXTURES / "hjres130_source.txt").read_text()
HJRES130_RENDERING = json.loads((FIXTURES / "hjres130_rendering.json").read_text())
HJRES130_TITLE = (
    "Providing for congressional disapproval under chapter 8 of title 5, United States Code, "
    "of the rule submitted by the Bureau of Land Management relating to Buffalo Field Office "
    "Record of Decision and Approved Resource Management Plan Amendment."
)
GOOD = "Allow new federal coal leases in Wyoming's Buffalo Field Office area"


def hjres130(**overrides) -> Bill:
    values = {
        "bill_key": "119-hjres-130",
        "title": HJRES130_TITLE,
        "short_title": None,
        "source_text": HJRES130_SOURCE,
    }
    return Bill(**{**values, **overrides})


def answer(**overrides) -> str:
    rendering = {**HJRES130_RENDERING, "headline": GOOD}
    return json.dumps({**rendering, **overrides})


# -- eligibility: the undo formulas, in every form the titles use -------------


def test_every_cra_variant_is_eligible() -> None:
    titles = [
        HJRES130_TITLE,  # Providing for congressional disapproval…
        # The variant the site's first rewriter missed: no "for" (H.J.Res. 89).
        ("Providing congressional disapproval under chapter 8 of title 5, United States Code, "
         "of the rule submitted by the Environmental Protection Agency relating to "
         '"California State Motor Vehicle and Engine Pollution Control Standards".'),
        ("A joint resolution providing for congressional disapproval under chapter 8 of title 5, "
         "United States Code, of the rule submitted by the Environmental Protection Agency "
         'relating to "National Emission Standards for Hazardous Air Pollutants".'),
        # S.J.Res. 18's form: disapproving the rule, no chapter 8 formula.
        ("A joint resolution disapproving the rule submitted by the Bureau of Consumer Financial "
         "Protection relating to Overdraft Lending: Very Large Financial Institutions."),
        ("Disapproving the action of the District of Columbia Council in approving the "
         "D.C. Income and Franchise Tax Clarification Emergency Amendment Act of 2025."),
    ]
    for title in titles:
        assert headline.undo_kind(title) == "cra", title
        assert headline.eligible(title, None), title


def test_emergency_terminations_are_eligible_and_nothing_else_is() -> None:
    title = "A joint resolution terminating the national emergency declared to impose global tariffs."
    assert headline.undo_kind(title) == "emergency"
    assert headline.eligible(title, None)
    # A short title of its own, or an ordinary title, is never eligible.
    assert not headline.eligible(title, "Global Tariffs Act")
    assert not headline.eligible("Secure America Act", None)
    assert not headline.eligible(HJRES130_TITLE, "Buffalo Field Office Act")


def test_the_agency_comes_from_the_title() -> None:
    assert headline.agency_of(HJRES130_TITLE) == "Bureau of Land Management"
    assert headline.agency_of(
        "Disapproving the action of the District of Columbia Council in approving the D.C. Act."
    ) == "District of Columbia Council"
    assert headline.agency_of("Secure America Act") is None


# -- the prompt suffix ---------------------------------------------------------


def test_the_suffix_carries_the_perspective_and_the_guardrails() -> None:
    suffix = headline.HEADLINE_SUFFIX
    assert "working-class perspective" in suffix
    assert "pay" in suffix and "fees" in suffix and "air and water" in suffix
    assert "never adds an effect" in suffix
    assert "Direct effect only" in suffix
    assert "Allow coal leasing in eastern Montana" in suffix
    assert "Block California's stricter vehicle pollution standards" in suffix
    assert "Let big banks keep charging higher overdraft fees" in suffix
    assert "Allow less-efficient gas water heaters" in suffix


def test_a_dry_run_appends_the_suffix_for_eligible_bills_only(tmp_path: Path) -> None:
    records = [
        {"bill_key": "119-hjres-130", "title": HJRES130_TITLE, "short_title": None,
         "summary_text": HJRES130_SOURCE},
        {"bill_key": "119-s-2", "title": "Secure America Act",
         "short_title": "Secure America Act",
         "summary_text": (FIXTURES / "s2_source.txt").read_text()},
    ]
    path = tmp_path / "bills.json"
    path.write_text(json.dumps(records))
    out = tmp_path / "out"
    assert generate.main([str(path), "--out", str(out)]) == 0
    prompts = {}
    for line in (out / "batch.jsonl").read_text().splitlines():
        row = json.loads(line)
        prompts[row["custom_id"]] = row["body"]["input"]
    assert "working-class perspective" in prompts["119-hjres-130"]
    assert "working-class perspective" not in prompts["119-s-2"]
    # The bake-off template itself is untouched: S. 2's prompt is still the fixture's.
    assert prompts["119-s-2"].startswith((FIXTURES / "s2_prompt.txt").read_text())


# -- the headline gates --------------------------------------------------------


def test_a_good_headline_passes() -> None:
    assert headline.check_headline(GOOD, HJRES130_SOURCE) == []
    assert headline.check_headline("Allow coal leasing in eastern Montana", "coal leasing") == []


def test_a_headline_that_breaks_the_shape_is_held() -> None:
    long = "Allow a great many new things for a great many people in a great many places now"
    assert any("at most" in failure for failure in headline.check_headline(long, "coal"))
    assert headline.check_headline(GOOD + ".", HJRES130_SOURCE)
    assert headline.check_headline("Coal leasing in eastern Montana", "coal leasing")
    assert headline.check_headline("", HJRES130_SOURCE)


def test_a_headline_cannot_invent_a_number_or_use_banned_jargon() -> None:
    failures = headline.check_headline("Allow 500 new coal leases", HJRES130_SOURCE)
    assert any("number not in the source" in failure for failure in failures)
    failures = headline.check_headline("End the appropriations for coal", HJRES130_SOURCE)
    assert any("banned jargon" in failure for failure in failures)


# -- the route: the headline publishes, holds, or is dropped with its rendering -


def test_an_eligible_rendering_publishes_with_its_headline() -> None:
    published, held_item, note = generate.route(
        hjres130(), batch.Answer(answer(), None, 0, 0), date(2026, 12, 21)
    )
    assert held_item is None and note is None
    assert published is not None and published["headline"] == GOOD


def test_an_eligible_rendering_without_a_headline_is_held_whole() -> None:
    published, held_item, _ = generate.route(
        hjres130(), batch.Answer(json.dumps(HJRES130_RENDERING), None, 0, 0), date(2026, 12, 21)
    )
    assert published is None and held_item is not None
    assert "headline" in held_item.row["reasoning"]


def test_a_failing_headline_holds_the_whole_rendering() -> None:
    published, held_item, _ = generate.route(
        hjres130(), batch.Answer(answer(headline="Coal leasing, maybe, somehow"), None, 0, 0),
        date(2026, 12, 21),
    )
    assert published is None and held_item is not None
    assert "headline" in held_item.row["reasoning"]


def test_an_ineligible_bills_stray_headline_is_dropped_not_published() -> None:
    bill = Bill(bill_key="119-s-2", title="Secure America Act",
                short_title="Secure America Act", source_text=HJRES130_SOURCE)
    published, held_item, _ = generate.route(
        bill, batch.Answer(answer(), None, 0, 0), date(2026, 12, 21)
    )
    assert held_item is None and published is not None
    assert "headline" not in published


def test_plan_regenerates_a_cached_eligible_rendering_that_has_no_headline() -> None:
    digest = generate.source_hash(HJRES130_SOURCE)
    cache = {"119-hjres-130": {"source_hash": digest, "rendering": {"question": "x?", "note": "x"}}}
    todo, notes = generate.plan([hjres130()], cache)
    assert [bill.bill_key for bill in todo] == ["119-hjres-130"]
    assert any("no headline" in note for note in notes)
    cache["119-hjres-130"]["rendering"]["headline"] = GOOD
    todo, notes = generate.plan([hjres130()], cache)
    assert todo == [] and any("cached" in note for note in notes)


# -- the field survives the screen and the review queue ------------------------


def test_the_screen_carries_the_headline() -> None:
    from explainers.publish_screen import build_screen

    digest = generate.source_hash(HJRES130_SOURCE)
    rendering = {
        "plain_english": HJRES130_RENDERING["plain_english"],
        "if_it_passes": HJRES130_RENDERING["if_it_passes"],
        "short_line": HJRES130_RENDERING["short_line"],
        "headline": GOOD,
        "source": "CRS summary",
        "source_hash": digest,
    }
    bill = {"bill_key": "119-hjres-130", "title": HJRES130_TITLE, "short_title": None,
            "summary_text": HJRES130_SOURCE, "treatment": "normal"}
    cache = {"119-hjres-130": {"source_hash": digest, "rendering": rendering}}
    screen = build_screen([bill], cache, [])
    assert screen["entries"]["119-hjres-130"]["headline"] == GOOD


def test_an_approved_rendering_keeps_its_headline_through_the_queue() -> None:
    digest = generate.source_hash(HJRES130_SOURCE)
    item = {
        "kind": "held",
        "item_id": "plain_english:119-hjres-130:abcd1234",
        "source_hash": digest,
        "rendering": answer(),
    }
    held = [{"item_id": item["item_id"], "source_label": "CRS summary"}]
    rendering = queue._rendering(item, held)
    assert rendering is not None and rendering["headline"] == GOOD
    broken = {**item, "rendering": answer(headline=5)}
    assert queue._rendering(broken, held) is None
