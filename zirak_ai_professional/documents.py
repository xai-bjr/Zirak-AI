from pathlib import Path
from zipfile import BadZipFile, ZipFile

MAX_DOCUMENT_BYTES = 1_500_000
MAX_CONTEXT_CHARS = 24_000
MAX_PDF_PAGES = 100
MAX_OFFICE_PACKAGE_BYTES = 64_000_000
MAX_OFFICE_PACKAGE_MEMBERS = 10_000

SUPPORTED_EXTENSIONS = frozenset({".txt", ".md", ".csv", ".pdf", ".docx", ".xlsx"})


def extract_document_text(path: str | Path) -> str:
    document = Path(path)
    if document.suffix.lower() not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise ValueError(f"Supported document types are: {supported}.")
    try:
        size = document.stat().st_size
    except OSError:
        raise
    if size > MAX_DOCUMENT_BYTES:
        raise ValueError("Documents are limited to 1.5 MB.")

    extension = document.suffix.lower()
    if extension in {".txt", ".md", ".csv"}:
        text = document.read_text(encoding="utf-8", errors="replace")
    elif extension == ".pdf":
        text = _extract_pdf(document)
    elif extension == ".docx":
        text = _extract_docx(document)
    else:
        text = _extract_xlsx(document)
    return text[:MAX_CONTEXT_CHARS]


def _extract_pdf(path: Path) -> str:
    from pypdf import PdfReader

    from pypdf.errors import PdfReadError

    try:
        reader = PdfReader(str(path), strict=False)
    except (OSError, PdfReadError) as error:
        raise ValueError(f"Could not read PDF document: {error}") from error
    pages = []
    for page in reader.pages[:MAX_PDF_PAGES]:
        value = page.extract_text() or ""
        if value:
            pages.append(value)
        if sum(map(len, pages)) >= MAX_CONTEXT_CHARS:
            break
    return "\n\n".join(pages)[:MAX_CONTEXT_CHARS]


def _extract_docx(path: Path) -> str:
    from docx import Document
    from docx.opc.exceptions import PackageNotFoundError

    try:
        _validate_office_package(path)
        document = Document(str(path))
    except (OSError, BadZipFile, PackageNotFoundError) as error:
        raise ValueError(f"Could not read Word document: {error}") from error
    parts = [paragraph.text for paragraph in document.paragraphs if paragraph.text]
    for table in document.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text for cell in row.cells))
            if sum(map(len, parts)) >= MAX_CONTEXT_CHARS:
                return "\n".join(parts)[:MAX_CONTEXT_CHARS]
    return "\n".join(parts)[:MAX_CONTEXT_CHARS]


def _extract_xlsx(path: Path) -> str:
    from openpyxl import load_workbook
    from openpyxl.utils.exceptions import InvalidFileException

    try:
        _validate_office_package(path)
        workbook = load_workbook(path, read_only=True, data_only=True)
    except (OSError, BadZipFile, InvalidFileException) as error:
        raise ValueError(f"Could not read Excel workbook: {error}") from error
    parts: list[str] = []
    try:
        for sheet in workbook.worksheets:
            parts.append(f"[Sheet: {sheet.title}]")
            for row in sheet.iter_rows(values_only=True):
                cells = [str(value) for value in row if value is not None]
                if cells:
                    parts.append(" | ".join(cells))
                if sum(map(len, parts)) >= MAX_CONTEXT_CHARS:
                    return "\n".join(parts)[:MAX_CONTEXT_CHARS]
    finally:
        workbook.close()
    return "\n".join(parts)[:MAX_CONTEXT_CHARS]


def _validate_office_package(path: Path) -> None:
    try:
        with ZipFile(path) as package:
            members = package.infolist()
    except BadZipFile as error:
        raise ValueError("The office document is not a valid OOXML package.") from error
    if len(members) > MAX_OFFICE_PACKAGE_MEMBERS:
        raise ValueError("Office document contains too many package entries.")
    if sum(member.file_size for member in members) > MAX_OFFICE_PACKAGE_BYTES:
        raise ValueError("Office document expands beyond the 64 MB safety limit.")
