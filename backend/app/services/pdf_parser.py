import threading
from pathlib import Path


MAX_PDF_PAGES = 50
MAX_CV_CHARS = 200_000

# MuPDF is not thread-safe, and CVs are processed on worker threads.
_mupdf_lock = threading.Lock()


class CVInputError(ValueError):
    """The uploaded file cannot be scored. The message is safe to show to the user."""


def extract_pdf_text(path: Path) -> str:
    try:
        import fitz
    except Exception as exc:
        raise RuntimeError("PyMuPDF is not installed. Run pip install -r backend/requirements.txt") from exc

    parts: list[str] = []
    with _mupdf_lock:
        try:
            # Opened from memory because MuPDF keeps the file locked on Windows after a failure.
            doc = fitz.open(stream=path.read_bytes(), filetype="pdf")
        except Exception as exc:
            raise CVInputError("This file could not be read as a PDF.") from exc
        with doc:
            if doc.needs_pass:
                raise CVInputError("This PDF is password-protected. Remove the password and upload it again.")
            if doc.page_count > MAX_PDF_PAGES:
                raise CVInputError(f"This PDF has more than {MAX_PDF_PAGES} pages, which is too long for a CV.")
            for page in doc:
                parts.append(page.get_text("text"))
    text = "\n".join(parts).strip()
    if not text:
        raise CVInputError("No selectable text was found in this PDF. Scanned or image-only CVs are not supported.")
    if len(text) > MAX_CV_CHARS:
        raise CVInputError("This PDF contains too much text to be a CV.")
    return text
