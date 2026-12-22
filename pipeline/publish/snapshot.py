"""Plan a snapshot: which blobs to upload and the root that names them. Pure; nothing here touches the bucket.

A snapshot root points at index shards; each shard maps screen paths to blob hashes. A shard
that would pass SHARD_LIMIT bytes splits into narrower shards (state, then district, then
candidate, then committee). A reader resolves a path to the most specific shard key the root has.
"""

import json
import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import date

from publish.canonical import ScreenFile, canonical, digest

SHARD_LIMIT = 100_000
SNAPSHOT_ID = re.compile(r"\d{4}-\d{2}-\d{2}(\.\d+)?")

MEMBER = re.compile(r"members/([HS]\d([A-Z]{2})(\d{2})\w{3})\.json")
MEMBER_VOTES = re.compile(r"member-votes/([HS]\d([A-Z]{2})(\d{2})\w{3})\.json")
PROFILE = re.compile(r"profiles/([HS]\d([A-Z]{2})(\d{2})\w{3})\.json")
LEDGER = re.compile(r"ledger/([HS]\d([A-Z]{2})(\d{2})\w{3})/(C\d{8})-\d+-\d+\.json")
SINGLE_FILES = {
    "story.json": "story",
    "preview.json": "preview",
    "votes.json": "votes",
    "explore.json": "explore",
    "donors.json": "donor-index",
    "review.json": "review",
    "ask-samples.json": "ask-samples",
    "roll-calls.json": "roll-calls",
    "verdict.json": "verdict",
    "upcoming.json": "upcoming",
    "explainers.json": "explainers",
}
DONOR = re.compile(r"donors/(C\d{5}(\d)(\d{2}))\.json")


@dataclass(frozen=True)
class SnapshotPlan:
    snapshot_id: str
    blobs: dict[str, bytes]
    root: bytes


def shard_keys(path: str) -> list[str]:
    """Shard keys for a path, broadest first."""
    if path in SINGLE_FILES:
        return [SINGLE_FILES[path]]
    if match := MEMBER.fullmatch(path):
        candidate, state, district = match.groups()
        return [
            f"members-{state}",
            f"members-{state}-{district}",
            f"members-{state}-{district}-{candidate}",
        ]
    if match := MEMBER_VOTES.fullmatch(path):
        candidate, state, district = match.groups()
        return [
            f"member-votes-{state}",
            f"member-votes-{state}-{district}",
            f"member-votes-{state}-{district}-{candidate}",
        ]
    if match := PROFILE.fullmatch(path):
        candidate, state, district = match.groups()
        return [f"profiles-{state}", f"profiles-{state}-{district}", f"profiles-{state}-{district}-{candidate}"]
    if match := LEDGER.fullmatch(path):
        candidate, state, district, committee = match.groups()
        by_candidate = f"ledger-{state}-{district}-{candidate}"
        return [
            f"ledger-{state}",
            f"ledger-{state}-{district}",
            by_candidate,
            f"{by_candidate}-{committee}",
        ]
    if match := DONOR.fullmatch(path):
        _, hundreds, last_two = match.groups()
        return [f"donors-{last_two}", f"donors-{hundreds}{last_two}"]
    raise ValueError(f"{path}: not a screen path this snapshot knows how to shard")


def shard_key(path: str) -> str:
    return shard_keys(path)[0]


def find_shard(path: str, shards: Mapping[str, str]) -> str | None:
    """The key of the shard that lists this path, or None if the snapshot has no such shard."""
    return next((key for key in reversed(shard_keys(path)) if key in shards), None)


def next_snapshot_id(today: date, existing: set[str]) -> str:
    base = today.isoformat()
    if base not in existing:
        return base
    run = 2
    while f"{base}.{run}" in existing:
        run += 1
    return f"{base}.{run}"


def build_shards(files: Iterable[ScreenFile]) -> dict[str, bytes]:
    index = {file.path: digest(file.body) for file in files}
    groups: dict[str, dict[str, str]] = {}
    for path, hash_ in index.items():
        groups.setdefault(shard_key(path), {})[path] = hash_
    shards: dict[str, bytes] = {}
    for key, entries in groups.items():
        split_into(shards, key, entries, level=0)
    return shards


def split_into(shards: dict[str, bytes], key: str, entries: dict[str, str], level: int) -> None:
    body = canonical(entries)
    if len(body) <= SHARD_LIMIT or any(len(shard_keys(path)) <= level + 1 for path in entries):
        shards[key] = body
        return
    narrower: dict[str, dict[str, str]] = {}
    for path, hash_ in entries.items():
        narrower.setdefault(shard_keys(path)[level + 1], {})[path] = hash_
    for child, child_entries in narrower.items():
        split_into(shards, child, child_entries, level + 1)


def plan(
    snapshot_id: str,
    files: list[ScreenFile],
    filed_thru: date | None,
    archive: dict[str, str],
    previous_hashes: frozenset[str],
    checked_with: str | None = None,
) -> SnapshotPlan:
    """Blobs the previous snapshot didn't reference, and the new root."""
    paths = [file.path for file in files]
    if len(paths) != len(set(paths)):
        raise ValueError("two screen files share a path")
    shards = build_shards(files)
    candidates = {digest(file.body): file.body for file in files}
    candidates.update({digest(body): body for body in shards.values()})
    root = {
        "snapshot": snapshot_id,
        "filed_thru": filed_thru.isoformat() if filed_thru else None,
        "shards": {key: digest(body) for key, body in shards.items()},
        "archive": archive,
        "checked_with": checked_with,
    }
    blobs = {hash_: body for hash_, body in candidates.items() if hash_ not in previous_hashes}
    return SnapshotPlan(snapshot_id, blobs, canonical(root))


def referenced_hashes(root: bytes, read_blob: Callable[[str], bytes]) -> frozenset[str]:
    """Every blob a published snapshot points at: its shards and the files they list."""
    shard_hashes = json.loads(root)["shards"].values()
    hashes = set(shard_hashes)
    for shard_hash in shard_hashes:
        hashes.update(json.loads(read_blob(shard_hash)).values())
    return frozenset(hashes)


def checked_files(
    root: bytes, shards: Mapping[str, bytes], checked_with: str
) -> frozenset[tuple[str, str]]:
    """The (path, hash) pairs a snapshot published, when it ran the same check; else none."""
    if json.loads(root).get("checked_with") != checked_with:
        return frozenset()
    return frozenset(pair for body in shards.values() for pair in json.loads(body).items())
