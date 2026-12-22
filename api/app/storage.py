"""Where published files go: Cloudflare R2, or a local folder (PUBLISH_DIR) for testing."""
from pathlib import Path
from typing import Protocol

import boto3

from .settings import settings


class Store(Protocol):
    def put(self, key: str, body: bytes, max_age: int) -> None: ...
    def get(self, key: str) -> bytes: ...


class R2Store:
    def __init__(self):
        self._s3 = boto3.client(
            "s3", endpoint_url=f"https://{settings.r2_account_id}.r2.cloudflarestorage.com",
            aws_access_key_id=settings.r2_access_key_id,
            aws_secret_access_key=settings.r2_secret_access_key, region_name="auto")

    def put(self, key: str, body: bytes, max_age: int) -> None:
        self._s3.put_object(Bucket=settings.r2_bucket, Key=key, Body=body, ContentType="application/json",
                            CacheControl=f"public, max-age={max_age}")

    def get(self, key: str) -> bytes:
        try:
            return self._s3.get_object(Bucket=settings.r2_bucket, Key=key)["Body"].read()
        except self._s3.exceptions.NoSuchKey:
            raise FileNotFoundError(key)


class FolderStore:
    def __init__(self, root: str):
        self._root = Path(root)

    def put(self, key: str, body: bytes, max_age: int) -> None:
        path = self._root / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)

    def get(self, key: str) -> bytes:
        return (self._root / key).read_bytes()


def get_store() -> Store | None:
    """None when nothing is set up: a publish is then refused instead of looking as if it worked."""
    if settings.r2_account_id:
        return R2Store()
    if settings.publish_dir:
        return FolderStore(settings.publish_dir)
    return None
