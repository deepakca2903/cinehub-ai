"""
Automated tests for CineHub AI Phase 3.5: Natural-Language AI Movie Search.

Covers all 14 requested scenarios:
1. Telugu action movie search
2. Kannada thriller movie search
3. Hindi romantic movie search
4. English science-fiction movie search
5. Rating-based search
6. Release-year search
7. Duration-based search
8. Combined filters
9. Similar movie search (reference found & not found)
10. Empty input & invalid queries (422)
11. SQL injection safety (parameterized ORM queries)
12. No matching movies & empty database
13. Groq API failure (429, 504, 502)
14. Database connection failure (503)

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
from sqlalchemy.exc import OperationalError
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


def _mock_filter_completion(filters: dict) -> SimpleNamespace:
    return SimpleNamespace(
        model="llama-3.3-70b-versatile",
        choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(filters)))],
        usage=SimpleNamespace(prompt_tokens=140, completion_tokens=55, total_tokens=195),
    )


def _mock_httpx_response(status_code: int) -> httpx.Response:
    req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    return httpx.Response(status_code=status_code, request=req)


class CineHubNaturalSearchTests(unittest.TestCase):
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
        settings.jwt_secret_key = "test-jwt-secret-for-search-tests-0123456789abcdef"
        settings.groq_api_key = "gsk-test-fake-key-for-search"

        with self.SessionLocal() as db:
            user = User(
                name="Kiran Reddy",
                email="kiran@example.com",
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
        self.engine.dispose()

    def _seed_catalog(self) -> None:
        catalog = [
            Movie(
                title="Deccan Storm",
                genre="Action",
                language="Telugu",
                description="An explosive hero rises to fight corruption in Hyderabad.",
                release_year=2023,
                rating=8.4,
                duration_minutes=155,
                is_available=True,
            ),
            Movie(
                title="Old Frontier",
                genre="Action",
                language="Telugu",
                description="Classic action drama from an earlier decade.",
                release_year=2018,
                rating=7.2,
                duration_minutes=140,
                is_available=True,
            ),
            Movie(
                title="Bengaluru Shadows",
                genre="Thriller",
                language="Kannada",
                description="A detective chases a serial mastermind through misty nights.",
                release_year=2022,
                rating=8.1,
                duration_minutes=132,
                is_available=True,
            ),
            Movie(
                title="Monsoon Hearts",
                genre="Romance, Drama",
                language="Hindi",
                description="Two musicians find love and inspiration in Mumbai.",
                release_year=2024,
                rating=8.5,
                duration_minutes=128,
                is_available=True,
            ),
            Movie(
                title="Inception",
                genre="Science Fiction, Thriller",
                language="English",
                description="A thief enters dreams to plant an idea inside a target's mind.",
                release_year=2010,
                rating=8.8,
                duration_minutes=148,
                is_available=True,
            ),
            Movie(
                title="Quantum Echo",
                genre="Science Fiction, Thriller",
                language="English",
                description="A physicist races across timelines to prevent collapse.",
                release_year=2025,
                rating=8.2,
                duration_minutes=118,
                is_available=True,
            ),
            Movie(
                title="Quick Laughs",
                genre="Comedy",
                language="English",
                description="A crisp feel-good comedy about chasing big success.",
                release_year=2021,
                rating=7.6,
                duration_minutes=98,
                is_available=True,
            ),
            Movie(
                title="Unavailable Flick",
                genre="Action",
                language="Telugu",
                description="Must never appear in results.",
                release_year=2024,
                rating=9.5,
                duration_minutes=120,
                is_available=False,
            ),
        ]
        with self.SessionLocal() as db:
            db.add_all(catalog)
            db.commit()

    def test_requires_authentication(self) -> None:
        code, _ = request("POST", "/api/ai/natural-search", {"query": "Telugu action movies"})
        self.assertEqual(code, 401)

    def test_empty_and_invalid_queries_rejected(self) -> None:
        for payload in [{}, {"query": ""}, {"query": "  "}, {"query": "ab"}, {"query": "x" * 501}, {"query": "valid query", "limit": 0}]:
            code, body = request("POST", "/api/ai/natural-search", payload, headers=self.auth_headers)
            self.assertEqual(code, 422, f"Expected 422 for payload={payload}")
            self.assertEqual(body["error_type"], "validation_error")

    @patch("app.services.search_service._create_groq_client")
    def test_multilingual_genre_and_combined_searches(self, mock_client_fn: MagicMock) -> None:
        self._seed_catalog()
        mock_create = mock_client_fn.return_value.chat.completions.create

        # 1. Telugu action after 2020 + high rating (combined filters)
        mock_create.return_value = _mock_filter_completion(
            {
                "genre": "action",
                "language": "Telugu",
                "year_from": 2021,
                "min_rating": 7.5,
                "sort_by": "rating_desc",
                "interpretation": "Searching for highly rated Telugu action movies released after 2020.",
            }
        )
        code, body = request(
            "POST",
            "/api/ai/natural-search",
            {"query": "Find Telugu action movies released after 2020."},
            headers=self.auth_headers,
        )
        self.assertEqual(code, 200)
        self.assertEqual(body["source"], "db_matched")
        self.assertEqual([m["title"] for m in body["results"]], ["Deccan Storm"])
        self.assertEqual(body["filters"]["language"], "Telugu")
        self.assertEqual(body["filters"]["year_from"], 2021)

        # 2. Kannada thriller
        mock_create.return_value = _mock_filter_completion(
            {"genre": "thriller", "language": "Kannada", "interpretation": "Kannada thriller films."}
        )
        code, body = request(
            "POST",
            "/api/ai/natural-search",
            {"query": "Find Kannada thriller movies."},
            headers=self.auth_headers,
        )
        self.assertEqual(code, 200)
        self.assertEqual([m["title"] for m in body["results"]], ["Bengaluru Shadows"])

        # 3. Hindi romantic > 8
        mock_create.return_value = _mock_filter_completion(
            {"genre": "romance", "language": "Hindi", "min_rating": 8.0, "interpretation": "Romantic Hindi movies rated 8+."}
        )
        code, body = request(
            "POST",
            "/api/ai/natural-search",
            {"query": "Show romantic Hindi movies with ratings above 8."},
            headers=self.auth_headers,
        )
        self.assertEqual(code, 200)
        self.assertEqual([m["title"] for m in body["results"]], ["Monsoon Hearts"])

        # 4. English science-fiction
        mock_create.return_value = _mock_filter_completion(
            {"genre": "sci-fi", "language": "English", "sort_by": "rating_desc", "interpretation": "English science fiction films."}
        )
        code, body = request(
            "POST",
            "/api/ai/natural-search",
            {"query": "Find English science-fiction movies."},
            headers=self.auth_headers,
        )
        self.assertEqual(code, 200)
        self.assertEqual(body["filters"]["genre"], "science fiction")
        self.assertEqual({m["title"] for m in body["results"]}, {"Inception", "Quantum Echo"})

    @patch("app.services.search_service._create_groq_client")
    def test_duration_rating_and_keyword_filters(self, mock_client_fn: MagicMock) -> None:
        self._seed_catalog()
        mock_create = mock_client_fn.return_value.chat.completions.create

        # Duration < 120 mins comedy
        mock_create.return_value = _mock_filter_completion(
            {"genre": "comedy", "max_duration_minutes": 120, "sort_by": "duration_asc", "interpretation": "Comedies under 120 minutes."}
        )
        code, body = request(
            "POST",
            "/api/ai/natural-search",
            {"query": "Show comedy movies shorter than 120 minutes."},
            headers=self.auth_headers,
        )
        self.assertEqual(code, 200)
        self.assertEqual([m["title"] for m in body["results"]], ["Quick Laughs"])

        # Rating range > 8.4
        mock_create.return_value = _mock_filter_completion(
            {"min_rating": 8.4, "sort_by": "rating_desc", "interpretation": "Movies rated 8.4 or higher."}
        )
        code, body = request(
            "POST",
            "/api/ai/natural-search",
            {"query": "Find movies rated above 8.4"},
            headers=self.auth_headers,
        )
        self.assertEqual(code, 200)
        self.assertTrue(all(m["rating"] >= 8.4 for m in body["results"]))
        self.assertEqual(body["results"][0]["title"], "Inception")

        # Keyword search ("success")
        mock_create.return_value = _mock_filter_completion(
            {"keywords": ["success"], "interpretation": "Movies about success."}
        )
        code, body = request(
            "POST",
            "/api/ai/natural-search",
            {"query": "Find inspiring movies about success."},
            headers=self.auth_headers,
        )
        self.assertEqual(code, 200)
        self.assertEqual([m["title"] for m in body["results"]], ["Quick Laughs"])

    @patch("app.services.search_service._create_groq_client")
    def test_similar_movie_search_found_and_missing(self, mock_client_fn: MagicMock) -> None:
        self._seed_catalog()
        mock_create = mock_client_fn.return_value.chat.completions.create

        # Inception exists in test DB -> returns Quantum Echo (excludes Inception itself)
        mock_create.return_value = _mock_filter_completion(
            {"similar_to": "Inception", "interpretation": "Movies similar to Inception."}
        )
        code, body = request(
            "POST",
            "/api/ai/natural-search",
            {"query": "Show movies similar to Inception."},
            headers=self.auth_headers,
        )
        self.assertEqual(code, 200)
        titles = [m["title"] for m in body["results"]]
        self.assertIn("Quantum Echo", titles)
        self.assertNotIn("Inception", titles)

        # Reference movie not in DB -> honest empty response
        mock_create.return_value = _mock_filter_completion(
            {"similar_to": "Nonexistent Movie XYZ", "interpretation": "Movies similar to Nonexistent Movie XYZ."}
        )
        code, body = request(
            "POST",
            "/api/ai/natural-search",
            {"query": "Show movies similar to Nonexistent Movie XYZ."},
            headers=self.auth_headers,
        )
        self.assertEqual(code, 200)
        self.assertEqual(body["source"], "no_matches")
        self.assertEqual(body["results"], [])

    @patch("app.services.search_service._create_groq_client")
    def test_empty_db_no_matches_and_sql_injection_safety(self, mock_client_fn: MagicMock) -> None:
        mock_create = mock_client_fn.return_value.chat.completions.create
        mock_create.return_value = _mock_filter_completion(
            {"language": "Telugu", "genre": "action", "interpretation": "Telugu action."}
        )
        code, body = request(
            "POST",
            "/api/ai/natural-search",
            {"query": "Find Telugu action movies."},
            headers=self.auth_headers,
        )
        self.assertEqual(code, 200)
        self.assertEqual(body["source"], "database_empty")
        self.assertEqual(body["results"], [])

        # Seed and verify SQL injection string cannot break query or return unauthorized rows
        self._seed_catalog()
        mock_create.return_value = _mock_filter_completion(
            {"title": "' OR 1=1; --", "interpretation": "Literal title search."}
        )
        code, body = request(
            "POST",
            "/api/ai/natural-search",
            {"query": "' OR 1=1; DROP TABLE movies; --"},
            headers=self.auth_headers,
        )
        self.assertEqual(code, 200)
        self.assertEqual(body["source"], "no_matches")
        self.assertEqual(body["results"], [])

    @patch("app.services.search_service._create_groq_client")
    def test_groq_errors_handled_cleanly(self, mock_client_fn: MagicMock) -> None:
        self._seed_catalog()
        mock_create = mock_client_fn.return_value.chat.completions.create

        mock_create.side_effect = groq.RateLimitError(
            message="Rate limit", response=_mock_httpx_response(429), body=None
        )
        code, body = request(
            "POST", "/api/ai/natural-search", {"query": "Telugu movies"}, headers=self.auth_headers
        )
        self.assertEqual(code, 429)
        self.assertEqual(body["error_type"], "ai_rate_limit")

        req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
        mock_create.side_effect = groq.APITimeoutError(request=req)
        code, body = request(
            "POST", "/api/ai/natural-search", {"query": "Telugu movies"}, headers=self.auth_headers
        )
        self.assertEqual(code, 504)
        self.assertEqual(body["error_type"], "ai_timeout")

        mock_create.side_effect = None
        mock_create.return_value = SimpleNamespace(
            model="llama-3.3-70b-versatile",
            choices=[SimpleNamespace(message=SimpleNamespace(content="SELECT * FROM movies"))],
            usage=None,
        )
        code, body = request(
            "POST", "/api/ai/natural-search", {"query": "Telugu movies"}, headers=self.auth_headers
        )
        self.assertEqual(code, 502)
        self.assertEqual(body["error_type"], "ai_invalid_response")

    def test_database_connection_error_returns_503(self) -> None:
        broken_db = MagicMock()
        broken_db.scalar.side_effect = OperationalError("SELECT 1", {}, Exception("Connection lost"))

        def override_broken():
            yield broken_db

        app.dependency_overrides[get_db] = override_broken
        code, body = request(
            "POST", "/api/ai/natural-search", {"query": "Find action movies"}, headers=self.auth_headers
        )
        self.assertEqual(code, 503)
        self.assertEqual(body["error_type"], "database_error")

    def test_swagger_documents_natural_search_and_existing_routes(self) -> None:
        code, schema = request("GET", "/openapi.json")
        self.assertEqual(code, 200)
        paths = schema.get("paths", {})
        self.assertIn("/api/ai/natural-search", paths)
        self.assertIn("post", paths["/api/ai/natural-search"])
        self.assertIn("/api/ai/detect-mood", paths)
        self.assertIn("/api/ai/recommendations", paths)
        self.assertIn("/api/ai/chat", paths)
        self.assertIn("/api/auth/login", paths)


if __name__ == "__main__":
    unittest.main()
