"""Natural-language AI movie search routes (Phase 3.5)."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.user import User
from app.routes.auth import get_current_user
from app.schemas.ai import AIErrorResponse
from app.schemas.search import NaturalSearchRequest, NaturalSearchResponse
from app.services.search_service import run_natural_language_search

router = APIRouter(prefix="/api/ai", tags=["AI Search"])


@router.post(
    "/natural-search",
    response_model=NaturalSearchResponse,
    summary="Search MySQL movies using natural-language English queries",
    description=(
        "Requires a valid Bearer JWT. Uses Groq AI to extract structured search "
        "filters (title, keywords, genre, language, rating range, release year range, "
        "max duration, similar movie reference) — never SQL — and executes safe "
        "parameterized SQLAlchemy queries against the MySQL `movies` table."
    ),
    responses={
        401: {
            "model": AIErrorResponse,
            "description": "Missing or invalid Bearer JWT access token.",
        },
        422: {
            "model": AIErrorResponse,
            "description": "Empty, too short (<3 chars), >500 char query, or invalid limit.",
        },
        429: {
            "model": AIErrorResponse,
            "description": "Groq API rate limit temporarily reached.",
        },
        502: {
            "model": AIErrorResponse,
            "description": "Groq API error or unparseable search filter JSON.",
        },
        503: {
            "model": AIErrorResponse,
            "description": "GROQ_API_KEY missing, Groq unreachable, or MySQL database error.",
        },
        504: {
            "model": AIErrorResponse,
            "description": "Groq API request timed out.",
        },
    },
)
def natural_language_movie_search(
    payload: NaturalSearchRequest,
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> NaturalSearchResponse:
    """Understand a plain-English movie query and search verified MySQL records."""
    result = run_natural_language_search(db=db, payload=payload)
    return NaturalSearchResponse(**result)
