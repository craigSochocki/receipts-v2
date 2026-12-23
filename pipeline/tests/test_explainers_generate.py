"""Generation end to end, dry and collected, with a fake Batch API opener."""

import io
import json
from datetime import date
from pathlib import Path

import pytest

from explainers import batch, generate
from explainers.prompt import Bill

FIXTURES = Path(__file__).parent / "fixtures" / "explainers"
S2_SOURCE = (FIXTURES / "s2_source.txt").read_text()
S2_RENDERING = (FIXTURES / "s2_rendering.json").read_text()
HR1_SOURCE = (FIXTURES / "hr1_source.txt").read_text()
HR1_RENDERING = (FIXTURES / "hr1_rendering.json").read_text()


def s2(**overrides) -> Bill:
    values = {
        "bill_key": "119-s-2",
        "title": "Secure America Act",
        "short_title": "Secure America Act",
        "source_text": S2_SOURCE,
    }
    return Bill(**{**values, **overrides})


def bills_file(tmp_path: Path, records: list[dict]) -> Path:
    path = tmp_path / "bills.json"
    path.write_text(json.dumps(records))
    return path


def s2_record() -> dict:
    return {
        "bill_key": "119-s-2",
        "title": "Secure America Act",
        "short_title": "Secure America Act",
        "summary_text": S2_SOURCE,
    }


def test_cost_is_the_batch_price_in_absolute_terms() -> None:
    # $4 in / $20 out per million tokens is 4 and 20 microdollars a token.
    assert generate.cost_microdollars(1_000_000, 0) == 4_000_000
    assert generate.cost_microdollars(0, 1_000_000) == 20_000_000
    assert generate.cost_microdollars(1_000_000, 1_000_000) == 24_000_000


def test_the_estimate_counts_the_output_allowance_per_bill() -> None:
    # An empty prompt costs only its output allowance: 2,000 tokens at $20
    # per million is $0.04 a bill, so 214 bills come to $8.56, not $0.01.
    assert generate.estimate_microdollars({"bill": ""}) == 40_000
    assert generate.estimate_microdollars({str(n): "" for n in range(214)}) == 8_560_000


def hr1(**overrides) -> Bill:
    values = {
        "bill_key": "119-hr-1",
        "title": "One Big Beautiful Bill Act",
        "short_title": None,
        "source_text": HR1_SOURCE,
        "treatment": "massive",
    }
    return Bill(**{**values, **overrides})


def hr1_record() -> dict:
    return {
        "bill_key": "119-hr-1",
        "title": "One Big Beautiful Bill Act",
        "short_title": None,
        "summary_text": HR1_SOURCE,
        "treatment": "massive",
    }


def test_plan_skips_cached_unbuilt_treatments_and_missing_summaries() -> None:
    cache = {
        "119-s-2": {
            "source_hash": generate.source_hash(S2_SOURCE),
            "rendering": json.loads(S2_RENDERING),
        }
    }
    todo, notes = generate.plan([s2()], cache)
    assert todo == [] and any("cached" in note for note in notes)
    todo, _ = generate.plan([s2(treatment="massive")], {})
    assert [bill.bill_key for bill in todo] == ["119-s-2"]
    todo, _ = generate.plan([s2(treatment="fallback")], {})
    assert [bill.bill_key for bill in todo] == ["119-s-2"]
    todo, notes = generate.plan([s2(treatment="amendment")], {})
    assert todo == [] and any("later slice" in note for note in notes)
    todo, notes = generate.plan([s2(source_text="  ")], {})
    assert todo == [] and any("no CRS summary" in note for note in notes)
    todo, _ = generate.plan([s2()], {})
    assert todo == [s2()]


def test_a_massive_rendering_publishes_with_its_pieces() -> None:
    published, held_item, note = generate.route(
        hr1(), batch.Answer(HR1_RENDERING, None, 0, 0), date(2026, 12, 21)
    )
    assert held_item is None and note is None
    assert published is not None
    assert published["main_pieces"] == json.loads(HR1_RENDERING)["main_pieces"]
    assert published["source_hash"] == generate.source_hash(HR1_SOURCE)


