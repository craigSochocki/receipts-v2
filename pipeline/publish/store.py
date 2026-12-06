"""Where snapshots are written: the R2 bucket, or a folder for tests and dry runs.

Everything is written create-once except latest.json. Nothing here deletes.
"""

import json
from pathlib import Path
from typing import Protocol

import boto3
from botocore.exceptions import ClientError

from publish.snapshot import SnapshotPlan

JSON = "application/json"
LATEST = "latest.json"


class SnapshotExists(RuntimeError):
    pass


class UploadFailed(RuntimeError):
    pass


class ObjectStore(Protocol):
    def put_once(self, key: str, data: bytes, content_type: str) -> bool:
        """Write the key unless it exists. False when it already did."""
        ...

    def put(self, key: str, data: bytes, content_type: str) -> None:
        """Overwrite the key. Only latest.json is written this way."""
        ...

    def get(self, key: str) -> bytes | None: ...

    def keys(self, prefix: str) -> set[str]: ...


class LocalStore:
    def __init__(self, root: Path) -> None:
        self.root = root

    def path(self, key: str) -> Path:
        path = (self.root / key).resolve()
        if not path.is_relative_to(self.root.resolve()):
            raise ValueError(f"{key}: outside the store")
        return path

    def put_once(self, key: str, data: bytes, content_type: str) -> bool:
        path = self.path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with path.open("xb") as file:
                file.write(data)
        except FileExistsError:
            return False
        return True

    def put(self, key: str, data: bytes, content_type: str) -> None:
        path = self.path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def get(self, key: str) -> bytes | None:
        path = self.path(key)
        return path.read_bytes() if path.exists() else None

    def keys(self, prefix: str) -> set[str]:
        root = self.root.resolve()
        if not root.exists():
            return set()
        found = (path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file())
        return {key for key in found if key.startswith(prefix)}


class R2Store:
    """R2 through its S3 API, with a token scoped to the one bucket."""

    def __init__(self, account_id: str, access_key_id: str, secret_access_key: str, bucket: str):
        self.bucket = bucket
        self.client = boto3.client(
            "s3",
            endpoint_url=f"https://{account_id}.r2.cloudflarestorage.com",
            aws_access_key_id=access_key_id,
            aws_secret_access_key=secret_access_key,
            region_name="auto",
        )

    def put_once(self, key: str, data: bytes, content_type: str) -> bool:
        try:
            self.client.put_object(
                Bucket=self.bucket, Key=key, Body=data, ContentType=content_type, IfNoneMatch="*"
            )
        except ClientError as error:
            if error.response.get("ResponseMetadata", {}).get("HTTPStatusCode") == 412:
                return False
            raise
        return True

    def put(self, key: str, data: bytes, content_type: str) -> None:
        self.client.put_object(Bucket=self.bucket, Key=key, Body=data, ContentType=content_type)

    def get(self, key: str) -> bytes | None:
        try:
            response = self.client.get_object(Bucket=self.bucket, Key=key)
        except ClientError as error:
            if error.response.get("Error", {}).get("Code") in ("NoSuchKey", "404"):
                return None
            raise
        body: bytes = response["Body"].read()
        return body

    def keys(self, prefix: str) -> set[str]:
        found: set[str] = set()
        for page in self.client.get_paginator("list_objects_v2").paginate(
            Bucket=self.bucket, Prefix=prefix
        ):
            found.update(item["Key"] for item in page.get("Contents", []))
        return found


def snapshot_key(snapshot_id: str) -> str:
    return f"snapshots/{snapshot_id}.json"


def publish_snapshot(store: ObjectStore, plan: SnapshotPlan) -> None:
    """Blobs first, then the root, then latest.json, so a reader never meets a half snapshot."""
    try:
        for hash_, body in sorted(plan.blobs.items()):
            store.put_once(f"blobs/{hash_}.json", body, JSON)
        written = store.put_once(snapshot_key(plan.snapshot_id), plan.root, JSON)
    except Exception as error:
        raise UploadFailed(
            f"snapshot {plan.snapshot_id} did not finish uploading: {error}"
        ) from error
    if not written and store.get(snapshot_key(plan.snapshot_id)) != plan.root:
        raise SnapshotExists(f"snapshot {plan.snapshot_id} already exists with other content")
    store.put(LATEST, json.dumps({"snapshot": plan.snapshot_id}).encode(), JSON)
