"""Personalized & mood-based AI movie recommendation routes (Phase 3.3 & 3.4)."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.user import User
from app.routes.auth import get_current_user
from app.schemas.ai import AIErrorResponse
from app.schemas.recommendations import (
    MoodDetectionRequest,
    MoodDetectionResponse,
    RecommendationRequest,
    RecommendationResponse,
)
from app.services.recommendation_service import (
    detect_mood_with_groq,
    generate_personalized_recommendations,
)

router = APIRouter(prefix="/api/ai", tags=["AI Recommendations"])


@router.post(
    "/detect-mood",
    response_model=MoodDetectionResponse,
    summary="Detect viewer mood from natural-language text",
    description=(
        "Requires a valid Bearer JWT. Uses Groq AI to analyze a natural-language "
        "mood description and classify it into one of CineHub AI's 10 supported "
        "mood categories along with suggested genres and a short empathetic summary."
    ),
    responses={
        401: {
            "model": AIErrorResponse,
            "description": "Missing or invalid Bearer JWT access token.",
        },
        422: {
            "model": AIErrorResponse,
            "description": "Empty, too short (<3 chars), or >500 char mood description.",
        },
        429: {
            "model": AIErrorResponse,
            "description": "Groq API rate limit temporarily reached.",
        },
        502: {
            "model": AIErrorResponse,
            "description": "Groq API error or invalid/unrecognized mood output.",
        },
        503: {
            "model": AIErrorResponse,
            "description": "GROQ_API_KEY missing or Groq unreachable.",
        },
        504: {
            "model": AIErrorResponse,
            "description": "Groq API request timed out.",
        },
    },
)
def detect_mood(
    payload: MoodDetectionRequest,
    _current_user: User = Depends(get_current_user),
) -> MoodDetectionResponse:
    """Classify a user's natural-language mood using Groq AI."""
    result = detect_mood_with_groq(payload.mood_text)
    return MoodDetectionResponse(**result)


@router.post(
    "/recommendations",
    response_model=RecommendationResponse,
    summary="Generate personalized AI movie recommendations from MySQL",
    description=(
        "Requires a valid Bearer JWT. Queries real movie records from the MySQL "
        "`movies` table, uses Groq AI to rank and explain the best matches for the "
        "user's mood, optional mood description, genre, and language preferences, "
        "and strictly validates every returned `movie_id` against the database.\n\n"
        "Never invents movie titles, IDs, descriptions, or ratings. Returns an empty "
        "`recommendations` list with a clear message if the database is empty or no "
        "movies match the requested filters."
    ),
    responses={
        401: {
            "model": AIErrorResponse,
            "description": "Missing or invalid Bearer JWT access token.",
        },
        422: {
            "model": AIErrorResponse,
            "description": "Unsupported mood, genre, or invalid limit.",
        },
        429: {
            "model": AIErrorResponse,
            "description": "Groq API rate limit temporarily reached.",
        },
        502: {
            "model": AIErrorResponse,
            "description": "Groq API error or invalid/unverified AI output.",
        },
        503: {
            "model": AIErrorResponse,
            "description": "GROQ_API_KEY missing or Groq/database unreachable.",
        },
        504: {
            "model": AIErrorResponse,
            "description": "Groq API request timed out.",
        },
    },
)
def recommend_movies(
    payload: RecommendationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RecommendationResponse:
    """Return personalized, database-grounded movie recommendations."""
    result = generate_personalized_recommendations(
        db=db,
        prefs=payload,
        current_user=current_user,
    )
    return RecommendationResponse(**result)
