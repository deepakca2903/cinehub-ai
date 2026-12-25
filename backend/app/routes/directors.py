"""
FastAPI routes for Director-Based Movie Discovery & Similar Style Engine.

Endpoints:
- GET    /api/directors
- GET    /api/directors/search?q=
- GET    /api/directors/{director_id}
- GET    /api/directors/{director_id}/movies
- GET    /api/directors/{director_id}/similar
- PATCH  /api/directors/{director_id}/style-profile
- POST   /api/directors/{director_id}/sync-tmdb
- POST   /api/directors/import-tmdb/{tmdb_person_id}
- GET    /api/users/me/favorite-directors
- POST   /api/users/me/favorite-directors
- DELETE /api/users/me/favorite-directors/{director_id}
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import TokenValidationError, decode_access_token
from app.db.database import get_db
from app.models.director import Director
from app.models.user import User
from app.routes.auth import get_current_user
from app.schemas.auth import MessageResponse
from app.schemas.directors import (
    DirectorDetailResponse,
    DirectorMoviesResponse,
    DirectorSearchResponse,
    DirectorSummary,
    DirectorSyncResponse,
    FavoriteDirectorRequest,
    SimilarDirectorStyleResponse,
    StyleProfileUpdateRequest,
)
from app.services.director_service import (
    add_favorite_director,
    get_director_movies,
    get_similar_style_movies,
    list_directors,
    remove_favorite_director,
    search_directors,
    serialize_director,
    sync_director_from_tmdb,
)
from app.services.tmdb_service import TMDBConfigError, TMDBServiceError

router = APIRouter(tags=["Directors"])
_optional_bearer = HTTPBearer(auto_error=False)


def _optional_user_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(_optional_bearer),
) -> int | None:
    """Resolve authenticated user ID when a Bearer token is supplied, else None."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        return None
    try:
        payload = decode_access_token(credentials.credentials)
        return int(payload.get("sub"))
    except (TokenValidationError, TypeError, ValueError):
        return None


def _get_director_or_404(db: Session, director_id: int) -> Director:
    director = db.get(Director, director_id)
    if director is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Director not found.",
        )
    return director


@router.get(
    "/api/directors",
    response_model=list[DirectorSummary],
    summary="List curated and imported international & Indian directors",
)
def get_directors(
    region: str | None = Query(default=None, description="Filter by 'international' or 'indian'."),
    language: str | None = Query(default=None, description="Filter by supported language."),
    popular: bool = Query(default=False, description="Order by catalog count & TMDB popularity."),
    favorites_only: bool = Query(default=False, description="Return only current user's favourites."),
    db: Session = Depends(get_db),
    user_id: int | None = Depends(_optional_user_id),
) -> list[DirectorSummary]:
    if favorites_only and user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required to view favourite directors.",
        )
    rows = list_directors(
        db=db,
        region=region,
        language=language,
        popular_only=popular,
        favorites_only=favorites_only,
        user_id=user_id,
    )
    return [DirectorSummary(**r) for r in rows]


@router.get(
    "/api/directors/search",
    response_model=DirectorSearchResponse,
    summary="Search local directors and live TMDB people API",
)
def search_directors_endpoint(
    q: str = Query(..., min_length=1, max_length=120, description="Director name query."),
    include_tmdb: bool = Query(default=True, description="Include live TMDB results when configured."),
    db: Session = Depends(get_db),
    user_id: int | None = Depends(_optional_user_id),
) -> DirectorSearchResponse:
    result = search_directors(db=db, query=q, user_id=user_id, include_tmdb=include_tmdb)
    return DirectorSearchResponse(**result)


@router.get(
    "/api/directors/{director_id}",
    response_model=DirectorDetailResponse,
    summary="Get director profile details and editable style metadata",
)
def get_director_detail(
    director_id: int,
    db: Session = Depends(get_db),
    user_id: int | None = Depends(_optional_user_id),
) -> DirectorDetailResponse:
    director = _get_director_or_404(db, director_id)
    from sqlalchemy import func, select
    from app.models.director import FavoriteDirector, MovieDirector
    from app.models.movie import Movie

    count = db.scalar(
        select(func.count(MovieDirector.movie_id))
        .join(Movie, MovieDirector.movie_id == Movie.id)
        .where(MovieDirector.director_id == director.id, Movie.is_available.is_(True))
    ) or 0
    is_fav = False
    if user_id is not None:
        is_fav = (
            db.scalars(
                select(FavoriteDirector.id).where(
                    FavoriteDirector.user_id == user_id,
                    FavoriteDirector.director_id == director.id,
                )
            ).first()
            is not None
        )
    return DirectorDetailResponse(
        **serialize_director(director, movie_count=int(count), is_favorite=is_fav)
    )


