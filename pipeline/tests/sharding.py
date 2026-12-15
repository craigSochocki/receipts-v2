"""Splits the suite across parallel CI jobs: PYTEST_SHARD=2/3 runs the second of three shares.

Whole files go to one share, so a module's shared dbt build runs once. Files are dealt
out heaviest first, by the seconds in shard_weights.json, to the lightest share so far.
A file missing from the weights counts as one second.
"""

import json
import os
from pathlib import Path

import pytest

WEIGHTS = Path(__file__).parent / "shard_weights.json"


def assign(weights: dict[str, float], files: list[str], shards: int) -> dict[str, int]:
    loads = [0.0] * shards
    shard_of: dict[str, int] = {}
    for name in sorted(files, key=lambda f: (-weights.get(f, 1.0), f)):
        lightest = loads.index(min(loads))
        shard_of[name] = lightest
        loads[lightest] += weights.get(name, 1.0)
    return shard_of


def parse(value: str) -> tuple[int, int]:
    index, total = (int(part) for part in value.split("/"))
    if not 1 <= index <= total:
        raise ValueError(f"PYTEST_SHARD={value} must look like 2/3")
    return index - 1, total


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    value = os.environ.get("PYTEST_SHARD")
    if not value:
        return
    index, total = parse(value)
    weights = json.loads(WEIGHTS.read_text())
    files = sorted({item.path.name for item in items})
    shard_of = assign(weights, files, total)
    kept = [item for item in items if shard_of[item.path.name] == index]
    dropped = [item for item in items if shard_of[item.path.name] != index]
    if dropped:
        config.hook.pytest_deselected(items=dropped)
    items[:] = kept
