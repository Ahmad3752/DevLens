"""Frontend serving, middleware and startup behaviour."""

import asyncio
import logging
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from dotenv import dotenv_values
from fastapi import FastAPI
from fastapi.testclient import TestClient
from loguru import logger as loguru_logger

from app.config import ENV_PATH, Settings
from app.frontend import register_frontend
from app.main import app
from app.services.pipeline import create_pipeline_status, load_pipeline_status, update_stage
from helpers import OfflineTestCase


def raw_get(asgi_app, path: str) -> tuple[int, bytes]:
    """Send a path exactly as uvicorn passes it on; HTTP clients would normalise "../" away."""
    messages = []
    pending = [{"type": "http.request", "body": b"", "more_body": False}]

    async def receive():
        if not pending:
            await asyncio.Event().wait()  # Like a real server, block until the client disconnects.
        return pending.pop()

    async def send(message):
        messages.append(message)

    scope = {
        "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "GET", "scheme": "http",
        "path": path, "raw_path": path.encode(), "root_path": "", "query_string": b"", "headers": [],
        "client": ("127.0.0.1", 1), "server": ("testserver", 80),
    }
    asyncio.run(asgi_app(scope, receive, send))
    return messages[0]["status"], b"".join(message.get("body", b"") for message in messages)


class FrontendServingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.dist = self.root / "dist"
        (self.dist / "assets").mkdir(parents=True)
        (self.dist / "index.html").write_text("INDEX", encoding="utf-8")
        (self.dist / "favicon.svg").write_text("ICON", encoding="utf-8")
        (self.dist / "assets" / "app.js").write_text("SCRIPT", encoding="utf-8")
        (self.root / "secret.env").write_text("SECRET", encoding="utf-8")
        self.app = FastAPI()
        register_frontend(self.app, self.dist)

    def test_serves_built_files_and_falls_back_to_index(self):
        for path, body in {"/": b"INDEX", "/favicon.svg": b"ICON", "/assets/app.js": b"SCRIPT", "/any/page": b"INDEX"}.items():
            with self.subTest(path=path):
                self.assertEqual(raw_get(self.app, path), (200, body))

    def test_file_removed_after_startup_falls_back_to_index(self):
        (self.dist / "favicon.svg").unlink()
        self.assertEqual(raw_get(self.app, "/favicon.svg"), (200, b"INDEX"))

    def test_never_serves_files_outside_the_build(self):
        absolute = (self.root / "secret.env").as_posix()
        for path in (
            "/../secret.env",
            "/..\\secret.env",
            "/assets/../../secret.env",
            "/assets/..\\..\\secret.env",
            f"/{absolute}",
            f"//{absolute}",
            "/%2e%2e/secret.env",
            "/secret.env\x00",
        ):
            with self.subTest(path=path):
                self.assertNotIn(b"SECRET", raw_get(self.app, path)[1])

    def test_missing_build_leaves_the_api_working(self):
        api_only = FastAPI()
        register_frontend(api_only, self.root / "nowhere")

        self.assertEqual(raw_get(api_only, "/")[0], 404)


class MiddlewareTests(unittest.TestCase):
    def test_health(self):
        response = TestClient(app).get("/health")

        self.assertEqual((response.status_code, response.json()), (200, {"status": "ok"}))

    def test_request_id_is_echoed_only_when_well_formed(self):
        client = TestClient(app)

        self.assertEqual(client.get("/health", headers={"x-request-id": "abc-123"}).headers["x-request-id"], "abc-123")
        self.assertNotEqual(client.get("/health", headers={"x-request-id": "a b;c"}).headers["x-request-id"], "a b;c")

    def test_cors_allows_any_origin_but_never_credentials(self):
        client = TestClient(app)
        plain = client.get("/health", headers={"origin": "https://other.example"})
        with_cookie = client.get("/health", headers={"origin": "https://other.example", "cookie": "a=b"})

        self.assertEqual(plain.headers["access-control-allow-origin"], "*")
        self.assertNotIn("access-control-allow-credentials", with_cookie.headers)


class ConfigurationTests(unittest.TestCase):
    def test_env_example_covers_every_setting_and_loads(self):
        documented = dotenv_values(ENV_PATH.with_name(".env.example"))
        supported = {field.alias for field in Settings.model_fields.values() if field.alias}

        self.assertEqual(supported - set(documented), set())
        with patch.dict(os.environ, documented):
            self.assertFalse(Settings().openrouter_key)


class LoggingTests(unittest.TestCase):
    def test_stdlib_records_keep_their_call_site(self):
        records = []
        sink = loguru_logger.add(lambda message: records.append(message.record), level="WARNING")
        self.addCleanup(loguru_logger.remove, sink)

        logging.getLogger("devlens.test").warning("hello")

        self.assertEqual(records[0]["function"], "test_stdlib_records_keep_their_call_site")


class StartupRecoveryTests(OfflineTestCase):
    def test_restart_fails_unfinished_runs_and_leaves_finished_ones(self):
        create_pipeline_status("queued-run", "backend")
        create_pipeline_status("running-run", "backend")
        update_stage("running-run", "cv_upload", "completed", "Uploaded.")
        update_stage("running-run", "extraction", "completed", "Extracted.")
        update_stage("running-run", "scoring", "in_progress", "Scoring.")
        create_pipeline_status("failed-run", "backend")
        update_stage("failed-run", "extraction", "error", "Original reason.")
        create_pipeline_status("a-bad-file", "backend")
        jobs = self.storage / "jobs"
        (jobs / "a-bad-file.json").rename(jobs / "a bad file.json")

        with TestClient(app):
            pass

        running = load_pipeline_status("running-run")
        self.assertEqual(running.status, "error")
        self.assertIn("restarted", running.error_message)
        self.assertEqual({stage.key: stage.status for stage in running.stages}["scoring"], "error")
        self.assertEqual(load_pipeline_status("queued-run").status, "error")
        self.assertEqual(load_pipeline_status("failed-run").error_message, "Original reason.")


if __name__ == "__main__":
    unittest.main()
