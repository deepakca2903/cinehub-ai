"""
Personalized AI movie recommendation engine & profile service (Phase 3.6).

Signals considered:
- Saved favorite genres & preferred languages
- Preferred movie types (classic, modern, short runtime, epic, critically acclaimed, etc.)
- Preferred release period & rating range
- Watch history (excludes already watched movies when exclude_watched=True)
- User ratings (boosts genres/languages of >= 7.5, penalizes <= 4.5)
- Likes / dislikes / favorites (boosts liked/favorited taste, excludes disliked movies)

All recommendations come strictly from the existing MySQL `movies` table.
Groq AI generates personalized explanations and every returned movie_id is
validated against the candidate DB map. Never leaks email or sensitive auth data.
"""

from collections import Counter
import json
import logging
import re
from typing import Any

import groq
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.director import Director, FavoriteDirector, MovieDirector
from app.models.movie import Movie
from app.models.personalization import UserMovieFeedback, UserPreference, WatchHistory
from app.models.user import User, utcnow_naive
from app.schemas.personalization import (
    MovieFeedbackUpdate,
    PersonalizedRecommendationRequest,
    UserPreferencesUpdate,
)
from app.services.ai_service import AIServiceError, _create_groq_client
from app.services.recommendation_service import (
    _extract_json_object,
    _extract_usage,
    _handle_groq_exception,
)

logger = logging.getLogger(__name__)

MAX_PERSONALIZED_CANDIDATES = 20

PERSONALIZED_SYSTEM_PROMPT = (
    "You are CineHub AI's personalized movie recommender. "
    "You will receive a viewer's non-sensitive taste profile (favorite genres, "
    "preferred languages, movie types, rating range, release period, and titles they liked/rated) "
    "plus a JSON list of REAL candidate movies from the CineHub MySQL database.\n"
    "Select up to the requested limit of the BEST matching movies strictly from candidate_movies, "
    "and write a concise, warm 1-2 sentence personalized explanation referencing how each movie "
    "aligns with the viewer's actual preferences, liked movies, or ratings.\n"
    "STRICT RULES:\n"
    "1. Only use movie_id values present in candidate_movies.\n"
    "2. Never invent movie titles, IDs, ratings, cast, or availability.\n"
    "3. Do NOT claim the viewer liked/watched a movie unless listed in the profile summary.\n"
    "4. Respond ONLY with valid JSON (no markdown fences) matching:\n"
    '{"recommendations": [{"movie_id": <int>, "reason": "<personalized explanation>"}]}'
)


def _split_genres(raw_genre: str | None) -> list[str]:
    if not raw_genre:
        return []
    return [part.strip().lower() for part in re.split(r"[,/|]", raw_genre) if part.strip()]


def _matches_release_period(year: int | None, period: str | None) -> bool:
    if not period or period == "any" or year is None:
        return True
    if period == "classic":
        return year < 2000
    if period == "2000s":
        return 2000 <= year <= 2009
    if period == "2010s":
        return 2010 <= year <= 2019
    if period == "modern":
        return year >= 2020
    return True


def _normalize_genre_token(token: str) -> str:
    low = token.strip().lower()
    if low in {"sci-fi", "scifi", "science-fiction"}:
        return "science fiction"
    return low


def get_or_default_preferences(db: Session, user_id: int) -> dict[str, Any]:
    pref = db.scalars(
        select(UserPreference).where(UserPreference.user_id == user_id)
    ).first()
    if pref is None:
        return {
            "favorite_genres": [],
            "preferred_languages": [],
            "preferred_movie_types": [],
            "release_period": "any",
            "min_rating": None,
            "max_rating": None,
            "actors_supported": False,
            "updated_at": None,
        }
    return {
        "favorite_genres": list(pref.favorite_genres or []),
        "preferred_languages": list(pref.preferred_languages or []),
        "preferred_movie_types": list(pref.preferred_movie_types or []),
        "release_period": pref.release_period or "any",
        "min_rating": pref.min_rating,
        "max_rating": pref.max_rating,
        "actors_supported": False,
        "updated_at": pref.updated_at,
    }


