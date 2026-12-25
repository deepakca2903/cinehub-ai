"""Movie catalog collections backed by TMDB metadata and poster images."""

from fastapi import APIRouter, HTTPException, Query

from app.services.tmdb_service import (
    TMDBConfigError,
    TMDBServiceError,
    fetch_language_collection,
    fetch_movie_details,
)

router = APIRouter(prefix="/api/movies", tags=["Movies"])


@router.get("/collections/{language}")
def get_movie_collection(
    language: str,
    limit: int = Query(default=50, ge=1, le=50),
) -> dict:
    """Get up to 50 highly rated titles with available posters for a language."""
    try:
        movies = fetch_language_collection(language, limit=limit)
    except TMDBConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except TMDBServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return {
        "language": language.lower(),
        "count": len(movies),
        "movies": movies,
        "source": "TMDB",
    }


@router.get("/tmdb/{movie_id}")
def get_tmdb_movie_details(movie_id: int) -> dict:
    """Get a movie's full TMDB details for a shareable catalog page."""
    try:
        return fetch_movie_details(movie_id)
    except TMDBConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except TMDBServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
