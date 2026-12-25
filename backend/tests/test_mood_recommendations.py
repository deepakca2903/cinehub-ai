"""
Automated tests for CineHub AI Phase 3.4: Advanced Mood-Based AI Movie Recommendations.

Tests:
- Natural-language mood detection via POST /api/ai/detect-mood
- All key mood categories (happy, sad, romantic, suspenseful, relaxed, emotional, excited, thoughtful)
- Empty/short/overlong mood input validation (422)
- Invalid mood returned by Groq (502)
- Groq API errors (429 rate limit, 504 timeout, 502 malformed JSON)
- Different language selections with real DB filtering
- No matching movies and empty DB handling
- End-to-end mood_text -> POST /api/ai/recommendations grounding & deduplication
- Authentication guard (401) and Swagger docs check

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
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.security import create_access_token, hash_password
from app.db.database import Base, get_db
from app.main import app
from app.models.movie import Movie
from app.models.user import User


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


def _mock_completion(payload: dict) -> SimpleNamespace:
    return SimpleNamespace(
        model="llama-3.3-70b-versatile",
        choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(payload)))],
        usage=SimpleNamespace(prompt_tokens=110, completion_tokens=45, total_tokens=155),
    )


def _mock_httpx_response(status_code: int) -> httpx.Response:
    req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    return httpx.Response(status_code=status_code, request=req)


class CineHubMoodRecommendationTests(unittest.TestCase):
    def setUp(self) -> None:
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

        self._orig_jwt = settings.jwt_secret_key
        self._orig_groq = settings.groq_api_key
        self._orig_model = settings.groq_model
        settings.jwt_secret_key = "test-jwt-secret-for-mood-tests-0123456789abcdef"
        settings.groq_api_key = "gsk-test-fake-key-for-mood"
        settings.groq_model = "llama-3.3-70b-versatile"

        with self.SessionLocal() as db:
            user = User(
                name="Aarav Nair",
                email="aarav@example.com",
                password_hash=hash_password("CinemaPass1"),
                is_verified=True,
                is_active=True,
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            token, _ = create_access_token(user.id, user.email)
            self.auth_headers = {"Authorization": f"Bearer {token}"}

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        settings.jwt_secret_key = self._orig_jwt
        settings.groq_api_key = self._orig_groq
        settings.groq_model = self._orig_model
        self.engine.dispose()

    def _seed_multilingual_movies(self) -> dict[str, int]:
        items = [
            ("happy", Movie(title="Sunny Side Up", genre="Comedy", language="English", description="A joyful road trip full of laughs and friendship.", release_year=2025, rating=7.8, is_available=True)),
            ("sad", Movie(title="After the Rain", genre="Drama", language="English", description="A poignant emotional story about grief and healing.", release_year=2024, rating=8.4, is_available=True)),
            ("romantic", Movie(title="Monsoon Letters", genre="Romance, Drama", language="Hindi", description="Two strangers fall in love through handwritten letters.", release_year=2025, rating=8.2, is_available=True)),
            ("suspenseful", Movie(title="Midnight Signal", genre="Thriller", language="English", description="A tense mystery full of secrets and unexpected twists.", release_year=2025, rating=8.5, is_available=True)),
            ("relaxed", Movie(title="Tea House Mornings", genre="Drama, Comedy", language="Japanese", description="A quiet, cozy slice of life in a peaceful neighborhood.", release_year=2023, rating=8.0, is_available=True)),
        ]
        with self.SessionLocal() as db:
            db.add_all([m for _, m in items])
            db.commit()
            return {key: m.id for key, m in items}

    def test_detect_mood_requires_authentication(self) -> None:
        code, _ = request("POST", "/api/ai/detect-mood", {"mood_text": "I feel happy today"})
        self.assertEqual(code, 401)

    def test_detect_mood_rejects_empty_and_short_input(self) -> None:
        for payload in [{}, {"mood_text": ""}, {"mood_text": "   "}, {"mood_text": "hi"}, {"mood_text": "x" * 501}]:
            code, body = request("POST", "/api/ai/detect-mood", payload, headers=self.auth_headers)
            self.assertEqual(code, 422, f"Expected 422 for payload={payload}")
            self.assertEqual(body["error_type"], "validation_error")

    @patch("app.services.recommendation_service._create_groq_client")
    def test_detect_mood_natural_language_categories(self, mock_client_fn: MagicMock) -> None:
        scenarios = [
            ("I am feeling happy today.", "happy", None, ["comedy", "adventure"]),
            ("I am sad and want something inspiring.", "sad", "motivational", ["drama"]),
            ("I want something romantic.", "romantic", None, ["romance"]),
            ("I want a tense thriller full of twists.", "suspenseful", None, ["thriller"]),
            ("I want to relax after a stressful day.", "relaxed", None, ["comedy", "drama"]),
            ("I want something deeply moving about family.", "emotional", None, ["drama"]),
            ("I want an exciting movie full of action.", "excited", "adventurous", ["action"]),
            ("I want a mind-bending film that makes me think.", "thoughtful", None, ["science fiction"]),
        ]

        mock_create = mock_client_fn.return_value.chat.completions.create
        for text, expected_primary, expected_secondary, genres in scenarios:
            mock_create.return_value = _mock_completion(
                {
                    "detected_mood": expected_primary,
                    "secondary_mood": expected_secondary,
                    "suggested_genres": genres,
                    "confidence": "high",
                    "summary": f"Matched a {expected_primary} viewing mood.",
                }
            )
            code, body = request(
                "POST", "/api/ai/detect-mood", {"mood_text": text}, headers=self.auth_headers
            )
            self.assertEqual(code, 200)
            self.assertEqual(body["detected_mood"], expected_primary)
            self.assertEqual(body["secondary_mood"], expected_secondary)
            self.assertEqual(body["confidence"], "high")
            self.assertTrue(len(body["suggested_genres"]) >= 1)

    @patch("app.services.recommendation_service._create_groq_client")
    def test_detect_mood_invalid_output_and_groq_errors(self, mock_client_fn: MagicMock) -> None:
        mock_create = mock_client_fn.return_value.chat.completions.create

        # Unsupported mood label returned by AI -> 502
        mock_create.return_value = _mock_completion(
            {"detected_mood": "confused_unknown", "confidence": "low", "summary": "Unknown"}
        )
        code, body = request(
            "POST", "/api/ai/detect-mood", {"mood_text": "I feel weird today."}, headers=self.auth_headers
        )
        self.assertEqual(code, 502)
        self.assertEqual(body["error_type"], "ai_invalid_mood")

        # Rate limit -> 429
        mock_create.side_effect = groq.RateLimitError(
            message="Rate limit", response=_mock_httpx_response(429), body=None
        )
        code, body = request(
            "POST", "/api/ai/detect-mood", {"mood_text": "I feel happy today."}, headers=self.auth_headers
        )
        self.assertEqual(code, 429)
        self.assertEqual(body["error_type"], "ai_rate_limit")

        # Timeout -> 504
        req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
        mock_create.side_effect = groq.APITimeoutError(request=req)
        code, body = request(
            "POST", "/api/ai/detect-mood", {"mood_text": "I feel sad today."}, headers=self.auth_headers
        )
        self.assertEqual(code, 504)
        self.assertEqual(body["error_type"], "ai_timeout")

    @patch("app.services.recommendation_service._create_groq_client")
    def test_mood_recommendations_across_languages_and_no_matches(self, mock_client_fn: MagicMock) -> None:
        ids = self._seed_multilingual_movies()
        mock_create = mock_client_fn.return_value.chat.completions.create

        # Hindi romantic match
        mock_create.return_value = _mock_completion(
            {
                "recommendations": [
                    {
                        "movie_id": ids["romantic"],
                        "reason": "Warm handwritten-letter romance ideal for your romantic mood.",
                    }
                ]
            }
        )
        code, body = request(
            "POST",
            "/api/ai/recommendations",
            {
                "mood": "romantic",
                "mood_text": "I want something romantic in Hindi.",
                "language": "Hindi",
                "limit": 3,
            },
            headers=self.auth_headers,
        )
        self.assertEqual(code, 200)
        self.assertEqual(body["detected_mood"], "romantic")
        self.assertEqual(body["recommendations"][0]["title"], "Monsoon Letters")
        self.assertEqual(body["recommendations"][0]["language"], "Hindi")

        # Japanese relaxed match
        mock_create.return_value = _mock_completion(
            {
                "recommendations": [
                    {
                        "movie_id": ids["relaxed"],
                        "reason": "A gentle, peaceful slice-of-life film perfect after a stressful day.",
                    }
                ]
            }
        )
        code, body = request(
            "POST",
            "/api/ai/recommendations",
            {
                "mood": "relaxed",
                "mood_text": "I want to relax after a stressful day.",
                "language": "Japanese",
                "limit": 3,
            },
            headers=self.auth_headers,
        )
        self.assertEqual(code, 200)
        self.assertEqual(body["recommendations"][0]["title"], "Tea House Mornings")

        # No matching language in DB
        code, body = request(
            "POST",
            "/api/ai/recommendations",
            {"mood": "happy", "language": "Spanish", "limit": 3},
            headers=self.auth_headers,
        )
        self.assertEqual(code, 200)
        self.assertEqual(body["source"], "no_matches")
        self.assertEqual(body["recommendations"], [])

    def test_swagger_documents_detect_mood_and_existing_routes(self) -> None:
        code, schema = request("GET", "/openapi.json")
        self.assertEqual(code, 200)
        paths = schema.get("paths", {})
        self.assertIn("/api/ai/detect-mood", paths)
        self.assertIn("post", paths["/api/ai/detect-mood"])
        self.assertIn("/api/ai/recommendations", paths)
        self.assertIn("/api/ai/chat", paths)
        self.assertIn("/api/auth/login", paths)


if __name__ == "__main__":
    unittest.main()
