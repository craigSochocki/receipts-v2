"""The explainers screen builder: tonight's bills plus the run folder's cache and held rows."""

import json
from pathlib import Path

import duckdb

from explainers.generate import source_hash
from explainers.publish_screen import build_screen, main
from model.screens import SCREENS, ExplainersScreen
from publish.canonical import ScreenFile, canonical, read_screens
from publish.check import check_screen
from publish.snapshot import shard_keys

FIXTURES = Path(__file__).parent / "fixtures" / "explainers"
S2_SOURCE = (FIXTURES / "s2_source.txt").read_text()
S2_ANSWER = json.loads((FIXTURES / "s2_rendering.json").read_text())
S2_HASH = source_hash(S2_SOURCE)
HR1_SOURCE = (FIXTURES / "hr1_source.txt").read_text()
HR1_ANSWER = json.loads((FIXTURES / "hr1_rendering.json").read_text())
HR1_HASH = source_hash(HR1_SOURCE)


def bill(**overrides) -> dict:
    record = {
        "bill_key": "119-s-2",
        "title": "Secure America Act",
        "short_title": "Secure America Act",
        "summary_text": S2_SOURCE,
        "treatment": "normal",
    }
    return {**record, **overrides}


def rendering() -> dict:
    return {
        "plain_english": S2_ANSWER["plain_english"],
        "if_it_passes": S2_ANSWER["if_it_passes"],
        "short_line": S2_ANSWER["short_line"],
        "question": S2_ANSWER["question"],
        "note": S2_ANSWER["note"],
        "source": "CRS summary",
        "source_hash": S2_HASH,
    }


def held_row(bill_key: str, hash_: str) -> dict:
    return {"bill_key": bill_key, "item_id": f"plain_english:{bill_key}:{hash_[:8]}"}


def test_a_cached_rendering_publishes_with_its_text_and_source():
    cache = {"119-s-2": {"source_hash": S2_HASH, "rendering": rendering()}}
    screen = build_screen([bill()], cache, [])
    assert screen["schema"] == "explainers/1" and screen["filed_thru"] is None
    assert screen["entries"] == {"119-s-2": {"status": "published", **rendering()}}


def test_a_rendering_made_before_the_question_publishes_with_both_fields_null():
    old = {key: value for key, value in rendering().items() if key not in ("question", "note")}
    screen = build_screen([bill()], {"119-s-2": {"source_hash": S2_HASH, "rendering": old}}, [])
    assert screen["entries"]["119-s-2"] == {"status": "published", **old, "question": None, "note": None}
    check_screen(ExplainersScreen, "explainers.json", json.dumps(screen))


def test_a_rendering_of_an_older_source_does_not_publish():
    stale = {"source_hash": source_hash("yesterday's text"), "rendering": rendering()}
    assert build_screen([bill()], {"119-s-2": stale}, [])["entries"] == {}


def test_a_held_bill_is_a_status_only_entry_and_never_carries_the_failed_text():
    screen = build_screen([bill()], {}, [held_row("119-s-2", S2_HASH)])
    assert screen["entries"] == {"119-s-2": {"status": "held", "source_hash": S2_HASH}}


def test_a_hold_on_an_older_source_does_not_mark_the_bill_held():
    held = [held_row("119-s-2", source_hash("yesterday's text"))]
    assert build_screen([bill()], {}, held)["entries"] == {}


def massive_bill() -> dict:
    return bill(
        bill_key="119-hr-1",
        title="One Big Beautiful Bill Act",
        summary_text=HR1_SOURCE,
        treatment="massive",
    )


def massive_rendering() -> dict:
    fields = ("plain_english", "if_it_passes", "short_line", "main_pieces", "question", "note")
    return {
        **{name: HR1_ANSWER[name] for name in fields},
        "source": "CRS summary",
        "source_hash": HR1_HASH,
    }


