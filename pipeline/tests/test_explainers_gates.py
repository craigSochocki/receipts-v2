"""The plain-language gates: the bake-off's winning renderings pass, and each
failure the bake-off actually produced is caught."""

import json
from pathlib import Path

from explainers import gates

FIXTURES = Path(__file__).parent / "fixtures" / "explainers"


def rendering(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


def test_the_winning_renderings_pass() -> None:
    s2 = (FIXTURES / "s2_source.txt").read_text()
    assert gates.check(rendering("s2_rendering.json"), s2) == []
    hjres130 = (FIXTURES / "hjres130_source.txt").read_text()
    assert gates.check(rendering("hjres130_rendering.json"), hjres130) == []


def test_a_number_the_source_never_states_fails() -> None:
    changed = rendering("s2_rendering.json")
    changed["plain_english"] = changed["plain_english"].replace("$70 billion", "$80 billion")
    failures = gates.check(changed, (FIXTURES / "s2_source.txt").read_text())
    assert any("80" in failure for failure in failures)


def test_banned_jargon_fails() -> None:
    changed = rendering("hjres130_rendering.json")
    changed["short_line"] = "This bill rescinds the rule under the Congressional Review Act."
    failures = gates.check(changed, (FIXTURES / "hjres130_source.txt").read_text())
    assert any("rescinds" in failure for failure in failures)
    assert any("congressional review act" in failure for failure in failures)


def test_sentence_and_word_caps_fail() -> None:
    changed = rendering("s2_rendering.json")
    changed["plain_english"] = "One. Two. Three."
    changed["short_line"] = " ".join(["word"] * 21) + "."
    failures = gates.check(changed, (FIXTURES / "s2_source.txt").read_text())
    assert any("plain_english" in failure for failure in failures)
    assert any("short_line" in failure for failure in failures)


def test_if_it_passes_needs_its_prefix_and_cap() -> None:
    changed = rendering("s2_rendering.json")
    changed["if_it_passes"] = "The money flows."
    failures = gates.check(changed, (FIXTURES / "s2_source.txt").read_text())
    assert any('start with "If it passes:"' in failure for failure in failures)


def test_the_shape_is_checked() -> None:
    source = (FIXTURES / "s2_source.txt").read_text()
    assert gates.check("not an object", source) != []
    assert gates.check({"plain_english": "x"}, source) != []
    changed = rendering("s2_rendering.json")
    changed["main_pieces"] = ["a piece"]
    assert any("main_pieces" in failure for failure in gates.check(changed, source))
