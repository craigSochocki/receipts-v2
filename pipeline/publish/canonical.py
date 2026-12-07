"""Screen files in canonical form: the same content always gives the same bytes and the same hash."""

import hashlib
import inspect
import json
import logging
from dataclasses import dataclass
from pathlib import Path

import duckdb
import pydantic

import model.screens as screens_module
import publish.check as check_module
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


def read_screens(
    out_dir: Path, already_checked: frozenset[tuple[str, str]] = frozenset()
) -> list[ScreenFile]:
    """Every screen file dbt built, checked against its class and rewritten canonically.

    A file whose path and canonical hash are in already_checked passed the same check
    in an earlier snapshot, so it isn't checked again.
    """
    files: dict[str, ScreenFile] = {}
    checked = 0
    for model, screen in SCREENS.items():
        parquet = out_dir / f"{model}.parquet"
        if not parquet.exists():
            raise FileNotFoundError(f"{parquet} is missing; run dbt build first")
        query = "select path, body from read_parquet(?) order by path"
        rows = duckdb.connect().execute(query, [str(parquet)]).fetchall()
        for path, body in rows:
            if path in files:
                raise ScreenFileInvalid(f"{path}: built by two screen models")
            file = ScreenFile(path, canonical(json.loads(body)))
            if (path, digest(file.body)) not in already_checked:
                check_screen(screen, path, body)
                checked += 1
            files[path] = file
    logging.info(f"checked {checked:,} of {len(files):,} screen files; the rest passed before")
    return [files[path] for path in sorted(files)]


def checker_fingerprint() -> str:
    """Names the check: the screen classes, the check itself and the Pydantic that runs it.

    A snapshot records it, so a later night skips rechecking a file only when the check is the same.
    """
    parts = [Path(inspect.getfile(module)).read_bytes() for module in (screens_module, check_module)]
    return digest(b"\0".join([*parts, pydantic.VERSION.encode()]))