def test_a_massive_rendering_publishes_with_its_pieces():
    cache = {"119-hr-1": {"source_hash": HR1_HASH, "rendering": massive_rendering()}}
    screen = build_screen([massive_bill()], cache, [])
    assert screen["entries"] == {"119-hr-1": {"status": "published", **massive_rendering()}}
    check_screen(ExplainersScreen, "explainers.json", json.dumps(screen))


def test_a_held_massive_bill_is_a_status_only_entry():
    screen = build_screen([massive_bill()], {}, [held_row("119-hr-1", HR1_HASH)])
    assert screen["entries"] == {"119-hr-1": {"status": "held", "source_hash": HR1_HASH}}


def test_other_treatments_and_ungenerated_bills_get_no_entry():
    cache = {"119-s-2": {"source_hash": S2_HASH, "rendering": rendering()}}
    for treatment in ("amendment",):
        assert build_screen([bill(treatment=treatment)], cache, [])["entries"] == {}
    assert build_screen([bill()], {}, [])["entries"] == {}
    # A bill in the cache but not among tonight's bills gets no entry either.
    assert build_screen([], cache, [])["entries"] == {}


HJRES72_SOURCE = (FIXTURES / "hjres72_source.txt").read_text()
HJRES72_HASH = source_hash(HJRES72_SOURCE)


def fallback_bill(**overrides) -> dict:
    record = {
        "bill_key": "119-hjres-72",
        "title": "Terminating the national emergency",
        "short_title": None,
        "summary_text": "",
        "treatment": "fallback",
        "source_text": HJRES72_SOURCE,
        "source_label": "bill text",
    }
    return {**record, **overrides}


def fallback_rendering() -> dict:
    return {**rendering(), "source": "bill text", "source_hash": HJRES72_HASH}


def test_a_fallback_rendering_publishes_under_its_own_label():
    cache = {"119-hjres-72": {"source_hash": HJRES72_HASH, "rendering": fallback_rendering()}}
    screen = build_screen([fallback_bill()], cache, [])
    assert screen["entries"] == {"119-hjres-72": {"status": "published", **fallback_rendering()}}


def test_a_fallback_bill_is_stamped_by_its_text_never_by_its_empty_summary():
    # A cache entry keyed to the empty summary's hash is a rendering of nothing:
    # the fallback text is the source, so only its hash can publish.
    cache = {"119-hjres-72": {"source_hash": source_hash(""), "rendering": fallback_rendering()}}
    assert build_screen([fallback_bill()], cache, [])["entries"] == {}


def test_a_held_fallback_bill_is_a_status_only_entry():
    screen = build_screen([fallback_bill()], {}, [held_row("119-hjres-72", HJRES72_HASH)])
    assert screen["entries"] == {"119-hjres-72": {"status": "held", "source_hash": HJRES72_HASH}}


def test_the_screen_passes_the_publish_check_including_a_not_available_entry():
    cache = {"119-s-2": {"source_hash": S2_HASH, "rendering": rendering()}}
    screen = build_screen([bill(), bill(bill_key="119-hr-7")], cache, [])
    screen["entries"]["119-hr-7"] = {"status": "not_available", "source_hash": S2_HASH}
    check_screen(ExplainersScreen, "explainers.json", json.dumps(screen))


AMENDMENT_SOURCE = "To prohibit the use of appropriated amounts by DOGE."
AMENDMENT_HASH = source_hash(AMENDMENT_SOURCE)


def amendment_bill(**overrides) -> dict:
    record = {
        "amendment_key": "119-s-2360",
        "bill_key": "119-hr-1",
        "title": "One Big Beautiful Bill Act",
        "short_title": None,
        "summary_text": "",
        "treatment": "amendment",
        "designation": "S.Amdt. 2360",
        "source_text": AMENDMENT_SOURCE,
        "source_label": "the amendment's official purpose",
    }
    return {**record, **overrides}


