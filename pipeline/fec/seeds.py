"""The shared seeds: constants written once, in CSVs under rules/seeds/, read by Python and dbt alike.

This module knows nothing of the domain types, so any module can read a
seed without an import cycle.
"""

import csv
from pathlib import Path

SEEDS_DIR = Path(__file__).parents[2] / "rules" / "seeds"


def read_seed(name: str) -> list[dict[str, str]]:
    with (SEEDS_DIR / f"{name}.csv").open(newline="") as file:
        return list(csv.DictReader(file))


def named_committee_id(key: str) -> str:
    return only_committee_for(read_seed("named_committees"), key)


def only_committee_for(rows: list[dict[str, str]], key: str) -> str:
    matches = [row["committee_id"] for row in rows if row["key"] == key]
    if not matches:
        raise KeyError(f"No named committee {key!r} in rules/seeds/named_committees.csv")
    if len(matches) > 1:
        raise ValueError(f"Named committee {key!r} appears {len(matches)} times")
    return matches[0]


def seed_codes(name: str, field: str) -> frozenset[str]:
    return frozenset(row["code"] for row in read_seed(name) if row["field"] == field)
