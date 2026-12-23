"""Application-owned document parsing boundary."""

from pathlib import Path
from typing import Protocol

from app.application.knowledge import ParsedDocument


class DocumentParser(Protocol):
    async def parse(self, path: Path) -> ParsedDocument: ...
