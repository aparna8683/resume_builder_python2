"""Safe text extraction helpers for uploaded PDF resumes."""
from __future__ import annotations

from io import BytesIO

from pypdf import PdfReader

MAX_PDF_BYTES = 10 * 1024 * 1024
MAX_EXTRACTED_CHARS = 30_000


class PDFImportError(ValueError):
    """Raised when a resume PDF cannot be safely parsed."""


def extract_resume_text(filename: str, content: bytes) -> str:
    """Extract text from a bounded PDF upload; OCR is intentionally not attempted."""
    if not filename.lower().endswith(".pdf"):
        raise PDFImportError("Please upload a PDF file (.pdf).")
    if not content:
        raise PDFImportError("The uploaded PDF is empty.")
    if len(content) > MAX_PDF_BYTES:
        raise PDFImportError("PDF files must be 10 MB or smaller.")
    if not content.startswith(b"%PDF-"):
        raise PDFImportError("The selected file is not a valid PDF.")

    try:
        reader = PdfReader(BytesIO(content), strict=False)
        if reader.is_encrypted:
            try:
                if reader.decrypt("") == 0:
                    raise PDFImportError("Password-protected PDFs are not supported.")
            except PDFImportError:
                raise
            except Exception as exc:
                raise PDFImportError("Password-protected PDFs are not supported.") from exc

        parts: list[str] = []
        total = 0
        for page in reader.pages:
            page_text = (page.extract_text() or "").strip()
            if not page_text:
                continue
            remaining = MAX_EXTRACTED_CHARS - total
            if remaining <= 0:
                break
            parts.append(page_text[:remaining])
            total += min(len(page_text), remaining)
        extracted = "\n\n".join(parts).strip()
    except PDFImportError:
        raise
    except Exception as exc:
        raise PDFImportError("The PDF could not be read. Please try another PDF.") from exc

    if len(extracted) < 20:
        raise PDFImportError(
            "No readable text was found. This may be a scanned PDF; use a text-based PDF or paste the resume text."
        )
    return extracted
