import io
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from app.schemas.cv import CandidatePipelineStatus
from app.services import storage
from app.services.pdf_parser import CVInputError


class StorageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.path = self.directory / "jobs" / "candidate-1.json"

    def test_candidate_ids_are_restricted_to_plain_names(self):
        for valid in ("candidate-1", "3f2b8c1e-0d4a-4f0e-9a51-6d0c5b7e2f10"):
            self.assertEqual(storage.candidate_file(self.directory, valid).parent, self.directory)
        for invalid in ("", ".", "..", "../x", "..\\x", "a/b", "C:x", "a\x00", "a\n", "x" * 65):
            with self.subTest(candidate_id=invalid), self.assertRaises(ValueError):
                storage.candidate_file(self.directory, invalid)

    def test_failed_write_keeps_the_previous_document(self):
        storage.write_model(self.path, CandidatePipelineStatus(candidate_id="first"))

        with patch("app.services.storage.os.replace", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                storage.write_model(self.path, CandidatePipelineStatus(candidate_id="second"))

        self.assertEqual(storage.read_model(self.path, CandidatePipelineStatus).candidate_id, "first")

    def test_reader_never_sees_a_partial_document(self):
        status = CandidatePipelineStatus(candidate_id="candidate-1", error_message="x" * 200_000)
        storage.write_model(self.path, status)
        done = threading.Event()
        problems = []

        def poll():
            while not done.is_set():
                if storage.read_model(self.path, CandidatePipelineStatus) != status:
                    problems.append("partial read")

        reader = threading.Thread(target=poll)
        reader.start()
        try:
            for _ in range(60):
                storage.write_model(self.path, status)
        finally:
            done.set()
            reader.join()

        self.assertEqual(problems, [])

    def test_unreadable_documents_are_reported_without_their_content(self):
        self.path.parent.mkdir()
        for content in ("", "{", '{"status": "SECRET-CV-CONTENT"}'):
            self.path.write_text(content, encoding="utf-8")
            with self.subTest(content=content), self.assertLogs("devlens.storage", level="ERROR") as logs:
                self.assertIsNone(storage.read_model(self.path, CandidatePipelineStatus))
            self.assertNotIn("SECRET", "".join(logs.output))
        self.assertIsNone(storage.read_model(self.directory / "missing.json", CandidatePipelineStatus))

    def test_save_pdf(self):
        content = b"%PDF-1.7" + bytes(range(256)) * 20_000
        path = storage.save_pdf(io.BytesIO(content), self.directory)
        self.assertEqual(path.read_bytes(), content)
        path.unlink()

        with self.assertRaises(CVInputError):
            storage.save_pdf(io.BytesIO(b"PK\x03\x04"), self.directory)
        with patch("app.services.storage.MAX_UPLOAD_BYTES", 100), self.assertRaises(storage.UploadTooLargeError):
            storage.save_pdf(io.BytesIO(content), self.directory)
        self.assertEqual(list(self.directory.glob("*.pdf")), [])


if __name__ == "__main__":
    unittest.main()
