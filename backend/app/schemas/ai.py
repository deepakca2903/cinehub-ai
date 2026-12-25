"""Pydantic schemas for CineHub AI Groq chat endpoints (Phase 3.1)."""

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AIChatRequest(BaseModel):
    """Request body for POST /api/ai/chat."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "message": "What does the ending of Inception leave open to interpretation?"
                }
            ]
        }
    )

    message: str = Field(
        ...,
        min_length=2,
        max_length=1000,
        description="A movie-related question for the CineHub AI assistant (2–1000 characters).",
    )

    @field_validator("message")
    @classmethod
    def clean_message(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Please enter a movie question of at least 2 characters.")
        if len(cleaned) > 1000:
            raise ValueError("Message must be 1000 characters or fewer.")
        return cleaned


class AIUsage(BaseModel):
    """Token usage summary returned by Groq."""

    prompt_tokens: int = Field(..., description="Number of input prompt tokens used.")
    completion_tokens: int = Field(..., description="Number of output completion tokens used.")
    total_tokens: int = Field(..., description="Total tokens consumed by the request.")


class AIChatResponse(BaseModel):
    """Successful response body returned by POST /api/ai/chat."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "status": "ok",
                    "reply": "Inception intentionally cuts to black before showing whether the spinning top falls, leaving viewers to decide whether Cobb is awake or still dreaming.",
                    "model": "llama-3.3-70b-versatile",
                    "usage": {
                        "prompt_tokens": 112,
                        "completion_tokens": 42,
                        "total_tokens": 154,
                    },
                }
            ]
        }
    )

    status: str = Field(default="ok", description="Request status indicator.")
    reply: str = Field(..., description="The assistant's answer from Groq.")
    model: str = Field(..., description="The Groq model used to generate the reply.")
    usage: AIUsage | None = Field(
        default=None,
        description="Optional token usage statistics returned by Groq.",
    )


class AIErrorResponse(BaseModel):
    """Structured error response documented in Swagger."""

    status: str = Field(default="error")
    error_type: str = Field(..., description="Machine-readable error identifier.")
    message: str = Field(..., description="Human-readable explanation of the error.")


