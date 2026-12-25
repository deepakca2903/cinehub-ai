"""Pydantic schemas for Director-Based Movie Discovery & Similar Style Engine."""

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StyleProfile(BaseModel):
    """Editable filmmaking style metadata used for TF-IDF similarity."""

    traits: list[str] = Field(default_factory=list)
    themes: list[str] = Field(default_factory=list)
    note: str | None = (
        "Editable recommendation metadata; not an absolute description of every film."
    )


class DirectorSummary(BaseModel):
    """Compact director card response for listings and search."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    tmdb_person_id: int | None = None
    name: str
    region: str
    profile_image_url: str | None = None
    biography: str | None = None
    known_for_department: str | None = "Directing"
    nationality: str | None = None
    supported_languages: list[str] = Field(default_factory=list)
    known_genres: list[str] = Field(default_factory=list)
    style_profile: StyleProfile | None = None
    popularity: float | None = None
    movie_count: int = 0
    is_curated: bool = False
    tmdb_synced: bool = False
    is_favorite: bool = False


class DirectorDetailResponse(DirectorSummary):
    """Detailed director view including filmography preview metadata."""

    last_synced_at: datetime | None = None
    tmdb_configured: bool = False

    @field_validator("last_synced_at", mode="after")
    @classmethod
    def ensure_utc(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


class DirectorMovieItem(BaseModel):
    """Real movie entry from local MySQL or live TMDB filmography."""

    id: int | None = None
    tmdb_id: int | None = None
    title: str
    genre: str | None = None
    language: str | None = None
    original_language: str | None = None
    description: str | None = None
    release_year: int | None = None
    rating: float | None = None
    duration_minutes: int | None = None
    popularity: float | None = None
    poster_url: str | None = None
    in_local_db: bool = True
    directors: list[str] = Field(default_factory=list)


class DirectorMoviesResponse(BaseModel):
    """Filtered and sorted director filmography."""

    director: DirectorSummary
    source: Literal["local_db", "local_and_tmdb", "empty"]
    total_local: int
    total_tmdb: int = 0
    tmdb_configured: bool = False
    message: str
    available_languages: list[str] = Field(default_factory=list)
    available_genres: list[str] = Field(default_factory=list)
    movies: list[DirectorMovieItem] = Field(default_factory=list)


class SimilarMovieRecommendation(BaseModel):
    """Movie recommended via scikit-learn TF-IDF + cosine similarity."""

    id: int
    title: str
    genre: str | None = None
    language: str | None = None
    description: str | None = None
    release_year: int | None = None
    rating: float | None = None
    duration_minutes: int | None = None
    poster_url: str | None = None
    directors: list[str] = Field(default_factory=list)
    similarity_score: float = Field(
        ..., ge=0.0, le=1.0, description="Genuine cosine similarity computed with TF-IDF."
    )
    matched_features: list[str] = Field(
        default_factory=list,
        description="Shared genres, themes, or TF-IDF terms explaining the similarity.",
    )
    explanation: str


class SimilarDirectorStyleResponse(BaseModel):
    """Response for GET /api/directors/{director_id}/similar."""

    director: DirectorSummary
    method: str = "TF-IDF + Cosine Similarity (scikit-learn)"
    note: str = (
        "Movies are ranked by metadata and text similarity rather than claiming "
        "another director shares the exact same filmmaking style."
    )
    total_compared: int
    recommendations: list[SimilarMovieRecommendation] = Field(default_factory=list)


class TMDBPersonResult(BaseModel):
    """Live TMDB person search hit."""

    tmdb_person_id: int
    name: str
    profile_image_url: str | None = None
    known_for_department: str = "Directing"
    popularity: float | None = None
    known_for: list[str] = Field(default_factory=list)
    in_local_db: bool = False
    local_director_id: int | None = None


class DirectorSearchResponse(BaseModel):
    """Combined local + live TMDB director search results."""

    query: str
    tmdb_configured: bool
    local_results: list[DirectorSummary] = Field(default_factory=list)
    tmdb_results: list[TMDBPersonResult] = Field(default_factory=list)
    tmdb_message: str | None = None


class FavoriteDirectorRequest(BaseModel):
    """Payload for POST /api/users/me/favorite-directors."""

    director_id: int = Field(..., ge=1)


class DirectorSyncResponse(BaseModel):
    """Result of syncing a director and their filmography from TMDB."""

    status: str = "ok"
    director: DirectorDetailResponse
    imported_movies: int
    updated_movies: int
    linked_credits: int
    message: str


class StyleProfileUpdateRequest(BaseModel):
    """Optional editable style profile metadata update."""

    traits: list[str] = Field(default_factory=list, max_length=12)
    themes: list[str] = Field(default_factory=list, max_length=15)
    note: str | None = Field(default=None, max_length=300)
