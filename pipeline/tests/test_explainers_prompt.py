"""The explainer prompt: the bake-off's v2 text, with a bill filled in."""

from pathlib import Path

from explainers.prompt import Bill, build_prompt

FIXTURES = Path(__file__).parent / "fixtures" / "explainers"


def test_prompt_rebuilds_the_bakeoffs_s2_prompt() -> None:
    """Byte for byte, the prompt the tuning round sent for S. 2 (s2_prompt.txt
    is that prompt, saved; its source text is the gold set's, SHA-256
    ce4e0f874acc in the gold manifest). A wording change in the template
    fails here on purpose: the prompt changes only through a new bake-off."""
    bill = Bill(
        bill_key="119-s-2",
        title="Secure America Act",
        short_title="Secure America Act",
        source_text=(FIXTURES / "s2_source.txt").read_text(),
    )
    assert build_prompt(bill) == (FIXTURES / "s2_prompt.txt").read_text()


def test_prompt_names_the_bill_and_its_source() -> None:
    bill = Bill(
        bill_key="119-hjres-130", title="A Placeholder Title", short_title=None, source_text="Text."
    )
    prompt = build_prompt(bill)
    assert "Bill: H.J.Res. 130" in prompt
    assert "Official title: A Placeholder Title" in prompt
    assert "Short title: none" in prompt
    assert "Treatment: normal" in prompt
    assert "Source: CRS summary" in prompt
    assert prompt.endswith("Source text:\nText.\n")


def test_display_names() -> None:
    cases = {"119-hr-1": "H.R. 1", "119-s-2": "S. 2", "119-sjres-31": "S.J.Res. 31"}
    for key, name in cases.items():
        assert Bill(bill_key=key, title="t", short_title=None, source_text="x").display == name