def test_a_massive_rendering_without_pieces_is_held() -> None:
    answer = json.loads(HR1_RENDERING)
    answer["main_pieces"] = None
    published, held_item, _ = generate.route(
        hr1(), batch.Answer(json.dumps(answer), None, 0, 0), date(2026, 12, 21)
    )
    assert published is None and held_item is not None
    assert "main_pieces" in held_item.row["reasoning"]


def test_dry_run_writes_the_batch_file_and_sends_nothing(tmp_path: Path) -> None:
    class NoNetwork:
        def open(self, request, timeout=None):  # pragma: no cover - must never run
            raise AssertionError("a dry run touched the network")

    out = tmp_path / "out"
    call = [str(bills_file(tmp_path, [s2_record()])), "--out", str(out)]
    assert generate.main(call, opener=NoNetwork()) == 0
    lines = (out / "batch.jsonl").read_text().splitlines()
    assert len(lines) == 1 and json.loads(lines[0])["custom_id"] == "119-s-2"
    manifest = json.loads((out / "manifest.json").read_text())
    assert manifest["to_generate"] == ["119-s-2"]
    assert manifest["estimated_cost_microdollars"] > 0


class FakeBatch:
    """The Batch API for one completed batch whose only answer is S. 2's."""

    def __init__(self, answer_text: str) -> None:
        self.answer_text = answer_text
        self.requests: list[str] = []

    def open(self, request, timeout=None):
        url = request.full_url
        self.requests.append(url)
        if url.endswith("/files"):
            body: dict = {"id": "file-1"}
        elif url.endswith("/batches"):
            body = {"id": "batch-1", "status": "validating"}
        elif "/batches/" in url:
            body = {"id": "batch-1", "status": "completed", "output_file_id": "file-out"}
        elif url.endswith("/files/file-out/content"):
            row = {
                "custom_id": "119-s-2",
                "response": {
                    "status_code": 200,
                    "body": {
                        "output_text": self.answer_text,
                        "usage": {"input_tokens": 900, "output_tokens": 200},
                    },
                },
                "error": None,
            }
            return io.BytesIO((json.dumps(row) + "\n").encode())
        else:  # pragma: no cover
            raise AssertionError(url)
        return io.BytesIO(json.dumps(body).encode())


def run_submit_and_collect(tmp_path: Path, answer_text: str, monkeypatch) -> Path:
    monkeypatch.setenv(batch.API_KEY_VARIABLE, "test-key")
    out = tmp_path / "out"
    path = bills_file(tmp_path, [s2_record()])
    fake = FakeBatch(answer_text)
    assert generate.main([str(path), "--out", str(out), "--submit"], opener=fake) == 0
    assert generate.main([str(path), "--out", str(out), "--collect"], opener=fake) == 0
    return out


def test_a_passing_rendering_publishes_and_is_cached(tmp_path: Path, monkeypatch) -> None:
    out = run_submit_and_collect(tmp_path, S2_RENDERING, monkeypatch)
    explainers = json.loads((out / "explainers.json").read_text())
    assert explainers["119-s-2"]["plain_english"].startswith("The bill provides $70 billion")
    assert json.loads((out / "held.json").read_text()) == []
    ledger = json.loads((out / "ledger.json").read_text())
    assert sum(ledger["months"].values()) == generate.cost_microdollars(900, 200)
    # A second run finds the bill cached and sends nothing.
    call = [str(bills_file(tmp_path, [s2_record()])), "--out", str(out)]
    assert generate.main(call, opener=FakeBatch("")) == 0
    assert json.loads((out / "manifest.json").read_text())["to_generate"] == []


