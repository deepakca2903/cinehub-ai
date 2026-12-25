"""Opt-in demo inventory for trying Phase 4 locally (not real listings)."""
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
import sys

from sqlalchemy import select

# When launched as ``python scripts/seed_booking_demo.py``, Python puts the
# scripts directory (rather than backend/) first on sys.path. Add the project
# root so the existing ``app`` package can be imported reliably.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.database import SessionLocal
from app.models.booking import Screen, Seat, Showtime, Theater
from app.models.movie import Movie
from app.models.user import utcnow_naive


def main() -> None:
    with SessionLocal() as db:
        movie = db.scalar(select(Movie).where(Movie.is_available.is_(True)).order_by(Movie.id).limit(1))
        if movie is None:
            raise SystemExit("Import at least one available movie before creating demo booking inventory.")
        theater = db.scalar(select(Theater).where(Theater.name == "CineHub Demo Cinema", Theater.city == "Demo City"))
        if theater is None:
            theater = Theater(name="CineHub Demo Cinema", city="Demo City", address="Local development demo data")
            db.add(theater)
            db.flush()
        screen = db.scalar(select(Screen).where(Screen.theater_id == theater.id, Screen.name == "Demo Screen 1"))
        if screen is None:
            screen = Screen(theater_id=theater.id, name="Demo Screen 1")
            db.add(screen)
            db.flush()
            db.add_all([Seat(screen_id=screen.id, row_label=chr(65 + row), number=number)
                        for row in range(5) for number in range(1, 9)])
            db.flush()
        existing = db.scalar(select(Showtime).where(Showtime.screen_id == screen.id, Showtime.movie_id == movie.id))
        if existing is None:
            db.add(Showtime(movie_id=movie.id, screen_id=screen.id,
                            starts_at=utcnow_naive() + timedelta(days=1), price=Decimal("9.50")))
        db.commit()
        print("Added clearly labeled demo inventory: CineHub Demo Cinema / Demo City.")
        print(f"Demo movie: {movie.title}. Demo showtime: tomorrow at the local server time.")


if __name__ == "__main__":
    main()
