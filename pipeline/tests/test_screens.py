import dataclasses
import typing
from pathlib import Path

from model.screens import SCREENS, Figure, MemberScreen
from model.typescript import in_dependency_order, render, ts_type

GENERATED = Path(__file__).parents[2] / "site" / "src" / "lib" / "screens.generated.ts"


def test_committed_typescript_matches_the_classes():
    assert GENERATED.read_text() == render(SCREENS.values())


def test_every_screen_carries_its_schema_and_filed_thru():
    for screen in SCREENS.values():
        names = [field.name for field in dataclasses.fields(screen)]
        assert names[0] == "schema"
        assert "filed_thru" in names


def test_money_is_int_cents_everywhere():
    for cls in in_dependency_order(SCREENS.values()):
        for name, hint in typing.get_type_hints(cls).items():
            if name.endswith("_cents"):
                assert hint in (int, int | None), (cls.__name__, name)


def test_types_translate_for_the_site():
    hints = typing.get_type_hints(MemberScreen)
    assert ts_type(hints["schema"]) == '"member/1"'
    assert ts_type(hints["filed_thru"]) == "string | null"
    assert ts_type(hints["figures"]) == "Figure[]"
    assert ts_type(typing.get_type_hints(Figure)["value"]) == "number | null"


def test_nested_types_come_before_the_screens_that_use_them():
    text = render(SCREENS.values())
    assert text.index("interface Figure ") < text.index("interface MemberScreen ")
    assert text.index("interface LedgerRow ") < text.index("interface LedgerPage ")

