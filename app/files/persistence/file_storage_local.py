"""Local-disk adapter for file storage.

Implements ``FileStoragePort`` by writing blobs to a directory with unique UUID
names. It is the swappable adapter that will later be replaced by an S3/MinIO
adapter honouring the same contract.
"""

import os
import uuid

from ..domain.ports import FileStoragePort


class LocalFileStorageService(FileStoragePort):
    def __init__(self, storage_dir: str) -> None:
        self._dir = storage_dir
        os.makedirs(self._dir, exist_ok=True)

    async def save(self, data: bytes, original_filename: str) -> str:
        extension = os.path.splitext(original_filename or "")[1]
        path = os.path.join(self._dir, f"{uuid.uuid4()}{extension}")
        with open(path, "wb") as handle:
            handle.write(data)
        return path

    async def delete(self, path: str) -> None:
        if path and os.path.exists(path):
            os.remove(path)

    def size(self, path: str) -> int | None:
        if path and os.path.exists(path):
            return os.path.getsize(path)
        return None