def amendment_rendering() -> dict:
    return {
        "plain_english": "The amendment bars DOGE from using the money this bill provides.",
        "short_line": "Bars DOGE from using the bill's money.",
        "source": "the amendment's official purpose",
        "source_hash": AMENDMENT_HASH,
    }


def test_every_mix_of_pieces_and_headline_passes_the_publish_check():
    # A massive undo resolution carries both; the publish check once knew only one or the other.
    plain = {
        "status": "published", "plain_english": "p", "if_it_passes": "i", "short_line": "s",
        "question": None, "note": "n", "source": "CRS summary", "source_hash": "h",
    }
    pieces, line = {"main_pieces": ["one piece"]}, {"headline": "Allow a placeholder"}
    entries = {
        "119-hr-1": plain,
        "119-hr-2": {**plain, **pieces},
        "119-hjres-3": {**plain, **line},
        "119-hjres-4": {**plain, **pieces, **line},
    }
    screen = {"schema": "explainers/1", "filed_thru": None, "model": "m", "entries": entries, "amendment_entries": {}}
    check_screen(ExplainersScreen, "explainers.json", json.dumps(screen))


def test_an_amendment_rendering_publishes_in_its_own_map_under_its_label():
    cache = {"amdt-119-s-2360": {"source_hash": AMENDMENT_HASH, "rendering": amendment_rendering()}}
    screen = build_screen([amendment_bill()], cache, [])
    assert screen["entries"] == {}
    assert screen["amendment_entries"] == {
        "119-s-2360": {"status": "published", **amendment_rendering()}
    }
    check_screen(ExplainersScreen, "explainers.json", json.dumps(screen))


def test_a_held_amendment_is_a_status_only_entry_in_its_own_map():
    held = [
        {
            "bill_key": "119-hr-1",
            "amendment_key": "119-s-2360",
            "item_id": f"plain_english:amdt-119-s-2360:{AMENDMENT_HASH[:8]}",
        }
    ]
    screen = build_screen([amendment_bill()], {}, held)
    assert screen["entries"] == {}
    assert screen["amendment_entries"] == {
        "119-s-2360": {"status": "held", "source_hash": AMENDMENT_HASH}
    }


def test_an_amendments_hold_does_not_mark_its_parent_bill_held():
    # The held row names the parent bill (the queue's unit) but its hash is the
    # amendment's text: the parent's own entry must not pick it up.
    held = [
        {
            "bill_key": "119-hr-1",
            "amendment_key": "119-s-2360",
            "item_id": f"plain_english:amdt-119-s-2360:{AMENDMENT_HASH[:8]}",
        }
    ]
    parent = bill(bill_key="119-hr-1", title="One Big Beautiful Bill Act")
    screen = build_screen([parent], {}, held)
    assert screen["entries"] == {}


def test_the_explainers_file_has_a_shard_of_its_own():
    assert shard_keys("explainers.json") == ["explainers"]


def test_the_built_parquet_reads_back_through_the_publish_machinery(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    (run / "cache.json").write_text(
        json.dumps({"119-s-2": {"source_hash": S2_HASH, "rendering": rendering()}})
    )
    (run / "held.json").write_text("[]")
    bills = tmp_path / "bills.json"
    bills.write_text(json.dumps([bill()]))
    out = tmp_path / "published"
    assert main([str(bills), "--run", str(run), "--out", str(out)]) == 0

    # Every other screen's Parquet exists but is empty, as a build with nothing
    # for them would leave it; read_screens must find the explainers file among them.
    for model in SCREENS:
        if model == "explainers_screen":
            continue
        connection = duckdb.connect()
        connection.execute("create table t (path varchar, body varchar)")
        connection.execute(f"copy t to '{out / f'{model}.parquet'}' (format parquet)")
        connection.close()
    cache = {"119-s-2": {"source_hash": S2_HASH, "rendering": rendering()}}
    screen = build_screen([bill()], cache, [])
    assert read_screens(out) == [ScreenFile("explainers.json", canonical(screen))]
