"""Phase 5 review sentiment tests with mocked Groq output and SQLite."""
import asyncio
from datetime import timedelta
import json
import unittest
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.security import create_access_token
from app.db.database import Base, get_db
from app.main import app
from app.models.movie import Movie
from app.models.review import MovieReview, MovieReviewSummary
from app.models.user import User, utcnow_naive


async def _request(method: str, path: str, body: dict | None = None, token: str | None = None):
    content = json.dumps(body).encode() if body is not None else b""
    headers = [(b"content-type", b"application/json")]
    if token:
        headers.append((b"authorization", f"Bearer {token}".encode()))
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": method,
             "scheme": "http", "path": path, "raw_path": path.encode(), "query_string": b"",
             "headers": headers, "server": ("testserver", 80)}
    sent, status_code, chunks = False, 500, []

    async def receive():
        nonlocal sent
        if not sent:
            sent = True
            return {"type": "http.request", "body": content, "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message):
        nonlocal status_code
        if message["type"] == "http.response.start": status_code = message["status"]
        elif message["type"] == "http.response.body": chunks.append(message.get("body", b""))

    await app(scope, receive, send)
    raw = b"".join(chunks).decode()
    return status_code, json.loads(raw) if raw else {}


def request(method: str, path: str, body: dict | None = None, token: str | None = None):
    return asyncio.run(_request(method, path, body, token))


class CineHubReviewTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        Base.metadata.create_all(bind=self.engine)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)

        def override_get_db():
            db = self.SessionLocal()
            try: yield db
            finally: db.close()

        app.dependency_overrides[get_db] = override_get_db
        self.old_secret = settings.jwt_secret_key
        settings.jwt_secret_key = "test-only-jwt-secret-key-for-review-tests-0123456789"
        with self.SessionLocal() as db:
            user = User(name="Review Fan", email="review@example.test", password_hash="unused", is_verified=True, is_active=True)
            movie = Movie(title="Review Test Film", is_available=True)
            db.add_all([user, movie]); db.commit()
            self.user_id, self.movie_id = user.id, movie.id
        self.token = create_access_token(self.user_id, "review@example.test")[0]

    def tearDown(self):
        app.dependency_overrides.clear()
        settings.jwt_secret_key = self.old_secret
        self.engine.dispose()

    @patch("app.services.review_service.generate_movie_assistant_reply")
    def test_review_is_analyzed_saved_and_can_be_updated(self, mocked_ai):
        mocked_ai.return_value = {"reply": '{"sentiment":"positive","summary":"Strong performances and a moving story."}'}
        code, result = request("POST", f"/api/movies/{self.movie_id}/reviews", {"review_text": "A wonderful movie with a moving ending."}, self.token)
        self.assertEqual(code, 201)
        self.assertEqual(result["review"]["sentiment"], "positive")
        self.assertTrue(result["review"]["is_mine"])
        request("POST", f"/api/movies/{self.movie_id}/reviews", {"review_text": "A slow movie, but the acting was excellent."}, self.token)
        with self.SessionLocal() as db:
            self.assertEqual(db.query(MovieReview).filter_by(user_id=self.user_id, movie_id=self.movie_id).count(), 1)

    def test_review_requires_authentication(self):
        code, _ = request("POST", f"/api/movies/{self.movie_id}/reviews", {"review_text": "A thoughtful movie."})
        self.assertEqual(code, 401)

    def test_review_validation_rejects_short_text(self):
        code, _ = request("POST", f"/api/movies/{self.movie_id}/reviews", {"review_text": "bad"}, self.token)
        self.assertEqual(code, 422)

    def test_audience_summary_and_sentiment_counts(self):
        with self.SessionLocal() as db:
            db.add(MovieReview(user_id=self.user_id, movie_id=self.movie_id, review_text="Loved it!", sentiment="positive", sentiment_summary="Loved it.", created_at=utcnow_naive() - timedelta(seconds=1)))
            db.add(MovieReviewSummary(movie_id=self.movie_id, summary="Viewers praised the film. Overall response is positive."))
            db.commit()
        code, result = request("GET", f"/api/movies/{self.movie_id}/reviews")
        self.assertEqual(code, 200)
        self.assertEqual(result["sentiment_counts"]["positive"], 1)
        self.assertIn("Overall response", result["audience_summary"])


if __name__ == "__main__":
    unittest.main()