def upsert_preferences(
    db: Session, user_id: int, payload: UserPreferencesUpdate
) -> UserPreference:
    pref = db.scalars(
        select(UserPreference).where(UserPreference.user_id == user_id)
    ).first()
    if pref is None:
        pref = UserPreference(
            user_id=user_id,
            favorite_genres=payload.favorite_genres,
            preferred_languages=payload.preferred_languages,
            preferred_movie_types=payload.preferred_movie_types,
            release_period=payload.release_period or "any",
            min_rating=payload.min_rating,
            max_rating=payload.max_rating,
        )
        db.add(pref)
    else:
        pref.favorite_genres = payload.favorite_genres
        pref.preferred_languages = payload.preferred_languages
        pref.preferred_movie_types = payload.preferred_movie_types
        pref.release_period = payload.release_period or "any"
        pref.min_rating = payload.min_rating
        pref.max_rating = payload.max_rating
        pref.updated_at = utcnow_naive()

    db.commit()
    db.refresh(pref)
    return pref


def list_watch_history(db: Session, user_id: int) -> list[tuple[WatchHistory, Movie]]:
    stmt = (
        select(WatchHistory, Movie)
        .join(Movie, WatchHistory.movie_id == Movie.id)
        .where(WatchHistory.user_id == user_id)
        .order_by(WatchHistory.watched_at.desc(), WatchHistory.id.desc())
    )
    return list(db.execute(stmt).all())


def add_watch_history(db: Session, user_id: int, movie_id: int) -> tuple[WatchHistory, Movie] | None:
    movie = db.get(Movie, movie_id)
    if movie is None:
        return None

    existing = db.scalars(
        select(WatchHistory).where(
            WatchHistory.user_id == user_id,
            WatchHistory.movie_id == movie_id,
        )
    ).first()
    if existing is not None:
        existing.watched_at = utcnow_naive()
        db.commit()
        db.refresh(existing)
        return existing, movie

    entry = WatchHistory(user_id=user_id, movie_id=movie_id, watched_at=utcnow_naive())
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry, movie


def remove_watch_history(db: Session, user_id: int, movie_id: int) -> bool:
    existing = db.scalars(
        select(WatchHistory).where(
            WatchHistory.user_id == user_id,
            WatchHistory.movie_id == movie_id,
        )
    ).first()
    if existing is None:
        return False
    db.delete(existing)
    db.commit()
    return True


def list_user_feedback(db: Session, user_id: int) -> list[tuple[UserMovieFeedback, Movie]]:
    stmt = (
        select(UserMovieFeedback, Movie)
        .join(Movie, UserMovieFeedback.movie_id == Movie.id)
        .where(UserMovieFeedback.user_id == user_id)
        .order_by(UserMovieFeedback.updated_at.desc(), UserMovieFeedback.id.desc())
    )
    return list(db.execute(stmt).all())


def upsert_user_feedback(
    db: Session, user_id: int, movie_id: int, payload: MovieFeedbackUpdate
) -> tuple[UserMovieFeedback, Movie] | None:
    movie = db.get(Movie, movie_id)
    if movie is None:
        return None

    entry = db.scalars(
        select(UserMovieFeedback).where(
            UserMovieFeedback.user_id == user_id,
            UserMovieFeedback.movie_id == movie_id,
        )
    ).first()
    if entry is None:
        entry = UserMovieFeedback(
            user_id=user_id,
            movie_id=movie_id,
            rating=payload.rating,
            reaction=payload.reaction,
            is_favorite=payload.is_favorite,
        )
        db.add(entry)
    else:
        entry.rating = payload.rating
        entry.reaction = payload.reaction
        entry.is_favorite = payload.is_favorite
        entry.updated_at = utcnow_naive()

    db.commit()
    db.refresh(entry)
    return entry, movie


def delete_user_feedback(db: Session, user_id: int, movie_id: int) -> bool:
    entry = db.scalars(
        select(UserMovieFeedback).where(
            UserMovieFeedback.user_id == user_id,
            UserMovieFeedback.movie_id == movie_id,
        )
    ).first()
    if entry is None:
        return False
    db.delete(entry)
    db.commit()
    return True


