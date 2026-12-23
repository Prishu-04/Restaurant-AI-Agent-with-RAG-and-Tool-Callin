"""PostgreSQL/pgvector storage and exact cosine-distance retrieval."""

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.outbound.persistence.orm_models import KnowledgeChunkORM, KnowledgeDocumentORM
from app.application.knowledge import KnowledgeChunk, ParsedDocument, RetrievedEvidence


class SqlAlchemyKnowledgeRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def is_current_version(self, source_name: str, content_hash: str) -> bool:
        current = await self._session.scalar(
            select(KnowledgeDocumentORM.id).where(
                KnowledgeDocumentORM.source_name == source_name,
                KnowledgeDocumentORM.content_hash == content_hash,
                KnowledgeDocumentORM.is_active.is_(True),
            )
        )
        return current is not None

    async def ingest_version(
        self,
        document: ParsedDocument,
        content_hash: str,
        embeddings: Sequence[Sequence[float]],
        chunks: Sequence[KnowledgeChunk],
    ) -> tuple[bool, int]:
        current = await self._session.scalar(
            select(KnowledgeDocumentORM).where(
                KnowledgeDocumentORM.source_name == document.source_name,
                KnowledgeDocumentORM.is_active.is_(True),
            )
        )
        if current is not None and current.content_hash == content_hash:
            return False, 0

        version = (
            int(
                await self._session.scalar(
                    select(func.coalesce(func.max(KnowledgeDocumentORM.version), 0)).where(
                        KnowledgeDocumentORM.source_name == document.source_name
                    )
                )
                or 0
            )
            + 1
        )
        document_id = uuid5(NAMESPACE_URL, f"restaurant-knowledge:{document.source_name}:{version}")
        if current is not None:
            await self._session.execute(
                update(KnowledgeDocumentORM)
                .where(KnowledgeDocumentORM.id == current.id)
                .values(is_active=False)
            )
        metadata = dict(document.metadata)
        metadata.update({"effective": metadata.get("effective_date"), "version": version})
        self._session.add(
            KnowledgeDocumentORM(
                id=document_id,
                source_name=document.source_name,
                document_type=document.document_type,
                language=document.language,
                content_hash=content_hash,
                version=version,
                ingested_at=datetime.now(UTC),
                is_active=True,
                metadata_json=metadata,
            )
        )
        await self._session.flush()
        for chunk, embedding in zip(chunks, embeddings, strict=True):
            self._session.add(
                KnowledgeChunkORM(
                    id=uuid5(document_id, f"chunk:{chunk.chunk_index}"),
                    document_id=document_id,
                    chunk_index=chunk.chunk_index,
                    content=chunk.text,
                    embedding=list(embedding),
                    page_number=chunk.page_number,
                    section=chunk.section,
                    metadata_json=dict(chunk.metadata),
                )
            )
        return True, len(chunks)

    async def retrieve(
        self,
        embedding: Sequence[float],
        top_k: int,
        filters: dict[str, Any] | None = None,
    ) -> list[RetrievedEvidence]:
        distance = KnowledgeChunkORM.embedding.cosine_distance(list(embedding))
        statement = (
            select(KnowledgeChunkORM, KnowledgeDocumentORM, distance.label("distance"))
            .join(KnowledgeDocumentORM, KnowledgeChunkORM.document_id == KnowledgeDocumentORM.id)
            .where(
                KnowledgeDocumentORM.is_active.is_(True), KnowledgeChunkORM.embedding.is_not(None)
            )
        )
        filters = filters or {}
        allowed = {"language", "document_type", "source_name"}
        unknown = set(filters) - allowed - {"metadata"}
        if unknown:
            raise ValueError(f"unsupported retrieval filters: {', '.join(sorted(unknown))}")
        for key in allowed & filters.keys():
            column = getattr(KnowledgeDocumentORM, key)
            statement = statement.where(column == str(filters[key]))
        metadata_filter = filters.get("metadata", {})
        if not isinstance(metadata_filter, dict):
            raise ValueError("metadata filter must be a mapping")
        for key, value in metadata_filter.items():
            statement = statement.where(
                KnowledgeDocumentORM.metadata_json[key].astext == str(value)
            )
        rows = (await self._session.execute(statement.order_by(distance).limit(top_k))).all()
        result = []
        for chunk, document, raw_distance in rows:
            score = max(0.0, min(1.0, 1.0 - float(raw_distance)))
            result.append(
                RetrievedEvidence(
                    chunk_id=chunk.id,
                    text=chunk.content,
                    score=score,
                    source_name=document.source_name,
                    section=chunk.section,
                    page_number=chunk.page_number,
                    language=document.language,
                    document_id=document.id,
                    version=document.version,
                    content_hash=document.content_hash,
                )
            )
        return result
