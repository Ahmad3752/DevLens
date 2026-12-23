import json
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.services.storage import MAX_UPLOAD_BYTES
from helpers import OfflineTestCase, make_pdf


class CandidatesApiTests(OfflineTestCase):
    def setUp(self):
        super().setUp()
        self.client = TestClient(app)

    def _upload(self, path="/candidates/upload/start", *, content=None, name="cv.pdf", role="backend"):
        content = make_pdf() if content is None else content
        return self.client.post(path, files={"file": (name, content, "application/pdf")}, data={"target_role": role})

    def _stored_uploads(self):
        return list((self.storage / "uploads").glob("*"))

    def test_roles_lists_every_supported_role(self):
        payload = self.client.get("/roles").json()

        self.assertEqual(len(payload["roles"]), 9)
        self.assertIn({"key": "ai_ml", "label": "AI/ML Engineer"}, payload["roles"])

    def test_background_upload_can_be_polled_and_read_back(self):
        started = self._upload()

        self.assertEqual(started.status_code, 200)
        body = started.json()
        self.assertEqual(body["status"], "processing")
        self.assertEqual(body["stages"][0]["status"], "completed")

        candidate_id = body["candidate_id"]
        status = self.client.get(f"/candidates/{candidate_id}/status").json()
        self.assertEqual(status["status"], "complete")
        self.assertEqual({stage["status"] for stage in status["stages"]}, {"completed"})

        scores = self.client.get(f"/candidates/{candidate_id}/scores")
        self.assertEqual(scores.status_code, 200)
        self.assertEqual(scores.json()["candidate_id"], candidate_id)
        self.assertEqual(scores.json()["summary"]["overall_score"], status["overall_score"])

    def test_synchronous_upload_returns_the_result(self):
        response = self._upload("/candidates/upload")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["target_role"], "Backend Developer")
        self.assertEqual(len(response.json()["modules"]), 7)

    def test_unsupported_role_and_extension_are_rejected(self):
        self.assertEqual(self._upload(role="astronaut").status_code, 400)
        self.assertEqual(self._upload(name="cv.docx").status_code, 400)
        self.assertEqual(self._stored_uploads(), [])

    def test_file_that_is_not_a_pdf_is_rejected_and_not_kept(self):
        response = self._upload(content=b"<html>renamed</html>")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"], "This file is not a valid PDF.")
        self.assertEqual(self._stored_uploads(), [])

    def test_oversized_upload_is_rejected_and_not_kept(self):
        for extra in (1, 1024 * 1024):  # Caught while saving, then by the request body limit.
            with self.subTest(extra=extra):
                content = b"%PDF-1.7" + b"0" * (MAX_UPLOAD_BYTES + extra)
                response = self._upload(content=content)

                self.assertEqual(response.status_code, 413)
                self.assertEqual(self._stored_uploads(), [])

    def test_unreadable_cv_explains_itself_to_the_user(self):
        started = self._upload(content=make_pdf(text=""))
        status = self.client.get(f"/candidates/{started.json()['candidate_id']}/status").json()

        self.assertEqual(status["status"], "error")
        self.assertIn("No selectable text", status["error_message"])
        self.assertEqual(status["stages"][1]["status"], "error")
        self.assertEqual(self._upload("/candidates/upload", content=make_pdf(text="")).status_code, 422)

    def test_internal_errors_are_not_returned_to_the_client(self):
        with patch("app.services.pipeline.run_scoring_graph", side_effect=RuntimeError("C:/secret/path")):
            sync = self._upload("/candidates/upload")
            started = self._upload()
            status = self.client.get(f"/candidates/{started.json()['candidate_id']}/status")
        with patch("app.routers.candidates.save_upload", side_effect=OSError("C:/secret/path")):
            unsaved = self._upload()

        self.assertEqual((sync.status_code, sync.json()["detail"]), (500, "CV scoring failed."))
        self.assertEqual((unsaved.status_code, unsaved.json()["detail"]), (500, "CV upload failed."))
        self.assertEqual(status.json()["error_message"], "CV scoring failed during scoring.")
        self.assertNotIn("secret", status.text)

    def test_llm_errors_are_not_exposed_in_results(self):
        response = self._upload("/candidates/upload")

        self.assertNotIn("SECRET-PROVIDER-DETAIL", response.text)
        self.assertIn("LLM extraction unavailable", response.text)
        self.assertIn("LLM scoring unavailable", response.text)

    def test_unknown_candidate(self):
        self.assertEqual(self.client.get("/candidates/missing/scores").status_code, 404)
        self.assertEqual(self.client.get("/candidates/missing/jobs").status_code, 404)
        self.assertEqual(self.client.get("/candidates/missing/status").json()["status"], "not_found")

    def test_candidate_id_cannot_escape_the_storage_directory(self):
        nested = self.storage / "data"
        nested.mkdir()
        self.settings.storage_dir = nested
        (self.storage / "outside.json").write_text(json.dumps({"candidate_id": "x", "status": "complete"}), encoding="utf-8")

        for candidate_id in ("..%5Coutside", "..%2Foutside", "%00", "a" * 300):
            with self.subTest(candidate_id=candidate_id):
                self.assertIn(self.client.get(f"/candidates/{candidate_id}/scores").status_code, {404, 200})
                self.assertNotIn("complete", self.client.get(f"/candidates/{candidate_id}/status").text)
        self.assertEqual(self.client.get("/candidates/..%5Coutside/scores").status_code, 404)


if __name__ == "__main__":
    unittest.main()
