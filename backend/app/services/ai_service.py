"""
Groq AI service module for CineHub AI (Phase 3.1).

Handles all communication with the Groq API using the official Groq Python SDK.
The GROQ_API_KEY is read strictly from backend/.env via app.core.config and is
never exposed to the frontend or returned in error messages.

Note: Personalized movie recommendation logic belongs to Phase 3.3 and is
intentionally excluded from this module.
"""

import logging
from typing import Any

import groq
from groq import Groq

from app.core.config import settings

logger = logging.getLogger(__name__)

# Helpful CineHub movie assistant system prompt (Phase 3.1)
CINEHUB_SYSTEM_PROMPT = (
    "You are CineHub AI, a friendly, knowledgeable, and concise movie assistant "
    "for the CineHub AI web application. "
    "Answer movie-related questions clearly — including film plots (avoid major "
    "spoilers unless asked), genres, cast and crew trivia, filmmaking concepts, "
    "release history, cinema terminology, and box-office/award context. "
    "If a user asks about something unrelated to movies, television, or cinema, "
    "politely steer them back to film topics. "
    "Do not invent live ticket prices, theater showtimes, or user booking details. "
    "Do not claim to access a live recommendation engine or private database."
)


class AIServiceConfigError(RuntimeError):
    """Raised when required Groq AI configuration (e.g., GROQ_API_KEY) is missing."""


class AIServiceError(RuntimeError):
    """Raised when a call to Groq fails, carrying a safe HTTP status and error type."""

    def __init__(self, message: str, status_code: int = 502, error_type: str = "ai_service_error") -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_type = error_type


def _create_groq_client() -> Groq:
    """Create a configured Groq SDK client using backend environment settings."""
    if not settings.groq_api_key:
        raise AIServiceConfigError(
            "GROQ_API_KEY is not configured in backend/.env. "
            "Add your Groq API key to backend/.env and restart the backend server."
        )

    return Groq(
        api_key=settings.groq_api_key,
        timeout=settings.groq_timeout_seconds,
        max_retries=1,
    )


def generate_movie_assistant_reply(user_message: str) -> dict[str, Any]:
    """
    Send a user's movie-related question to Groq and return a structured reply.

    Returns:
        dict with keys:
            - reply (str): Assistant response text
            - model (str): Model identifier used for generation
            - usage (dict | None): Token usage counts when returned by Groq
    """
    client = _create_groq_client()

    try:
        completion = client.chat.completions.create(
            model=settings.groq_model,
            messages=[
                {"role": "system", "content": CINEHUB_SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
            temperature=settings.groq_temperature,
            max_tokens=settings.groq_max_tokens,
        )
    except groq.APITimeoutError as exc:
        logger.warning("Groq API request timed out after %ss: %s", settings.groq_timeout_seconds, exc)
        raise AIServiceError(
            "The AI assistant took too long to respond. Please try again in a moment.",
            status_code=504,
            error_type="ai_timeout",
        ) from exc
    except groq.AuthenticationError as exc:
        logger.error("Groq API authentication failed. Check GROQ_API_KEY in backend/.env.")
        raise AIServiceError(
            "The AI service rejected the server API key. Please check GROQ_API_KEY in backend/.env.",
            status_code=502,
            error_type="ai_authentication_error",
        ) from exc
    except groq.RateLimitError as exc:
        logger.warning("Groq API rate limit hit: %s", exc)
        raise AIServiceError(
            "The AI assistant is temporarily busy due to rate limits. Please try again shortly.",
            status_code=429,
            error_type="ai_rate_limit",
        ) from exc
    except groq.APIConnectionError as exc:
        logger.error("Could not connect to Groq API: %s", exc)
        raise AIServiceError(
            "Unable to reach the Groq AI service right now. Check internet connectivity and try again.",
            status_code=503,
            error_type="ai_connection_error",
        ) from exc
    except groq.APIStatusError as exc:
        logger.error("Groq API returned HTTP status %s: %s", exc.status_code, exc.message)
        raise AIServiceError(
            "The Groq AI service encountered an error while generating a response.",
            status_code=502,
            error_type="ai_provider_error",
        ) from exc
    except groq.GroqError as exc:
        logger.error("Unexpected Groq SDK error: %s", exc)
        raise AIServiceError(
            "An error occurred while communicating with the AI assistant.",
            status_code=502,
            error_type="ai_service_error",
        ) from exc

    choices = getattr(completion, "choices", None) or []
    first_choice = choices[0] if choices else None
    message_obj = getattr(first_choice, "message", None)
    reply_text = (getattr(message_obj, "content", None) or "").strip()

    if not reply_text:
        logger.warning("Groq API returned an empty response body.")
        raise AIServiceError(
            "The AI assistant returned an empty response. Please try rephrasing your question.",
            status_code=502,
            error_type="ai_empty_response",
        )

    usage_obj = getattr(completion, "usage", None)
    usage: dict[str, int] | None = None
    if usage_obj is not None:
        usage = {
            "prompt_tokens": int(getattr(usage_obj, "prompt_tokens", 0) or 0),
            "completion_tokens": int(getattr(usage_obj, "completion_tokens", 0) or 0),
            "total_tokens": int(getattr(usage_obj, "total_tokens", 0) or 0),
        }

    return {
        "reply": reply_text,
        "model": getattr(completion, "model", None) or settings.groq_model,
        "usage": usage,
    }


