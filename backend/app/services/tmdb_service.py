"""
Real TMDB (The Movie Database) API client for director search, person details,
and directing filmography credits (using httpx).

Reads TMDB_API_KEY strictly from backend/.env via app.core.config.
Never fabricates director or movie records, and never exposes the API key.
"""

import logging
from typing import Any

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

# Standard TMDB ISO 639-1 language display mapping
LANGUAGE_NAMES: dict[str, str] = {
    "en": "English",
    "hi": "Hindi",
    "te": "Telugu",
    "kn": "Kannada",
    "ta": "Tamil",
    "ml": "Malayalam",
    "ko": "Korean",
    "ja": "Japanese",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "it": "Italian",
    "zh": "Chinese",
    "pt": "Portuguese",
    "bn": "Bengali",
    "mr": "Marathi",
    "pa": "Punjabi",
}

# Standard TMDB movie genre ID lookup (cached on first fetch if needed)
_TMDB_GENRE_CACHE: dict[int, str] = {}
_MOVIE_COLLECTION_CACHE: dict[str, list[dict[str, Any]]] = {}


class TMDBConfigError(RuntimeError):
    """Raised when TMDB_API_KEY is missing from backend/.env."""


class TMDBServiceError(RuntimeError):
    """Raised when a TMDB API request fails."""

    def __init__(self, message: str, status_code: int = 502, error_type: str = "tmdb_error") -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_type = error_type


def _require_tmdb_key() -> str:
    if not settings.tmdb_api_key:
        raise TMDBConfigError(
            "TMDB_API_KEY is not configured in backend/.env. "
            "Add your TMDB API key (v3) to backend/.env to search or import live TMDB director data."
        )
    return settings.tmdb_api_key


def build_image_url(path: str | None, size: str = "w500") -> str | None:
    if not path:
        return None
    cleaned = path if path.startswith("/") else f"/{path}"
    return f"{settings.tmdb_image_base_url}/{size}{cleaned}"


