"""pypdf adapter for PDF merging.

Implements ``PdfMergerPort`` using ``pypdf.PdfWriter`` (the current, non-
deprecated API; ``PdfMerger`` was deprecated). Isolating the library behind a
port means the merge use case in the domain does not depend on pypdf directly.
"""

import io

from pypdf import PdfWriter

from ..domain.ports import PdfMergerPort


class PypdfMergerService(PdfMergerPort):
    async def merge(self, paths: list[str]) -> bytes:
        writer = PdfWriter()
        for path in paths:
            writer.append(path)
        buffer = io.BytesIO()
        writer.write(buffer)
        writer.close()
        return buffer.getvalue()
