"""
End-to-end integration test suite for CineHub AI (Phase 3.7).

Exercises the complete integrated lifecycle across:
- Phase 1: /, /health
- Phase 2: register -> OTP verify -> login -> /api/auth/me
- Phase 3.1: POST /api/ai/chat
- Phase 3.3: POST /api/ai/recommendations
- Phase 3.4: POST /api/ai/detect-mood + mood-driven recommendations
- Phase 3.5: POST /api/ai/natural-search (plus single COUNT query verification)
- Phase 3.6: preferences, watch history, ratings/favorites, personalized recs & user isolation

Uses an isolated in-memory SQLite DB and mocked SMTP/Groq so live MySQL data is never altered.
"""

import asyncio
import json
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.db.database import Base, get_db
from app.main import app
from app.models.movie import Movie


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


def _completion_text(text: str) -> SimpleNamespace:
    return SimpleNamespace(
        model="openai/gpt-oss-120b",
        choices=[SimpleNamespace(message=SimpleNamespace(content=text))],
        usage=SimpleNamespace(prompt_tokens=100, completion_tokens=50, total_tokens=150),
    )


class CineHubEndToEndIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(bind=self.engine)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)

        self.executed_sql: list[str] = []

        @event.listens_for(self.engine, "before_cursor_execute")
        def capture_sql(_conn, _cursor, statement, _params, _context, _many):
            self.executed_sql.append(statement)

        def override_get_db():
            db = self.SessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db

        self._orig_jwt = settings.jwt_secret_key
        self._orig_otp = settings.otp_secret_key
        self._orig_groq = settings.groq_api_key
        settings.jwt_secret_key = "e2e-jwt-secret-key-0123456789abcdef0123456789"
        settings.otp_secret_key = "e2e-otp-secret-key-0123456789abcdef0123456789"
        settings.groq_api_key = "gsk-e2e-fake-key"

        self.captured_otps: dict[str, str] = {}

        def fake_smtp(recipient_email: str, recipient_name: str, otp_code: str, purpose: str) -> None:
            self.captured_otps[recipient_email] = otp_code

        self._smtp_patch = patch("app.routes.auth.send_otp_email", side_effect=fake_smtp)
        self._smtp_patch.start()

        # Seed realistic sample movies mirroring cinehub_ai_db schema
        with self.SessionLocal() as db:
            db.add_all(
                [
                    Movie(title="Inception", genre="Science Fiction, Thriller", language="English", description="Dream heist thriller.", release_year=2010, rating=8.8, duration_minutes=148, is_available=True),
                    Movie(title="Interstellar", genre="Science Fiction, Drama", language="English", description="Space exploration journey to save Earth.", release_year=2014, rating=8.7, duration_minutes=169, is_available=True),
                    Movie(title="RRR", genre="Action, Drama", language="Telugu", description="Epic action story of friendship and revolt.", release_year=2022, rating=7.8, duration_minutes=187, is_available=True),
                    Movie(title="3 Idiots", genre="Comedy, Drama", language="Hindi", description="Heartwarming college comedy about chasing passion.", release_year=2009, rating=8.4, duration_minutes=170, is_available=True),
                ]
            )
            db.commit()

    def tearDown(self) -> None:
        self._smtp_patch.stop()
        app.dependency_overrides.clear()
        settings.jwt_secret_key = self._orig_jwt
        settings.otp_secret_key = self._orig_otp
        settings.groq_api_key = self._orig_groq
        self.engine.dispose()

    def _register_and_login(self, name: str, email: str, password: str) -> dict[str, str]:
        code, _ = request("POST", "/api/auth/register", {"name": name, "email": email, "password": password})
        self.assertEqual(code, 201)
        code, _ = request("POST", "/api/auth/verify-email", {"email": email, "otp": self.captured_otps[email]})
        self.assertEqual(code, 200)
        code, body = request("POST", "/api/auth/login", {"email": email, "password": password})
        self.assertEqual(code, 200)
        return {"Authorization": f"Bearer {body['access_token']}"}

    @patch("app.services.ai_service.Groq")
    def test_full_cross_phase_user_journey_and_isolation(self, mock_groq_cls: MagicMock) -> None:
        # Phase 1 health check
        self.assertEqual(request("GET", "/")[0], 200)
        self.assertEqual(request("GET", "/health")[0], 200)

        # Phase 2 register, OTP verify, login for two distinct users
        headers_a = self._register_and_login("Ananya Rao", "ananya@example.com", "CinemaPass1")
        headers_b = self._register_and_login("Vikram Das", "vikram@example.com", "CinemaPass2")

        me_code, me_a = request("GET", "/api/auth/me", headers=headers_a)
        self.assertEqual(me_code, 200)
        self.assertEqual(me_a["email"], "ananya@example.com")

        # Catalog read
        movies_code, movies = request("GET", "/api/movies")
        self.assertEqual(movies_code, 200)
        self.assertEqual(len(movies), 4)
        id_by_title = {m["title"]: m["id"] for m in movies}

        mock_create = mock_groq_cls.return_value.chat.completions.create

        # Phase 3.1 AI Chat
        mock_create.return_value = _completion_text("Inception ends on an ambiguous spinning top.")
        chat_code, chat_body = request("POST", "/api/ai/chat", {"message": "Explain Inception ending"})
        self.assertEqual(chat_code, 200)
        self.assertIn("Inception", chat_body["reply"])

        # Phase 3.3 Smart recommendations
        mock_create.return_value = _completion_text(
            json.dumps({"recommendations": [{"movie_id": id_by_title["Interstellar"], "reason": "Sci-fi journey."}]})
        )
        smart_code, smart_body = request(
            "POST",
            "/api/ai/recommendations",
            {"mood": "adventurous", "genre": "science fiction", "language": "English", "limit": 2},
            headers=headers_a,
        )
        self.assertEqual(smart_code, 200)
        self.assertEqual(smart_body["recommendations"][0]["title"], "Interstellar")

        # Phase 3.4 Mood detection
        mock_create.return_value = _completion_text(
            json.dumps({
                "detected_mood": "happy",
                "secondary_mood": "motivational",
                "suggested_genres": ["comedy", "drama"],
                "confidence": "high",
                "summary": "Upbeat and inspiring mood detected.",
            })
        )
        mood_code, mood_body = request(
            "POST",
            "/api/ai/detect-mood",
            {"mood_text": "I feel happy and want something inspiring!"},
            headers=headers_a,
        )
        self.assertEqual(mood_code, 200)
        self.assertEqual(mood_body["detected_mood"], "happy")

        # Phase 3.5 Natural-language search + confirm no duplicate COUNT(*) query
        self.executed_sql.clear()
        mock_create.return_value = _completion_text(
            json.dumps({
                "genre": "action",
                "language": "Telugu",
                "year_from": 2021,
                "min_rating": 7.5,
                "sort_by": "rating_desc",
                "interpretation": "Telugu action movies from 2021+.",
            })
        )
        search_code, search_body = request(
            "POST",
            "/api/ai/natural-search",
            {"query": "Find Telugu action movies released after 2020"},
            headers=headers_a,
        )
        self.assertEqual(search_code, 200)
        self.assertEqual([r["title"] for r in search_body["results"]], ["RRR"])
        count_queries = [q for q in self.executed_sql if "count(" in q.lower()]
        self.assertEqual(len(count_queries), 1, f"Expected 1 COUNT query, got {len(count_queries)}")

        # Phase 3.6 Preferences, watch history, feedback & personalized recommendations
        self.assertEqual(
            request(
                "PUT",
                "/api/profile/preferences",
                {"favorite_genres": ["Science Fiction"], "preferred_languages": ["English"]},
                headers=headers_a,
            )[0],
            200,
        )
        self.assertEqual(
            request("POST", f"/api/profile/watch-history/{id_by_title['Inception']}", headers=headers_a)[0],
            201,
        )
        self.assertEqual(
            request(
                "PUT",
                f"/api/profile/feedback/{id_by_title['Interstellar']}",
                {"rating": 9.5, "reaction": "like", "is_favorite": True},
                headers=headers_a,
            )[0],
            200,
        )

        # User B must not see User A's data
        self.assertEqual(request("GET", "/api/profile/watch-history", headers=headers_b)[1], [])
        self.assertEqual(request("GET", "/api/profile/feedback", headers=headers_b)[1], [])
        self.assertEqual(
            request("GET", "/api/profile/preferences", headers=headers_b)[1]["favorite_genres"],
            [],
        )

        mock_create.return_value = _completion_text(
            json.dumps({
                "recommendations": [
                    {"movie_id": id_by_title["Interstellar"], "reason": "Top sci-fi match for your taste profile."}
                ]
            })
        )
        pers_code, pers_body = request(
            "POST",
            "/api/ai/personalized-recommendations",
            {"limit": 3, "exclude_watched": True},
            headers=headers_a,
        )
        self.assertEqual(pers_code, 200)
        self.assertEqual([r["title"] for r in pers_body["recommendations"]], ["Interstellar"])


if __name__ == "__main__":
    unittest.main()
