"""Pydantic schemas for Phase 3.3 & 3.4 Personalized & Mood-Based AI Movie Recommendations."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

ALLOWED_GENRES = (
    "action",
    "comedy",
    "drama",
    "horror",
    "romance",
    "thriller",
    "science fiction",
    "adventure",
)

ALLOWED_MOODS = (
    "happy",
    "sad",
    "romantic",
    "adventurous",
    "suspenseful",
    "relaxed",
    "motivational",
    "emotional",
    "excited",
    "thoughtful",
)

CONFIDENCE_LEVELS = ("high", "medium", "low")

# Accept common alias spellings (e.g., "sci-fi") and normalize cleanly
_GENRE_ALIASES = {
    "sci-fi": "science fiction",
    "scifi": "science fiction",
    "sci fi": "science fiction",
}


class MoodDetectionRequest(BaseModel):
    """Natural-language mood description submitted to POST /api/ai/detect-mood."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"mood_text": "I am sad and want something inspiring."}
            ]
        }
    )

    mood_text: str = Field(
        ...,
        min_length=3,
        max_length=500,
        description="Natural-language description of how the user is feeling (3–500 characters).",
    )

    @field_validator("mood_text")
    @classmethod
    def clean_mood_text(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if len(cleaned) < 3:
            raise ValueError("Please describe your mood in at least 3 characters.")
        if len(cleaned) > 500:
            raise ValueError("Mood description must be 500 characters or fewer.")
        return cleaned


class MoodDetectionResponse(BaseModel):
    """Classified mood returned by POST /api/ai/detect-mood."""

    status: str = "ok"
    mood_text: str
    detected_mood: str = Field(..., description="Primary mood category detected by Groq AI.")
    secondary_mood: str | None = Field(
        default=None, description="Optional secondary mood nuance."
    )
    suggested_genres: list[str] = Field(
        default_factory=list,
        description="Supported CineHub genres aligned with the detected mood.",
    )
    confidence: Literal["high", "medium", "low"] = "medium"
    summary: str = Field(
        ..., description="Short empathetic reflection describing the detected mood."
    )
    model: str | None = None
    usage: "AIUsageSummary | None" = None


class RecommendationRequest(BaseModel):
    """User preferences submitted to POST /api/ai/recommendations."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "mood": "adventurous",
                    "mood_text": "I want an exciting movie full of action and discovery.",
                    "genre": "science fiction",
                    "language": "English",
                    "limit": 5,
                }
            ]
        }
    )

    mood: str | None = Field(
        default=None,
        description=(
            "Desired mood: happy, sad, romantic, adventurous, suspenseful, "
            "relaxed, motivational, emotional, excited, or thoughtful."
        ),
    )
    mood_text: str | None = Field(
        default=None,
        max_length=500,
        description="Optional natural-language mood description used to personalize explanations.",
    )
    genre: str | None = Field(
        default=None,
        description=(
            "Preferred genre: action, comedy, drama, horror, romance, "
            "thriller, science fiction, or adventure."
        ),
    )
    language: str | None = Field(
        default=None,
        max_length=64,
        description="Optional preferred language (e.g., English, Hindi, Japanese).",
    )
    limit: int = Field(
        default=5,
        ge=1,
        le=10,
        description="Maximum number of movie recommendations to return (1–10).",
    )

    @field_validator("mood", mode="before")
    @classmethod
    def validate_mood(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = str(value).strip().lower()
        if not cleaned or cleaned == "any":
            return None
        if cleaned not in ALLOWED_MOODS:
            allowed = ", ".join(m.title() for m in ALLOWED_MOODS)
            raise ValueError(f"Unsupported mood '{value}'. Choose from: {allowed}.")
        return cleaned

    @field_validator("mood_text", mode="before")
    @classmethod
    def validate_mood_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = " ".join(str(value).split())
        if not cleaned:
            return None
        if len(cleaned) > 500:
            raise ValueError("Mood description must be 500 characters or fewer.")
        return cleaned

    @field_validator("genre", mode="before")
    @classmethod
    def validate_genre(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = str(value).strip().lower()
        if not cleaned or cleaned == "any":
            return None
        cleaned = _GENRE_ALIASES.get(cleaned, cleaned)
        if cleaned not in ALLOWED_GENRES:
            allowed = ", ".join(g.title() for g in ALLOWED_GENRES)
            raise ValueError(f"Unsupported genre '{value}'. Choose from: {allowed}.")
        return cleaned

    @field_validator("language", mode="before")
    @classmethod
    def validate_language(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = str(value).strip()
        if not cleaned or cleaned.lower() == "any":
            return None
        if len(cleaned) > 64:
            raise ValueError("Language must be 64 characters or fewer.")
        return cleaned


class AIUsageSummary(BaseModel):
    """Token usage summary returned by Groq when invoked."""

    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class RecommendedMovie(BaseModel):
    """A verified MySQL Movie record paired with a Groq-generated explanation."""

    id: int = Field(..., description="Actual primary key from the MySQL movies table.")
    title: str
    genre: str | None = None
    language: str | None = None
    description: str | None = None
    release_year: int | None = None
    rating: float | None = None
    duration_minutes: int | None = None
    poster_url: str | None = None
    reason: str = Field(
        ..., description="Short AI explanation grounded in the database record."
    )


class RecommendationResponse(BaseModel):
    """Response returned by POST /api/ai/recommendations."""

    status: str = "ok"
    source: Literal["groq_grounded_db", "database_empty", "no_matches"]
    message: str
    preferences_applied: dict[str, str | int | None]
    detected_mood: str | None = None
    total_candidates: int
    model: str | None = None
    usage: AIUsageSummary | None = None
    recommendations: list[RecommendedMovie] = Field(default_factory=list)
