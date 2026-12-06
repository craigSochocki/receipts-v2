"""Screen files in canonical form: the same content always gives the same bytes and the same hash."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import duckdb

from model.screens import SCREENS
from publish.check import ScreenFileInvalid, check_screen


@dataclass(frozen=True)
class ScreenFile:
    path: str
    body: bytes


def canonical(value: object) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode()


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_digest(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def read_screens(out_dir: Path) -> list[ScreenFile]:
    """Every screen file dbt built, checked against its class and rewritten canonically."""
    files: dict[str, ScreenFile] = {}
    for model, screen in SCREENS.items():
        parquet = out_dir / f"{model}.parquet"
        if not parquet.exists():
            raise FileNotFoundError(f"{parquet} is missing; run dbt build first")
        query = "select path, body from read_parquet(?) order by path"
        rows = duckdb.connect().execute(query, [str(parquet)]).fetchall()
        for path, body in rows:
            check_screen(screen, path, body)
            if path in files:
                raise ScreenFileInvalid(f"{path}: built by two screen models")
            files[path] = ScreenFile(path, canonical(json.loads(body)))
    return [files[path] for path in sorted(files)]
