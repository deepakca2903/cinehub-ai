"""Pydantic schemas for Phase 3.6 personalization, watch history, feedback & recommendations."""

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.recommendations import AIUsageSummary

ALLOWED_RELEASE_PERIODS = ("any", "classic", "2000s", "2010s", "modern")
ALLOWED_MOVIE_TYPES = (
    "blockbuster",
    "critically acclaimed",
    "classic",
    "modern",
    "short runtime",
    "epic",
    "feel-good",
    "mind-bending",
)
ReactionType = Literal["like", "dislike"]


def _clean_string_list(values: list[str] | None, max_items: int = 12, max_len: int = 64) -> list[str]:
    if not values:
        return []
    result: list[str] = []
    seen: set[str] = set()
    for raw in values:
        if not isinstance(raw, str):
            continue
        cleaned = " ".join(raw.split()).strip()
        if not cleaned or len(cleaned) > max_len:
            continue
        key = cleaned.lower()
        if key not in seen:
            seen.add(key)
            result.append(cleaned)
        if len(result) >= max_items:
            break
    return result


class MovieSummary(BaseModel):
    """Read-only movie record from MySQL."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    genre: str | None = None
    language: str | None = None
    description: str | None = None
    release_year: int | None = None
    rating: float | None = None
    duration_minutes: int | None = None
    poster_url: str | None = None


class UserPreferencesUpdate(BaseModel):
    """Body accepted by PUT /api/profile/preferences."""

    favorite_genres: list[str] = Field(default_factory=list, max_length=12)
    preferred_languages: list[str] = Field(default_factory=list, max_length=12)
    preferred_movie_types: list[str] = Field(default_factory=list, max_length=8)
    release_period: str | None = Field(
        default="any",
        description="One of: any, classic (<2000), 2000s, 2010s, modern (2020+).",
    )
    min_rating: float | None = Field(default=None, ge=0.0, le=10.0)
    max_rating: float | None = Field(default=None, ge=0.0, le=10.0)

    @field_validator("favorite_genres", "preferred_languages", mode="before")
    @classmethod
    def sanitize_lists(cls, value: list[str] | None) -> list[str]:
        return _clean_string_list(value)

    @field_validator("preferred_movie_types", mode="before")
    @classmethod
    def sanitize_types(cls, value: list[str] | None) -> list[str]:
        cleaned = _clean_string_list(value, max_items=8, max_len=40)
        return [item.lower() for item in cleaned if item.lower() in ALLOWED_MOVIE_TYPES]

    @field_validator("release_period", mode="before")
    @classmethod
    def validate_release_period(cls, value: str | None) -> str:
        if value is None or not str(value).strip():
            return "any"
        cleaned = str(value).strip().lower()
        if cleaned not in ALLOWED_RELEASE_PERIODS:
            raise ValueError(
                f"Unsupported release_period '{value}'. Choose from: {', '.join(ALLOWED_RELEASE_PERIODS)}."
            )
        return cleaned

    @model_validator(mode="after")
    def check_rating_order(self) -> "UserPreferencesUpdate":
        if (
            self.min_rating is not None
            and self.max_rating is not None
            and self.min_rating > self.max_rating
        ):
            raise ValueError("min_rating cannot be greater than max_rating.")
        return self


class UserPreferencesResponse(BaseModel):
    """Saved preferences returned to the authenticated user."""

    favorite_genres: list[str] = Field(default_factory=list)
    preferred_languages: list[str] = Field(default_factory=list)
    preferred_movie_types: list[str] = Field(default_factory=list)
    release_period: str = "any"
    min_rating: float | None = None
    max_rating: float | None = None
    actors_supported: bool = False
    updated_at: datetime | None = None

    @field_validator("updated_at", mode="after")
    @classmethod
    def ensure_utc(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


class WatchHistoryItemResponse(BaseModel):
    """Single watched movie record with real MySQL movie metadata."""

    id: int
    movie_id: int
    watched_at: datetime
    movie: MovieSummary

    @field_validator("watched_at", mode="after")
    @classmethod
    def ensure_utc(cls, value: datetime) -> datetime:
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


class MovieFeedbackUpdate(BaseModel):
    """Body accepted by PUT /api/profile/feedback/{movie_id}."""

    rating: float | None = Field(default=None, ge=1.0, le=10.0)
    reaction: ReactionType | None = None
    is_favorite: bool = False


class MovieFeedbackItemResponse(BaseModel):
    """User rating, like/dislike, and favorite entry joined with Movie."""

    id: int
    movie_id: int
    rating: float | None = None
    reaction: str | None = None
    is_favorite: bool = False
    updated_at: datetime
    movie: MovieSummary

    @field_validator("updated_at", mode="after")
    @classmethod
    def ensure_utc(cls, value: datetime) -> datetime:
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


class PersonalizedRecommendationRequest(BaseModel):
    """Options for POST /api/ai/personalized-recommendations."""

    limit: int = Field(default=5, ge=1, le=10)
    exclude_watched: bool = Field(default=True)


class PersonalizedRecommendedMovie(MovieSummary):
    """Verified MySQL Movie paired with a personalized AI explanation."""

    score: float = Field(..., description="Deterministic profile match score used for candidate ranking.")
    reason: str = Field(..., description="Personalized explanation grounded in DB movie + user profile.")


class PersonalizedRecommendationResponse(BaseModel):
    """Response returned by POST /api/ai/personalized-recommendations."""

    status: str = "ok"
    source: Literal["groq_personalized_db", "database_empty", "all_watched", "no_matches"]
    message: str
    profile_signals_used: dict[str, object]
    total_candidates: int
    model: str | None = None
    usage: AIUsageSummary | None = None
    recommendations: list[PersonalizedRecommendedMovie] = Field(default_factory=list)
