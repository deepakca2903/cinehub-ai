"""
FastAPI routes for Phase 3.6:
- Read-only movie catalog list (GET /api/movies)
- User movie preferences (GET/PUT /api/profile/preferences)
- Watch history (GET /api/profile/watch-history, POST/DELETE /api/profile/watch-history/{movie_id})
- Ratings, likes/dislikes & favorites (GET /api/profile/feedback, PUT/DELETE /api/profile/feedback/{movie_id})
- Personalized AI recommendations (POST /api/ai/personalized-recommendations)

All user-specific endpoints require a valid Bearer JWT and scope strictly to current_user.id.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.movie import Movie
from app.models.user import User
from app.routes.auth import get_current_user
from app.schemas.ai import AIErrorResponse
from app.schemas.auth import MessageResponse
from app.schemas.personalization import (
    MovieFeedbackItemResponse,
    MovieFeedbackUpdate,
    MovieSummary,
    PersonalizedRecommendationRequest,
    PersonalizedRecommendationResponse,
    UserPreferencesResponse,
    UserPreferencesUpdate,
    WatchHistoryItemResponse,
)
from app.services.personalization_service import (
    add_watch_history,
    delete_user_feedback,
    generate_user_personalized_recommendations,
    get_or_default_preferences,
    list_user_feedback,
    list_watch_history,
    remove_watch_history,
    upsert_preferences,
    upsert_user_feedback,
)

router = APIRouter(tags=["Personalization"])


@router.get(
    "/api/movies",
    response_model=list[MovieSummary],
    summary="List available movies from MySQL",
    tags=["Movies"],
)
def list_available_movies(db: Session = Depends(get_db)) -> list[MovieSummary]:
    """Read-only catalog listing for watch-history, ratings, and favorites selection."""
    rows = db.scalars(
        select(Movie)
        .where(Movie.is_available.is_(True))
        .order_by(Movie.rating.is_(None), Movie.rating.desc(), Movie.title.asc())
    ).all()
    return [MovieSummary.model_validate(m) for m in rows]


@router.get(
    "/api/profile/preferences",
    response_model=UserPreferencesResponse,
    summary="Get authenticated user's saved movie preferences",
)
def get_preferences(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserPreferencesResponse:
    return UserPreferencesResponse(**get_or_default_preferences(db, current_user.id))


@router.put(
    "/api/profile/preferences",
    response_model=UserPreferencesResponse,
    summary="Create or update authenticated user's movie preferences",
)
def update_preferences(
    payload: UserPreferencesUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserPreferencesResponse:
    pref = upsert_preferences(db, current_user.id, payload)
    return UserPreferencesResponse(
        favorite_genres=list(pref.favorite_genres or []),
        preferred_languages=list(pref.preferred_languages or []),
        preferred_movie_types=list(pref.preferred_movie_types or []),
        release_period=pref.release_period or "any",
        min_rating=pref.min_rating,
        max_rating=pref.max_rating,
        actors_supported=False,
        updated_at=pref.updated_at,
    )


@router.get(
    "/api/profile/watch-history",
    response_model=list[WatchHistoryItemResponse],
    summary="Get authenticated user's watch history",
)
def get_watch_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[WatchHistoryItemResponse]:
    rows = list_watch_history(db, current_user.id)
    return [
        WatchHistoryItemResponse(
            id=entry.id,
            movie_id=entry.movie_id,
            watched_at=entry.watched_at,
            movie=MovieSummary.model_validate(movie),
        )
        for entry, movie in rows
    ]


@router.post(
    "/api/profile/watch-history/{movie_id}",
    response_model=WatchHistoryItemResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Mark a movie as watched (idempotent)",
)
def mark_movie_watched(
    movie_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> WatchHistoryItemResponse:
    result = add_watch_history(db, current_user.id, movie_id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Movie not found in the database.",
        )
    entry, movie = result
    return WatchHistoryItemResponse(
        id=entry.id,
        movie_id=entry.movie_id,
        watched_at=entry.watched_at,
        movie=MovieSummary.model_validate(movie),
    )


@router.delete(
    "/api/profile/watch-history/{movie_id}",
    response_model=MessageResponse,
    summary="Remove a movie from authenticated user's watch history",
)
def delete_from_watch_history(
    movie_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MessageResponse:
    removed = remove_watch_history(db, current_user.id, movie_id)
    if not removed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Movie is not in your watch history.",
        )
    return MessageResponse(message="Removed movie from your watch history.")


@router.get(
    "/api/profile/feedback",
    response_model=list[MovieFeedbackItemResponse],
    summary="List authenticated user's ratings, likes/dislikes, and favorites",
)
def get_feedback(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[MovieFeedbackItemResponse]:
    rows = list_user_feedback(db, current_user.id)
    return [
        MovieFeedbackItemResponse(
            id=entry.id,
            movie_id=entry.movie_id,
            rating=entry.rating,
            reaction=entry.reaction,
            is_favorite=entry.is_favorite,
            updated_at=entry.updated_at,
            movie=MovieSummary.model_validate(movie),
        )
        for entry, movie in rows
    ]


@router.put(
    "/api/profile/feedback/{movie_id}",
    response_model=MovieFeedbackItemResponse,
    summary="Rate, like/dislike, or favorite a movie",
)
def save_feedback(
    movie_id: int,
    payload: MovieFeedbackUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MovieFeedbackItemResponse:
    result = upsert_user_feedback(db, current_user.id, movie_id, payload)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Movie not found in the database.",
        )
    entry, movie = result
    return MovieFeedbackItemResponse(
        id=entry.id,
        movie_id=entry.movie_id,
        rating=entry.rating,
        reaction=entry.reaction,
        is_favorite=entry.is_favorite,
        updated_at=entry.updated_at,
        movie=MovieSummary.model_validate(movie),
    )


@router.delete(
    "/api/profile/feedback/{movie_id}",
    response_model=MessageResponse,
    summary="Remove authenticated user's feedback for a movie",
)
def remove_feedback(
    movie_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MessageResponse:
    removed = delete_user_feedback(db, current_user.id, movie_id)
    if not removed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No feedback found for this movie.",
        )
    return MessageResponse(message="Feedback removed successfully.")


@router.post(
    "/api/ai/personalized-recommendations",
    response_model=PersonalizedRecommendationResponse,
    tags=["AI Recommendations"],
    summary="Generate personalized AI movie recommendations from user profile, history & ratings",
    description=(
        "Requires a valid Bearer JWT. Learns from the authenticated user's saved "
        "preferences, watch history, ratings, likes/dislikes, and favorites, then "
        "selects and explains ONLY real MySQL movie records via Groq AI."
    ),
    responses={
        401: {"model": AIErrorResponse, "description": "Authentication required."},
        429: {"model": AIErrorResponse, "description": "Groq rate limit hit."},
        502: {"model": AIErrorResponse, "description": "Groq or invalid response error."},
        503: {"model": AIErrorResponse, "description": "Missing API key or connection error."},
        504: {"model": AIErrorResponse, "description": "Groq API timeout."},
    },
)
def personalized_recommendations(
    payload: PersonalizedRecommendationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PersonalizedRecommendationResponse:
    result = generate_user_personalized_recommendations(
        db=db,
        current_user=current_user,
        payload=payload,
    )
    return PersonalizedRecommendationResponse(**result)