class FakeMassiveBatch(FakeBatch):
    """The Batch API for one completed batch whose only answer is H.R. 1's."""

    def open(self, request, timeout=None):
        if request.full_url.endswith("/files/file-out/content"):
            row = {
                "custom_id": "119-hr-1",
                "response": {
                    "status_code": 200,
                    "body": {
                        "output_text": self.answer_text,
                        "usage": {"input_tokens": 5000, "output_tokens": 800},
                    },
                },
                "error": None,
            }
            return io.BytesIO((json.dumps(row) + "\n").encode())
        return super().open(request, timeout=timeout)


def test_a_massive_bill_generates_and_publishes_its_pieces(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv(batch.API_KEY_VARIABLE, "test-key")
    out = tmp_path / "out"
    path = bills_file(tmp_path, [hr1_record()])
    fake = FakeMassiveBatch(HR1_RENDERING)
    assert generate.main([str(path), "--out", str(out), "--submit"], opener=fake) == 0
    assert generate.main([str(path), "--out", str(out), "--collect"], opener=fake) == 0
    explainers = json.loads((out / "explainers.json").read_text())
    assert explainers["119-hr-1"]["main_pieces"] == json.loads(HR1_RENDERING)["main_pieces"]
    assert json.loads((out / "held.json").read_text()) == []


def test_a_failing_rendering_is_held_as_a_review_proposal(tmp_path: Path, monkeypatch) -> None:
    bad = json.loads(S2_RENDERING)
    bad["plain_english"] = "This act rescinds unobligated funds."
    out = run_submit_and_collect(tmp_path, json.dumps(bad), monkeypatch)
    assert json.loads((out / "explainers.json").read_text()) == {}
    held = json.loads((out / "held.json").read_text())
    assert len(held) == 1
    assert held[0]["item_kind"] == "plain_english"
    assert held[0]["bill_key"] == "119-s-2"
    assert "rescinds" in held[0]["reasoning"]


def test_the_cap_stops_a_submission(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv(batch.API_KEY_VARIABLE, "test-key")
    out = tmp_path / "out"
    monkeypatch.setattr(generate, "CAP_MICRODOLLARS", 1)
    with pytest.raises(SystemExit, match="cap"):
        generate.main(
            [str(bills_file(tmp_path, [s2_record()])), "--out", str(out), "--submit"],
            opener=FakeBatch(S2_RENDERING),
        )


def test_collecting_a_settled_batch_again_charges_nothing(tmp_path: Path, monkeypatch) -> None:
    out = run_submit_and_collect(tmp_path, S2_RENDERING, monkeypatch)
    ledger = json.loads((out / "ledger.json").read_text())
    held = json.loads((out / "held.json").read_text())
    # Settlement retires the batch state, so a second collect has nothing to
    # settle: it cannot charge the ledger or append the held rows again.
    assert not (out / "batch-state.json").exists()
    with pytest.raises(SystemExit, match="no batch-state"):
        generate.main(
            [str(bills_file(tmp_path, [s2_record()])), "--out", str(out), "--collect"],
            opener=FakeBatch(S2_RENDERING),
        )
    assert json.loads((out / "ledger.json").read_text()) == ledger
    assert json.loads((out / "held.json").read_text()) == held


def test_a_second_submit_is_refused_while_a_batch_is_uncollected(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv(batch.API_KEY_VARIABLE, "test-key")
    out = tmp_path / "out"
    path = bills_file(tmp_path, [s2_record()])
    fake = FakeBatch(S2_RENDERING)
    assert generate.main([str(path), "--out", str(out), "--submit"], opener=fake) == 0
    with pytest.raises(SystemExit, match="not collected yet"):
        generate.main([str(path), "--out", str(out), "--submit"], opener=fake)
    creates = [url for url in fake.requests if url.endswith("/batches")]
    assert len(creates) == 1


class FakeDeadBatch(FakeBatch):
    """A batch that ends without completing: the API reports it expired."""

    def open(self, request, timeout=None):
        if "/batches/" in request.full_url:
            return io.BytesIO(json.dumps({"id": "batch-1", "status": "expired"}).encode())
        return super().open(request, timeout=timeout)


def test_an_expired_batch_is_retired_and_its_bill_planned_again(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv(batch.API_KEY_VARIABLE, "test-key")
    out = tmp_path / "out"
    path = bills_file(tmp_path, [s2_record()])
    fake = FakeDeadBatch(S2_RENDERING)
    assert generate.main([str(path), "--out", str(out), "--submit"], opener=fake) == 0
    assert generate.main([str(path), "--out", str(out), "--collect"], opener=fake) == 0
    # The batch is over, not still pending: its state is retired, nothing was
    # charged, and tonight's plan sends the bill again.
    assert not (out / "batch-state.json").exists()
    assert not (out / "ledger.json").exists()
    assert generate.main([str(path), "--out", str(out)], opener=FakeBatch("")) == 0
    assert json.loads((out / "manifest.json").read_text())["to_generate"] == ["119-s-2"]


def test_a_summary_changed_while_the_batch_ran_holds_the_rendering(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv(batch.API_KEY_VARIABLE, "test-key")
    out = tmp_path / "out"
    path = bills_file(tmp_path, [s2_record()])
    fake = FakeBatch(S2_RENDERING)
    assert generate.main([str(path), "--out", str(out), "--submit"], opener=fake) == 0
    changed = s2_record()
    changed["summary_text"] = S2_SOURCE + " The program is carried out over five years."
    generate.main(
        [str(bills_file(tmp_path, [changed])), "--out", str(out), "--collect"], opener=fake
    )
    # The rendering was made from the earlier summary: held, never published
    # or cached under tonight's hash.
    assert json.loads((out / "explainers.json").read_text()) == {}
    assert "119-s-2" not in json.loads((out / "cache.json").read_text())
    held = json.loads((out / "held.json").read_text())
    assert len(held) == 1 and "changed" in held[0]["reasoning"]


def test_a_bill_missing_from_tonights_input_does_not_crash_the_collect(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv(batch.API_KEY_VARIABLE, "test-key")
    out = tmp_path / "out"
    fake = FakeBatch(S2_RENDERING)
    path = bills_file(tmp_path, [s2_record()])
    assert generate.main([str(path), "--out", str(out), "--submit"], opener=fake) == 0
    empty = tmp_path / "empty.json"
    empty.write_text("[]")
    assert generate.main([str(empty), "--out", str(out), "--collect"], opener=fake) == 0
    assert json.loads((out / "explainers.json").read_text()) == {}


# -- the fallback: a bill CRS has not summarized, rendered from its own text ---

HJRES72_SOURCE = (FIXTURES / "hjres72_source.txt").read_text()
HJRES72_RENDERING = (FIXTURES / "hjres72_rendering.json").read_text()
HJRES72_HASH = generate.source_hash(HJRES72_SOURCE)


def hjres72_record(**overrides) -> dict:
    record = {
        "bill_key": "119-hjres-72",
        # The bill's real title: it names the emergency but is no undo
        # formula, so the bill is not headline-eligible.
        "title": "Relating to a national emergency by the President on February 1, 2025.",
        "short_title": None,
        "summary_text": "",
        "treatment": "fallback",
        "source_text": HJRES72_SOURCE,
        "source_label": "bill text",
    }
    return {**record, **overrides}


def test_plan_generates_a_fallback_bill_from_the_text_its_record_carries(tmp_path: Path) -> None:
    bills = generate.read_bills(bills_file(tmp_path, [hjres72_record()]))
    assert bills[0].treatment == "fallback"
    assert bills[0].source_text == HJRES72_SOURCE
    assert bills[0].source_label == "bill text"
    todo, _ = generate.plan(bills, {})
    assert todo == bills


def test_plan_skips_a_fallback_bill_whose_record_carries_no_text(tmp_path: Path) -> None:
    path = bills_file(tmp_path, [hjres72_record(source_text="")])
    todo, notes = generate.plan(generate.read_bills(path), {})
    assert todo == []
    assert any("no fallback text" in note for note in notes)


class FakeBatchFor:
    """The Batch API for one completed batch whose only answer is one bill's."""

    def __init__(self, bill_key: str, answer_text: str) -> None:
        self.bill_key = bill_key
        self.answer_text = answer_text

    def open(self, request, timeout=None):
        url = request.full_url
        if url.endswith("/files"):
            body: dict = {"id": "file-1"}
        elif url.endswith("/batches"):
            body = {"id": "batch-1", "status": "validating"}
        elif "/batches/" in url:
            body = {"id": "batch-1", "status": "completed", "output_file_id": "file-out"}
        elif url.endswith("/files/file-out/content"):
            row = {
                "custom_id": self.bill_key,
                "response": {
                    "status_code": 200,
                    "body": {
                        "output_text": self.answer_text,
                        "usage": {"input_tokens": 300, "output_tokens": 60},
                    },
                },
                "error": None,
            }
            return io.BytesIO((json.dumps(row) + "\n").encode())
        else:  # pragma: no cover
            raise AssertionError(url)
        return io.BytesIO(json.dumps(body).encode())


def run_fallback(tmp_path: Path, answer_text: str, monkeypatch) -> Path:
    monkeypatch.setenv(batch.API_KEY_VARIABLE, "test-key")
    out = tmp_path / "out"
    path = bills_file(tmp_path, [hjres72_record()])
    fake = FakeBatchFor("119-hjres-72", answer_text)
    assert generate.main([str(path), "--out", str(out), "--submit"], opener=fake) == 0
    assert generate.main([str(path), "--out", str(out), "--collect"], opener=fake) == 0
    return out


def test_a_fallback_rendering_publishes_under_its_label_and_its_texts_hash(
    tmp_path: Path, monkeypatch
) -> None:
    out = run_fallback(tmp_path, HJRES72_RENDERING, monkeypatch)
    entry = json.loads((out / "explainers.json").read_text())["119-hjres-72"]
    assert entry["source"] == "bill text"
    # The stamp names the text the rendering came from — the bill's own text,
    # never the empty summary a fallback bill has instead of one.
    assert entry["source_hash"] == HJRES72_HASH
    prompt = json.loads((out / "batch.jsonl").read_text().splitlines()[0])["body"]["input"]
    assert "Treatment: fallback" in prompt
    assert "Source: bill text" in prompt
    assert HJRES72_SOURCE in prompt


def test_a_fallback_rendering_is_cached_under_the_fallback_hash(
    tmp_path: Path, monkeypatch
) -> None:
    out = run_fallback(tmp_path, HJRES72_RENDERING, monkeypatch)
    cache = json.loads((out / "cache.json").read_text())
    path = bills_file(tmp_path, [hjres72_record()])
    todo, notes = generate.plan(generate.read_bills(path), cache)
    assert todo == [] and any("cached" in note for note in notes)


def test_a_fallback_rendering_that_invents_a_number_is_held_with_its_label(
    tmp_path: Path, monkeypatch
) -> None:
    invented = json.loads(HJRES72_RENDERING)
    invented["plain_english"] = "This ends the national emergency and saves $5 billion."
    out = run_fallback(tmp_path, json.dumps(invented), monkeypatch)
    assert json.loads((out / "explainers.json").read_text()) == {}
    held = json.loads((out / "held.json").read_text())
    assert len(held) == 1
    assert held[0]["source_label"] == "bill text"
    assert "number not in the source text: 5" in held[0]["reasoning"]


# -- amendments: a rendering of the amendment's Bill Status description or purpose ---

AMENDMENT_SOURCE = "To prohibit the use of appropriated amounts by DOGE."
AMENDMENT_RENDERING = json.dumps(
    {
        "plain_english": "The amendment bars DOGE from using the money this bill provides.",
        "short_line": "Bars DOGE from using the bill's money.",
    }
)
AMENDMENT_HASH = generate.source_hash(AMENDMENT_SOURCE)


def amendment_record(**overrides) -> dict:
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


def test_an_amendment_record_reads_under_its_own_identity_beside_its_parent_bill(
    tmp_path: Path,
) -> None:
    parent = {
        "bill_key": "119-hr-1",
        "title": "One Big Beautiful Bill Act",
        "short_title": None,
        "summary_text": HR1_SOURCE,
        "treatment": "massive",
    }
    bills = generate.read_bills(bills_file(tmp_path, [parent, amendment_record()]))
    assert [bill.bill_key for bill in bills] == ["119-hr-1", "amdt-119-s-2360"]
    amendment = bills[1]
    assert amendment.amendment_key == "119-s-2360"
    assert amendment.parent_bill_key == "119-hr-1"
    assert amendment.source_text == AMENDMENT_SOURCE
    todo, _ = generate.plan(bills, {})
    assert todo == bills


def test_plan_skips_an_amendment_record_whose_record_carries_no_text(tmp_path: Path) -> None:
    path = bills_file(tmp_path, [amendment_record(source_text="")])
    todo, notes = generate.plan(generate.read_bills(path), {})
    assert todo == []
    assert any("no matched Bill Status" in note for note in notes)


def run_amendment(tmp_path: Path, answer_text: str, monkeypatch) -> Path:
    monkeypatch.setenv(batch.API_KEY_VARIABLE, "test-key")
    out = tmp_path / "out"
    path = bills_file(tmp_path, [amendment_record()])
    fake = FakeBatchFor("amdt-119-s-2360", answer_text)
    assert generate.main([str(path), "--out", str(out), "--submit"], opener=fake) == 0
    assert generate.main([str(path), "--out", str(out), "--collect"], opener=fake) == 0
    return out


def test_an_amendment_rendering_publishes_under_its_label_and_its_texts_hash(
    tmp_path: Path, monkeypatch
) -> None:
    out = run_amendment(tmp_path, AMENDMENT_RENDERING, monkeypatch)
    entry = json.loads((out / "explainers.json").read_text())["amdt-119-s-2360"]
    assert entry == {
        "plain_english": "The amendment bars DOGE from using the money this bill provides.",
        "short_line": "Bars DOGE from using the bill's money.",
        "source": "the amendment's official purpose",
        "source_hash": AMENDMENT_HASH,
    }
    prompt = json.loads((out / "batch.jsonl").read_text().splitlines()[0])["body"]["input"]
    assert "Amendment: S.Amdt. 2360" in prompt
    assert "Source: the amendment's official purpose" in prompt
    assert AMENDMENT_SOURCE in prompt


def test_an_amendment_rendering_that_invents_a_number_is_held_for_its_parent_bill(
    tmp_path: Path, monkeypatch
) -> None:
    invented = json.loads(AMENDMENT_RENDERING)
    invented["plain_english"] = "The amendment bars DOGE from using the money and saves $5 billion."
    out = run_amendment(tmp_path, json.dumps(invented), monkeypatch)
    assert json.loads((out / "explainers.json").read_text()) == {}
    held = json.loads((out / "held.json").read_text())
    assert len(held) == 1
    assert held[0]["bill_key"] == "119-hr-1"
    assert held[0]["amendment_key"] == "119-s-2360"
    assert held[0]["item_id"].startswith("plain_english:amdt-119-s-2360:")
    assert held[0]["source_label"] == "the amendment's official purpose"
    assert "number not in the source text: 5" in held[0]["reasoning"]


def test_an_amendment_the_model_cannot_explain_publishes_and_holds_nothing(
    tmp_path: Path, monkeypatch
) -> None:
    answer = json.dumps(
        {
            "plain_english": (
                "Not available yet — the official source does not say enough "
                "to explain this amendment plainly."
            ),
            "short_line": None,
        }
    )
    out = run_amendment(tmp_path, answer, monkeypatch)
    assert json.loads((out / "explainers.json").read_text()) == {}
    assert json.loads((out / "held.json").read_text()) == []
