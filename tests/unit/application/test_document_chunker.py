import pytest

from app.application.knowledge import DocumentBlock, ParsedDocument
from app.application.services.chunk_documents import DocumentChunker


def test_chunker_preserves_sections_and_atomic_menu_rows() -> None:
    document = ParsedDocument(
        "menu.csv",
        "csv",
        "en",
        (
            DocumentBlock("sku: BOWL-001\nprice: 12900 INR\nallergens: milk", "Row 2", atomic=True),
            DocumentBlock("ordinary paragraph that can be grouped", "Menu"),
            DocumentBlock("- Severe allergies must be checked with staff.", "Allergy", atomic=True),
        ),
    )
    chunks = DocumentChunker(chunk_size=24, overlap=5).chunk(document)
    assert chunks[0].text == "sku: BOWL-001\nprice: 12900 INR\nallergens: milk"
    assert chunks[0].section == "Row 2"
    assert chunks[-1].text.startswith("- Severe allergies")
    assert all(
        "price: 12900" not in chunk.text or "allergens: milk" in chunk.text for chunk in chunks
    )


def test_chunker_keeps_oversized_atomic_block_intact_and_tracks_page() -> None:
    content = "one atomic menu row with long fields"
    chunks = DocumentChunker(chunk_size=8, overlap=2).chunk(
        ParsedDocument("menu", "csv", "en", (DocumentBlock(content, page_number=3, atomic=True),))
    )
    assert len(chunks) == 1
    assert chunks[0].text == content
    assert chunks[0].page_number == 3


@pytest.mark.parametrize("size,overlap", [(0, 0), (10, 10), (10, -1)])
def test_chunker_rejects_invalid_boundaries(size: int, overlap: int) -> None:
    with pytest.raises(ValueError):
        DocumentChunker(size, overlap)


def test_chunker_applies_whole_paragraph_overlap() -> None:
    document = ParsedDocument(
        "p.txt",
        "text",
        "en",
        tuple(DocumentBlock(value) for value in ("alpha", "bravo", "charlie")),
    )
    chunks = DocumentChunker(chunk_size=12, overlap=5).chunk(document)
    assert [chunk.text for chunk in chunks] == ["alpha\n\nbravo", "bravo\n\ncharlie"]
