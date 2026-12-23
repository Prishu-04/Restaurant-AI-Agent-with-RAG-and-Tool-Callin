"""Allow-listed parsers for offline knowledge ingestion."""

import csv
import json
import re
from pathlib import Path
from typing import Any

from app.application.knowledge import DocumentBlock, ParsedDocument, supported_document_path


class UnsupportedDocumentType(ValueError):
    """Raised when a file type is outside the explicit ingestion allow-list."""


class FileDocumentParser:
    async def parse(self, path: Path) -> ParsedDocument:
        if not supported_document_path(path):
            raise UnsupportedDocumentType(
                f"unsupported file type: {path.suffix or '(no extension)'}"
            )
        suffix = path.suffix.casefold()
        if suffix in {".md", ".markdown"}:
            text = path.read_text(encoding="utf-8-sig")
            return self._markdown(path, text)
        if suffix == ".txt":
            text = path.read_text(encoding="utf-8-sig")
            metadata, body = self._frontmatter(text)
            return self._paragraph_document(path, "text", body, metadata)
        if suffix == ".csv":
            return self._csv(path)
        if suffix == ".json":
            return self._json(path)
        if suffix == ".pdf":
            return self._pdf(path)
        return self._docx(path)

    @staticmethod
    def _frontmatter(text: str) -> tuple[dict[str, Any], str]:
        if not text.startswith("---\n"):
            return {}, text
        end = text.find("\n---", 4)
        if end < 0:
            return {}, text
        metadata: dict[str, Any] = {}
        for line in text[4:end].splitlines():
            key, separator, value = line.partition(":")
            if separator:
                metadata[key.strip().casefold()] = value.strip().strip("\"'")
        return metadata, text[end + 4 :].lstrip("\r\n")

    @classmethod
    def _markdown(cls, path: Path, text: str) -> ParsedDocument:
        metadata, body = cls._frontmatter(text)
        blocks: list[DocumentBlock] = []
        heading: str | None = None
        for paragraph in re.split(r"\n\s*\n", body):
            paragraph = paragraph.strip()
            if not paragraph:
                continue
            heading_match = re.match(r"^#{1,6}\s+(.+?)\s*#*\s*$", paragraph)
            if heading_match:
                heading = heading_match.group(1)
                continue
            bullet = bool(re.match(r"^(?:[-*+]\s|\d+[.)]\s)", paragraph))
            blocks.append(DocumentBlock(paragraph, heading, atomic=bullet))
        return cls._document(path, "markdown", blocks, metadata)

    @classmethod
    def _paragraph_document(
        cls, path: Path, document_type: str, text: str, metadata: dict[str, Any]
    ) -> ParsedDocument:
        blocks = [
            DocumentBlock(block.strip()) for block in re.split(r"\n\s*\n", text) if block.strip()
        ]
        return cls._document(path, document_type, blocks, metadata)

    @classmethod
    def _csv(cls, path: Path) -> ParsedDocument:
        blocks: list[DocumentBlock] = []
        with path.open("r", encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            if not reader.fieldnames:
                raise ValueError("CSV must contain a header row")
            for row_number, row in enumerate(reader, start=2):
                pairs = [f"{key}: {value or ''}" for key, value in row.items()]
                blocks.append(
                    DocumentBlock("\n".join(pairs), section=f"Row {row_number}", atomic=True)
                )
        return cls._document(path, "csv", blocks, {})

    @classmethod
    def _json(cls, path: Path) -> ParsedDocument:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        metadata: dict[str, Any] = {}
        if isinstance(data, dict) and isinstance(data.get("metadata"), dict):
            metadata = {str(key).casefold(): value for key, value in data["metadata"].items()}
        records = (
            data
            if isinstance(data, list)
            else data.get("items")
            if isinstance(data, dict)
            else None
        )
        if (
            isinstance(records, list)
            and records
            and all(isinstance(item, dict) for item in records)
        ):
            blocks = [
                DocumentBlock(
                    json.dumps(item, ensure_ascii=False, sort_keys=True),
                    section=f"Record {index}",
                    atomic=True,
                )
                for index, item in enumerate(records, start=1)
            ]
        else:
            content = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)
            blocks = [DocumentBlock(content, atomic=True)]
        return cls._document(path, "json", blocks, metadata)

    @classmethod
    def _pdf(cls, path: Path) -> ParsedDocument:
        from pypdf import PdfReader

        reader = PdfReader(str(path), strict=False)
        metadata = cls._pdf_metadata(reader.metadata)
        blocks = []
        for number, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                blocks.append(DocumentBlock(text, page_number=number))
        if not blocks:
            raise ValueError("PDF contains no extractable text")
        return cls._document(path, "pdf", blocks, metadata)

    @classmethod
    def _docx(cls, path: Path) -> ParsedDocument:
        from docx import Document

        source = Document(path)
        blocks: list[DocumentBlock] = []
        section: str | None = None
        for paragraph in source.paragraphs:
            text = paragraph.text.strip()
            if not text:
                continue
            if paragraph.style.name.casefold().startswith("heading"):
                section = text
            else:
                is_list = paragraph.style.name.casefold().startswith(("list bullet", "list number"))
                blocks.append(
                    DocumentBlock(text, section, atomic=is_list or text.startswith(("- ", "• ")))
                )
        for table_number, table in enumerate(source.tables, start=1):
            rows = list(table.rows)
            if not rows:
                continue
            headings = [cell.text.strip() for cell in rows[0].cells]
            for row_number, row in enumerate(rows[1:], start=1):
                values = [cell.text.strip() for cell in row.cells]
                pairs = [f"{key}: {value}" for key, value in zip(headings, values, strict=False)]
                blocks.append(
                    DocumentBlock(
                        "\n".join(pairs),
                        section=f"Table {table_number} row {row_number}",
                        atomic=True,
                    )
                )
        return cls._document(path, "docx", blocks, {})

    @staticmethod
    def _pdf_metadata(raw: Any) -> dict[str, Any]:
        if raw is None:
            return {}
        result = {}
        for source, target in (
            ("/Author", "author"),
            ("/Subject", "subject"),
            ("/Keywords", "keywords"),
        ):
            value = raw.get(source)
            if value:
                result[target] = str(value)
        return result

    @staticmethod
    def _document(
        path: Path, document_type: str, blocks: list[DocumentBlock], metadata: dict[str, Any]
    ) -> ParsedDocument:
        language = str(metadata.pop("language", "en")).strip().casefold() or "unknown"
        normalized = {
            str(key).casefold().replace("-", "_"): value
            for key, value in metadata.items()
            if value is not None
        }
        return ParsedDocument(
            source_name=path.name,
            document_type=document_type,
            language=language,
            blocks=tuple(blocks),
            metadata=normalized,
        )
