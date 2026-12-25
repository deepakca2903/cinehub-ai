"""
Natural-language AI movie search service (Phase 3.5).

Security & accuracy guarantees:
1. Uses Groq AI ONLY to extract structured JSON search filters — never generates
   or executes AI-produced SQL queries.
2. Strictly validates and sanitizes every extracted filter before querying MySQL.
3. Uses parameterized SQLAlchemy ORM queries exclusively against the existing
   `movies` table in `cinehub_ai_db`.
4. Never invents movie titles, IDs, ratings, durations, descriptions, or posters.
5. Eliminates duplicate movie records by primary key.
"""

import json
import logging
import re
from typing import Any

import groq
from sqlalchemy import func, or_, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.director import Director, MovieDirector
from app.models.movie import Movie
from app.schemas.search import ExtractedSearchFilters, NaturalSearchRequest
from app.services.ai_service import AIServiceError, _create_groq_client
from app.services.director_service import get_similar_style_movies
from app.services.recommendation_service import (
    GENRE_SEARCH_TERMS,
    _extract_json_object,
    _extract_usage,
    _handle_groq_exception,
)

logger = logging.getLogger(__name__)

# Genre alias map so natural phrasing maps cleanly to DB search terms
_EXTRA_GENRE_TERMS: dict[str, tuple[str, ...]] = {
    **GENRE_SEARCH_TERMS,
    "sci-fi": ("science fiction", "sci-fi", "scifi"),
    "scifi": ("science fiction", "sci-fi", "scifi"),
    "science-fiction": ("science fiction", "sci-fi", "scifi"),
    "mystery": ("mystery",),
    "crime": ("crime",),
    "animation": ("animation", "animated"),
    "documentary": ("documentary",),
    "family": ("family",),
    "fantasy": ("fantasy",),
    "biography": ("biography", "biopic"),
    "history": ("history", "historical"),
}

_VALID_SORT_OPTIONS = {
    "relevance",
    "rating_desc",
    "year_desc",
    "year_asc",
    "duration_asc",
}

NATURAL_SEARCH_SYSTEM_PROMPT = (
    "You are CineHub AI's natural-language movie search parser. "
    "Convert the user's English search sentence into structured JSON filters. "
    "NEVER output SQL queries.\n"
    "Rules:\n"
    "- Extract only what the user implies; use null for unspecified fields.\n"
    "- For 'after YYYY', set year_from = YYYY + 1. For 'before YYYY', set year_to = YYYY - 1.\n"
    "- For 'from YYYY to ZZZZ', set year_from = YYYY and year_to = ZZZZ.\n"
    "- For 'highly rated' / 'top rated' / 'best' without a number, set min_rating = 7.5 and sort_by = 'rating_desc'.\n"
    "- For 'rating above X', set min_rating = X. For 'rating below X', set max_rating = X.\n"
    "- For 'shorter than N minutes' or 'under 2 hours', set max_duration_minutes (e.g. 120).\n"
    "- For 'movies similar to X', set similar_to = 'X' (do NOT set title = 'X').\n"
    "- For 'movies directed by D' or 'D films', set director = 'D'.\n"
    "- For 'movies like D films' or 'similar to D movies' (where D is a director), set similar_to_director = 'D'.\n"
    "- For thematic words (e.g. 'inspiring', 'success', 'space', 'revenge'), put 1-4 concise words in keywords.\n"
    "- Normalize genre names like 'sci-fi' or 'science-fiction' to 'science fiction'.\n"
    "- Keep language properly capitalized (e.g. 'Telugu', 'Kannada', 'Hindi', 'English', 'Tamil', 'Malayalam').\n"
    "- sort_by must be one of: relevance, rating_desc, year_desc, year_asc, duration_asc.\n"
    "- Write a concise 1-sentence plain-English 'interpretation'.\n"
    "Respond ONLY with valid JSON (no markdown fences) matching:\n"
    '{"title": null, "director": null, "similar_to_director": null, "keywords": [], "genre": null, "language": null, '
    '"min_rating": null, "max_rating": null, "year_from": null, "year_to": null, '
    '"max_duration_minutes": null, "similar_to": null, "sort_by": "relevance", '
    '"interpretation": "..."}'
)


