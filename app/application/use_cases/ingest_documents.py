"""Offline parse, chunk, embed, and transactionally version knowledge documents."""

import hashlib
import time
from pathlib import Path

from app.application.knowledge import IngestionError, IngestionReport, supported_document_path
from app.application.ports.document_parser import DocumentParser
from app.application.ports.embedding import EmbeddingProvider
from app.application.ports.knowledge import KnowledgeUnitOfWorkFactory
from app.application.services.chunk_documents import DocumentChunker


class IngestDocuments:
    def __init__(
        self,
        parser: DocumentParser,
        embedder: EmbeddingProvider,
        uow_factory: KnowledgeUnitOfWorkFactory,
        chunker: DocumentChunker,
    ) -> None:
        self._parser = parser
        self._embedder = embedder
        self._uow_factory = uow_factory
        self._chunker = chunker

    async def execute(self, path: Path, dry_run: bool = False) -> IngestionReport:
        started = time.perf_counter()
        if path.is_symlink():
            return IngestionReport(
                scanned_files=1,
                ingested_documents=0,
                unchanged_documents=0,
                chunks_written=0,
                skipped_files=(path.name,),
                errors=(),
                model_name=self._embedder.model_name,
                duration_seconds=time.perf_counter() - started,
                content_hashes={},
                dry_run=dry_run,
            )
        root = path.resolve()
        if not root.exists():
            return IngestionReport(
                scanned_files=0,
                ingested_documents=0,
                unchanged_documents=0,
                chunks_written=0,
                skipped_files=(),
                errors=(
                    IngestionError(str(path), "FileNotFoundError: ingestion path does not exist"),
                ),
                model_name=self._embedder.model_name,
                duration_seconds=time.perf_counter() - started,
                content_hashes={},
                dry_run=dry_run,
            )
        candidates = (
            [root] if root.is_file() else sorted(item for item in root.rglob("*") if item.is_file())
        )
        symlinks = [item for item in candidates if item.is_symlink()]
        candidates = [item for item in candidates if not item.is_symlink()]
        supported = [item for item in candidates if supported_document_path(item)]
        skipped = tuple(
            str(item.relative_to(root) if root.is_dir() else item.name)
            for item in [*candidates, *symlinks]
            if item not in supported
        )
        errors: list[IngestionError] = []
        hashes: dict[str, str] = {}
        documents = unchanged = chunks_written = 0

        for file_path in supported:
            relative = str(file_path.relative_to(root) if root.is_dir() else file_path.name)
            try:
                digest = hashlib.sha256(file_path.read_bytes()).hexdigest()
                hashes[relative] = digest
                parsed = await self._parser.parse(file_path)
                parsed = type(parsed)(
                    source_name=relative,
                    document_type=parsed.document_type,
                    language=parsed.language,
                    blocks=parsed.blocks,
                    metadata=parsed.metadata,
                )
                chunks = self._chunker.chunk(parsed)
                if not chunks:
                    raise ValueError("document has no ingestible text")
                if dry_run:
                    documents += 1
                    chunks_written += len(chunks)
                    continue
                async with self._uow_factory() as uow:
                    unchanged_version = await uow.knowledge.is_current_version(relative, digest)
                if unchanged_version:
                    unchanged += 1
                    continue
                vectors = await self._embedder.embed([chunk.text for chunk in chunks])
                if len(vectors) != len(chunks):
                    raise ValueError("embedding result count does not match chunk count")
                async with self._uow_factory() as uow:
                    inserted, count = await uow.knowledge.ingest_version(
                        parsed, digest, vectors, chunks
                    )
                    await uow.commit()
                if inserted:
                    documents += 1
                    chunks_written += count
                else:
                    unchanged += 1
            except Exception as error:
                errors.append(IngestionError(relative, f"{type(error).__name__}: {error}"))

        return IngestionReport(
            scanned_files=len(candidates),
            ingested_documents=documents,
            unchanged_documents=unchanged,
            chunks_written=chunks_written,
            skipped_files=skipped,
            errors=tuple(errors),
            model_name=self._embedder.model_name,
            duration_seconds=time.perf_counter() - started,
            content_hashes=hashes,
            dry_run=dry_run,
        )
