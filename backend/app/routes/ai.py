"""AI assistant routes powered by Groq (Phase 3.1)."""

from fastapi import APIRouter

from app.schemas.ai import AIChatRequest, AIChatResponse, AIErrorResponse, AIUsage
from app.services.ai_service import generate_movie_assistant_reply

router = APIRouter(prefix="/api/ai", tags=["AI Assistant"])


@router.post(
    "/chat",
    response_model=AIChatResponse,
    summary="Chat with the CineHub AI Movie Assistant",
    description=(
        "Accepts a user's movie-related question, forwards it to the Groq API with "
        "the CineHub AI movie assistant system prompt, and returns the AI response "
        "along with the active model and token usage."
    ),
    responses={
        422: {
            "model": AIErrorResponse,
            "description": "Validation error (missing, blank, too short, or >1000 char message).",
        },
        429: {
            "model": AIErrorResponse,
            "description": "Groq API rate limit temporarily reached.",
        },
        502: {
            "model": AIErrorResponse,
            "description": "Groq API rejected the request or returned an empty/invalid response.",
        },
        503: {
            "model": AIErrorResponse,
            "description": "GROQ_API_KEY is missing in backend/.env or Groq is unreachable.",
        },
        504: {
            "model": AIErrorResponse,
            "description": "Groq API request timed out.",
        },
    },
)
def chat_with_ai(payload: AIChatRequest) -> AIChatResponse:
    """Send a movie-related question to Groq and return the assistant's reply."""
    result = generate_movie_assistant_reply(payload.message)
    usage = AIUsage(**result["usage"]) if result.get("usage") is not None else None
    return AIChatResponse(
        status="ok",
        reply=result["reply"],
        model=result["model"],
        usage=usage,
    )


