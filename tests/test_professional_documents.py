import pytest

from zirak_ai_professional import documents
from zirak_ai_professional.documents import (
    MAX_CONTEXT_CHARS,
    MAX_DOCUMENT_BYTES,
    extract_document_text,
)


def test_plain_text_context_is_bounded_and_utf8_is_preserved(tmp_path):
    document = tmp_path / "notes.md"
    document.write_text("Zirak AI café\n" + ("x" * MAX_CONTEXT_CHARS), encoding="utf-8")

    text = extract_document_text(document)

    assert text.startswith("Zirak AI café")
    assert len(text) == MAX_CONTEXT_CHARS


def test_unsupported_and_oversized_documents_are_rejected(tmp_path):
    unsupported = tmp_path / "program.exe"
    unsupported.write_text("no", encoding="utf-8")
    with pytest.raises(ValueError, match="Supported document types"):
        extract_document_text(unsupported)

    oversized = tmp_path / "too-large.txt"
    oversized.write_bytes(b"x" * (MAX_DOCUMENT_BYTES + 1))
    with pytest.raises(ValueError, match="1.5 MB"):
        extract_document_text(oversized)


def test_pdf_docx_and_xlsx_context_are_extracted(tmp_path, monkeypatch):
    from docx import Document
    from openpyxl import Workbook
    import pypdf

    class FakePage:
        @staticmethod
        def extract_text():
            return "PDF context included"

    class FakeReader:
        pages = [FakePage()]

    pdf_path = tmp_path / "notes.pdf"
    pdf_path.write_bytes(b"test pdf placeholder")
    monkeypatch.setattr(pypdf, "PdfReader", lambda *_args, **_kwargs: FakeReader())
    assert "PDF context included" in extract_document_text(pdf_path)

    docx_path = tmp_path / "notes.docx"
    word = Document()
    word.add_paragraph("Word context included")
    word.add_table(rows=1, cols=2).rows[0].cells[0].text = "Table cell"
    word.save(docx_path)
    docx_text = extract_document_text(docx_path)
    assert "Word context included" in docx_text
    assert "Table cell" in docx_text

    xlsx_path = tmp_path / "notes.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Tasks"
    sheet.append(["Task", "Status"])
    sheet.append(["Test Professional", "Ready"])
    workbook.save(xlsx_path)
    xlsx_text = extract_document_text(xlsx_path)
    assert "[Sheet: Tasks]" in xlsx_text
    assert "Test Professional | Ready" in xlsx_text


def test_office_package_expansion_limit_is_enforced(tmp_path, monkeypatch):
    class OversizedMember:
        file_size = documents.MAX_OFFICE_PACKAGE_BYTES + 1

    class FakePackage:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        @staticmethod
        def infolist():
            return [OversizedMember()]

    monkeypatch.setattr(documents, "ZipFile", lambda _path: FakePackage())

    with pytest.raises(ValueError, match="64 MB safety limit"):
        documents._validate_office_package(tmp_path / "large.docx")
