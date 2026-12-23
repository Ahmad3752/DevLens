"""Shared test support. Nothing here talks to a real LLM, Redis, Supabase or .env file."""

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import fitz


CV_TEXT = """Sana Malik
sana.malik@example.com
Experience
Backend Engineer
Jan 2020 - Dec 2022
Projects
Payments Platform | FastAPI, PostgreSQL, Docker
• Built a REST payments platform deployed for 1,200 users and reduced latency 40%
Education
BS Computer Science
"""


def make_pdf(text: str = CV_TEXT, *, pages: int = 1, password: str | None = None) -> bytes:
    with fitz.open() as doc:
        for _ in range(pages):
            page = doc.new_page()
            if text:
                page.insert_text((40, 40), text.replace("•", "-"), fontsize=9)
        options = {}
        if password:
            options = {"encryption": fitz.PDF_ENCRYPT_AES_256, "user_pw": password, "owner_pw": password}
        return doc.tobytes(**options)


def offline_settings(storage_dir: Path, **overrides) -> SimpleNamespace:
    values = {
        "storage_dir": storage_dir,
        "supabase_url": None,
        "supabase_service_role_key": None,
        "devlens_redis_url": None,
        "redis_url": None,
        "openrouter_key": None,
    }
    return SimpleNamespace(**{**values, **overrides})


class OfflineTestCase(unittest.TestCase):
    """Runs against a temporary storage directory with every external service unavailable."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.storage = Path(tmp.name)
        self.settings = offline_settings(self.storage)
        for module in ("pipeline", "score_cache", "supabase_scores", "jobs"):
            self.patch(f"app.services.{module}.get_settings", return_value=self.settings)
        self.extraction_llm = self.patch(
            "app.services.extractor.invoke_model_openrouter_first", side_effect=RuntimeError("SECRET-PROVIDER-DETAIL")
        )
        self.scoring_llm = self.patch(
            "app.services.scoring.llm_modules.invoke_model_bedrock_first", side_effect=RuntimeError("SECRET-PROVIDER-DETAIL")
        )

    def patch(self, target: str, *args, **kwargs):
        patcher = patch(target, *args, **kwargs)
        self.addCleanup(patcher.stop)
        return patcher.start()
