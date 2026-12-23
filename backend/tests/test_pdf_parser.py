import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.services.pdf_parser import MAX_PDF_PAGES, CVInputError, extract_pdf_text
from helpers import make_pdf


class PdfParserTests(unittest.TestCase):
    def _extract(self, content: bytes) -> str:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cv.pdf"
            path.write_bytes(content)
            return extract_pdf_text(path)

    def test_extracts_text_from_every_page(self):
        self.assertEqual(self._extract(make_pdf("Python developer", pages=2)).count("Python developer"), 2)

    def test_unusable_files_are_rejected_with_a_readable_reason(self):
        cases = {
            "could not be read": b"%PDF-1.7 truncated",
            "password-protected": make_pdf(password="pw"),
            "pages": make_pdf("x", pages=MAX_PDF_PAGES + 1),
            "No selectable text": make_pdf(""),
        }
        for reason, content in cases.items():
            with self.subTest(reason=reason), self.assertRaisesRegex(CVInputError, reason):
                self._extract(content)

    def test_text_volume_is_limited(self):
        with patch("app.services.pdf_parser.MAX_CV_CHARS", 10), self.assertRaisesRegex(CVInputError, "too much text"):
            self._extract(make_pdf("More than ten characters"))


if __name__ == "__main__":
    unittest.main()
