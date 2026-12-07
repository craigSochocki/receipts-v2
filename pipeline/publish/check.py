"""The publish check: every screen file must round-trip exactly through its dataclass.

Pydantic reads the file into the class strictly; writing it back out must give the same JSON.
A missing field, a wrong type, or a field the class doesn't have fails the check.
"""

import json
from functools import cache

from pydantic import TypeAdapter, ValidationError


class ScreenFileInvalid(ValueError):
    pass


def check_screen(screen: type, path: str, body: str) -> None:
    adapter = adapter_for(screen)
    try:
        value = adapter.validate_json(body, strict=True)
    except ValidationError as error:
        raise ScreenFileInvalid(f"{path}: {error}") from error
    if adapter.dump_python(value, mode="json") != json.loads(body):
        raise ScreenFileInvalid(f"{path}: has fields that {screen.__name__} does not")


@cache
def adapter_for(screen: type) -> TypeAdapter[object]:
    return TypeAdapter(screen)
