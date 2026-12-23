"""Application-owned persistence boundary for ingested and retrieved evidence."""

from collections.abc import Sequence
from typing import Any, Protocol

from app.application.knowledge import KnowledgeChunk, ParsedDocument, RetrievedEvidence


class KnowledgeRepository(Protocol):
    async def is_current_version(self, source_name: str, content_hash: str) -> bool: ...

    async def ingest_version(
        self,
        document: ParsedDocument,
        content_hash: str,
        embeddings: Sequence[Sequence[float]],
        chunks: Sequence[KnowledgeChunk],
    ) -> tuple[bool, int]: ...

    async def retrieve(
        self,
        embedding: Sequence[float],
        top_k: int,
        filters: dict[str, Any] | None = None,
    ) -> list[RetrievedEvidence]: ...


class KnowledgeUnitOfWork(Protocol):
    knowledge: KnowledgeRepository

    async def __aenter__(self) -> "KnowledgeUnitOfWork": ...

    async def __aexit__(self, exc_type, exc, traceback) -> None: ...

    async def commit(self) -> None: ...


class KnowledgeUnitOfWorkFactory(Protocol):
    def __call__(self) -> KnowledgeUnitOfWork: ...
