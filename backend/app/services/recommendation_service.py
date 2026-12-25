"""
Personalized & mood-based AI movie recommendation service (Phase 3.3 & 3.4).

Core guarantees:
1. Classifies natural-language moods strictly into CineHub's 10 supported mood categories.
2. Retrieves ONLY real movie records from the MySQL `movies` table via SQLAlchemy.
3. Uses Groq AI to analyze user preferences and select/explain matching database movies.
4. Strictly validates every movie_id returned by Groq against the queried DB map.
5. Never invents movie titles, IDs, descriptions, ratings, languages, or availability.
6. Never sends sensitive user data (email, password hash, tokens) to Groq.
"""

import json
import logging
import re
from typing import Any

import groq
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.movie import Movie
from app.models.user import User
from app.schemas.recommendations import (
    ALLOWED_GENRES,
    ALLOWED_MOODS,
    CONFIDENCE_LEVELS,
    RecommendationRequest,
)
from app.services.ai_service import AIServiceError, _create_groq_client

logger = logging.getLogger(__name__)

# Maximum candidate movies passed to Groq to keep prompt size & latency bounded
MAX_CANDIDATES_FOR_AI = 20

# Genre keyword aliases for safe SQL filtering
GENRE_SEARCH_TERMS: dict[str, tuple[str, ...]] = {
    "action": ("action",),
    "comedy": ("comedy",),
    "drama": ("drama",),
    "horror": ("horror",),
    "romance": ("romance", "romantic"),
    "thriller": ("thriller",),
    "science fiction": ("science fiction", "sci-fi", "scifi"),
    "adventure": ("adventure",),
}

# Mood affinity mapping used for deterministic candidate ranking (10 categories)
MOOD_GENRE_AFFINITY: dict[str, tuple[str, ...]] = {
    "happy": ("comedy", "adventure", "romance"),
    "sad": ("drama", "romance"),
    "romantic": ("romance", "drama", "comedy"),
    "adventurous": ("adventure", "action", "science fiction", "sci-fi"),
    "suspenseful": ("thriller", "horror", "action"),
    "relaxed": ("comedy", "drama", "romance"),
    "motivational": ("drama", "adventure", "action"),
    "emotional": ("drama", "romance"),
    "excited": ("action", "adventure", "science fiction", "sci-fi", "thriller"),
    "thoughtful": ("drama", "science fiction", "sci-fi", "thriller"),
}

MOOD_KEYWORDS: dict[str, tuple[str, ...]] = {
    "happy": ("joy", "laugh", "fun", "heartwarming", "uplifting", "friendship", "celebrat"),
    "sad": ("loss", "grief", "emotional", "tear", "lonely", "farewell", "memory", "poignant"),
    "romantic": ("love", "heart", "romance", "couple", "relationship", "destiny", "passion"),
    "adventurous": ("journey", "quest", "explore", "expedition", "mission", "world", "galaxy", "survival"),
    "suspenseful": ("mystery", "twist", "secret", "trap", "chase", "danger", "tense", "investigation"),
    "relaxed": ("gentle", "slice", "quiet", "warm", "peaceful", "weekend", "calm", "cozy"),
    "motivational": ("dream", "overcome", "inspire", "courage", "triumph", "rise", "persever", "achieve"),
    "emotional": ("family", "heartbreak", "bond", "forgiveness", "sacrifice", "healing", "touching", "moving"),
    "excited": ("explosive", "high-stakes", "fast", "battle", "adrenaline", "race", "heist", "intense"),
    "thoughtful": ("philosophy", "mind", "identity", "reality", "moral", "future", "time", "humanity"),
}

MOOD_DETECTION_SYSTEM_PROMPT = (
    "You are the CineHub AI mood classifier. "
    "Analyze the user's natural-language mood description and classify it into ONE primary mood "
    f"from this exact list: {', '.join(ALLOWED_MOODS)}.\n"
    "Also pick an optional secondary_mood from the same list (or null), "
    f"1 to 3 suggested_genres strictly from: {', '.join(ALLOWED_GENRES)}, "
    "a confidence level ('high', 'medium', or 'low'), "
    "and a warm 1-sentence summary acknowledging how the viewer feels.\n"
    "Respond ONLY with valid JSON (no markdown fences) matching:\n"
    '{"detected_mood": "<mood>", "secondary_mood": "<mood or null>", '
    '"suggested_genres": ["<genre>"], "confidence": "high|medium|low", '
    '"summary": "<1-sentence empathetic summary>"}'
)

