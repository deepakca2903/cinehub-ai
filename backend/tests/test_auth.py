"""
Automated test suite for CineHub AI authentication & Phase 1 endpoints.

Uses:
- Python's built-in unittest (no extra test runner install needed)
- An isolated in-memory SQLite database via SQLAlchemy dependency override
- Mocked Gmail SMTP sender (captures outgoing 6-digit OTPs without sending real mail)
- Direct in-process ASGI requests against the FastAPI app

Run from CineHub-AI/backend:
    .\\.venv\\Scripts\\python.exe -m unittest discover -s tests -v
"""

import asyncio
from datetime import timedelta
import json
import unittest
from unittest.mock import patch

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.security import create_access_token
from app.db.database import Base, get_db
from app.main import app
from app.models.user import OTPCode, OTPPurpose, User, utcnow_naive


async def _asgi_request(
    method: str,
    path: str,
    json_body: dict | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, dict]:
    body_bytes = json.dumps(json_body).encode("utf-8") if json_body is not None else b""
    req_headers = [(b"content-type", b"application/json")]
    for k, v in (headers or {}).items():
        req_headers.append((k.lower().encode("latin-1"), v.encode("latin-1")))

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method.upper(),
        "scheme": "http",
        "path": path,
        "raw_path": path.encode("utf-8"),
        "query_string": b"",
        "headers": req_headers,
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


def request(
    method: str,
    path: str,
    json_body: dict | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, dict]:
    return asyncio.run(_asgi_request(method, path, json_body=json_body, headers=headers))


