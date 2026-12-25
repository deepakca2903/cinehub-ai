"""Pydantic schemas for Phase 3.5 Natural-Language AI Movie Search."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.recommendations import AIUsageSummary

SortOption = Literal[
    "relevance",
    "rating_desc",
    "year_desc",
    "year_asc",
    "duration_asc",
]


class NaturalSearchRequest(BaseModel):
    """Natural-language query submitted to POST /api/ai/natural-search."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "query": "Find Telugu action movies released after 2020 with high ratings.",
                    "limit": 10,
                }
            ]
        }
    )

    query: str = Field(
        ...,
        min_length=3,
        max_length=500,
        description="Ordinary English sentence describing the movies to search for (3–500 characters).",
    )
    limit: int = Field(
        default=10,
        ge=1,
        le=20,
        description="Maximum number of matching database movies to return (1–20).",
    )

    @field_validator("query")
    @classmethod
    def clean_query(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if len(cleaned) < 3:
            raise ValueError("Please enter a search query of at least 3 characters.")
        if len(cleaned) > 500:
            raise ValueError("Search query must be 500 characters or fewer.")
        return cleaned


class ExtractedSearchFilters(BaseModel):
    """Validated structured search criteria extracted by Groq AI (never raw SQL)."""

    title: str | None = Field(default=None, description="Explicit movie title mentioned in the query.")
    director: str | None = Field(default=None, description="Director name explicitly requested (e.g., 'Lokesh Kanagaraj').")
    similar_to_director: str | None = Field(default=None, description="Reference director name for similar-style movies (e.g., 'Christopher Nolan').")
    keywords: list[str] = Field(default_factory=list, description="Theme or plot keywords extracted from the query.")
    genre: str | None = Field(default=None, description="Normalized movie genre filter.")
    language: str | None = Field(default=None, description="Movie language filter.")
    min_rating: float | None = Field(default=None, ge=0.0, le=10.0)
    max_rating: float | None = Field(default=None, ge=0.0, le=10.0)
    year_from: int | None = Field(default=None, ge=1888, le=2100, description="Inclusive start release year.")
    year_to: int | None = Field(default=None, ge=1888, le=2100, description="Inclusive end release year.")
    max_duration_minutes: int | None = Field(default=None, ge=1, le=600)
    similar_to: str | None = Field(default=None, description="Reference movie title for similarity search.")
    sort_by: SortOption = "relevance"
    interpretation: str = Field(
        default="",
        description="Short plain-English explanation of how the AI understood the query.",
    )


class NaturalSearchMovie(BaseModel):
    """Verified MySQL Movie record returned by natural-language search."""

    id: int
    title: str
    genre: str | None = None
    language: str | None = None
    description: str | None = None
    release_year: int | None = None
    rating: float | None = None
    duration_minutes: int | None = None
    poster_url: str | None = None
    match_reason: str = Field(
        ..., description="Transparent explanation of which extracted filters this DB record matched."
    )


class NaturalSearchResponse(BaseModel):
    """Response returned by POST /api/ai/natural-search."""

    status: str = "ok"
    source: Literal["db_matched", "database_empty", "no_matches"]
    query: str
    message: str
    filters: ExtractedSearchFilters
    total_results: int
    model: str | None = None
    usage: AIUsageSummary | None = None
    results: list[NaturalSearchMovie] = Field(default_factory=list)
