"""
CLI script to sync CineHub AI's curated director collection from the real TMDB API.

Usage (from CineHub-AI/backend, after setting TMDB_API_KEY in backend/.env):
    .\\.venv\\Scripts\\python.exe scripts\\sync_directors.py
    .\\.venv\\Scripts\\python.exe scripts\\sync_directors.py --region indian --limit 5
"""

import argparse
from pathlib import Path
import sys

# Ensure backend/ is importable
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from app.core.config import settings
from app.db.database import Base, SessionLocal, engine
from app import models  # noqa: F401
from app.models.director import Director
from app.services.director_service import (
    seed_curated_directors_and_existing_credits,
    sync_director_from_tmdb,
)
from app.services.tmdb_service import TMDBConfigError, TMDBServiceError


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync CineHub AI directors from TMDB.")
    parser.add_argument("--region", choices=["all", "international", "indian"], default="all")
    parser.add_argument("--limit", type=int, default=0, help="Max directors to sync (0 = all).")
    parser.add_argument("--max-movies", type=int, default=25, help="Max directed movies per person.")
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_info = seed_curated_directors_and_existing_credits(db)
        print("Curated directors ready:", seed_info)

        if not settings.tmdb_configured:
            print("TMDB_API_KEY is not set in backend/.env. Aborting live TMDB sync.")
            return

        stmt = select(Director).order_by(Director.name.asc())
        if args.region != "all":
            stmt = stmt.where(Director.region == args.region)
        directors = list(db.scalars(stmt).all())
        if args.limit > 0:
            directors = directors[: args.limit]

        for director in directors:
            try:
                res = sync_director_from_tmdb(
                    db=db,
                    director=director,
                    max_movies=args.max_movies,
                )
                print("OK:", res["message"])
            except (TMDBConfigError, TMDBServiceError) as exc:
                print(f"SKIP {director.name}: {exc}")


if __name__ == "__main__":
    main()
