"""Reading FEC bulk files into rows of fields."""

from pathlib import Path


def read_rows(path: Path) -> list[list[str]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [line.split("|") for line in lines if line]
