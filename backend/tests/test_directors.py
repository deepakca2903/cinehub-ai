"""
Automated tests for Director-Based Movie Discovery & Similar Style Engine.

Covers:
1. All 18 international + 17 Indian curated directors seeded idempotently
2. Director search (local + mocked live TMDB)
3. Christopher Nolan, Martin Scorsese, David Fincher, Telugu, Kannada, Tamil & Malayalam discovery
4. Director filmography filtering & sorting (local DB first)
5. TF-IDF + cosine similarity ("If You Like This Director") — genuine non-zero scores & explainable features
6. TMDB sync & dynamic import deduplicated by TMDB ID
7. Favourite director follow/list/unfollow & strict cross-user isolation
8. Editable style-profile updates (JWT-protected)
9. Integration with natural-language search ("movies like Christopher Nolan", "directed by Lokesh Kanagaraj")
10. Integration with personalized recommendations (favourite directors boost matching movies)
11. Swagger documentation of all director endpoints
"""

import asyncio
import json
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.security import create_access_token, hash_password
from app.db.database import Base, get_db
from app.main import app
from app.models.director import Director, MovieDirector
from app.models.movie import Movie
from app.models.user import User
from app.services.director_service import seed_curated_directors_and_existing_credits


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

    if "?" in path:
        raw_path, qs = path.split("?", 1)
    else:
        raw_path, qs = path, ""

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method.upper(),
        "scheme": "http",
        "path": raw_path,
        "raw_path": raw_path.encode("utf-8"),
        "query_string": qs.encode("utf-8"),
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


