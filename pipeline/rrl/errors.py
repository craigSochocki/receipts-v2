"""A compile error in an .rrl file, written for a human.

Carries the source position so it can render in RRL.md's format:
file, line, the offending line, a caret under the span, and a fix hint.
"""

from dataclasses import dataclass


@dataclass
class RrlError(Exception):
    path: str
    line: int
    message: str
    fix: str
    source_line: str = ""
    col: int = 1
    span: int = 1

    def __str__(self) -> str:
        out = [f"{self.path}:{self.line} — {self.message}"]
        if self.source_line:
            out.append(f"  {self.source_line}")
            out.append("  " + " " * (self.col - 1) + "^" * max(self.span, 1))
        out.append(f"  Fix: {self.fix}")
        return "\n".join(out)


class GenError(Exception):
    """A valid rule the generators cannot express yet."""