def _score_movie_for_user(
    movie: Movie,
    fav_genres: set[str],
    pref_langs: set[str],
    pref_types: set[str],
    release_period: str,
    min_rating: float | None,
    max_rating: float | None,
    positive_genre_weights: Counter[str],
    negative_genre_weights: Counter[str],
    positive_lang_weights: Counter[str],
    negative_lang_weights: Counter[str],
) -> float:
    score = 0.0
    movie_genres = {_normalize_genre_token(g) for g in _split_genres(movie.genre)}
    movie_lang = (movie.language or "").strip().lower()

    # Explicit user preferences
    if fav_genres:
        matched_genres = movie_genres & fav_genres
        score += len(matched_genres) * 4.5
    if pref_langs and movie_lang in pref_langs:
        score += 3.5

    # Learned feedback affinities (likes, favorites, high/low ratings)
    for g in movie_genres:
        score += min(positive_genre_weights.get(g, 0) * 2.0, 6.0)
        score -= min(negative_genre_weights.get(g, 0) * 2.0, 5.0)
    if movie_lang:
        score += min(positive_lang_weights.get(movie_lang, 0) * 1.5, 4.5)
        score -= min(negative_lang_weights.get(movie_lang, 0) * 1.5, 3.0)

    # Release period preference
    if release_period != "any" and movie.release_year is not None:
        if _matches_release_period(movie.release_year, release_period):
            score += 2.0
        else:
            score -= 1.5

    # Rating range preference
    if movie.rating is not None:
        if min_rating is not None and movie.rating < min_rating:
            score -= 3.0
        if max_rating is not None and movie.rating > max_rating:
            score -= 3.0
        # Base quality bonus (scaled gently)
        score += float(movie.rating) * 0.35

    # Movie type hints
    if "classic" in pref_types and movie.release_year and movie.release_year < 2000:
        score += 1.5
    if "modern" in pref_types and movie.release_year and movie.release_year >= 2015:
        score += 1.5
    if "critically acclaimed" in pref_types and movie.rating and movie.rating >= 8.5:
        score += 1.8
    if "short runtime" in pref_types and movie.duration_minutes and movie.duration_minutes <= 115:
        score += 1.5
    if "epic" in pref_types and movie.duration_minutes and movie.duration_minutes >= 145:
        score += 1.5
    if "feel-good" in pref_types and (movie_genres & {"comedy", "romance"}):
        score += 1.2
    if "mind-bending" in pref_types and (movie_genres & {"science fiction", "thriller"}):
        score += 1.5

    return round(score, 2)


