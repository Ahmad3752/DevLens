import json
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from botocore.awsrequest import AWSResponse
from pydantic import BaseModel

from app.services import llm_client
from app.services.extractor import ExtractedProfile
from app.services.scoring.llm_modules import StructuredModuleScore


# Without credentials botocore probes the instance metadata service.
DUMMY_AWS_CREDENTIALS = {"AWS_ACCESS_KEY_ID": "dummy", "AWS_SECRET_ACCESS_KEY": "dummy"}


class Reply(BaseModel):
    score: float


class LlmClientTests(unittest.TestCase):
    def _settings(self, **overrides):
        values = {
            "openrouter_key": "dummy-key",
            "openrouter_model": "test/model",
            "openrouter_api_base": "https://llm.invalid/api/v1",
            "bedrock_model_id": "test-model",
            "aws_region": "us-east-1",
        }
        return patch("app.services.llm_client.get_settings", return_value=SimpleNamespace(**{**values, **overrides}))

    def test_clients_have_bounded_timeouts(self):
        with self._settings(), patch.dict(os.environ, DUMMY_AWS_CREDENTIALS):
            openrouter = llm_client._openrouter_llm()
            bedrock = llm_client._bedrock_llm()

        self.assertEqual(openrouter.request_timeout, llm_client.REQUEST_TIMEOUT_SECONDS)
        self.assertEqual(bedrock.client.meta.config.read_timeout, llm_client.REQUEST_TIMEOUT_SECONDS)

    def test_bedrock_accepts_every_schema_we_send(self):
        replies = {
            ExtractedProfile: {"name": "Sana Malik", "programming_languages": ["Python"]},
            StructuredModuleScore: {"score": 5, "llm_reasoning": "Clear evidence."},
        }
        for model, reply in replies.items():
            body = {
                "output": {"message": {"role": "assistant", "content": [
                    {"toolUse": {"toolUseId": "t1", "name": model.__name__, "input": reply}},
                ]}},
                "stopReason": "tool_use",
                "usage": {"inputTokens": 1, "outputTokens": 1, "totalTokens": 2},
                "metrics": {"latencyMs": 1},
            }

            # Answers after botocore has validated the request and before anything is sent.
            def answer(request, body=body, **_kwargs):
                raw = SimpleNamespace(stream=lambda: iter([json.dumps(body).encode()]))
                return AWSResponse(request.url, 200, {"content-type": "application/json"}, raw)

            with self.subTest(schema=model.__name__), self._settings(), patch.dict(os.environ, DUMMY_AWS_CREDENTIALS):
                bedrock = llm_client._bedrock_llm()
                bedrock.client.meta.events.register("before-send.bedrock-runtime.Converse", answer)
                with patch("app.services.llm_client._bedrock_llm", return_value=bedrock):
                    result = llm_client.invoke_model_bedrock_first("prompt", model)

                self.assertEqual(result.model_dump(include=set(reply)), reply)

    def test_unconfigured_openrouter_is_skipped(self):
        with self._settings(openrouter_key=None), patch("app.services.llm_client._bedrock_llm", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "No LLM provider configured"):
                llm_client.invoke_model_openrouter_first("prompt", Reply)

    def test_invoke_json_accepts_fenced_replies(self):
        llm = SimpleNamespace(invoke=lambda _messages: SimpleNamespace(content='```json\n{"ok": true}\n```'))

        with patch("app.services.llm_client._openrouter_llm", return_value=llm):
            self.assertEqual(llm_client.invoke_json("prompt"), {"ok": True})

    def test_invalid_model_output_is_not_logged(self):
        structured = SimpleNamespace(invoke=lambda _messages: {"score": "SECRET-CV-CONTENT"})
        llm = SimpleNamespace(with_structured_output=lambda _model: structured)

        with patch("app.services.llm_client._openrouter_llm", return_value=llm):
            with patch("app.services.llm_client._bedrock_llm", return_value=None):
                with self.assertLogs("devlens.llm", level="WARNING") as logs, self.assertRaises(RuntimeError) as raised:
                    llm_client.invoke_model_openrouter_first("prompt", Reply)

        self.assertIn("score", logs.output[0])
        self.assertNotIn("SECRET", logs.output[0] + str(raised.exception))


if __name__ == "__main__":
    unittest.main()
