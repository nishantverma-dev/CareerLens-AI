"""PDF validation and text extraction using PyMuPDF."""
from __future__ import annotations

from dataclasses import dataclass

import pymupdf

from .text_utils import normalize_resume_text


class PDFValidationError(Exception):
    """Raised when an upload is not a usable resume PDF. The message is safe to show to users."""

    def __init__(self, message: str, status_code: int = 422, code: str = "invalid_pdf") -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


@dataclass
class ExtractedPDF:
    text: str
    pages: int


MIN_TEXT_CHARS = 150
MAX_TEXT_CHARS = 60000


def extract_pdf_text(data: bytes, filename: str | None, max_bytes: int, max_pages: int) -> ExtractedPDF:
    if not data:
        raise PDFValidationError("The uploaded file is empty.", 400, "empty_file")
    if len(data) > max_bytes:
        raise PDFValidationError(f"The file is larger than {max_bytes // (1024 * 1024)} MB. Please upload a smaller PDF.", 413, "file_too_large")
    if filename and not filename.lower().endswith(".pdf"):
        raise PDFValidationError("Only PDF files are supported. Please export your resume as a PDF.", 415, "unsupported_type")
    if not data.lstrip()[:5] == b"%PDF-":
        raise PDFValidationError("This file does not look like a real PDF. Please export your resume as a PDF and try again.", 415, "not_a_pdf")

    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:  # noqa: BLE001 - library raises several error types
        raise PDFValidationError("The PDF could not be opened. It may be damaged. Try exporting it again.", 422, "corrupt_pdf") from exc

    try:
        if doc.needs_pass:
            raise PDFValidationError("This PDF is password protected. Remove the password and upload it again.", 422, "encrypted_pdf")
        if doc.page_count == 0:
            raise PDFValidationError("The PDF has no pages.", 422, "empty_pdf")
        if doc.page_count > max_pages:
            raise PDFValidationError(f"The PDF has {doc.page_count} pages. Resumes longer than {max_pages} pages are not supported.", 422, "too_many_pages")
        parts = [page.get_text("text", sort=True) for page in doc]
        pages = doc.page_count
    finally:
        doc.close()

    text = normalize_resume_text("\n".join(parts))[:MAX_TEXT_CHARS]
    if len(text) < MIN_TEXT_CHARS:
        raise PDFValidationError(
            "We could not read enough text from this PDF. It may be a scanned image. Export a text-based PDF from Word or Google Docs and try again.",
            422, "no_text")
    return ExtractedPDF(text=text, pages=pages)