class CineHubAuthTests(unittest.TestCase):
    def setUp(self) -> None:
        # Isolated in-memory SQLite DB per test
        self.engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(bind=self.engine)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)

        def override_get_db():
            db = self.SessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db

        # Test secrets (never used in production)
        self._orig_jwt_secret = settings.jwt_secret_key
        self._orig_otp_secret = settings.otp_secret_key
        self._orig_expire = settings.otp_expire_minutes
        self._orig_cooldown = settings.otp_resend_cooldown_seconds
        settings.jwt_secret_key = "test-only-jwt-secret-key-for-unit-tests-0123456789"
        settings.otp_secret_key = "test-only-otp-secret-key-for-unit-tests-0123456789"
        settings.otp_expire_minutes = 5
        settings.otp_resend_cooldown_seconds = 60

        self.sent_emails: list[dict] = []

        def fake_send_otp(recipient_email: str, recipient_name: str, otp_code: str, purpose: str) -> None:
            self.sent_emails.append(
                {
                    "email": recipient_email,
                    "name": recipient_name,
                    "otp": otp_code,
                    "purpose": purpose,
                }
            )

        self._smtp_patcher = patch("app.routes.auth.send_otp_email", side_effect=fake_send_otp)
        self._smtp_patcher.start()

    def tearDown(self) -> None:
        self._smtp_patcher.stop()
        app.dependency_overrides.clear()
        settings.jwt_secret_key = self._orig_jwt_secret
        settings.otp_secret_key = self._orig_otp_secret
        settings.otp_expire_minutes = self._orig_expire
        settings.otp_resend_cooldown_seconds = self._orig_cooldown
        self.engine.dispose()

    def _register_sample_user(self, email: str = "alex@example.com", password: str = "Cinema123"):
        return request(
            "POST",
            "/api/auth/register",
            {"name": "Alex Mercer", "email": email, "password": password},
        )

    def test_phase1_root_and_health_endpoints_preserved(self) -> None:
        code, body = request("GET", "/")
        self.assertEqual(code, 200)
        self.assertEqual(body["status"], "running")

        code, body = request("GET", "/health")
        self.assertEqual(code, 200)
        self.assertEqual(body["status"], "ok")

    def test_register_hashes_password_with_argon2_and_stores_hashed_otp(self) -> None:
        code, body = self._register_sample_user()
        self.assertEqual(code, 201)
        self.assertEqual(body["expires_in_minutes"], 5)
        self.assertEqual(len(self.sent_emails), 1)
        sent_otp = self.sent_emails[0]["otp"]
        self.assertRegex(sent_otp, r"^\d{6}$")

        with self.SessionLocal() as db:
            user = db.scalars(select(User).where(User.email == "alex@example.com")).first()
            self.assertIsNotNone(user)
            self.assertFalse(user.is_verified)
            self.assertTrue(user.password_hash.startswith("$argon2"))
            self.assertNotIn("Cinema123", user.password_hash)

            otp_row = db.scalars(select(OTPCode).where(OTPCode.user_id == user.id)).first()
            self.assertIsNotNone(otp_row)
            self.assertNotEqual(otp_row.otp_hash, sent_otp)
            self.assertEqual(len(otp_row.otp_hash), 64)
            # Expiry window should be close to 5 minutes
            delta = otp_row.expires_at - otp_row.created_at
            self.assertGreaterEqual(delta.total_seconds(), 295)
            self.assertLessEqual(delta.total_seconds(), 305)

    def test_register_rejects_weak_password_and_duplicate_email(self) -> None:
        code, body = request(
            "POST",
            "/api/auth/register",
            {"name": "Test User", "email": "weak@example.com", "password": "weak"},
        )
        self.assertEqual(code, 422)
        self.assertEqual(body["error_type"], "validation_error")

        self.assertEqual(self._register_sample_user()[0], 201)
        dup_code, dup_body = self._register_sample_user()
        self.assertEqual(dup_code, 409)
        self.assertEqual(dup_body["error_type"], "email_pending_verification")

    def test_login_blocked_until_email_verified_then_issues_jwt_for_me(self) -> None:
        self._register_sample_user()
        sent_otp = self.sent_emails[-1]["otp"]

        # Login before verification must fail with 403
        code, body = request(
            "POST",
            "/api/auth/login",
            {"email": "alex@example.com", "password": "Cinema123"},
        )
        self.assertEqual(code, 403)
        self.assertEqual(body["error_type"], "email_not_verified")

        # Verify email with valid OTP
        v_code, v_body = request(
            "POST",
            "/api/auth/verify-email",
            {"email": "alex@example.com", "otp": sent_otp},
        )
        self.assertEqual(v_code, 200)
        self.assertEqual(v_body["status"], "ok")

        # Wrong password still rejected with 401
        bad_code, bad_body = request(
            "POST",
            "/api/auth/login",
            {"email": "alex@example.com", "password": "WrongPassword1"},
        )
        self.assertEqual(bad_code, 401)
        self.assertEqual(bad_body["error_type"], "invalid_credentials")

        # Valid login returns JWT access token
        login_code, login_body = request(
            "POST",
            "/api/auth/login",
            {"email": "alex@example.com", "password": "Cinema123"},
        )
        self.assertEqual(login_code, 200)
        self.assertEqual(login_body["token_type"], "bearer")
        token = login_body["access_token"]
        self.assertTrue(len(token) > 20)

        # Protected /api/auth/me requires valid Bearer JWT
        no_auth_code, _ = request("GET", "/api/auth/me")
        self.assertEqual(no_auth_code, 401)

        bad_auth_code, _ = request(
            "GET", "/api/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"}
        )
        self.assertEqual(bad_auth_code, 401)

        me_code, me_body = request(
            "GET", "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
        )
        self.assertEqual(me_code, 200)
        self.assertEqual(me_body["email"], "alex@example.com")
        self.assertTrue(me_body["is_verified"])
        self.assertNotIn("password_hash", me_body)

    def test_expired_otp_and_max_attempts_rejected(self) -> None:
        self._register_sample_user(email="expire@example.com")
        sent_otp = self.sent_emails[-1]["otp"]

        # Force OTP expiry
        with self.SessionLocal() as db:
            otp_row = db.scalars(select(OTPCode)).first()
            otp_row.expires_at = utcnow_naive() - timedelta(seconds=1)
            db.commit()

        code, body = request(
            "POST",
            "/api/auth/verify-email",
            {"email": "expire@example.com", "otp": sent_otp},
        )
        self.assertEqual(code, 400)
        self.assertIn("expired", body["message"].lower())

        # Register another user and exhaust 5 wrong attempts
        self._register_sample_user(email="brute@example.com")
        real_otp = self.sent_emails[-1]["otp"]
        wrong_otp = "000000" if real_otp != "000000" else "999999"

        for _ in range(5):
            code, body = request(
                "POST",
                "/api/auth/verify-email",
                {"email": "brute@example.com", "otp": wrong_otp},
            )
            self.assertEqual(code, 400)

        # Even the real OTP is now invalidated after 5 failed attempts
        code, body = request(
            "POST",
            "/api/auth/verify-email",
            {"email": "brute@example.com", "otp": real_otp},
        )
        self.assertEqual(code, 400)
        self.assertIn("no active otp", body["message"].lower())

    def test_resend_otp_cooldown_enforced(self) -> None:
        self._register_sample_user(email="cooldown@example.com")
        code, body = request(
            "POST",
            "/api/auth/resend-otp",
            {"email": "cooldown@example.com", "purpose": "email_verification"},
        )
        self.assertEqual(code, 429)
        self.assertEqual(body["error_type"], "resend_cooldown")

    def test_forgot_password_and_otp_reset_flow(self) -> None:
        self._register_sample_user(email="reset@example.com", password="OldPassword1")
        verify_otp = self.sent_emails[-1]["otp"]
        code, _ = request(
            "POST",
            "/api/auth/verify-email",
            {"email": "reset@example.com", "otp": verify_otp},
        )
        self.assertEqual(code, 200)

        # Request reset OTP
        fp_code, fp_body = request(
            "POST", "/api/auth/forgot-password", {"email": "reset@example.com"}
        )
        self.assertEqual(fp_code, 200)
        self.assertEqual(self.sent_emails[-1]["purpose"], OTPPurpose.PASSWORD_RESET.value)
        reset_otp = self.sent_emails[-1]["otp"]

        # Reset password with OTP
        rp_code, _ = request(
            "POST",
            "/api/auth/reset-password",
            {
                "email": "reset@example.com",
                "otp": reset_otp,
                "new_password": "NewPassword2",
            },
        )
        self.assertEqual(rp_code, 200)

        # Old password no longer works
        old_code, _ = request(
            "POST",
            "/api/auth/login",
            {"email": "reset@example.com", "password": "OldPassword1"},
        )
        self.assertEqual(old_code, 401)

        # New password works and issues JWT
        new_code, new_body = request(
            "POST",
            "/api/auth/login",
            {"email": "reset@example.com", "password": "NewPassword2"},
        )
        self.assertEqual(new_code, 200)
        self.assertIn("access_token", new_body)

    def test_expired_jwt_rejected_on_profile_route(self) -> None:
        self._register_sample_user(email="jwt@example.com")
        verify_otp = self.sent_emails[-1]["otp"]
        request("POST", "/api/auth/verify-email", {"email": "jwt@example.com", "otp": verify_otp})

        with self.SessionLocal() as db:
            user = db.scalars(select(User).where(User.email == "jwt@example.com")).first()
            orig_minutes = settings.jwt_access_token_expire_minutes
            settings.jwt_access_token_expire_minutes = -1
            expired_token, _ = create_access_token(user.id, user.email)
            settings.jwt_access_token_expire_minutes = orig_minutes

        code, body = request(
            "GET", "/api/auth/me", headers={"Authorization": f"Bearer {expired_token}"}
        )
        self.assertEqual(code, 401)
        self.assertIn("expired", body["message"].lower())


if __name__ == "__main__":
    unittest.main()
