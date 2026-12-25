"""
Automated tests for CineHub AI Groq AI integration (Phase 3.1).

Uses:
- Python's built-in unittest
- Direct in-process ASGI calls against the FastAPI app
- Mocked Groq SDK responses and exception types (no live API key or internet required)

Run from CineHub-AI/backend:
    .\\.venv\\Scripts\\python.exe -m unittest discover -s tests -v
"""

import asyncio
import json
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

import groq
import httpx

from app.core.config import settings
from app.main import app
from app.services.ai_service import CINEHUB_SYSTEM_PROMPT


async def _asgi_request(
    method: str,
    path: str,
    json_body: dict | None = None,
) -> tuple[int, dict]:
    body_bytes = json.dumps(json_body).encode("utf-8") if json_body is not None else b""
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method.upper(),
        "scheme": "http",
        "path": path,
        "raw_path": path.encode("utf-8"),
        "query_string": b"",
        "headers": [(b"content-type", b"application/json")],
        "server": ("testserver", 80),
    }

    sent = False

    async def receive():
        nonlocal sent
        if not sent:
            sent = True
            return {"type": "http.request", "body": body_bytes, "more_body": False}
        return {"type": "http.disconnect"}

    status_code = 500
    chunks: list[bytes] = []

    async def send(message):
        nonlocal status_code
        if message["type"] == "http.response.start":
            status_code = message["status"]
        elif message["type"] == "http.response.body":
            chunks.append(message.get("body", b""))

    await app(scope, receive, send)
    raw = b"".join(chunks).decode("utf-8")
    return status_code, json.loads(raw) if raw else {}


def request(method: str, path: str, json_body: dict | None = None) -> tuple[int, dict]:
    return asyncio.run(_asgi_request(method, path, json_body=json_body))

def _mock_httpx_response(status_code: int) -> httpx.Response:
    req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    return httpx.Response(status_code=status_code, request=req)