def _tmdb_get(endpoint: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    api_key = _require_tmdb_key()
    url = f"{settings.tmdb_base_url}{endpoint}"
    merged_params = {"api_key": api_key, **(params or {})}

    try:
        with httpx.Client(timeout=settings.tmdb_timeout_seconds) as client:
            response = client.get(url, params=merged_params)
    except httpx.TimeoutException as exc:
        logger.warning("TMDB request timed out for %s: %s", endpoint, exc)
        raise TMDBServiceError(
            "TMDB API request timed out. Please try again.",
            status_code=504,
            error_type="tmdb_timeout",
        ) from exc
    except httpx.HTTPError as exc:
        logger.error("TMDB connection failed for %s: %s", endpoint, exc)
        raise TMDBServiceError(
            "Unable to reach TMDB right now. Check internet connectivity.",
            status_code=503,
            error_type="tmdb_connection_error",
        ) from exc

    if response.status_code == 401:
        raise TMDBServiceError(
            "TMDB rejected the server API key. Verify TMDB_API_KEY in backend/.env.",
            status_code=502,
            error_type="tmdb_auth_error",
        )
    if response.status_code == 404:
        raise TMDBServiceError(
            "The requested record was not found on TMDB.",
            status_code=404,
            error_type="tmdb_not_found",
        )
    if response.status_code == 429:
        raise TMDBServiceError(
            "TMDB API rate limit temporarily reached. Please try again shortly.",
            status_code=429,
            error_type="tmdb_rate_limit",
        )
    if response.status_code >= 400:
        logger.error("TMDB returned HTTP %s for %s", response.status_code, endpoint)
        raise TMDBServiceError(
            f"TMDB API returned an error (HTTP {response.status_code}).",
            status_code=502,
            error_type="tmdb_provider_error",
        )

    return response.json()


def get_genre_map() -> dict[int, str]:
    """Fetch and cache TMDB official movie genre ID -> name mapping."""
    if _TMDB_GENRE_CACHE:
        return _TMDB_GENRE_CACHE
    data = _tmdb_get("/genre/movie/list", {"language": "en-US"})
    for entry in data.get("genres", []):
        gid = entry.get("id")
        name = entry.get("name")
        if isinstance(gid, int) and isinstance(name, str):
            _TMDB_GENRE_CACHE[gid] = name
    return _TMDB_GENRE_CACHE


def search_people(query: str, page: int = 1) -> list[dict[str, Any]]:
    """Search TMDB people and return normalized director-focused results."""
    data = _tmdb_get(
        "/search/person",
        {"query": query, "page": page, "include_adult": "false", "language": "en-US"},
    )
    results = data.get("results", []) or []
    # Prioritize people known for Directing
    results.sort(
        key=lambda p: (
            1 if (p.get("known_for_department") or "").lower() == "directing" else 0,
            float(p.get("popularity") or 0.0),
        ),
        reverse=True,
    )
    normalized: list[dict[str, Any]] = []
    for person in results:
        pid = person.get("id")
        name = person.get("name")
        if not pid or not name:
            continue
        known_for_titles = [
            item.get("title") or item.get("name")
            for item in (person.get("known_for") or [])
            if item.get("title") or item.get("name")
        ]
        normalized.append(
            {
                "tmdb_person_id": int(pid),
                "name": name,
                "profile_image_url": build_image_url(person.get("profile_path"), size="w300"),
                "known_for_department": person.get("known_for_department") or "Directing",
                "popularity": person.get("popularity"),
                "known_for": known_for_titles[:4],
            }
        )
    return normalized


def fetch_person_details(tmdb_person_id: int) -> dict[str, Any]:
    """Fetch full TMDB person biography, profile image, and place of birth."""
    data = _tmdb_get(f"/person/{tmdb_person_id}", {"language": "en-US"})
    return {
        "tmdb_person_id": int(data["id"]),
        "name": data.get("name") or "",
        "biography": (data.get("biography") or "").strip() or None,
        "profile_image_url": build_image_url(data.get("profile_path"), size="w500"),
        "known_for_department": data.get("known_for_department") or "Directing",
        "nationality": (data.get("place_of_birth") or "").strip() or None,
        "popularity": data.get("popularity"),
    }


def fetch_director_filmography(tmdb_person_id: int) -> list[dict[str, Any]]:
    """
    Fetch real movies where the TMDB person is credited with job == 'Director'.
    Deduplicates by TMDB movie ID.
    """
    genre_map = get_genre_map()
    credits = _tmdb_get(f"/person/{tmdb_person_id}/movie_credits", {"language": "en-US"})
    crew = credits.get("crew", []) or []

    seen: set[int] = set()
    movies: list[dict[str, Any]] = []
    for item in crew:
        if (item.get("job") or "").strip().lower() != "director":
            continue
        mid = item.get("id")
        title = (item.get("title") or "").strip()
        if not mid or not title or int(mid) in seen:
            continue
        seen.add(int(mid))

        release_date = item.get("release_date") or ""
        release_year = int(release_date[:4]) if len(release_date) >= 4 and release_date[:4].isdigit() else None
        lang_code = (item.get("original_language") or "").strip().lower() or None
        genre_names = [
            genre_map[gid]
            for gid in (item.get("genre_ids") or [])
            if gid in genre_map
        ]

        vote_avg = item.get("vote_average")
        rating = round(float(vote_avg), 1) if isinstance(vote_avg, (int, float)) and vote_avg > 0 else None

        movies.append(
            {
                "tmdb_id": int(mid),
                "title": title,
                "description": (item.get("overview") or "").strip() or None,
                "genre": ", ".join(genre_names) if genre_names else None,
                "original_language": lang_code,
                "language": LANGUAGE_NAMES.get(lang_code, lang_code.upper()) if lang_code else None,
                "release_year": release_year,
                "rating": rating,
                "popularity": item.get("popularity"),
                "poster_url": build_image_url(item.get("poster_path"), size="w500"),
                "duration_minutes": None,
            }
        )

    movies.sort(key=lambda m: (m["popularity"] or 0.0, m["rating"] or 0.0), reverse=True)
    return movies


def fetch_movie_details(movie_id: int) -> dict[str, Any]:
    """Return the public movie information used by the catalog detail page."""
    data = _tmdb_get(f"/movie/{movie_id}", {"language": "en-US", "append_to_response": "credits"})
    release_date = data.get("release_date") or ""
    directors = [
        person.get("name") for person in (data.get("credits") or {}).get("crew", [])
        if person.get("job") == "Director" and person.get("name")
    ]
    cast = [
        person.get("name") for person in (data.get("credits") or {}).get("cast", [])[:8]
        if person.get("name")
    ]
    return {
        "id": movie_id,
        "source": "tmdb",
        "title": data.get("title"),
        "year": int(release_date[:4]) if release_date[:4].isdigit() else None,
        "genre": ", ".join(item["name"] for item in data.get("genres", []) if item.get("name")),
        "language": LANGUAGE_NAMES.get(data.get("original_language"), data.get("original_language")),
        "rating": data.get("vote_average"),
        "poster_url": build_image_url(data.get("poster_path")),
        "description": data.get("overview"),
        "duration_minutes": data.get("runtime"),
        "directors": directors,
        "cast": cast,
    }


def fetch_language_collection(language: str, limit: int = 50) -> list[dict[str, Any]]:
    """Return a cached, poster-backed regional movie collection from TMDB."""
    language_code = language.strip().lower()
    if language_code not in {"en", "kn", "te", "ta", "ml"}:
        raise TMDBServiceError("Supported languages are en, kn, te, ta, and ml.", status_code=400)
    if language_code in _MOVIE_COLLECTION_CACHE:
        return _MOVIE_COLLECTION_CACHE[language_code][:limit]

    genre_map = get_genre_map()
    movies: list[dict[str, Any]] = []
    seen: set[int] = set()
    for page in range(1, 11):
        params: dict[str, Any] = {
            "language": "en-US",
            "with_original_language": language_code,
            "sort_by": "vote_average.desc",
            "vote_count.gte": 10,
            "include_adult": "false",
            "page": page,
        }
        if language_code != "en":
            params["with_origin_country"] = "IN"
        data = _tmdb_get("/discover/movie", params)
        for item in data.get("results", []) or []:
            movie_id = item.get("id")
            poster_path = item.get("poster_path")
            title = (item.get("title") or "").strip()
            if not movie_id or int(movie_id) in seen or not title or not poster_path:
                continue
            seen.add(int(movie_id))
            release_date = item.get("release_date") or ""
            genre_names = [genre_map[gid] for gid in item.get("genre_ids", []) if gid in genre_map]
            vote_average = item.get("vote_average")
            movies.append({
                "id": int(movie_id),
                "title": title,
                "year": int(release_date[:4]) if release_date[:4].isdigit() else None,
                "genre": genre_names[0] if genre_names else "Drama",
                "language": LANGUAGE_NAMES.get(language_code, language_code.upper()),
                "rating": round(float(vote_average), 1) if isinstance(vote_average, (int, float)) else None,
                "poster_url": build_image_url(poster_path, size="w500"),
            })
            if len(movies) >= limit:
                break
        if len(movies) >= limit or page >= int(data.get("total_pages", 1)):
            break

    _MOVIE_COLLECTION_CACHE[language_code] = movies
    return movies[:limit]
