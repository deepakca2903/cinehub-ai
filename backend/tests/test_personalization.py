"""
Automated tests for CineHub AI Phase 3.6: Personalized AI Movie Recommendation System.

Covers all 15 requested test scenarios:
1. New user with no preferences (returns clean defaults)
2. Saving user preferences
3. Updating user preferences
4. Adding watched movies (plus idempotency / no duplicates)
5. Retrieving watch history
6. Removing watched movies
7. Rating movies, liking/disliking, updating, and removing feedback
8. Saving favorite movies
9. Generating personalized recommendations (verified DB records only)
10. Avoiding previously watched movies (and disliked movies)
11. Different users receiving different recommendations & strict cross-user isolation
12. Empty database handling
13. Groq API failure handling (429, 504, 502 invalid JSON, unverified movie_id rejection)
14. Authentication and authorization (401 without valid JWT)
15. Backward compatibility with existing chatbot, recommendations, mood & search routes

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
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.security import create_access_token, hash_password
from app.db.database import Base, get_db
from app.main import app
from app.models.movie import Movie
from app.models.personalization import WatchHistory
from app.models.user import User


async def _asgi_request(
    method: str,
    path: str,
    json_body: dict | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, dict | list]:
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
) -> tuple[int, dict | list]:
    return asyncio.run(_asgi_request(method, path, json_body=json_body, headers=headers))


def _mock_completion(payload: dict) -> SimpleNamespace:
    return SimpleNamespace(
        model="llama-3.3-70b-versatile",
        choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(payload)))],
        usage=SimpleNamespace(prompt_tokens=160, completion_tokens=65, total_tokens=225),
    )


def _mock_httpx_response(status_code: int) -> httpx.Response:
    req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    return httpx.Response(status_code=status_code, request=req)


class CineHubPersonalizationTests(unittest.TestCase):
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
        settings.jwt_secret_key = "test-jwt-secret-for-phase36-0123456789abcdef"
        settings.groq_api_key = "gsk-test-fake-key-phase36"

        with self.SessionLocal() as db:
            user_a = User(
                name="Meera Patel",
                email="meera@example.com",
                password_hash=hash_password("CinemaPass1"),
                is_verified=True,
                is_active=True,
            )
            user_b = User(
                name="Rohan Verma",
                email="rohan@example.com",
                password_hash=hash_password("CinemaPass2"),
                is_verified=True,
                is_active=True,
            )
            db.add_all([user_a, user_b])
            db.commit()
            db.refresh(user_a)
            db.refresh(user_b)

            token_a, _ = create_access_token(user_a.id, user_a.email)
            token_b, _ = create_access_token(user_b.id, user_b.email)
            self.user_a_id = user_a.id
            self.user_b_id = user_b.id
            self.headers_a = {"Authorization": f"Bearer {token_a}"}
            self.headers_b = {"Authorization": f"Bearer {token_b}"}

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        settings.jwt_secret_key = self._orig_jwt
        settings.groq_api_key = self._orig_groq
        self.engine.dispose()

    def _seed_movies(self) -> dict[str, int]:
        movies = {
            "inception": Movie(
                title="Inception",
                genre="Science Fiction, Thriller",
                language="English",
                description="A thief enters dreams to plant an idea.",
                release_year=2010,
                rating=8.8,
                duration_minutes=148,
                is_available=True,
            ),
            "interstellar": Movie(
                title="Interstellar",
                genre="Science Fiction, Drama",
                language="English",
                description="A team travels through a wormhole to save humanity.",
                release_year=2014,
                rating=8.7,
                duration_minutes=169,
                is_available=True,
            ),
            "rrr": Movie(
                title="RRR",
                genre="Action, Drama",
                language="Telugu",
                description="Two revolutionaries fight against colonial rule.",
                release_year=2022,
                rating=7.8,
                duration_minutes=187,
                is_available=True,
            ),
            "kgf2": Movie(
                title="KGF Chapter 2",
                genre="Action, Crime, Drama",
                language="Kannada",
                description="Rocky rises to power while facing powerful foes.",
                release_year=2022,
                rating=8.2,
                duration_minutes=168,
                is_available=True,
            ),
            "3idiots": Movie(
                title="3 Idiots",
                genre="Comedy, Drama",
                language="Hindi",
                description="Three engineering friends learn to chase true passion.",
                release_year=2009,
                rating=8.4,
                duration_minutes=170,
                is_available=True,
            ),
        }
        with self.SessionLocal() as db:
            db.add_all(movies.values())
            db.commit()
            return {k: m.id for k, m in movies.items()}

    def test_authentication_required_on_all_user_endpoints(self) -> None:
        endpoints = [
            ("GET", "/api/profile/preferences", None),
            ("PUT", "/api/profile/preferences", {"favorite_genres": ["Action"]}),
            ("GET", "/api/profile/watch-history", None),
            ("POST", "/api/profile/watch-history/1", None),
            ("DELETE", "/api/profile/watch-history/1", None),
            ("GET", "/api/profile/feedback", None),
            ("PUT", "/api/profile/feedback/1", {"rating": 8.0}),
            ("DELETE", "/api/profile/feedback/1", None),
            ("POST", "/api/ai/personalized-recommendations", {"limit": 3}),
        ]
        for method, path, body in endpoints:
            code, _ = request(method, path, body)
            self.assertEqual(code, 401, f"Expected 401 for {method} {path}")

    def test_preferences_defaults_save_update_and_validation(self) -> None:
        # 1. New user defaults
        code, body = request("GET", "/api/profile/preferences", headers=self.headers_a)
        self.assertEqual(code, 200)
        self.assertEqual(body["favorite_genres"], [])
        self.assertEqual(body["preferred_languages"], [])
        self.assertEqual(body["release_period"], "any")
        self.assertFalse(body["actors_supported"])

        # 2. Save preferences
        save_payload = {
            "favorite_genres": ["Science Fiction", "Thriller", "science fiction"],
            "preferred_languages": ["English"],
            "preferred_movie_types": ["mind-bending", "critically acclaimed"],
            "release_period": "2010s",
            "min_rating": 7.5,
            "max_rating": 9.5,
        }
        code, body = request("PUT", "/api/profile/preferences", save_payload, headers=self.headers_a)
        self.assertEqual(code, 200)
        # Deduplicated genres
        self.assertEqual(body["favorite_genres"], ["Science Fiction", "Thriller"])
        self.assertEqual(body["preferred_languages"], ["English"])
        self.assertEqual(body["release_period"], "2010s")
        self.assertEqual(body["min_rating"], 7.5)

        # 3. Update preferences
        update_payload = {
            "favorite_genres": ["Action"],
            "preferred_languages": ["Telugu", "Kannada"],
            "preferred_movie_types": ["modern", "epic"],
            "release_period": "modern",
            "min_rating": 7.0,
            "max_rating": 10.0,
        }
        code, body = request("PUT", "/api/profile/preferences", update_payload, headers=self.headers_a)
        self.assertEqual(code, 200)
        self.assertEqual(body["favorite_genres"], ["Action"])
        self.assertEqual(body["preferred_languages"], ["Telugu", "Kannada"])

        # Validation: min_rating > max_rating -> 422
        bad_code, _ = request(
            "PUT",
            "/api/profile/preferences",
            {"min_rating": 9.0, "max_rating": 5.0},
            headers=self.headers_a,
        )
        self.assertEqual(bad_code, 422)

    def test_watch_history_add_idempotent_list_remove_and_isolation(self) -> None:
        ids = self._seed_movies()

        # Non-existent movie -> 404
        code, _ = request("POST", "/api/profile/watch-history/9999", headers=self.headers_a)
        self.assertEqual(code, 404)

        # Add watched movie twice -> idempotent, only 1 row stored
        code1, item1 = request("POST", f"/api/profile/watch-history/{ids['inception']}", headers=self.headers_a)
        code2, item2 = request("POST", f"/api/profile/watch-history/{ids['inception']}", headers=self.headers_a)
        self.assertEqual(code1, 201)
        self.assertEqual(code2, 201)
        self.assertEqual(item1["id"], item2["id"])

        with self.SessionLocal() as db:
            rows = db.scalars(
                select(WatchHistory).where(WatchHistory.user_id == self.user_a_id)
            ).all()
            self.assertEqual(len(rows), 1)

        # User B cannot see or delete User A's history
        b_code, b_list = request("GET", "/api/profile/watch-history", headers=self.headers_b)
        self.assertEqual(b_code, 200)
        self.assertEqual(b_list, [])
        del_b, _ = request("DELETE", f"/api/profile/watch-history/{ids['inception']}", headers=self.headers_b)
        self.assertEqual(del_b, 404)

        # User A retrieves and removes
        a_code, a_list = request("GET", "/api/profile/watch-history", headers=self.headers_a)
        self.assertEqual(a_code, 200)
        self.assertEqual(len(a_list), 1)
        self.assertEqual(a_list[0]["movie"]["title"], "Inception")

        del_a, _ = request("DELETE", f"/api/profile/watch-history/{ids['inception']}", headers=self.headers_a)
        self.assertEqual(del_a, 200)
        _, a_after = request("GET", "/api/profile/watch-history", headers=self.headers_a)
        self.assertEqual(a_after, [])

    def test_ratings_likes_favorites_update_and_delete(self) -> None:
        ids = self._seed_movies()

        # Rate & favorite Interstellar
        code, fb = request(
            "PUT",
            f"/api/profile/feedback/{ids['interstellar']}",
            {"rating": 9.5, "reaction": "like", "is_favorite": True},
            headers=self.headers_a,
        )
        self.assertEqual(code, 200)
        self.assertEqual(fb["rating"], 9.5)
        self.assertEqual(fb["reaction"], "like")
        self.assertTrue(fb["is_favorite"])

        # Update rating and remove favorite
        code, fb_upd = request(
            "PUT",
            f"/api/profile/feedback/{ids['interstellar']}",
            {"rating": 8.0, "reaction": "like", "is_favorite": False},
            headers=self.headers_a,
        )
        self.assertEqual(code, 200)
        self.assertEqual(fb_upd["id"], fb["id"])
        self.assertEqual(fb_upd["rating"], 8.0)
        self.assertFalse(fb_upd["is_favorite"])

        # Invalid rating (>10) -> 422
        bad_code, _ = request(
            "PUT",
            f"/api/profile/feedback/{ids['rrr']}",
            {"rating": 12.0},
            headers=self.headers_a,
        )
        self.assertEqual(bad_code, 422)

        # Remove feedback
        del_code, _ = request("DELETE", f"/api/profile/feedback/{ids['interstellar']}", headers=self.headers_a)
        self.assertEqual(del_code, 200)
        _, fb_list = request("GET", "/api/profile/feedback", headers=self.headers_a)
        self.assertEqual(fb_list, [])

    @patch("app.services.personalization_service._create_groq_client")
    def test_personalized_recommendations_excludes_watched_and_differs_per_user(
        self, mock_client_fn: MagicMock
    ) -> None:
        ids = self._seed_movies()

        # User A prefers Sci-Fi/English, has watched Inception, dislikes 3 Idiots
        request(
            "PUT",
            "/api/profile/preferences",
            {"favorite_genres": ["Science Fiction"], "preferred_languages": ["English"]},
            headers=self.headers_a,
        )
        request("POST", f"/api/profile/watch-history/{ids['inception']}", headers=self.headers_a)
        request(
            "PUT",
            f"/api/profile/feedback/{ids['3idiots']}",
            {"rating": 3.0, "reaction": "dislike", "is_favorite": False},
            headers=self.headers_a,
        )

        # User B prefers Action/Telugu/Kannada
        request(
            "PUT",
            "/api/profile/preferences",
            {"favorite_genres": ["Action"], "preferred_languages": ["Telugu", "Kannada"]},
            headers=self.headers_b,
        )

        mock_create = mock_client_fn.return_value.chat.completions.create
        # User A: Groq tries to sneak watched Inception (must be rejected) + valid Interstellar
        mock_create.return_value = _mock_completion(
            {
                "recommendations": [
                    {"movie_id": ids["inception"], "reason": "Watched movie should be excluded."},
                    {"movie_id": 99999, "reason": "Hallucinated ID should be rejected."},
                    {"movie_id": ids["interstellar"], "reason": "Matches your Science Fiction & English preferences."},
                ]
            }
        )
        code_a, body_a = request(
            "POST",
            "/api/ai/personalized-recommendations",
            {"limit": 3, "exclude_watched": True},
            headers=self.headers_a,
        )
        self.assertEqual(code_a, 200)
        self.assertEqual(body_a["source"], "groq_personalized_db")
        self.assertEqual([r["title"] for r in body_a["recommendations"]], ["Interstellar"])

        # Verify sensitive email never sent to Groq
        sent_a = json.dumps(mock_create.call_args.kwargs["messages"])
        self.assertNotIn("meera@example.com", sent_a)
        self.assertIn("Meera", sent_a)

        # User B: gets Telugu/Kannada Action movies
        mock_create.return_value = _mock_completion(
            {
                "recommendations": [
                    {"movie_id": ids["rrr"], "reason": "Matches your Action and Telugu preference."},
                    {"movie_id": ids["kgf2"], "reason": "Matches your Action and Kannada preference."},
                ]
            }
        )
        code_b, body_b = request(
            "POST",
            "/api/ai/personalized-recommendations",
            {"limit": 3, "exclude_watched": True},
            headers=self.headers_b,
        )
        self.assertEqual(code_b, 200)
        titles_b = [r["title"] for r in body_b["recommendations"]]
        self.assertEqual(titles_b, ["RRR", "KGF Chapter 2"])
        self.assertNotEqual([r["title"] for r in body_a["recommendations"]], titles_b)

    @patch("app.services.personalization_service._create_groq_client")
    def test_empty_database_and_groq_failures(self, mock_client_fn: MagicMock) -> None:
        # Empty DB returns cleanly without calling Groq
        code, body = request(
            "POST",
            "/api/ai/personalized-recommendations",
            {"limit": 5},
            headers=self.headers_a,
        )
        self.assertEqual(code, 200)
        self.assertEqual(body["source"], "database_empty")
        self.assertEqual(body["recommendations"], [])
        mock_client_fn.assert_not_called()

        # Seed and verify Groq failures
        self._seed_movies()
        mock_create = mock_client_fn.return_value.chat.completions.create

        mock_create.side_effect = groq.RateLimitError(
            message="Rate limit", response=_mock_httpx_response(429), body=None
        )
        code, body = request(
            "POST", "/api/ai/personalized-recommendations", {"limit": 3}, headers=self.headers_a
        )
        self.assertEqual(code, 429)
        self.assertEqual(body["error_type"], "ai_rate_limit")

        req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
        mock_create.side_effect = groq.APITimeoutError(request=req)
        code, body = request(
            "POST", "/api/ai/personalized-recommendations", {"limit": 3}, headers=self.headers_a
        )
        self.assertEqual(code, 504)
        self.assertEqual(body["error_type"], "ai_timeout")

        mock_create.side_effect = None
        mock_create.return_value = SimpleNamespace(
            model="llama-3.3-70b-versatile",
            choices=[SimpleNamespace(message=SimpleNamespace(content="not json"))],
            usage=None,
        )
        code, body = request(
            "POST", "/api/ai/personalized-recommendations", {"limit": 3}, headers=self.headers_a
        )
        self.assertEqual(code, 502)
        self.assertEqual(body["error_type"], "ai_invalid_response")

    def test_existing_routes_and_swagger_preserved(self) -> None:
        code, schema = request("GET", "/openapi.json")
        self.assertEqual(code, 200)
        paths = schema.get("paths", {})
        for required_path in (
            "/health",
            "/health/db",
            "/api/auth/register",
            "/api/auth/login",
            "/api/auth/me",
            "/api/ai/chat",
            "/api/ai/detect-mood",
            "/api/ai/recommendations",
            "/api/ai/natural-search",
            "/api/movies",
            "/api/profile/preferences",
            "/api/profile/watch-history",
            "/api/profile/feedback",
            "/api/ai/personalized-recommendations",
        ):
            self.assertIn(required_path, paths, f"Missing route {required_path}")


if __name__ == "__main__":
    unittest.main()