RECOMMENDATION_SYSTEM_PROMPT = (
    "You are the CineHub AI recommendation engine. "
    "You will receive user preferences and a JSON list of REAL movies from the CineHub database. "
    "Your ONLY job is to select the best matching movies from that list (up to the requested limit) "
    "and write a concise, engaging 1-2 sentence explanation of why each movie fits the user's preferences.\n"
    "STRICT RULES:\n"
    "1. You may ONLY select movie_id values that appear in the provided candidate list.\n"
    "2. Never invent, rename, or suggest movies outside the candidate list.\n"
    "3. Do NOT invent ratings, release years, ticket prices, or plot facts not supported by the provided description/genre.\n"
    "4. If a description or rating is missing, rely honestly on the available title, genre, language, and year.\n"
    "5. Respond ONLY with valid JSON using this exact schema (no markdown code fences):\n"
    '{"recommendations": [{"movie_id": <int>, "reason": "<short explanation>"}]}'
)


def _score_candidate(movie: Movie, mood: str | None, genre: str | None) -> tuple[float, float]:
    """
    Score a DB movie for deterministic candidate ordering before sending to Groq.
    Returns (affinity_score, rating_tiebreaker).
    """
    score = 0.0
    movie_genre = (movie.genre or "").lower()
    movie_desc = (movie.description or "").lower()
    movie_title = (movie.title or "").lower()

    if genre:
        terms = GENRE_SEARCH_TERMS.get(genre, (genre,))
        if any(term in movie_genre for term in terms):
            score += 4.0

    if mood:
        for idx, g_term in enumerate(MOOD_GENRE_AFFINITY.get(mood, ())):
            if g_term in movie_genre:
                score += max(3.0 - idx * 0.6, 1.0)
                break
        keyword_hits = sum(
            1
            for kw in MOOD_KEYWORDS.get(mood, ())
            if kw in movie_desc or kw in movie_title
        )
        score += min(keyword_hits * 0.8, 2.4)

    rating_value = float(movie.rating) if movie.rating is not None else -1.0
    return (score, rating_value)


