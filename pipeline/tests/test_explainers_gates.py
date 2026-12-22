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


def test_a_fallback_rendering_is_gated_against_the_bills_own_text() -> None:
    # The fallback treatment shares the normal shape, so the same gates judge
    # it — against the bill's own text, the source it was made from.
    source = (FIXTURES / "hjres72_source.txt").read_text()
    assert gates.check(rendering("hjres72_rendering.json"), source) == []
    changed = rendering("hjres72_rendering.json")
    changed["plain_english"] = "This ends the national emergency and frees $5 billion."
    failures = gates.check(changed, source)
    assert any("number not in the source" in failure for failure in failures)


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


def massive() -> tuple[dict, str]:
    return rendering("hr1_rendering.json"), (FIXTURES / "hr1_source.txt").read_text()


def test_the_massive_rendering_passes_its_gates() -> None:
    changed, source = massive()
    assert gates.check_massive(changed, source) == []
    # The normal gates refuse it: a massive rendering is not a normal one.
    assert gates.check(changed, source) != []


def test_massive_pieces_are_required_and_bounded() -> None:
    changed, source = massive()
    changed["main_pieces"] = None
    assert any("main_pieces" in failure for failure in gates.check_massive(changed, source))
    changed, source = massive()
    changed["main_pieces"] = changed["main_pieces"][:4]
    assert any("5-10" in failure for failure in gates.check_massive(changed, source))
    changed, source = massive()
    changed["main_pieces"] = changed["main_pieces"] + changed["main_pieces"][:2]
    assert any("5-10" in failure for failure in gates.check_massive(changed, source))


def test_a_piece_must_be_one_sentence_within_its_cap() -> None:
    changed, source = massive()
    changed["main_pieces"][0] = "Taxes change. Rates stay lower for everyone who pays them."
    assert any("main_pieces 1" in failure for failure in gates.check_massive(changed, source))
    changed, source = massive()
    changed["main_pieces"][0] = " ".join(["word"] * 36) + "."
    assert any("main_pieces 1" in failure for failure in gates.check_massive(changed, source))


def test_a_thin_or_repeated_piece_fails() -> None:
    changed, source = massive()
    changed["main_pieces"][0] = "Taxes change."
    assert any("too thin" in failure for failure in gates.check_massive(changed, source))
    changed, source = massive()
    changed["main_pieces"][1] = changed["main_pieces"][0]
    assert any("repeat" in failure for failure in gates.check_massive(changed, source))


def test_massive_language_rules_cover_the_pieces() -> None:
    changed, source = massive()
    changed["main_pieces"][0] = "The bill is a reconciliation measure that rewrites the tax code."
    assert any("reconciliation" in failure for failure in gates.check_massive(changed, source))
    changed, source = massive()
    changed["main_pieces"][2] = "Medicaid loses $999 billion in federal money over 10 years."
    assert any("999" in failure for failure in gates.check_massive(changed, source))


def test_massive_plain_english_uses_the_tighter_cap() -> None:
    changed, source = massive()
    changed["plain_english"] = " ".join(["word"] * 54) + " ends."
    assert any("50 words" in failure for failure in gates.check_massive(changed, source))


AMENDMENT_SOURCE = "To prohibit the use of appropriated amounts by DOGE."


def amendment_rendering(**overrides) -> dict:
    rendering = {
        "plain_english": "The amendment bars DOGE from using the money this bill provides.",
        "short_line": "Bars DOGE from using the bill's money.",
    }
    return {**rendering, **overrides}


def test_a_faithful_amendment_rendering_passes() -> None:
    assert gates.check_amendment(amendment_rendering(), AMENDMENT_SOURCE) == []


def test_an_amendment_rendering_with_a_bills_fields_fails_the_shape() -> None:
    changed = amendment_rendering(if_it_passes="If it passes: DOGE loses the money.")
    assert any("exactly the fields" in failure for failure in gates.check_amendment(changed, AMENDMENT_SOURCE))


def test_an_amendment_rendering_that_invents_a_number_is_held() -> None:
    changed = amendment_rendering(
        plain_english="The amendment bars DOGE from using the money and saves $5 billion."
    )
    failures = gates.check_amendment(changed, AMENDMENT_SOURCE)
    assert any("number not in the source text: 5" in failure for failure in failures)


def test_an_amendment_rendering_obeys_the_caps_and_the_jargon_list() -> None:
    changed = amendment_rendering(
        short_line="Bars DOGE from using any of the money that this bill provides for the work it does across the government today."
    )
    assert any("short_line" in failure for failure in gates.check_amendment(changed, AMENDMENT_SOURCE))
    changed = amendment_rendering(plain_english="The amendment makes a statutory change to the bill.")
    assert any("statutory" in failure for failure in gates.check_amendment(changed, AMENDMENT_SOURCE))
