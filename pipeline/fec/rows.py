"""Reading FEC bulk files into rows of fields."""

from collections.abc import Iterator
from pathlib import Path


def read_rows(path: Path) -> list[list[str]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [line.split("|") for line in lines if line]


def iter_rows(path: Path) -> Iterator[list[str]]:
    # The itemized files run to tens of millions of rows; they
    # stream line by line instead of loading whole.
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                yield line.rstrip("\r\n").split("|")