def _fetch_candidate_movies(db: Session, prefs: RecommendationRequest) -> tuple[int, list[Movie]]:
    """
    Fetch available candidate movies from MySQL safely using SQLAlchemy.

    Returns:
        (total_movies_in_db, ranked_candidates)
    """
    total_available = (
        db.scalar(select(func.count(Movie.id)).where(Movie.is_available.is_(True))) or 0
    )
    if total_available == 0:
        return 0, []

    stmt = select(Movie).where(Movie.is_available.is_(True))

    if prefs.genre:
        terms = GENRE_SEARCH_TERMS.get(prefs.genre, (prefs.genre,))
        stmt = stmt.where(or_(*(Movie.genre.ilike(f"%{term}%") for term in terms)))

    if prefs.language:
        stmt = stmt.where(Movie.language.ilike(f"%{prefs.language}%"))

    rows = list(db.scalars(stmt).all())
    if not rows:
        return total_available, []

    rows.sort(
        key=lambda m: _score_candidate(m, mood=prefs.mood, genre=prefs.genre),
        reverse=True,
    )
    return total_available, rows[:MAX_CANDIDATES_FOR_AI]


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    """Parse JSON safely even if a model wraps output in markdown fences."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned, flags=re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        # Attempt to extract outermost JSON object
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise ValueError("No valid JSON object found in AI response.")
        parsed = json.loads(cleaned[start : end + 1])

    if not isinstance(parsed, dict):
        raise ValueError("AI response JSON root must be an object.")
    return parsed


def _build_candidate_payload(candidates: list[Movie]) -> list[dict[str, Any]]:
    """Serialize strictly the non-sensitive DB fields Groq needs for ranking/explanations."""
    payload: list[dict[str, Any]] = []
    for movie in candidates:
        desc = (movie.description or "").strip()
        if len(desc) > 350:
            desc = desc[:347] + "..."
        payload.append(
            {
                "id": movie.id,
                "title": movie.title,
                "genre": movie.genre or "Not specified",
                "language": movie.language or "Not specified",
                "release_year": movie.release_year,
                "rating": movie.rating,
                "description": desc or "No description provided.",
            }
        )
    return payload


def _handle_groq_exception(exc: Exception, context: str) -> AIServiceError:
    """Map Groq SDK exceptions consistently without leaking credentials."""
    if isinstance(exc, groq.APITimeoutError):
        logger.warning("Groq %s request timed out: %s", context, exc)
        return AIServiceError(
            "The AI service took too long to respond. Please try again in a moment.",
            status_code=504,
            error_type="ai_timeout",
        )
    if isinstance(exc, groq.AuthenticationError):
        logger.error("Groq authentication failed during %s.", context)
        return AIServiceError(
            "The AI service rejected the server API key. Please check GROQ_API_KEY in backend/.env.",
            status_code=502,
            error_type="ai_authentication_error",
        )
    if isinstance(exc, groq.RateLimitError):
        logger.warning("Groq rate limit reached during %s: %s", context, exc)
        return AIServiceError(
            "The AI service is temporarily rate-limited. Please try again shortly.",
            status_code=429,
            error_type="ai_rate_limit",
        )
    if isinstance(exc, groq.APIConnectionError):
        logger.error("Could not reach Groq API during %s: %s", context, exc)
        return AIServiceError(
            "Unable to reach the Groq AI service right now. Check connectivity and try again.",
            status_code=503,
            error_type="ai_connection_error",
        )
    if isinstance(exc, groq.APIStatusError):
        logger.error("Groq API status error %s during %s: %s", exc.status_code, context, exc.message)
        return AIServiceError(
            "The Groq AI service encountered an error while processing your request.",
            status_code=502,
            error_type="ai_provider_error",
        )
    logger.error("Unexpected Groq error during %s: %s", context, exc)
    return AIServiceError(
        "An error occurred while communicating with the AI service.",
        status_code=502,
        error_type="ai_service_error",
    )


def _extract_usage(completion: Any) -> dict[str, int] | None:
    usage_obj = getattr(completion, "usage", None)
    if usage_obj is None:
        return None
    return {
        "prompt_tokens": int(getattr(usage_obj, "prompt_tokens", 0) or 0),
        "completion_tokens": int(getattr(usage_obj, "completion_tokens", 0) or 0),
        "total_tokens": int(getattr(usage_obj, "total_tokens", 0) or 0),
    }


def detect_mood_with_groq(mood_text: str) -> dict[str, Any]:
    """
    Use Groq AI to classify a user's natural-language mood description into one
    of CineHub AI's 10 supported mood categories.
    """
    client = _create_groq_client()

    try:
        completion = client.chat.completions.create(
            model=settings.groq_model,
            messages=[
                {"role": "system", "content": MOOD_DETECTION_SYSTEM_PROMPT},
                {"role": "user", "content": mood_text},
            ],
            temperature=0.2,
            max_tokens=max(settings.groq_max_tokens, 600),
            response_format={"type": "json_object"},
        )
    except groq.GroqError as exc:
        raise _handle_groq_exception(exc, "mood detection") from exc

    choices = getattr(completion, "choices", None) or []
    first_choice = choices[0] if choices else None
    raw_content = (getattr(getattr(first_choice, "message", None), "content", None) or "").strip()
    if not raw_content:
        raise AIServiceError(
            "The AI mood detector returned an empty response. Please try again.",
            status_code=502,
            error_type="ai_empty_response",
        )

    try:
        parsed = _extract_json_object(raw_content)
    except (ValueError, json.JSONDecodeError) as exc:
        logger.warning("Failed to parse Groq mood detection JSON: %s", exc)
        raise AIServiceError(
            "Could not parse the detected mood response. Please try again.",
            status_code=502,
            error_type="ai_invalid_response",
        ) from exc

    primary = str(parsed.get("detected_mood") or "").strip().lower()
    if primary not in ALLOWED_MOODS:
        logger.warning("Groq returned unsupported detected_mood=%r", primary)
        raise AIServiceError(
            "The AI returned an unrecognized mood category. Please rephrase your mood.",
            status_code=502,
            error_type="ai_invalid_mood",
        )

    raw_secondary = parsed.get("secondary_mood")
    secondary = None
    if isinstance(raw_secondary, str):
        candidate_sec = raw_secondary.strip().lower()
        if candidate_sec in ALLOWED_MOODS and candidate_sec != primary:
            secondary = candidate_sec

    raw_genres = parsed.get("suggested_genres")
    suggested_genres: list[str] = []
    if isinstance(raw_genres, list):
        for g in raw_genres:
            if isinstance(g, str):
                g_clean = g.strip().lower()
                if g_clean == "sci-fi":
                    g_clean = "science fiction"
                if g_clean in ALLOWED_GENRES and g_clean not in suggested_genres:
                    suggested_genres.append(g_clean)
    if not suggested_genres:
        # Derive safe defaults from mood affinity
        for affinity in MOOD_GENRE_AFFINITY.get(primary, ()):
            norm = "science fiction" if affinity == "sci-fi" else affinity
            if norm in ALLOWED_GENRES and norm not in suggested_genres:
                suggested_genres.append(norm)
            if len(suggested_genres) >= 2:
                break

    raw_conf = str(parsed.get("confidence") or "medium").strip().lower()
    confidence = raw_conf if raw_conf in CONFIDENCE_LEVELS else "medium"

    summary = str(parsed.get("summary") or "").strip()
    if not summary:
        summary = f"It sounds like you're in a {primary} mood — let's find matching films in the CineHub catalog."

    return {
        "status": "ok",
        "mood_text": mood_text,
        "detected_mood": primary,
        "secondary_mood": secondary,
        "suggested_genres": suggested_genres[:3],
        "confidence": confidence,
        "summary": summary,
        "model": getattr(completion, "model", None) or settings.groq_model,
        "usage": _extract_usage(completion),
    }


def _call_groq_for_recommendations(
    prefs: RecommendationRequest,
    candidates: list[Movie],
    user_first_name: str | None,
) -> tuple[list[dict[str, Any]], str, dict[str, int] | None]:
    """Send candidate DB movies and user preferences to Groq and parse structured selections."""
    client = _create_groq_client()

    user_context = {
        "viewer_first_name": user_first_name or "Guest",
        "preferences": {
            "mood": prefs.mood or "any",
            "mood_description": prefs.mood_text or None,
            "genre": prefs.genre or "any",
            "language": prefs.language or "any",
            "limit": min(prefs.limit, len(candidates)),
        },
        "candidate_movies": _build_candidate_payload(candidates),
    }

    try:
        completion = client.chat.completions.create(
            model=settings.groq_model,
            messages=[
                {"role": "system", "content": RECOMMENDATION_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": (
                        "Select and explain the best movies strictly from candidate_movies "
                        "using the viewer's preferences:\n"
                        f"{json.dumps(user_context, ensure_ascii=False)}"
                    ),
                },
            ],
            temperature=min(settings.groq_temperature, 0.5),
            max_tokens=max(settings.groq_max_tokens, 1024),
            response_format={"type": "json_object"},
        )
    except groq.GroqError as exc:
        raise _handle_groq_exception(exc, "recommendations") from exc

    choices = getattr(completion, "choices", None) or []
    first_choice = choices[0] if choices else None
    raw_content = (getattr(getattr(first_choice, "message", None), "content", None) or "").strip()
    if not raw_content:
        raise AIServiceError(
            "The AI recommendation service returned an empty response. Please try again.",
            status_code=502,
            error_type="ai_empty_response",
        )

    try:
        parsed = _extract_json_object(raw_content)
    except (ValueError, json.JSONDecodeError) as exc:
        logger.warning("Failed to parse Groq recommendation JSON: %s", exc)
        raise AIServiceError(
            "The AI recommendation response could not be parsed safely. Please try again.",
            status_code=502,
            error_type="ai_invalid_response",
        ) from exc

    items = parsed.get("recommendations")
    if not isinstance(items, list):
        raise AIServiceError(
            "The AI recommendation response had an unexpected format. Please try again.",
            status_code=502,
            error_type="ai_invalid_response",
        )

    model_name = getattr(completion, "model", None) or settings.groq_model
    return items, model_name, _extract_usage(completion)


def generate_personalized_recommendations(
    db: Session,
    prefs: RecommendationRequest,
    current_user: User,
) -> dict[str, Any]:
    """
    Generate personalized, DB-grounded movie recommendations using MySQL + Groq.

    Returns a dictionary conforming to RecommendationResponse.
    """
    preferences_applied = {
        "mood": prefs.mood,
        "mood_text": prefs.mood_text,
        "genre": prefs.genre,
        "language": prefs.language,
        "limit": prefs.limit,
    }

    total_available, candidates = _fetch_candidate_movies(db, prefs)

    if total_available == 0:
        return {
            "status": "ok",
            "source": "database_empty",
            "message": (
                "No movies are currently stored in the CineHub AI MySQL database. "
                "Add verified movie records to the `movies` table to generate AI recommendations."
            ),
            "preferences_applied": preferences_applied,
            "detected_mood": prefs.mood,
            "total_candidates": 0,
            "model": None,
            "usage": None,
            "recommendations": [],
        }

    if not candidates:
        return {
            "status": "ok",
            "source": "no_matches",
            "message": (
                "No movies in the database matched your selected genre or language filters. "
                "Try choosing a broader preference or setting filters to Any."
            ),
            "preferences_applied": preferences_applied,
            "detected_mood": prefs.mood,
            "total_candidates": 0,
            "model": None,
            "usage": None,
            "recommendations": [],
        }

    # Only pass the user's first name to Groq — never email or sensitive auth info
    first_name = (current_user.name or "").strip().split(" ")[0] or None
    ai_items, model_name, usage = _call_groq_for_recommendations(
        prefs=prefs,
        candidates=candidates,
        user_first_name=first_name,
    )

    candidate_map: dict[int, Movie] = {movie.id: movie for movie in candidates}
    seen_ids: set[int] = set()
    validated_recommendations: list[dict[str, Any]] = []

    for entry in ai_items:
        if not isinstance(entry, dict):
            continue
        raw_id = entry.get("movie_id")
        try:
            movie_id = int(raw_id)
        except (TypeError, ValueError):
            continue

        # Strictly reject hallucinated or duplicate movie IDs
        if movie_id not in candidate_map or movie_id in seen_ids:
            logger.warning("Rejected unverified or duplicate movie_id=%r from AI output.", raw_id)
            continue

        movie = candidate_map[movie_id]
        reason = str(entry.get("reason") or "").strip()
        if not reason:
            reason = "Selected from the CineHub catalog based on your preferences."

        seen_ids.add(movie_id)
        validated_recommendations.append(
            {
                "id": movie.id,
                "title": movie.title,
                "genre": movie.genre,
                "language": movie.language,
                "description": movie.description,
                "release_year": movie.release_year,
                "rating": movie.rating,
                "duration_minutes": movie.duration_minutes,
                "poster_url": movie.poster_url,
                "reason": reason,
            }
        )

        if len(validated_recommendations) >= prefs.limit:
            break

    if not validated_recommendations:
        raise AIServiceError(
            "The AI response did not reference any valid movies from the database. Please try again.",
            status_code=502,
            error_type="ai_invalid_movie_references",
        )

    count = len(validated_recommendations)
    return {
        "status": "ok",
        "source": "groq_grounded_db",
        "message": (
            f"Found {count} verified movie recommendation"
            f"{'s' if count != 1 else ''} from the CineHub AI database."
        ),
        "preferences_applied": preferences_applied,
        "detected_mood": prefs.mood,
        "total_candidates": len(candidates),
        "model": model_name,
        "usage": usage,
        "recommendations": validated_recommendations,
    }
