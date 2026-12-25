"""Phase 4 ticket booking API tests using isolated in-memory SQLite."""
import asyncio
from datetime import timedelta
import json
import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.security import create_access_token
from app.db.database import Base, get_db
from app.main import app
from app.models.booking import Screen, Seat, Showtime, Theater
from app.models.movie import Movie
from app.models.user import User, utcnow_naive


async def _request(method: str, path: str, json_body: dict | None = None, token: str | None = None):
    body = json.dumps(json_body).encode() if json_body is not None else b""
    headers = [(b"content-type", b"application/json")]
    if token:
        headers.append((b"authorization", f"Bearer {token}".encode()))
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
             "method": method, "scheme": "http", "path": path, "raw_path": path.encode(),
             "query_string": b"", "headers": headers, "server": ("testserver", 80)}
    sent = False
    status_code = 500
    chunks = []

    async def receive():
        nonlocal sent
        if not sent:
            sent = True
            return {"type": "http.request", "body": body, "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message):
        nonlocal status_code
        if message["type"] == "http.response.start":
            status_code = message["status"]
        elif message["type"] == "http.response.body":
            chunks.append(message.get("body", b""))

    await app(scope, receive, send)
    raw = b"".join(chunks).decode()
    return status_code, json.loads(raw) if raw else {}


def request(method: str, path: str, json_body: dict | None = None, token: str | None = None):
    return asyncio.run(_request(method, path, json_body, token))


class CineHubBookingTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        Base.metadata.create_all(bind=self.engine)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)

        def override_get_db():
            db = self.SessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        self.old_secret = settings.jwt_secret_key
        settings.jwt_secret_key = "test-only-jwt-secret-key-for-booking-tests-0123456789"
        with self.SessionLocal() as db:
            self.user_a = User(name="A", email="a@example.test", password_hash="unused", is_verified=True, is_active=True)
            self.user_b = User(name="B", email="b@example.test", password_hash="unused", is_verified=True, is_active=True)
            self.movie = Movie(title="Booking Test Movie", is_available=True)
            db.add_all([self.user_a, self.user_b, self.movie])
            db.flush()
            theater = Theater(name="Test Cinema", city="Test City", address="")
            db.add(theater); db.flush()
            screen = Screen(theater_id=theater.id, name="Screen 1")
            db.add(screen); db.flush()
            self.seats = [Seat(screen_id=screen.id, row_label="A", number=n) for n in range(1, 4)]
            db.add_all(self.seats); db.flush()
            self.showtime = Showtime(movie_id=self.movie.id, screen_id=screen.id,
                starts_at=utcnow_naive() + timedelta(days=1), price="12.50", currency="USD")
            db.add(self.showtime); db.commit()
            self.user_a_id, self.user_b_id = self.user_a.id, self.user_b.id
            self.seat_ids, self.showtime_id = [s.id for s in self.seats], self.showtime.id
        self.token_a = create_access_token(self.user_a_id, "a@example.test")[0]
        self.token_b = create_access_token(self.user_b_id, "b@example.test")[0]

    def tearDown(self):
        app.dependency_overrides.clear()
        settings.jwt_secret_key = self.old_secret
        self.engine.dispose()

    def test_inventory_and_seat_availability_are_listed(self):
        code, theaters = request("GET", "/api/theaters")
        self.assertEqual(code, 200)
        self.assertEqual(theaters[0]["name"], "Test Cinema")
        code, shows = request("GET", "/api/showtimes")
        self.assertEqual(code, 200)
        self.assertEqual(shows[0]["movie_title"], "Booking Test Movie")
        code, seats = request("GET", f"/api/showtimes/{self.showtime_id}/seats")
        self.assertEqual(code, 200)
        self.assertTrue(all(not seat["booked"] for seat in seats))

    def test_booking_requires_authentication(self):
        code, _ = request("POST", "/api/bookings", {"showtime_id": self.showtime_id, "seat_ids": [self.seat_ids[0]]})
        self.assertEqual(code, 401)

    def test_booking_succeeds_and_seat_becomes_unavailable(self):
        code, booking = request("POST", "/api/bookings", {"showtime_id": self.showtime_id, "seat_ids": self.seat_ids[:2]}, self.token_a)
        self.assertEqual(code, 201)
        self.assertEqual(booking["seat_labels"], ["A1", "A2"])
        self.assertEqual(float(booking["total_amount"]), 25.0)
        code, seats = request("GET", f"/api/showtimes/{self.showtime_id}/seats")
        self.assertEqual(code, 200)
        self.assertEqual([s["booked"] for s in seats], [True, True, False])

    def test_second_user_cannot_book_already_reserved_seat(self):
        payload = {"showtime_id": self.showtime_id, "seat_ids": [self.seat_ids[0]]}
        self.assertEqual(request("POST", "/api/bookings", payload, self.token_a)[0], 201)
        code, body = request("POST", "/api/bookings", payload, self.token_b)
        self.assertEqual(code, 409)
        self.assertIn("just booked", body["message"])

    def test_booking_history_is_scoped_to_authenticated_user(self):
        request("POST", "/api/bookings", {"showtime_id": self.showtime_id, "seat_ids": [self.seat_ids[0]]}, self.token_a)
        code, first_history = request("GET", "/api/bookings/mine", token=self.token_a)
        self.assertEqual(code, 200)
        self.assertEqual(len(first_history), 1)
        code, second_history = request("GET", "/api/bookings/mine", token=self.token_b)
        self.assertEqual(code, 200)
        self.assertEqual(second_history, [])


if __name__ == "__main__":
    unittest.main()