@router.get(
    "/api/directors/{director_id}/movies",
    response_model=DirectorMoviesResponse,
    summary="List a director's filmography with filtering and sorting",
)
def get_director_movies_endpoint(
    director_id: int,
    language: str | None = Query(default=None),
    genre: str | None = Query(default=None),
    release_period: str | None = Query(default=None, description="any, classic, 2000s, 2010s, modern"),
    min_rating: float | None = Query(default=None, ge=0.0, le=10.0),
    sort_by: str = Query(default="release_year", description="release_year, popularity, rating, title"),
    sort_order: str = Query(default="desc", description="asc or desc"),
    include_tmdb: bool = Query(default=False, description="Merge unimported live TMDB credits when configured."),
    db: Session = Depends(get_db),
) -> DirectorMoviesResponse:
    director = _get_director_or_404(db, director_id)
    result = get_director_movies(
        db=db,
        director=director,
        language=language,
        genre=genre,
        release_period=release_period,
        min_rating=min_rating,
        sort_by=sort_by,
        sort_order=sort_order,
        include_tmdb=include_tmdb,
    )
    return DirectorMoviesResponse(**result)


@router.get(
    "/api/directors/{director_id}/similar",
    response_model=SimilarDirectorStyleResponse,
    summary="If You Like This Director — TF-IDF & cosine similarity movie recommendations",
)
def get_similar_style_endpoint(
    director_id: int,
    limit: int = Query(default=8, ge=1, le=20),
    exclude_own_movies: bool = Query(default=True),
    db: Session = Depends(get_db),
) -> SimilarDirectorStyleResponse:
    director = _get_director_or_404(db, director_id)
    result = get_similar_style_movies(
        db=db,
        director=director,
        limit=limit,
        exclude_own_movies=exclude_own_movies,
    )
    return SimilarDirectorStyleResponse(**result)


@router.patch(
    "/api/directors/{director_id}/style-profile",
    response_model=DirectorDetailResponse,
    summary="Update a director's editable style profile metadata (authenticated)",
)
def update_style_profile(
    director_id: int,
    payload: StyleProfileUpdateRequest,
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> DirectorDetailResponse:
    director = _get_director_or_404(db, director_id)
    director.style_profile = {
        "traits": [t.strip() for t in payload.traits if t.strip()],
        "themes": [t.strip() for t in payload.themes if t.strip()],
        "note": payload.note
        or "Editable recommendation metadata; not an absolute description of every film.",
    }
    db.commit()
    db.refresh(director)
    return DirectorDetailResponse(**serialize_director(director))


@router.post(
    "/api/directors/{director_id}/sync-tmdb",
    response_model=DirectorSyncResponse,
    summary="Sync a director's real bio, profile image, and filmography from TMDB",
)
def sync_director_endpoint(
    director_id: int,
    max_movies: int = Query(default=30, ge=1, le=60),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> DirectorSyncResponse:
    director = _get_director_or_404(db, director_id)
    try:
        result = sync_director_from_tmdb(db=db, director=director, max_movies=max_movies)
    except TMDBConfigError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except TMDBServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return DirectorSyncResponse(**result)


@router.post(
    "/api/directors/import-tmdb/{tmdb_person_id}",
    response_model=DirectorSyncResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Import a new director and filmography dynamically by TMDB person ID",
)
def import_tmdb_director(
    tmdb_person_id: int,
    region: str = Query(default="international", description="'international' or 'indian'"),
    max_movies: int = Query(default=25, ge=1, le=60),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> DirectorSyncResponse:
    norm_region = region.lower() if region.lower() in {"international", "indian"} else "international"
    try:
        result = sync_director_from_tmdb(
            db=db,
            tmdb_person_id=tmdb_person_id,
            region=norm_region,
            max_movies=max_movies,
        )
    except TMDBConfigError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except TMDBServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return DirectorSyncResponse(**result)


@router.get(
    "/api/users/me/favorite-directors",
    response_model=list[DirectorSummary],
    summary="List authenticated user's favourite directors",
)
def get_my_favorite_directors(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[DirectorSummary]:
    rows = list_directors(db=db, favorites_only=True, user_id=current_user.id)
    return [DirectorSummary(**r) for r in rows]


@router.post(
    "/api/users/me/favorite-directors",
    response_model=DirectorSummary,
    status_code=status.HTTP_201_CREATED,
    summary="Follow / add a director to authenticated user's favourites",
)
def follow_director(
    payload: FavoriteDirectorRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DirectorSummary:
    director = add_favorite_director(db, current_user.id, payload.director_id)
    if director is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Director not found.",
        )
    return DirectorSummary(**serialize_director(director, is_favorite=True))


@router.delete(
    "/api/users/me/favorite-directors/{director_id}",
    response_model=MessageResponse,
    summary="Remove a director from authenticated user's favourites",
)
def unfollow_director(
    director_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MessageResponse:
    removed = remove_favorite_director(db, current_user.id, director_id)
    if not removed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Director is not in your favourites.",
        )
    return MessageResponse(message="Director removed from your favourites.")
