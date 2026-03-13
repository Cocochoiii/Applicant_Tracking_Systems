"""Utility functions, including PDF text extraction."""

from __future__ import annotations

from io import BytesIO

from PyPDF2 import PdfReader
from PyPDF2.errors import PdfReadError


def extract_text_from_pdf(pdf_bytes: bytes) -> tuple[str, str]:
    """Extract plain text from each page in a PDF file.

    Returns:
        tuple[str, str]: (extracted_text, error_message). error_message is empty on success.
    """
    if not pdf_bytes:
        return "", "Uploaded file is empty."

    try:
        reader = PdfReader(BytesIO(pdf_bytes))
    except PdfReadError:
        return "", "Unable to read this PDF. Please upload a valid, non-corrupted PDF file."
    except Exception:  # noqa: BLE001
        return "", "Unexpected PDF read error. Try exporting your resume as a new PDF and re-upload."

    if reader.is_encrypted:
        return "", "Encrypted PDFs are not supported. Please upload an unlocked resume PDF."

    text_chunks: list[str] = []
    for page in reader.pages:
        try:
            page_text = page.extract_text() or ""
        except Exception:  # noqa: BLE001
            # Keep processing other pages and return best-effort extraction.
            page_text = ""
        if page_text.strip():
            text_chunks.append(page_text.strip())

    extracted_text = "\n\n".join(text_chunks).strip()
    if not extracted_text:
        return "", "No readable text found in the PDF. Avoid scanned-image PDFs or use OCR first."

    return extracted_text, ""

