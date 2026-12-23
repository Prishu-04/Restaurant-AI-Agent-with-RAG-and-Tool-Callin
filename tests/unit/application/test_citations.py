from uuid import UUID

from app.application.knowledge import RetrievedEvidence
from app.application.services.citations import format_citation


def test_citation_uses_only_retrieved_source_section_and_page() -> None:
    evidence = RetrievedEvidence(
        chunk_id=UUID("00000000-0000-4000-8000-000000000001"),
        text="The actual retrieved policy evidence.",
        score=0.81,
        source_name="reservation-policy.md",
        section="Confirmation",
        page_number=4,
        language="en",
        document_id=UUID("00000000-0000-4000-8000-000000000002"),
        version=2,
        content_hash="a" * 64,
    )
    citation = format_citation(evidence)
    assert citation == (
        "reservation-policy.md — Confirmation, p. 4 " "(chunk 00000000-0000-4000-8000-000000000001)"
    )
