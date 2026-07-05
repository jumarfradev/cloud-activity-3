"""Business object for the files domain."""

from dataclasses import dataclass


@dataclass
class FileBO:
    id: int
    filename: str
    description: str | None
    owner_id: int
    content_path: str | None = None
    content_type: str | None = None

    @property
    def has_content(self) -> bool:
        return self.content_path is not None