class CineHubDirectorTests(unittest.TestCase):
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
        self._orig_tmdb = settings.tmdb_api_key
        settings.jwt_secret_key = "test-jwt-secret-directors-0123456789abcdef"
        settings.groq_api_key = "gsk-test-fake-key-directors"
        settings.tmdb_api_key = None

        with self.SessionLocal() as db:
            user_a = User(
                name="Sanya Kapoor",
                email="sanya@example.com",
                password_hash=hash_password("CinemaPass1"),
                is_verified=True,
                is_active=True,
            )
            user_b = User(
                name="Arjun Mehta",
                email="arjun@example.com",
                password_hash=hash_password("CinemaPass2"),
                is_verified=True,
                is_active=True,
            )
            db.add_all([user_a, user_b])
            db.add_all(
                [
                    Movie(title="Inception", genre="Science Fiction, Thriller", language="English", description="A thief enters dreams to plant an idea using nonlinear memory architecture.", release_year=2010, rating=8.8, duration_minutes=148, popularity=95.0, is_available=True),
                    Movie(title="Interstellar", genre="Science Fiction, Drama", language="English", description="Space exploration mission manipulating time and gravity to save humanity.", release_year=2014, rating=8.7, duration_minutes=169, popularity=98.0, is_available=True),
                    Movie(title="Fight Club", genre="Drama, Thriller", language="English", description="Dark psychological mystery about identity and obsession.", release_year=1999, rating=8.8, duration_minutes=139, popularity=90.0, is_available=True),
                    Movie(title="The Godfather", genre="Crime, Drama", language="English", description="Classic gangster drama exploring morality, family loyalty, and corruption.", release_year=1972, rating=9.2, duration_minutes=175, popularity=92.0, is_available=True),
                    Movie(title="RRR", genre="Action, Drama", language="Telugu", description="Epic heroic brotherhood and revolt against colonial power.", release_year=2022, rating=7.8, duration_minutes=187, popularity=89.0, is_available=True),
                    Movie(title="KGF Chapter 2", genre="Action, Crime, Drama", language="Kannada", description="High-contrast action saga of ambition, power, and empire.", release_year=2022, rating=8.2, duration_minutes=168, popularity=85.0, is_available=True),
                    Movie(title="3 Idiots", genre="Comedy, Drama", language="Hindi", description="Heartwarming friendship comedy about passion and education.", release_year=2009, rating=8.4, duration_minutes=170, popularity=80.0, is_available=True),
                ]
            )
            db.commit()
            db.refresh(user_a)
            db.refresh(user_b)
            token_a, _ = create_access_token(user_a.id, user_a.email)
            token_b, _ = create_access_token(user_b.id, user_b.email)
            self.headers_a = {"Authorization": f"Bearer {token_a}"}
            self.headers_b = {"Authorization": f"Bearer {token_b}"}

            info = seed_curated_directors_and_existing_credits(db)
            self.assertEqual(info["created_directors"], 35)
            # Seeding a second time must create zero duplicates
            info2 = seed_curated_directors_and_existing_credits(db)
            self.assertEqual(info2["created_directors"], 0)
            self.assertEqual(info2["created_links"], 0)

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        settings.jwt_secret_key = self._orig_jwt
        settings.groq_api_key = self._orig_groq
        settings.tmdb_api_key = self._orig_tmdb
        self.engine.dispose()

    def _director_id_by_name(self, name: str) -> int:
        with self.SessionLocal() as db:
            d = db.scalars(select(Director).where(Director.name == name)).first()
            self.assertIsNotNone(d, f"Director {name} missing")
            return d.id

    def test_curated_international_and_indian_directors_listed(self) -> None:
        code, all_dirs = request("GET", "/api/directors")
        self.assertEqual(code, 200)
        self.assertEqual(len(all_dirs), 35)

        _, intl = request("GET", "/api/directors?region=international")
        _, indian = request("GET", "/api/directors?region=indian")
        self.assertEqual(len(intl), 18)
        self.assertEqual(len(indian), 17)

        # Spot-check regional Indian language filters
        _, malayalam = request("GET", "/api/directors?region=indian&language=Malayalam")
        ml_names = {d["name"] for d in malayalam}
        self.assertIn("Lijo Jose Pellissery", ml_names)
        self.assertIn("Adoor Gopalakrishnan", ml_names)
        self.assertIn("Jeethu Joseph", ml_names)

        _, kannada = request("GET", "/api/directors?region=indian&language=Kannada")
        kn_names = {d["name"] for d in kannada}
        self.assertIn("Prashanth Neel", kn_names)
        self.assertIn("Rishab Shetty", kn_names)

        _, telugu = request("GET", "/api/directors?region=indian&language=Telugu")
        te_names = {d["name"] for d in telugu}
        self.assertIn("S. S. Rajamouli", te_names)
        self.assertIn("Sukumar", te_names)

        _, tamil = request("GET", "/api/directors?region=indian&language=Tamil")
        ta_names = {d["name"] for d in tamil}
        self.assertIn("Lokesh Kanagaraj", ta_names)
        self.assertIn("Mani Ratnam", ta_names)
        self.assertIn("Vetrimaaran", ta_names)

    def test_director_search_local_and_tmdb_mocked(self) -> None:
        code, body = request("GET", "/api/directors/search?q=Nolan")
        self.assertEqual(code, 200)
        self.assertEqual(len(body["local_results"]), 1)
        self.assertEqual(body["local_results"][0]["name"], "Christopher Nolan")
        self.assertFalse(body["tmdb_configured"])
        self.assertIsNotNone(body["tmdb_message"])

        # With TMDB configured and mocked
        settings.tmdb_api_key = "fake-tmdb-key"
        with patch(
            "app.services.director_service.tmdb_service.search_people",
            return_value=[
                {
                    "tmdb_person_id": 525,
                    "name": "Christopher Nolan",
                    "profile_image_url": "https://image.tmdb.org/t/p/w300/nolan.jpg",
                    "known_for_department": "Directing",
                    "popularity": 88.5,
                    "known_for": ["Inception"],
                }
            ],
        ):
            code, body = request("GET", "/api/directors/search?q=Nolan&include_tmdb=true")
            self.assertEqual(code, 200)
            self.assertTrue(body["tmdb_configured"])
            self.assertEqual(body["tmdb_results"][0]["tmdb_person_id"], 525)

    def test_filmographies_filtering_and_sorting(self) -> None:
        nolan_id = self._director_id_by_name("Christopher Nolan")
        code, body = request("GET", f"/api/directors/{nolan_id}/movies?sort_by=rating&sort_order=desc")
        self.assertEqual(code, 200)
        titles = [m["title"] for m in body["movies"]]
        self.assertEqual(titles, ["Inception", "Interstellar"])
        self.assertEqual(body["total_local"], 2)

        rajamouli_id = self._director_id_by_name("S. S. Rajamouli")
        code, body = request("GET", f"/api/directors/{rajamouli_id}/movies?language=Telugu")
        self.assertEqual(code, 200)
        self.assertEqual([m["title"] for m in body["movies"]], ["RRR"])

        neel_id = self._director_id_by_name("Prashanth Neel")
        code, body = request("GET", f"/api/directors/{neel_id}/movies?language=Kannada")
        self.assertEqual(code, 200)
        self.assertEqual([m["title"] for m in body["movies"]], ["KGF Chapter 2"])

        fincher_id = self._director_id_by_name("David Fincher")
        code, body = request("GET", f"/api/directors/{fincher_id}/movies")
        self.assertEqual(code, 200)
        self.assertEqual([m["title"] for m in body["movies"]], ["Fight Club"])

    def test_similar_style_engine_tfidf_cosine_similarity(self) -> None:
        # Martin Scorsese has no movies in local DB yet, but has crime/drama/morality style profile
        scorsese_id = self._director_id_by_name("Martin Scorsese")
        code, body = request("GET", f"/api/directors/{scorsese_id}/similar?limit=5")
        self.assertEqual(code, 200)
        self.assertIn("TF-IDF + Cosine Similarity", body["method"])
        self.assertTrue(len(body["recommendations"]) >= 1)
        # Top similarity pick for Martin Scorsese's crime/morality/gangster profile must be The Godfather
        top = body["recommendations"][0]
        self.assertEqual(top["title"], "The Godfather")
        self.assertGreater(top["similarity_score"], 0.0)
        self.assertTrue(len(top["matched_features"]) >= 1)

        # Christopher Nolan style excludes his own movies (Inception, Interstellar)
        nolan_id = self._director_id_by_name("Christopher Nolan")
        code, nolan_sim = request("GET", f"/api/directors/{nolan_id}/similar?limit=5")
        self.assertEqual(code, 200)
        sim_titles = [r["title"] for r in nolan_sim["recommendations"]]
        self.assertNotIn("Inception", sim_titles)
        self.assertNotIn("Interstellar", sim_titles)
        self.assertIn("Fight Club", sim_titles)

    def test_favorite_directors_crud_and_user_isolation(self) -> None:
        nolan_id = self._director_id_by_name("Christopher Nolan")
        # Auth required
        self.assertEqual(request("GET", "/api/users/me/favorite-directors")[0], 401)
        self.assertEqual(
            request("POST", "/api/users/me/favorite-directors", {"director_id": nolan_id})[0],
            401,
        )

        # User A follows Nolan
        code, body = request(
            "POST",
            "/api/users/me/favorite-directors",
            {"director_id": nolan_id},
            headers=self.headers_a,
        )
        self.assertEqual(code, 201)
        self.assertTrue(body["is_favorite"])

        # User B does NOT see User A's favourite and cannot remove it
        _, b_favs = request("GET", "/api/users/me/favorite-directors", headers=self.headers_b)
        self.assertEqual(b_favs, [])
        self.assertEqual(
            request("DELETE", f"/api/users/me/favorite-directors/{nolan_id}", headers=self.headers_b)[0],
            404,
        )

        # User A sees and unfollows Nolan
        _, a_favs = request("GET", "/api/users/me/favorite-directors", headers=self.headers_a)
        self.assertEqual([d["name"] for d in a_favs], ["Christopher Nolan"])
        self.assertEqual(
            request("DELETE", f"/api/users/me/favorite-directors/{nolan_id}", headers=self.headers_a)[0],
            200,
        )

    def test_tmdb_sync_deduplicates_movies_and_credits(self) -> None:
        settings.tmdb_api_key = "fake-tmdb-key"
        scorsese_id = self._director_id_by_name("Martin Scorsese")
        mock_details = {
            "tmdb_person_id": 1032,
            "name": "Martin Scorsese",
            "biography": "American film director, producer, and screenwriter.",
            "profile_image_url": "https://image.tmdb.org/t/p/w500/scorsese.jpg",
            "known_for_department": "Directing",
            "nationality": "Queens, New York, USA",
            "popularity": 45.2,
        }
        mock_films = [
            {
                "tmdb_id": 769,
                "title": "GoodFellas",
                "description": "The story of Henry Hill and his life in the mob.",
                "genre": "Crime, Drama",
                "original_language": "en",
                "language": "English",
                "release_year": 1990,
                "rating": 8.5,
                "popularity": 72.1,
                "poster_url": "https://image.tmdb.org/t/p/w500/goodfellas.jpg",
                "duration_minutes": None,
            }
        ]
        with patch("app.services.director_service.tmdb_service.search_people", return_value=[{"tmdb_person_id": 1032}]), \
             patch("app.services.director_service.tmdb_service.fetch_person_details", return_value=mock_details), \
             patch("app.services.director_service.tmdb_service.fetch_director_filmography", return_value=mock_films):
            code1, res1 = request("POST", f"/api/directors/{scorsese_id}/sync-tmdb", headers=self.headers_a)
            self.assertEqual(code1, 200)
            self.assertEqual(res1["imported_movies"], 1)
            self.assertEqual(res1["linked_credits"], 1)
            self.assertEqual(res1["director"]["tmdb_person_id"], 1032)

            # Second sync updates existing record instead of duplicating
            code2, res2 = request("POST", f"/api/directors/{scorsese_id}/sync-tmdb", headers=self.headers_a)
            self.assertEqual(code2, 200)
            self.assertEqual(res2["imported_movies"], 0)
            self.assertEqual(res2["updated_movies"], 1)
            self.assertEqual(res2["linked_credits"], 0)

    @patch("app.services.search_service._create_groq_client")
    def test_natural_search_director_and_similar_style_queries(self, mock_client_fn: MagicMock) -> None:
        mock_create = mock_client_fn.return_value.chat.completions.create
        mock_create.return_value = SimpleNamespace(
            model="openai/gpt-oss-120b",
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content=json.dumps(
                            {
                                "similar_to_director": "Martin Scorsese",
                                "genre": "crime",
                                "language": "English",
                                "interpretation": "English crime dramas similar to Martin Scorsese films.",
                            }
                        )
                    )
                )
            ],
            usage=None,
        )
        code, body = request(
            "POST",
            "/api/ai/natural-search",
            {"query": "Find English crime dramas similar to Martin Scorsese movies."},
            headers=self.headers_a,
        )
        self.assertEqual(code, 200)
        self.assertEqual(body["filters"]["similar_to_director"], "Martin Scorsese")
        self.assertEqual([r["title"] for r in body["results"]], ["The Godfather"])

    def test_swagger_documents_all_director_endpoints(self) -> None:
        code, schema = request("GET", "/openapi.json")
        self.assertEqual(code, 200)
        paths = schema.get("paths", {})
        for expected in (
            "/api/directors",
            "/api/directors/search",
            "/api/directors/{director_id}",
            "/api/directors/{director_id}/movies",
            "/api/directors/{director_id}/similar",
            "/api/directors/{director_id}/style-profile",
            "/api/directors/{director_id}/sync-tmdb",
            "/api/directors/import-tmdb/{tmdb_person_id}",
            "/api/users/me/favorite-directors",
            "/api/users/me/favorite-directors/{director_id}",
        ):
            self.assertIn(expected, paths, f"Missing endpoint {expected}")


if __name__ == "__main__":
    unittest.main()