def _escape_like(term: str) -> str:
    """Escape SQL LIKE wildcard characters inside user/AI terms for safe parameterized ILIKE."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _clean_text(value: Any, max_len: int = 120) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = " ".join(value.split()).strip()
    if not cleaned or cleaned.lower() in {"null", "none", "any", "n/a"}:
        return None
    return cleaned[:max_len]


def _clean_float(value: Any, low: float, high: float) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if num < low or num > high:
        return None
    return round(num, 2)


def _clean_int(value: Any, low: int, high: int) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        num = int(value)
    except (TypeError, ValueError):
        return None
    if num < low or num > high:
        return None
    return num


def _sanitize_filters(raw: dict[str, Any], original_query: str) -> ExtractedSearchFilters:
    """Strictly validate and normalize AI-extracted JSON into ExtractedSearchFilters."""
    raw_genre = _clean_text(raw.get("genre"), max_len=64)
    if raw_genre:
        g_lower = raw_genre.lower()
        if g_lower in {"sci-fi", "scifi", "science-fiction", "sci fi"}:
            raw_genre = "science fiction"
        else:
            raw_genre = g_lower

    raw_keywords = raw.get("keywords")
    keywords: list[str] = []
    if isinstance(raw_keywords, list):
        for kw in raw_keywords:
            cleaned_kw = _clean_text(kw, max_len=40)
            if cleaned_kw and len(cleaned_kw) >= 2:
                # Strip punctuation that could interfere with matching
                sanitized_kw = re.sub(r"[^\w\s-]", "", cleaned_kw).strip()
                if sanitized_kw and sanitized_kw.lower() not in {k.lower() for k in keywords}:
                    keywords.append(sanitized_kw)
            if len(keywords) >= 6:
                break

    min_rating = _clean_float(raw.get("min_rating"), 0.0, 10.0)
    max_rating = _clean_float(raw.get("max_rating"), 0.0, 10.0)
    if min_rating is not None and max_rating is not None and min_rating > max_rating:
        min_rating, max_rating = max_rating, min_rating

    year_from = _clean_int(raw.get("year_from"), 1888, 2100)
    year_to = _clean_int(raw.get("year_to"), 1888, 2100)
    if year_from is not None and year_to is not None and year_from > year_to:
        year_from, year_to = year_to, year_from

    sort_by = str(raw.get("sort_by") or "relevance").strip().lower()
    if sort_by not in _VALID_SORT_OPTIONS:
        sort_by = "relevance"

    interpretation = _clean_text(raw.get("interpretation"), max_len=300)
    if not interpretation:
        interpretation = f"Searched the CineHub catalog for: {original_query}"

    return ExtractedSearchFilters(
        title=_clean_text(raw.get("title"), max_len=120),
        director=_clean_text(raw.get("director"), max_len=120),
        similar_to_director=_clean_text(raw.get("similar_to_director"), max_len=120),
        keywords=keywords,
        genre=raw_genre,
        language=_clean_text(raw.get("language"), max_len=64),
        min_rating=min_rating,
        max_rating=max_rating,
        year_from=year_from,
        year_to=year_to,
        max_duration_minutes=_clean_int(raw.get("max_duration_minutes"), 1, 600),
        similar_to=_clean_text(raw.get("similar_to"), max_len=120),
        sort_by=sort_by,  # type: ignore[arg-type]
        interpretation=interpretation,
    )


def parse_natural_search_query(query: str) -> tuple[ExtractedSearchFilters, str, dict[str, int] | None]:
    """Use Groq AI to convert an ordinary English query into validated ExtractedSearchFilters."""
    client = _create_groq_client()

    try:
        completion = client.chat.completions.create(
            model=settings.groq_model,
            messages=[
                {"role": "system", "content": NATURAL_SEARCH_SYSTEM_PROMPT},
                {"role": "user", "content": query},
            ],
            temperature=0.1,
            max_tokens=max(settings.groq_max_tokens, 700),
            response_format={"type": "json_object"},
        )
    except groq.GroqError as exc:
        raise _handle_groq_exception(exc, "natural-language search") from exc

    choices = getattr(completion, "choices", None) or []
    first_choice = choices[0] if choices else None
    raw_content = (getattr(getattr(first_choice, "message", None), "content", None) or "").strip()
    if not raw_content:
        raise AIServiceError(
            "The AI search parser returned an empty response. Please try rephrasing your query.",
            status_code=502,
            error_type="ai_empty_response",
        )

    try:
        parsed = _extract_json_object(raw_content)
    except (ValueError, json.JSONDecodeError) as exc:
        logger.warning("Failed to parse Groq natural-search JSON: %s", exc)
        raise AIServiceError(
            "Could not understand the search criteria returned by AI. Please try rephrasing your query.",
            status_code=502,
            error_type="ai_invalid_response",
        ) from exc

    filters = _sanitize_filters(parsed, original_query=query)
    model_name = getattr(completion, "model", None) or settings.groq_model
    return filters, model_name, _extract_usage(completion)


def _split_genres(raw_genre: str | None) -> list[str]:
    if not raw_genre:
        return []
    return [part.strip().lower() for part in re.split(r"[,/|]", raw_genre) if part.strip()]


def _build_match_reason(
    movie: Movie,
    filters: ExtractedSearchFilters,
    reference_movie: Movie | None = None,
) -> str:
    """Produce a grounded, factual explanation using ONLY real DB columns."""
    reasons: list[str] = []

    if reference_movie is not None:
        ref_genres = set(_split_genres(reference_movie.genre))
        movie_genres = set(_split_genres(movie.genre))
        shared = sorted(ref_genres & movie_genres)
        if shared:
            reasons.append(f"Shares {', '.join(g.title() for g in shared)} themes with {reference_movie.title}")
        elif reference_movie.language and movie.language == reference_movie.language:
            reasons.append(f"Same language ({movie.language}) as {reference_movie.title}")
        else:
            reasons.append(f"Catalog alternative related to {reference_movie.title}")

    if filters.genre and movie.genre:
        reasons.append(f"{movie.genre} genre")
    if filters.language and movie.language:
        reasons.append(f"{movie.language}")
    if filters.min_rating is not None and movie.rating is not None:
        reasons.append(f"rated {movie.rating:.1f}/10")
    elif filters.max_rating is not None and movie.rating is not None:
        reasons.append(f"rated {movie.rating:.1f}/10")
    if (filters.year_from is not None or filters.year_to is not None) and movie.release_year is not None:
        reasons.append(f"released in {movie.release_year}")
    if filters.max_duration_minutes is not None and movie.duration_minutes is not None:
        reasons.append(f"{movie.duration_minutes} min runtime")
    if filters.title and movie.title:
        reasons.append(f"title matches '{filters.title}'")
    if filters.director:
        reasons.append(f"directed by {filters.director}")
    if filters.similar_to_director:
        reasons.append(f"style-similar to {filters.similar_to_director} profile")
    if filters.keywords:
        haystack = f"{movie.title} {movie.description or ''} {movie.genre or ''}".lower()
        matched_kw = [kw for kw in filters.keywords if kw.lower() in haystack]
        if matched_kw:
            reasons.append(f"mentions {', '.join(matched_kw[:3])}")

    if not reasons:
        return "Matched from the CineHub AI MySQL movie database."
    return "Matched: " + " · ".join(reasons) + "."


def _execute_safe_movie_search(
    db: Session,
    filters: ExtractedSearchFilters,
    limit: int,
    total_available: int | None = None,
) -> tuple[int, list[Movie], Movie | None, str | None]:
    """
    Execute parameterized SQLAlchemy ORM queries against `movies`.

    Accepts an optional precomputed `total_available` count to avoid running
    a duplicate COUNT query on every natural-language search.

    Returns:
        (total_movies_in_db, unique_movies, reference_movie_if_found, note_if_any)
    """
    if total_available is None:
        total_available = (
            db.scalar(select(func.count(Movie.id)).where(Movie.is_available.is_(True))) or 0
        )
    if total_available == 0:
        return 0, [], None, None

    reference_movie: Movie | None = None
    note: str | None = None

    stmt = select(Movie).where(Movie.is_available.is_(True))

    # Handle "movies similar to X" safely using DB lookup
    if filters.similar_to:
        safe_ref = f"%{_escape_like(filters.similar_to)}%"
        reference_movie = db.scalars(
            select(Movie)
            .where(Movie.is_available.is_(True), Movie.title.ilike(safe_ref, escape="\\"))
            .limit(1)
        ).first()

        if reference_movie is not None:
            stmt = stmt.where(Movie.id != reference_movie.id)
            ref_genres = _split_genres(reference_movie.genre)
            if ref_genres and not filters.genre:
                stmt = stmt.where(
                    or_(*(Movie.genre.ilike(f"%{_escape_like(g)}%", escape="\\") for g in ref_genres))
                )
        else:
            # Don't pretend we know a movie not in MySQL — inform user clearly
            has_other_filters = any(
                [
                    filters.genre,
                    filters.language,
                    filters.title,
                    filters.keywords,
                    filters.min_rating is not None,
                    filters.max_rating is not None,
                    filters.year_from is not None,
                    filters.year_to is not None,
                    filters.max_duration_minutes is not None,
                ]
            )
            if not has_other_filters:
                note = (
                    f"'{filters.similar_to}' is not currently in the CineHub AI database, "
                    "so no verified similar movies could be matched from MySQL."
                )
                return total_available, [], None, note
            note = (
                f"'{filters.similar_to}' was not found in the database; "
                "results below use your other extracted filters."
            )

    # Handle "movies similar to <director>" using genuine TF-IDF cosine similarity
    if filters.similar_to_director:
        safe_dir = f"%{_escape_like(filters.similar_to_director)}%"
        matched_dir = db.scalars(
            select(Director).where(Director.name.ilike(safe_dir, escape="\\")).limit(1)
        ).first()
        if matched_dir is not None:
            sim_res = get_similar_style_movies(
                db=db,
                director=matched_dir,
                limit=max(limit * 3, 15),
                exclude_own_movies=True,
            )
            sim_ids = [r["id"] for r in sim_res["recommendations"]]
            if not sim_ids:
                return total_available, [], None, f"No style-similar movies matched {matched_dir.name} in the local database."
            stmt = stmt.where(Movie.id.in_(sim_ids))
            note = f"Ranked by TF-IDF similarity to {matched_dir.name}'s editable style profile."
        else:
            return (
                total_available,
                [],
                None,
                f"Director '{filters.similar_to_director}' is not in the CineHub director catalog yet.",
            )

    # Handle "movies directed by <director>" using movie_directors join
    if filters.director:
        safe_dir = f"%{_escape_like(filters.director)}%"
        matched_dir_ids = list(
            db.scalars(select(Director.id).where(Director.name.ilike(safe_dir, escape="\\"))).all()
        )
        if not matched_dir_ids:
            return (
                total_available,
                [],
                None,
                f"Director '{filters.director}' was not found in the local catalog. Try importing them from TMDB.",
            )
        stmt = stmt.join(MovieDirector, MovieDirector.movie_id == Movie.id).where(
            MovieDirector.director_id.in_(matched_dir_ids)
        )

    if filters.title:
        stmt = stmt.where(Movie.title.ilike(f"%{_escape_like(filters.title)}%", escape="\\"))

    if filters.genre:
        terms = _EXTRA_GENRE_TERMS.get(filters.genre, (filters.genre,))
        stmt = stmt.where(
            or_(*(Movie.genre.ilike(f"%{_escape_like(t)}%", escape="\\") for t in terms))
        )

    if filters.language:
        stmt = stmt.where(
            Movie.language.ilike(f"%{_escape_like(filters.language)}%", escape="\\")
        )

    if filters.min_rating is not None:
        stmt = stmt.where(Movie.rating.is_not(None), Movie.rating >= filters.min_rating)

    if filters.max_rating is not None:
        stmt = stmt.where(Movie.rating.is_not(None), Movie.rating <= filters.max_rating)

    if filters.year_from is not None:
        stmt = stmt.where(Movie.release_year.is_not(None), Movie.release_year >= filters.year_from)

    if filters.year_to is not None:
        stmt = stmt.where(Movie.release_year.is_not(None), Movie.release_year <= filters.year_to)

    if filters.max_duration_minutes is not None:
        stmt = stmt.where(
            Movie.duration_minutes.is_not(None),
            Movie.duration_minutes <= filters.max_duration_minutes,
        )

    if filters.keywords:
        keyword_clauses = []
        for kw in filters.keywords:
            pattern = f"%{_escape_like(kw)}%"
            keyword_clauses.append(Movie.title.ilike(pattern, escape="\\"))
            keyword_clauses.append(Movie.description.ilike(pattern, escape="\\"))
            keyword_clauses.append(Movie.genre.ilike(pattern, escape="\\"))
        stmt = stmt.where(or_(*keyword_clauses))

    # Deterministic safe ordering
    if filters.sort_by == "rating_desc":
        stmt = stmt.order_by(Movie.rating.is_(None), Movie.rating.desc(), Movie.id.asc())
    elif filters.sort_by == "year_desc":
        stmt = stmt.order_by(Movie.release_year.is_(None), Movie.release_year.desc(), Movie.id.asc())
    elif filters.sort_by == "year_asc":
        stmt = stmt.order_by(Movie.release_year.is_(None), Movie.release_year.asc(), Movie.id.asc())
    elif filters.sort_by == "duration_asc":
        stmt = stmt.order_by(Movie.duration_minutes.is_(None), Movie.duration_minutes.asc(), Movie.id.asc())
    else:
        stmt = stmt.order_by(Movie.rating.is_(None), Movie.rating.desc(), Movie.release_year.desc(), Movie.id.asc())

    rows = list(db.scalars(stmt.limit(limit * 2)).all())

    # Deduplicate by primary key defensively
    seen: set[int] = set()
    unique_movies: list[Movie] = []
    for movie in rows:
        if movie.id in seen:
            continue
        seen.add(movie.id)
        unique_movies.append(movie)
        if len(unique_movies) >= limit:
            break

    return total_available, unique_movies, reference_movie, note


def run_natural_language_search(
    db: Session,
    payload: NaturalSearchRequest,
) -> dict[str, Any]:
    """
    Parse a natural-language query via Groq AI, execute safe parameterized
    MySQL filtering, and return verified database movie records.
    """
    # Check DB availability & count safely before spending Groq tokens if empty
    try:
        total_available = (
            db.scalar(select(func.count(Movie.id)).where(Movie.is_available.is_(True))) or 0
        )
    except SQLAlchemyError as exc:
        logger.error("Database error during natural-language search: %s", exc)
        raise AIServiceError(
            "Unable to query the movie database right now. Please check MySQL connectivity.",
            status_code=503,
            error_type="database_error",
        ) from exc

    # Still parse filters via Groq so user sees the extracted criteria cleanly,
    # unless DB fails outright above.
    filters, model_name, usage = parse_natural_search_query(payload.query)

    if total_available == 0:
        return {
            "status": "ok",
            "source": "database_empty",
            "query": payload.query,
            "message": (
                "Your search query was understood, but the CineHub AI MySQL `movies` table "
                "is currently empty. Add verified movie records to see matching results."
            ),
            "filters": filters,
            "total_results": 0,
            "model": model_name,
            "usage": usage,
            "results": [],
        }

    try:
        _, matched_movies, ref_movie, note = _execute_safe_movie_search(
            db=db,
            filters=filters,
            limit=payload.limit,
            total_available=total_available,
        )
    except SQLAlchemyError as exc:
        logger.error("Database query error during natural-language search: %s", exc)
        raise AIServiceError(
            "A database error occurred while searching movies. Please try again.",
            status_code=503,
            error_type="database_error",
        ) from exc

    if not matched_movies:
        base_msg = (
            note
            or "No movies in the CineHub AI database matched all of your search criteria. "
            "Try loosening a filter (for example, rating, release year, or duration)."
        )
        return {
            "status": "ok",
            "source": "no_matches",
            "query": payload.query,
            "message": base_msg,
            "filters": filters,
            "total_results": 0,
            "model": model_name,
            "usage": usage,
            "results": [],
        }

    results = [
        {
            "id": m.id,
            "title": m.title,
            "genre": m.genre,
            "language": m.language,
            "description": m.description,
            "release_year": m.release_year,
            "rating": m.rating,
            "duration_minutes": m.duration_minutes,
            "poster_url": m.poster_url,
            "match_reason": _build_match_reason(m, filters, reference_movie=ref_movie),
        }
        for m in matched_movies
    ]

    count = len(results)
    message = f"Found {count} matching movie{'s' if count != 1 else ''} in the CineHub AI database."
    if note:
        message = f"{message} {note}"

    return {
        "status": "ok",
        "source": "db_matched",
        "query": payload.query,
        "message": message,
        "filters": filters,
        "total_results": count,
        "model": model_name,
        "usage": usage,
        "results": results,
    }
