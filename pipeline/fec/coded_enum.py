"""CodedEnum: the base class for enums whose members carry an FEC code."""

from enum import Enum
from typing import Self


class CodedEnum(Enum):
    """An FEC code with a plain-English description."""

    def __init__(self, code: str, description: str) -> None:
        self.code = code
        self.description = description

    @classmethod
    def from_code(cls, code: str) -> Self:
        for member in cls:
            if member.code == code:
                return member
        raise ValueError(f"Unknown {cls.__name__} code: {code!r}")
