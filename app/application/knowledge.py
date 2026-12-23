"""Framework-independent document and retrieval values."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from uuid import UUID


@dataclass(frozen=True, slots=True)
class DocumentBlock:
    text: str
    section: str | None = None
    page_number: int | None = None
    atomic: bool = False


@dataclass(frozen=True, slots=True)
class ParsedDocument:
    source_name: str
    document_type: str
    language: str
    blocks: tuple[DocumentBlock, ...]
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class KnowledgeChunk:
    chunk_index: int
    text: str
    section: str | None
    page_number: int | None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class RetrievedEvidence:
    chunk_id: UUID
    text: str
    score: float
    source_name: str
    section: str | None
    page_number: int | None
    language: str
    document_id: UUID
    version: int
    content_hash: str


@dataclass(frozen=True, slots=True)
class RetrievalResult:
    evidence: tuple[RetrievedEvidence, ...]
    sufficient: bool
    minimum_score: float


@dataclass(frozen=True, slots=True)
class IngestionError:
    path: str
    error: str


@dataclass(frozen=True, slots=True)
class IngestionReport:
    scanned_files: int
    ingested_documents: int
    unchanged_documents: int
    chunks_written: int
    skipped_files: tuple[str, ...]
    errors: tuple[IngestionError, ...]
    model_name: str
    duration_seconds: float
    content_hashes: dict[str, str]
    dry_run: bool = False


def supported_document_path(path: Path) -> bool:
    return path.suffix.casefold() in {".md", ".markdown", ".txt", ".csv", ".json", ".pdf", ".docx"}
