"""Citation formatting based exclusively on retrieved evidence metadata."""

from app.application.knowledge import RetrievedEvidence


def format_citation(evidence: RetrievedEvidence) -> str:
    location = evidence.section or "document"
    if evidence.page_number is not None:
        location = f"{location}, p. {evidence.page_number}"
    return f"{evidence.source_name} — {location} (chunk {evidence.chunk_id})"


def format_citations(evidence: tuple[RetrievedEvidence, ...]) -> tuple[str, ...]:
    return tuple(format_citation(item) for item in evidence)
