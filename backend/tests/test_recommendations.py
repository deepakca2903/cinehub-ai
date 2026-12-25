"""
Automated tests for CineHub AI Phase 3.3 Personalized AI Movie Recommendations.

Uses:
- Python's built-in unittest
- Isolated in-memory SQLite DB via SQLAlchemy dependency override
- Mocked Groq SDK responses & error types
- Real JWT auth dependency (tests both authenticated and unauthenticated access)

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
        usage=SimpleNamespace(prompt_tokens=150, completion_tokens=60, total_tokens=210),
    )


def _mock_httpx_response(status_code: int) -> httpx.Response:
    req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    return httpx.Response(status_code=status_code, request=req)


class CineHubRecommendationTests(unittest.TestCase):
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
        settings.jwt_secret_key = "test-jwt-secret-for-recommendations-0123456789abcdef"
        settings.groq_api_key = "gsk-test-fake-key-for-recs"
        settings.groq_model = "llama-3.3-70b-versatile"

        with self.SessionLocal() as db:
            user = User(
                name="Priya Sharma",
                email="priya@example.com",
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

    def _seed_test_movies(self) -> list[int]:
        movies = [
            Movie(
                title="Starward Odyssey",
                genre="Science Fiction, Adventure",
                language="English",
                description="An expedition mission crosses a distant galaxy to save Earth.",
                release_year=2025,
                rating=8.6,
                duration_minutes=142,
                is_available=True,
            ),
            Movie(
                title="Laughing Out Loud",
                genre="Comedy",
                language="English",
                description="Two awkward roommates throw an unforgettable weekend party.",
                release_year=2024,
                rating=7.4,
                duration_minutes=104,
                is_available=True,
            ),
            Movie(
                title="Silent Cipher",
                genre="Thriller",
                language="Hindi",
                description="A tense investigation uncovers a hidden twist behind a secret code.",
                release_year=2025,
                rating=8.1,
                duration_minutes=126,
                is_available=True,
            ),
            Movie(
                title="Incomplete Entry",
                genre=None,
                language="English",
                description=None,
                release_year=None,
                rating=None,
                duration_minutes=None,
                is_available=True,
            ),
            Movie(
                title="Hidden Movie",
                genre="Science Fiction",
                language="English",
                description="Should never be recommended because is_available=False.",
                release_year=2023,
                rating=9.0,
                duration_minutes=110,
                is_available=False,
            ),
        ]
        with self.SessionLocal() as db:
            db.add_all(movies)
            db.commit()
            return [m.id for m in movies]

    def test_requires_authentication(self) -> None:
        code, body = request(
            "POST",
            "/api/ai/recommendations",
            {"mood": "adventurous", "genre": "science fiction", "limit": 3},
        )
        self.assertEqual(code, 401)
        self.assertEqual(body["status"], "error")

    @patch("app.services.recommendation_service._create_groq_client")
    def test_empty_database_handled_without_calling_groq(self, mock_client_fn: MagicMock) -> None:
        code, body = request(
            "POST",
            "/api/ai/recommendations",
            {"mood": "adventurous", "genre": "science fiction", "language": "English", "limit": 5},
            headers=self.auth_headers,
        )
        self.assertEqual(code, 200)
        self.assertEqual(body["source"], "database_empty")
        self.assertEqual(body["recommendations"], [])
        self.assertEqual(body["total_candidates"], 0)
        mock_client_fn.assert_not_called()

    @patch("app.services.recommendation_service._create_groq_client")
    def test_valid_db_recommendations_and_rejects_hallucinated_ids(
        self, mock_client_fn: MagicMock
    ) -> None:
        ids = self._seed_test_movies()
        scifi_id = ids[0]

        mock_client = mock_client_fn.return_value
        # Groq returns one valid ID, one hallucinated ID (99999), and one duplicate
        mock_client.chat.completions.create.return_value = _mock_completion(
            {
                "recommendations": [
                    {
                        "movie_id": 99999,
                        "reason": "Hallucinated movie that must be discarded.",
                    },
                    {
                        "movie_id": scifi_id,
                        "reason": "Matches your adventurous science fiction mood with an epic galaxy mission.",
                    },
                    {
                        "movie_id": scifi_id,
                        "reason": "Duplicate entry that must be ignored.",
                    },
                ]
            }
        )

        code, body = request(
            "POST",
            "/api/ai/recommendations",
            {"mood": "adventurous", "genre": "sci-fi", "language": "English", "limit": 5},
            headers=self.auth_headers,
        )

        self.assertEqual(code, 200)
        self.assertEqual(body["source"], "groq_grounded_db")
        self.assertEqual(len(body["recommendations"]), 1)
        rec = body["recommendations"][0]
        self.assertEqual(rec["id"], scifi_id)
        self.assertEqual(rec["title"], "Starward Odyssey")
        self.assertEqual(rec["rating"], 8.6)
        self.assertEqual(body["preferences_applied"]["genre"], "science fiction")

        # Verify sensitive fields like email are never sent to Groq
        sent_messages = mock_client.chat.completions.create.call_args.kwargs["messages"]
        serialized = json.dumps(sent_messages)
        self.assertNotIn("priya@example.com", serialized)
        self.assertIn("Priya", serialized)
        # Verify unavailable movie was excluded from candidates
        self.assertNotIn("Hidden Movie", serialized)

    @patch("app.services.recommendation_service._create_groq_client")
    def test_no_matching_movies_returns_empty_gracefully(self, mock_client_fn: MagicMock) -> None:
        self._seed_test_movies()
        code, body = request(
            "POST",
            "/api/ai/recommendations",
            {"genre": "horror", "language": "English", "limit": 3},
            headers=self.auth_headers,
        )
        self.assertEqual(code, 200)
        self.assertEqual(body["source"], "no_matches")
        self.assertEqual(body["recommendations"], [])
        mock_client_fn.assert_not_called()

    @patch("app.services.recommendation_service._create_groq_client")
    def test_handles_missing_movie_metadata_and_mood_only(self, mock_client_fn: MagicMock) -> None:
        ids = self._seed_test_movies()
        incomplete_id = ids[3]
        mock_client_fn.return_value.chat.completions.create.return_value = _mock_completion(
            {
                "recommendations": [
                    {
                        "movie_id": incomplete_id,
                        "reason": "Included from the catalog despite minimal metadata.",
                    }
                ]
            }
        )

        code, body = request(
            "POST",
            "/api/ai/recommendations",
            {"mood": "relaxed", "limit": 3},
            headers=self.auth_headers,
        )
        self.assertEqual(code, 200)
        rec = body["recommendations"][0]
        self.assertEqual(rec["id"], incomplete_id)
        self.assertIsNone(rec["genre"])
        self.assertIsNone(rec["description"])
        self.assertIsNone(rec["rating"])

    @patch("app.services.recommendation_service._create_groq_client")
    def test_genre_filtering_produces_distinct_candidate_sets(self, mock_client_fn: MagicMock) -> None:
        ids = self._seed_test_movies()
        comedy_id = ids[1]
        thriller_id = ids[2]

        mock_client = mock_client_fn.return_value
        mock_client.chat.completions.create.side_effect = [
            _mock_completion({"recommendations": [{"movie_id": comedy_id, "reason": "Great happy comedy."}]}),
            _mock_completion({"recommendations": [{"movie_id": thriller_id, "reason": "Great tense thriller."}]}),
        ]

        c_code, c_body = request(
            "POST",
            "/api/ai/recommendations",
            {"mood": "happy", "genre": "comedy", "language": "English", "limit": 3},
            headers=self.auth_headers,
        )
        t_code, t_body = request(
            "POST",
            "/api/ai/recommendations",
            {"mood": "suspenseful", "genre": "thriller", "language": "Hindi", "limit": 3},
            headers=self.auth_headers,
        )

        self.assertEqual(c_code, 200)
        self.assertEqual(t_code, 200)
        self.assertEqual(c_body["recommendations"][0]["title"], "Laughing Out Loud")
        self.assertEqual(t_body["recommendations"][0]["title"], "Silent Cipher")

    def test_invalid_preferences_rejected_with_422(self) -> None:
        for payload in [
            {"mood": "angry"},
            {"genre": "documentary"},
            {"limit": 0},
            {"limit": 25},
        ]:
            code, body = request(
                "POST",
                "/api/ai/recommendations",
                payload,
                headers=self.auth_headers,
            )
            self.assertEqual(code, 422, f"Expected 422 for payload={payload}")
            self.assertEqual(body["error_type"], "validation_error")

    @patch("app.services.recommendation_service._create_groq_client")
    def test_groq_errors_handled_cleanly(self, mock_client_fn: MagicMock) -> None:
        self._seed_test_movies()
        mock_create = mock_client_fn.return_value.chat.completions.create

        # Rate limit -> 429
        mock_create.side_effect = groq.RateLimitError(
            message="Rate limit hit",
            response=_mock_httpx_response(429),
            body=None,
        )
        code, body = request(
            "POST", "/api/ai/recommendations", {"mood": "happy"}, headers=self.auth_headers
        )
        self.assertEqual(code, 429)
        self.assertEqual(body["error_type"], "ai_rate_limit")

        # Timeout -> 504
        req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
        mock_create.side_effect = groq.APITimeoutError(request=req)
        code, body = request(
            "POST", "/api/ai/recommendations", {"mood": "happy"}, headers=self.auth_headers
        )
        self.assertEqual(code, 504)
        self.assertEqual(body["error_type"], "ai_timeout")

        # Malformed JSON -> 502
        mock_create.side_effect = None
        mock_create.return_value = SimpleNamespace(
            model="llama-3.3-70b-versatile",
            choices=[SimpleNamespace(message=SimpleNamespace(content="not valid json"))],
            usage=None,
        )
        code, body = request(
            "POST", "/api/ai/recommendations", {"mood": "happy"}, headers=self.auth_headers
        )
        self.assertEqual(code, 502)
        self.assertEqual(body["error_type"], "ai_invalid_response")

    def test_swagger_documents_recommendations_endpoint(self) -> None:
        code, schema = request("GET", "/openapi.json")
        self.assertEqual(code, 200)
        paths = schema.get("paths", {})
        self.assertIn("/api/ai/recommendations", paths)
        self.assertIn("post", paths["/api/ai/recommendations"])
        self.assertIn("/api/ai/chat", paths)


if __name__ == "__main__":
    unittest.main()
