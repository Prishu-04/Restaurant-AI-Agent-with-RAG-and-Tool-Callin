from pathlib import Path

from app.application.knowledge import DocumentBlock, ParsedDocument, RetrievedEvidence
from app.application.services.chunk_documents import DocumentChunker
from app.application.use_cases.ingest_documents import IngestDocuments
from app.application.use_cases.retrieve_knowledge import RetrieveKnowledge


class Parser:
    async def parse(self, path: Path) -> ParsedDocument:
        if path.suffix == ".txt":
            return ParsedDocument(path.name, "text", "en", (DocumentBlock(path.read_text()),))
        raise ValueError("bad document")


class Embedder:
    model_name = "fake-384"

    async def embed(self, texts):
        return [[1.0, 0.0] for _ in texts]


class Knowledge:
    calls = 0

    async def is_current_version(self, source_name, content_hash):
        return self.calls > 0

    async def ingest_version(self, document, content_hash, embeddings, chunks):
        self.calls += 1
        return self.calls == 1, len(chunks) if self.calls == 1 else 0

    async def retrieve(self, embedding, top_k, filters=None):
        return [
            RetrievedEvidence(
                chunk_id=__import__("uuid").UUID(int=1),
                text="verified content",
                score=0.22,
                source_name="policy.md",
                section="Policy",
                page_number=None,
                language="en",
                document_id=__import__("uuid").UUID(int=2),
                version=1,
                content_hash="a" * 64,
            )
        ]


class UnitOfWork:
    def __init__(self, knowledge):
        self.knowledge = knowledge

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None

    async def commit(self):
        return None


async def test_ingestion_reports_dry_run_errors_skips_and_hashes(tmp_path: Path) -> None:
    (tmp_path / "good.txt").write_text("safe text", encoding="utf-8")
    (tmp_path / "bad.txt").write_text("parse error", encoding="utf-8")
    (tmp_path / "unsupported.bin").write_bytes(b"x")

    parser = Parser()
    original_parse = parser.parse

    async def parse(path):
        if path.name == "bad.txt":
            raise ValueError("fixture parse failure")
        return await original_parse(path)

    parser.parse = parse
    knowledge = Knowledge()
    use_case = IngestDocuments(parser, Embedder(), lambda: UnitOfWork(knowledge), DocumentChunker())
    report = await use_case.execute(tmp_path, dry_run=True)
    assert report.dry_run and report.ingested_documents == 1 and report.chunks_written == 1
    assert report.skipped_files == ("unsupported.bin",)
    assert report.errors[0].path == "bad.txt"
    assert len(report.content_hashes["good.txt"]) == 64
    assert len(report.content_hashes["bad.txt"]) == 64
    assert knowledge.calls == 0


async def test_ingestion_is_repeatable_through_repository_idempotency(tmp_path: Path) -> None:
    (tmp_path / "good.txt").write_text("safe text", encoding="utf-8")
    knowledge = Knowledge()
    use_case = IngestDocuments(
        Parser(), Embedder(), lambda: UnitOfWork(knowledge), DocumentChunker()
    )
    first = await use_case.execute(tmp_path)
    second = await use_case.execute(tmp_path)
    assert first.ingested_documents == 1 and second.unchanged_documents == 1


async def test_low_confidence_retrieval_is_marked_insufficient_and_empty_has_no_evidence() -> None:
    use_case = RetrieveKnowledge(Embedder(), lambda: UnitOfWork(Knowledge()), minimum_score=0.35)
    result = await use_case.execute("query")
    assert not result.sufficient and result.evidence == ()
    empty = await use_case.execute("   ")
    assert not empty.sufficient and empty.evidence == ()
