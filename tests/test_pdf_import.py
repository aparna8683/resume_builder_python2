from __future__ import annotations

import unittest
from io import BytesIO

from pypdf import PdfWriter

from app.pdf_import import PDFImportError, extract_resume_text


class TestPDFImport(unittest.TestCase):
    def empty_pdf(self) -> bytes:
        writer = PdfWriter()
        writer.add_blank_page(width=300, height=300)
        output = BytesIO()
        writer.write(output)
        return output.getvalue()

    def test_rejects_non_pdf_extension(self):
        with self.assertRaisesRegex(PDFImportError, "PDF file"):
            extract_resume_text("resume.docx", b"%PDF-1.4")

    def test_rejects_invalid_pdf_signature(self):
        with self.assertRaisesRegex(PDFImportError, "valid PDF"):
            extract_resume_text("resume.pdf", b"not a pdf")

    def test_rejects_oversized_pdf(self):
        with self.assertRaisesRegex(PDFImportError, "10 MB"):
            extract_resume_text("resume.pdf", b"%PDF-" + b"x" * (10 * 1024 * 1024))

    def test_rejects_pdf_without_extractable_text(self):
        with self.assertRaisesRegex(PDFImportError, "No readable text"):
            extract_resume_text("resume.pdf", self.empty_pdf())


if __name__ == "__main__":
    unittest.main()