class CineHubGroqAITests(unittest.TestCase):
    def setUp(self) -> None:
        self._orig_key = settings.groq_api_key
        self._orig_model = settings.groq_model
        self._orig_timeout = settings.groq_timeout_seconds
        settings.groq_api_key = "gsk-test-only-fake-key"
        settings.groq_model = "llama-3.3-70b-versatile"
        settings.groq_timeout_seconds = 30.0

    def tearDown(self) -> None:
        settings.groq_api_key = self._orig_key
        settings.groq_model = self._orig_model
        settings.groq_timeout_seconds = self._orig_timeout

    def _build_mock_completion(self, content: str = "Interstellar explores time dilation and love."):
        return SimpleNamespace(
            model="llama-3.3-70b-versatile",
            choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
            usage=SimpleNamespace(prompt_tokens=95, completion_tokens=18, total_tokens=113),
        )

    @patch("app.services.ai_service.Groq")
    def test_chat_success_sends_system_prompt_and_returns_reply(self, mock_groq_cls: MagicMock) -> None:
        mock_client = mock_groq_cls.return_value
        mock_client.chat.completions.create.return_value = self._build_mock_completion()

        code, body = request(
            "POST",
            "/api/ai/chat",
            {"message": "  Explain time dilation in Interstellar.  "},
        )

        self.assertEqual(code, 200)
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["reply"], "Interstellar explores time dilation and love.")
        self.assertEqual(body["model"], "llama-3.3-70b-versatile")
        self.assertEqual(body["usage"]["total_tokens"], 113)

        # Ensure client received timeout and API key, and prompt was stripped
        mock_groq_cls.assert_called_once_with(
            api_key="gsk-test-only-fake-key",
            timeout=30.0,
            max_retries=1,
        )
        call_kwargs = mock_client.chat.completions.create.call_args.kwargs
        self.assertEqual(call_kwargs["messages"][0], {"role": "system", "content": CINEHUB_SYSTEM_PROMPT})
        self.assertEqual(
            call_kwargs["messages"][1],
            {"role": "user", "content": "Explain time dilation in Interstellar."},
        )

    def test_chat_validation_rejects_invalid_inputs(self) -> None:
        for payload in [
            {},
            {"message": ""},
            {"message": "   "},
            {"message": "a"},
            {"message": "x" * 1001},
        ]:
            code, body = request("POST", "/api/ai/chat", payload)
            self.assertEqual(code, 422, f"Expected 422 for payload={payload}")
            self.assertEqual(body["error_type"], "validation_error")

    def test_chat_missing_api_key_returns_503(self) -> None:
        settings.groq_api_key = None
        code, body = request("POST", "/api/ai/chat", {"message": "Who directed Dune?"})
        self.assertEqual(code, 503)
        self.assertEqual(body["error_type"], "ai_config_error")
        self.assertIn("GROQ_API_KEY", body["message"])

    @patch("app.services.ai_service.Groq")
    def test_chat_timeout_returns_504(self, mock_groq_cls: MagicMock) -> None:
        req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
        mock_groq_cls.return_value.chat.completions.create.side_effect = groq.APITimeoutError(request=req)

        code, body = request("POST", "/api/ai/chat", {"message": "Who directed Blade Runner?"})
        self.assertEqual(code, 504)
        self.assertEqual(body["error_type"], "ai_timeout")

    @patch("app.services.ai_service.Groq")
    def test_chat_authentication_error_returns_502_without_leaking_key(self, mock_groq_cls: MagicMock) -> None:
        mock_groq_cls.return_value.chat.completions.create.side_effect = groq.AuthenticationError(
            message="Invalid API key",
            response=_mock_httpx_response(401),
            body=None,
        )

        code, body = request("POST", "/api/ai/chat", {"message": "Tell me about Oppenheimer."})
        self.assertEqual(code, 502)
        self.assertEqual(body["error_type"], "ai_authentication_error")
        self.assertNotIn("gsk-test-only-fake-key", json.dumps(body))

    @patch("app.services.ai_service.Groq")
    def test_chat_rate_limit_returns_429(self, mock_groq_cls: MagicMock) -> None:
        mock_groq_cls.return_value.chat.completions.create.side_effect = groq.RateLimitError(
            message="Rate limit exceeded",
            response=_mock_httpx_response(429),
            body=None,
        )

        code, body = request("POST", "/api/ai/chat", {"message": "What is cinematography?"})
        self.assertEqual(code, 429)
        self.assertEqual(body["error_type"], "ai_rate_limit")

    @patch("app.services.ai_service.Groq")
    def test_chat_connection_error_returns_503(self, mock_groq_cls: MagicMock) -> None:
        req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
        mock_groq_cls.return_value.chat.completions.create.side_effect = groq.APIConnectionError(request=req)

        code, body = request("POST", "/api/ai/chat", {"message": "What is a film noir?"})
        self.assertEqual(code, 503)
        self.assertEqual(body["error_type"], "ai_connection_error")

    @patch("app.services.ai_service.Groq")
    def test_chat_empty_response_returns_502(self, mock_groq_cls: MagicMock) -> None:
        mock_groq_cls.return_value.chat.completions.create.return_value = self._build_mock_completion(content="   ")

        code, body = request("POST", "/api/ai/chat", {"message": "Explain the French New Wave."})
        self.assertEqual(code, 502)
        self.assertEqual(body["error_type"], "ai_empty_response")

    def test_swagger_documents_ai_chat_endpoint_and_existing_routes(self) -> None:
        code, schema = request("GET", "/openapi.json")
        self.assertEqual(code, 200)
        paths = schema.get("paths", {})
        self.assertIn("/api/ai/chat", paths)
        self.assertIn("post", paths["/api/ai/chat"])
        post_spec = paths["/api/ai/chat"]["post"]
        self.assertIn("AI Assistant", post_spec.get("tags", []))
        for status_key in ("200", "422", "429", "502", "503", "504"):
            self.assertIn(status_key, post_spec.get("responses", {}))

        # Existing endpoints remain documented
        self.assertIn("/health", paths)
        self.assertIn("/health/db", paths)
        self.assertIn("/api/auth/register", paths)
        self.assertIn("/api/auth/login", paths)
        self.assertIn("/api/auth/me", paths)

if __name__ == "__main__":
    unittest.main()