def generate_user_personalized_recommendations(
    db: Session,
    current_user: User,
    payload: PersonalizedRecommendationRequest,
) -> dict[str, Any]:
    """Generate personalized movie recommendations from MySQL + user profile + Groq AI."""
    all_movies = list(
        db.scalars(select(Movie).where(Movie.is_available.is_(True))).all()
    )
    if not all_movies:
        return {
            "status": "ok",
            "source": "database_empty",
            "message": "No movies are currently available in the CineHub AI database.",
            "profile_signals_used": {},
            "total_candidates": 0,
            "model": None,
            "usage": None,
            "recommendations": [],
        }

    prefs = get_or_default_preferences(db, current_user.id)
    watched_rows = list_watch_history(db, current_user.id)
    feedback_rows = list_user_feedback(db, current_user.id)

    # Load user's favourite directors & their directed movie IDs (Phase: Director Discovery)
    fav_director_rows = db.execute(
        select(Director.id, Director.name)
        .join(FavoriteDirector, FavoriteDirector.director_id == Director.id)
        .where(FavoriteDirector.user_id == current_user.id)
    ).all()
    fav_director_ids = {did for did, _ in fav_director_rows}
    fav_director_names = [name for _, name in fav_director_rows]
    fav_director_movie_ids: set[int] = set()
    if fav_director_ids:
        fav_director_movie_ids = set(
            db.scalars(
                select(MovieDirector.movie_id).where(
                    MovieDirector.director_id.in_(fav_director_ids)
                )
            ).all()
        )

    watched_ids = {entry.movie_id for entry, _ in watched_rows}
    disliked_ids = {
        entry.movie_id for entry, _ in feedback_rows if entry.reaction == "dislike"
    }

    # Build learned genre/language affinity counters from feedback
    pos_genres: Counter[str] = Counter()
    neg_genres: Counter[str] = Counter()
    pos_langs: Counter[str] = Counter()
    neg_langs: Counter[str] = Counter()
    liked_titles: list[str] = []
    disliked_titles: list[str] = []
    high_rated_titles: list[str] = []

    for fb, movie in feedback_rows:
        m_genres = [_normalize_genre_token(g) for g in _split_genres(movie.genre)]
        m_lang = (movie.language or "").strip().lower()
        is_positive = (
            fb.reaction == "like"
            or fb.is_favorite
            or (fb.rating is not None and fb.rating >= 7.5)
        )
        is_negative = fb.reaction == "dislike" or (fb.rating is not None and fb.rating <= 4.5)

        if is_positive:
            for g in m_genres:
                pos_genres[g] += 1
            if m_lang:
                pos_langs[m_lang] += 1
            if fb.is_favorite or fb.reaction == "like":
                liked_titles.append(movie.title)
            if fb.rating is not None and fb.rating >= 7.5:
                high_rated_titles.append(f"{movie.title} ({fb.rating:.1f}/10)")

        if is_negative:
            for g in m_genres:
                neg_genres[g] += 1
            if m_lang:
                neg_langs[m_lang] += 1
            if fb.reaction == "dislike":
                disliked_titles.append(movie.title)

    # Filter out watched (if requested) and explicitly disliked movies
    candidates = [
        m
        for m in all_movies
        if (not payload.exclude_watched or m.id not in watched_ids)
        and m.id not in disliked_ids
    ]

    profile_signals = {
        "favorite_genres": prefs["favorite_genres"],
        "preferred_languages": prefs["preferred_languages"],
        "preferred_movie_types": prefs["preferred_movie_types"],
        "release_period": prefs["release_period"],
        "min_rating": prefs["min_rating"],
        "max_rating": prefs["max_rating"],
        "watched_count": len(watched_ids),
        "excluded_watched": payload.exclude_watched,
        "liked_or_favorite_count": len(liked_titles),
        "disliked_count": len(disliked_titles),
        "ratings_count": sum(1 for fb, _ in feedback_rows if fb.rating is not None),
        "favorite_directors": fav_director_names,
    }

    if not candidates:
        return {
            "status": "ok",
            "source": "all_watched" if watched_ids else "no_matches",
            "message": (
                "You have already watched or disliked all available movies in the catalog. "
                "Disable 'Exclude watched movies' to see rewatch suggestions."
                if watched_ids
                else "No eligible movies remain after filtering disliked entries."
            ),
            "profile_signals_used": profile_signals,
            "total_candidates": 0,
            "model": None,
            "usage": None,
            "recommendations": [],
        }

    fav_genres_set = {_normalize_genre_token(g) for g in prefs["favorite_genres"]}
    pref_langs_set = {lang.strip().lower() for lang in prefs["preferred_languages"]}
    pref_types_set = {t.strip().lower() for t in prefs["preferred_movie_types"]}

    scored_candidates: list[tuple[Movie, float]] = [
        (
            m,
            round(
                _score_movie_for_user(
                    movie=m,
                    fav_genres=fav_genres_set,
                    pref_langs=pref_langs_set,
                    pref_types=pref_types_set,
                    release_period=prefs["release_period"],
                    min_rating=prefs["min_rating"],
                    max_rating=prefs["max_rating"],
                    positive_genre_weights=pos_genres,
                    negative_genre_weights=neg_genres,
                    positive_lang_weights=pos_langs,
                    negative_lang_weights=neg_langs,
                )
                + (4.0 if m.id in fav_director_movie_ids else 0.0),
                2,
            ),
        )
        for m in candidates
    ]
    scored_candidates.sort(key=lambda pair: (pair[1], pair[0].rating or -1.0), reverse=True)
    top_candidates = scored_candidates[:MAX_PERSONALIZED_CANDIDATES]

    first_name = (current_user.name or "").strip().split(" ")[0] or "Viewer"
    ai_context = {
        "viewer_first_name": first_name,
        "limit": min(payload.limit, len(top_candidates)),
        "user_profile": {
            "favorite_genres": prefs["favorite_genres"],
            "preferred_languages": prefs["preferred_languages"],
            "preferred_movie_types": prefs["preferred_movie_types"],
            "release_period": prefs["release_period"],
            "rating_range": {
                "min": prefs["min_rating"],
                "max": prefs["max_rating"],
            },
            "liked_or_favorited_titles": liked_titles[:6],
            "highly_rated_titles": high_rated_titles[:6],
            "disliked_titles": disliked_titles[:6],
            "favorite_directors": fav_director_names[:6],
            "watched_count": len(watched_ids),
        },
        "candidate_movies": [
            {
                "id": m.id,
                "title": m.title,
                "genre": m.genre or "Not specified",
                "language": m.language or "Not specified",
                "release_year": m.release_year,
                "rating": m.rating,
                "duration_minutes": m.duration_minutes,
                "match_score": score,
                "description": ((m.description or "")[:300] or "No description provided."),
            }
            for m, score in top_candidates
        ],
    }

    client = _create_groq_client()
    try:
        completion = client.chat.completions.create(
            model=settings.groq_model,
            messages=[
                {"role": "system", "content": PERSONALIZED_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": (
                        "Recommend the best personalized movies strictly from candidate_movies:\n"
                        f"{json.dumps(ai_context, ensure_ascii=False)}"
                    ),
                },
            ],
            temperature=min(settings.groq_temperature, 0.5),
            max_tokens=max(settings.groq_max_tokens, 1024),
            response_format={"type": "json_object"},
        )
    except groq.GroqError as exc:
        raise _handle_groq_exception(exc, "personalized recommendations") from exc

    choices = getattr(completion, "choices", None) or []
    first_choice = choices[0] if choices else None
    raw_content = (getattr(getattr(first_choice, "message", None), "content", None) or "").strip()
    if not raw_content:
        raise AIServiceError(
            "The personalized AI recommender returned an empty response. Please try again.",
            status_code=502,
            error_type="ai_empty_response",
        )

    try:
        parsed = _extract_json_object(raw_content)
    except (ValueError, json.JSONDecodeError) as exc:
        logger.warning("Failed to parse Groq personalized JSON: %s", exc)
        raise AIServiceError(
            "The personalized AI recommendation response could not be parsed safely.",
            status_code=502,
            error_type="ai_invalid_response",
        ) from exc

    items = parsed.get("recommendations")
    if not isinstance(items, list):
        raise AIServiceError(
            "The personalized AI response had an unexpected format.",
            status_code=502,
            error_type="ai_invalid_response",
        )

    candidate_map: dict[int, tuple[Movie, float]] = {m.id: (m, score) for m, score in top_candidates}
    seen_ids: set[int] = set()
    recommendations: list[dict[str, Any]] = []

    for entry in items:
        if not isinstance(entry, dict):
            continue
        try:
            movie_id = int(entry.get("movie_id"))
        except (TypeError, ValueError):
            continue
        if movie_id not in candidate_map or movie_id in seen_ids:
            logger.warning("Rejected unverified or duplicate personalized movie_id=%r", entry.get("movie_id"))
            continue

        movie, score = candidate_map[movie_id]
        reason = str(entry.get("reason") or "").strip() or (
            "Picked from the CineHub catalog based on your taste profile and ratings."
        )
        seen_ids.add(movie_id)
        recommendations.append(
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
                "score": score,
                "reason": reason,
            }
        )
        if len(recommendations) >= payload.limit:
            break

    if not recommendations:
        raise AIServiceError(
            "The AI response did not reference any valid movies from your candidate list.",
            status_code=502,
            error_type="ai_invalid_movie_references",
        )

    count = len(recommendations)
    return {
        "status": "ok",
        "source": "groq_personalized_db",
        "message": (
            f"Generated {count} personalized recommendation{'s' if count != 1 else ''} "
            "from the CineHub AI database."
        ),
        "profile_signals_used": profile_signals,
        "total_candidates": len(top_candidates),
        "model": getattr(completion, "model", None) or settings.groq_model,
        "usage": _extract_usage(completion),
        "recommendations": recommendations,
    }
