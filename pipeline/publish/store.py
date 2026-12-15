"""Where snapshots are written: the R2 bucket, or a folder for tests and dry runs.

Everything is written create-once except latest.json. Nothing here deletes.
"""

import json
import os
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Protocol

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

from publish.canonical import file_digest
from publish.snapshot import SnapshotPlan

JSON = "application/json"
LATEST = "latest.json"
R2_VARIABLES = ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET")
# A first snapshot holds about 185,000 blobs; one upload at a time takes hours.
UPLOAD_WORKERS = 64


class SnapshotExists(RuntimeError):
    pass


class UploadFailed(RuntimeError):
    pass


class ObjectDiffers(RuntimeError):
    pass


class ObjectStore(Protocol):
    def put_once(self, key: str, data: bytes, content_type: str) -> bool:
        """Write the key unless it exists. False when it already did."""
        ...

    def put_file_once(self, key: str, path: Path, sha256: str, content_type: str) -> bool:
        """Stream a file from disk to the key unless it exists. False when it already did;
        raises ObjectDiffers when the existing object has another SHA-256."""
        ...

    def put(self, key: str, data: bytes, content_type: str) -> None:
        """Overwrite the key. Only latest.json is written this way."""
        ...

    def get(self, key: str) -> bytes | None: ...

    def get_file(self, key: str, path: Path) -> bool:
        """Stream the key to a file on disk. False when the key doesn't exist."""
        ...

    def keys(self, prefix: str) -> set[str]: ...

    def refresh(self, key: str) -> None:
        """Rewrite an existing object as it is, so raw/'s 7-day lifecycle rule counts from now."""
        ...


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

    def put_file_once(self, key: str, path: Path, sha256: str, content_type: str) -> bool:
        target = self.path(key)
        if target.exists():
            if file_digest(target) != sha256:
                raise ObjectDiffers(f"{key} already exists with other content")
            return False
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        return True

    def put(self, key: str, data: bytes, content_type: str) -> None:
        path = self.path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def get(self, key: str) -> bytes | None:
        path = self.path(key)
        return path.read_bytes() if path.exists() else None

    def get_file(self, key: str, path: Path) -> bool:
        source = self.path(key)
        if not source.exists():
            return False
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, path)
        return True

    def refresh(self, key: str) -> None:
        self.path(key).touch()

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
            config=Config(max_pool_connections=UPLOAD_WORKERS, retries={"mode": "standard"}),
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

    def put_file_once(self, key: str, path: Path, sha256: str, content_type: str) -> bool:
        # Large files go up in parts, which a conditional put can't guard, so this checks
        # first. One nightly run at a time writes the bucket, and the key's content is
        # recorded as metadata so a different file under the same key is caught.
        try:
            existing = self.client.head_object(Bucket=self.bucket, Key=key)
        except ClientError as error:
            if error.response.get("ResponseMetadata", {}).get("HTTPStatusCode") != 404:
                raise
        else:
            if existing.get("Metadata", {}).get("sha256") != sha256:
                raise ObjectDiffers(f"{key} already exists with other content")
            return False
        extra = {"ContentType": content_type, "Metadata": {"sha256": sha256}}
        self.client.upload_file(str(path), self.bucket, key, ExtraArgs=extra)
        return True

    def put(self, key: str, data: bytes, content_type: str) -> None:
        self.client.put_object(Bucket=self.bucket, Key=key, Body=data, ContentType=content_type)

    def refresh(self, key: str) -> None:
        # A copy onto itself is a new upload to R2, so the lifecycle rule's 7 days start again.
        existing = self.client.head_object(Bucket=self.bucket, Key=key)
        self.client.copy_object(
            Bucket=self.bucket,
            Key=key,
            CopySource={"Bucket": self.bucket, "Key": key},
            MetadataDirective="REPLACE",
            Metadata=existing.get("Metadata", {}),
            ContentType=existing.get("ContentType", "application/octet-stream"),
        )

    def get(self, key: str) -> bytes | None:
        try:
            response = self.client.get_object(Bucket=self.bucket, Key=key)
        except ClientError as error:
            if error.response.get("Error", {}).get("Code") in ("NoSuchKey", "404"):
                return None
            raise
        body: bytes = response["Body"].read()
        return body

    def get_file(self, key: str, path: Path) -> bool:
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.client.download_file(self.bucket, key, str(path))
        except ClientError as error:
            if error.response.get("Error", {}).get("Code") in ("NoSuchKey", "404"):
                return False
            raise
        return True

    def keys(self, prefix: str) -> set[str]:
        found: set[str] = set()
        for page in self.client.get_paginator("list_objects_v2").paginate(
            Bucket=self.bucket, Prefix=prefix
        ):
            found.update(item["Key"] for item in page.get("Contents", []))
        return found


def open_store(spec: str) -> ObjectStore:
    if spec.startswith("local:"):
        return LocalStore(Path(spec.removeprefix("local:")))
    if spec != "r2":
        raise SystemExit(f"--store must be r2 or local:<dir>, not {spec}")
    missing = [name for name in R2_VARIABLES if not os.environ.get(name)]
    if missing:
        raise SystemExit(f"--store r2 needs {', '.join(missing)} set")
    return R2Store(*(os.environ[name] for name in R2_VARIABLES))


def raw_key(entry: dict) -> str:
    """Where a night's download is stored: the zip as served, or the file when unzipped."""
    path, sha256 = (
        (entry["zip_path"], entry["zip_sha256"])
        if entry.get("zip_path")
        else (entry["path"], entry["sha256"])
    )
    return f"raw/{sha256}{Path(path).suffix}"


def snapshot_key(snapshot_id: str) -> str:
    return f"snapshots/{snapshot_id}.json"


def publish_snapshot(store: ObjectStore, plan: SnapshotPlan) -> None:
    """Blobs first, then the root, then latest.json, so a reader never meets a half snapshot."""
    try:
        with ThreadPoolExecutor(max_workers=UPLOAD_WORKERS) as pool:
            uploads = [
                pool.submit(store.put_once, f"blobs/{hash_}.json", body, JSON)
                for hash_, body in plan.blobs.items()
            ]
            try:
                for upload in uploads:
                    upload.result()
            except BaseException:
                pool.shutdown(cancel_futures=True)
                raise
        written = store.put_once(snapshot_key(plan.snapshot_id), plan.root, JSON)
    except Exception as error:
        raise UploadFailed(
            f"snapshot {plan.snapshot_id} did not finish uploading: {error}"
        ) from error
    if not written and store.get(snapshot_key(plan.snapshot_id)) != plan.root:
        raise SnapshotExists(f"snapshot {plan.snapshot_id} already exists with other content")
    store.put(LATEST, json.dumps({"snapshot": plan.snapshot_id}).encode(), JSON)
