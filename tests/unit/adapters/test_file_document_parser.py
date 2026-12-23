import sys
import types
from pathlib import Path

import pytest
from docx import Document
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from app.adapters.outbound.documents.file_parser import FileDocumentParser, UnsupportedDocumentType


@pytest.mark.parametrize("extension", ["md", "txt", "csv", "json", "pdf", "docx"])
async def test_parser_supports_document_formats(
    tmp_path: Path, extension: str, monkeypatch
) -> None:
    path = tmp_path / f"sample.{extension}"
    if extension == "md":
        path.write_text(
            "---\nlanguage: hi\neffective_date: 2026-01-01\n---\n# नियम\n\n- सुरक्षित रहें",
            encoding="utf-8",
        )
    elif extension == "txt":
        path.write_text("First paragraph.\n\nSecond paragraph.", encoding="utf-8")
    elif extension == "csv":
        path.write_text("sku,price\nBOWL-001,12900\n", encoding="utf-8")
    elif extension == "json":
        path.write_text('{"items":[{"sku":"BOWL-001","price":12900}]}', encoding="utf-8")
    elif extension == "pdf":

        class Page:
            def extract_text(self):
                return "PDF policy text"

        class Reader:
            metadata = {"/Author": "Synthetic"}
            pages = [Page()]

        monkeypatch.setitem(
            sys.modules, "pypdf", types.SimpleNamespace(PdfReader=lambda *_a, **_k: Reader())
        )
        path.write_bytes(b"synthetic pdf placeholder")
    else:
        document = Document()
        document.add_heading("Policy", level=1)
        document.add_paragraph("DOCX policy text")
        document.save(path)

    parsed = await FileDocumentParser().parse(path)
    expected_type = {"md": "markdown", "txt": "text"}.get(extension, extension)
    assert parsed.document_type == expected_type
    assert parsed.blocks
    if extension == "md":
        assert parsed.language == "hi"
        assert parsed.metadata["effective_date"] == "2026-01-01"
        assert parsed.blocks[0].section == "नियम"
        assert parsed.blocks[0].atomic
    if extension == "pdf":
        assert parsed.blocks[0].page_number == 1
    if extension == "csv":
        assert parsed.blocks[0].atomic and "sku: BOWL-001" in parsed.blocks[0].text


async def test_parser_rejects_unsupported_format_without_reading_it(tmp_path: Path) -> None:
    path = tmp_path / "secret.exe"
    path.write_bytes(b"not text")
    with pytest.raises(UnsupportedDocumentType):
        await FileDocumentParser().parse(path)


async def test_real_pdf_text_and_page_number_are_extracted(tmp_path: Path) -> None:
    path = tmp_path / "policy.pdf"
    writer = PdfWriter()
    page = writer.add_blank_page(width=612, height=792)
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    page[NameObject("/Resources")] = DictionaryObject(
        {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
    )
    content = DecodedStreamObject()
    content.set_data(b"BT /F1 12 Tf 72 720 Td (PDF policy text) Tj ET")
    page[NameObject("/Contents")] = content
    with path.open("wb") as output:
        writer.write(output)

    parsed = await FileDocumentParser().parse(path)
    assert parsed.blocks[0].text == "PDF policy text"
    assert parsed.blocks[0].page_number == 1


async def test_parser_records_malformed_json_as_parse_exception(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text("{invalid", encoding="utf-8")
    with pytest.raises(ValueError):
        await FileDocumentParser().parse(path)
