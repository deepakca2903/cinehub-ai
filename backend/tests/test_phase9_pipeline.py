"""Phase 9 regression checks for production request guardrails and readiness."""

import asyncio
import json
import unittest
from unittest.mock import patch

from app.main import _request_windows, _request_windows_lock, app


async def _request(method: str, path: str, *, ip: str = "198.51.100.10", scheme: str = "http"):
    body = json.dumps({"email": "ci-user@example.test", "password": "NotARealPassword1"}).encode() if method == "POST" else b""
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method,
        "scheme": scheme,
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "headers": [(b"content-type", b"application/json")],
        "server": ("testserver", 443 if scheme == "https" else 80),
        "client": (ip, 12345),
    }
    sent = False
    status = 500
    headers = {}
    chunks = []

    async def receive():
        nonlocal sent
        if not sent:
            sent = True
            return {"type": "http.request", "body": body, "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message):
        nonlocal status, headers
        if message["type"] == "http.response.start":
            status = message["status"]
            headers = {key.decode().lower(): value.decode() for key, value in message["headers"]}
        elif message["type"] == "http.response.body":
            chunks.append(message.get("body", b""))

    await app(scope, receive, send)
    raw = b"".join(chunks).decode()
    return status, headers, json.loads(raw) if raw else {}


def request(*args, **kwargs):
    return asyncio.run(_request(*args, **kwargs))


class Phase9ProductionGuardrailTests(unittest.TestCase):
    def setUp(self):
        with _request_windows_lock:
            _request_windows.clear()

    def tearDown(self):
        with _request_windows_lock:
            _request_windows.clear()

    def test_security_headers_are_present_and_hsts_requires_https(self):
        status, headers, _ = request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(headers["x-content-type-options"], "nosniff")
        self.assertEqual(headers["x-frame-options"], "DENY")
        self.assertEqual(headers["referrer-policy"], "strict-origin-when-cross-origin")
        self.assertNotIn("strict-transport-security", headers)

        status, headers, _ = request("GET", "/health", scheme="https")
        self.assertEqual(status, 200)
        self.assertEqual(headers["strict-transport-security"], "max-age=31536000")

    def test_login_rate_limit_is_per_ip_and_reports_retry_after(self):
        responses = [request("POST", "/api/auth/login", ip="198.51.100.10") for _ in range(11)]
        self.assertTrue(all(status == 503 for status, _, _ in responses[:10]))
        self.assertEqual(responses[10][0], 429)
        self.assertEqual(responses[10][2]["error_type"], "auth_rate_limited")
        self.assertGreaterEqual(int(responses[10][1]["retry-after"]), 1)

        different_ip = request("POST", "/api/auth/login", ip="198.51.100.11")
        self.assertEqual(different_ip[0], 503)

    @patch("app.routes.health.check_database_connection", return_value=(True, {"host": "private-host"}))
    def test_readiness_response_is_safe_and_reports_email_configuration(self, _check_db):
        status, _, body = request("GET", "/health/ready")
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "ready")
        self.assertEqual(body["checks"]["database"], "ok")
        self.assertIn(body["checks"]["otp_email"], {"configured", "needs_configuration"})
        self.assertNotIn("host", json.dumps(body))


if __name__ == "__main__":
    unittest.main()
