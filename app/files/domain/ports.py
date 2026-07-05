"""Ports (interfaces) for the files domain.

The files domain depends only on these abstractions:

* ``FilePersistencePort``  — metadata persistence (PostgreSQL adapter).
* ``FileStoragePort``      — physical bytes storage (local-disk adapter now,
                             S3/MinIO later).
* ``PdfMergerPort``        — PDF merging (pypdf adapter).
* ``AuthenticationPort``   — token validation. Its adapter talks to the
                             authentication service over HTTP, so the files
                             service never imports auth code or touches its DB.
"""

import abc

from .business_objects import FileBO


class FilePersistencePort(abc.ABC):
    @abc.abstractmethod
    async def list_by_owner(self, owner_id: int) -> list[FileBO]: ...

    @abc.abstractmethod
    async def create(self, filename: str, description: str | None, owner_id: int) -> FileBO: ...

    @abc.abstractmethod
    async def get(self, file_id: int) -> FileBO | None: ...

    @abc.abstractmethod
    async def set_content(
        self, file_id: int, content_path: str, content_type: str | None
    ) -> FileBO: ...

    @abc.abstractmethod
    async def delete(self, file_id: int) -> None: ...


class FileStoragePort(abc.ABC):
    @abc.abstractmethod
    async def save(self, data: bytes, original_filename: str) -> str:
        """Persist ``data`` and return the stored path."""

    @abc.abstractmethod
    async def delete(self, path: str) -> None: ...

    @abc.abstractmethod
    def size(self, path: str) -> int | None: ...


class PdfMergerPort(abc.ABC):
    @abc.abstractmethod
    async def merge(self, paths: list[str]) -> bytes:
        """Merge the PDFs at ``paths`` and return the resulting bytes."""


class AuthenticationPort(abc.ABC):
    @abc.abstractmethod
    async def introspect(self, token: str) -> int | None:
        """Return the owner's external_id for a valid token, else ``None``."""
