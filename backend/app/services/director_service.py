"""
Director database management, TMDB synchronization, and TF-IDF cosine similarity
engine ("If You Like This Director").

Uses genuine scikit-learn TfidfVectorizer + cosine_similarity on real movie
descriptions, genre combinations, keywords, runtime bucket, and editable director
style profiles. Never fabricates filmographies or similarity scores.
"""

import logging
import math
import re
from collections import Counter
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.data.director_profiles import CURATED_DIRECTORS, KNOWN_LOCAL_MOVIE_CREDITS
from app.models.director import Director, FavoriteDirector, MovieDirector
from app.models.movie import Movie
from app.models.user import utcnow_naive
from app.services import tmdb_service

logger = logging.getLogger(__name__)


def seed_curated_directors_and_existing_credits(db: Session) -> dict[str, int]:
    """
    Idempotently register all 35 curated international & Indian directors
    (without fake bios, fake profile URLs, or fake TMDB IDs) and link factual
    credits strictly for movies already present in MySQL.
    """
    created_directors = 0
    existing_by_name: dict[str, Director] = {
        d.name.strip().lower(): d for d in db.scalars(select(Director)).all()
    }

    for entry in CURATED_DIRECTORS:
        key = entry["name"].strip().lower()
        if key in existing_by_name:
            continue
        director = Director(
            name=entry["name"],
            region=entry["region"],
            supported_languages=entry["supported_languages"],
            known_genres=entry["known_genres"],
            style_profile=entry["style_profile"],
            known_for_department="Directing",
            is_curated=True,
            tmdb_synced=False,
        )
        db.add(director)
        db.flush()
        existing_by_name[key] = director
        created_directors += 1

    created_links = 0
    existing_movies = db.scalars(select(Movie)).all()
    for movie in existing_movies:
        target_director_name = KNOWN_LOCAL_MOVIE_CREDITS.get(movie.title.strip().lower())
        if not target_director_name:
            continue
        director = existing_by_name.get(target_director_name.strip().lower())
        if director is None:
            continue
        already = db.scalars(
            select(MovieDirector).where(
                MovieDirector.movie_id == movie.id,
                MovieDirector.director_id == director.id,
            )
        ).first()
        if already is None:
            db.add(MovieDirector(movie_id=movie.id, director_id=director.id, credit_job="Director"))
            created_links += 1

    if created_directors or created_links:
        db.commit()
    return {"created_directors": created_directors, "created_links": created_links}


def _movie_counts_map(db: Session) -> dict[int, int]:
    rows = db.execute(
        select(MovieDirector.director_id, func.count(MovieDirector.movie_id))
        .join(Movie, MovieDirector.movie_id == Movie.id)
        .where(Movie.is_available.is_(True))
        .group_by(MovieDirector.director_id)
    ).all()
    return {director_id: int(count) for director_id, count in rows}


def _favorite_ids_for_user(db: Session, user_id: int | None) -> set[int]:
    if user_id is None:
        return set()
    rows = db.scalars(
        select(FavoriteDirector.director_id).where(FavoriteDirector.user_id == user_id)
    ).all()
    return set(rows)


def serialize_director(
    director: Director,
    movie_count: int = 0,
    is_favorite: bool = False,
) -> dict[str, Any]:
    return {
        "id": director.id,
        "tmdb_person_id": director.tmdb_person_id,
        "name": director.name,
        "region": director.region,
        "profile_image_url": director.profile_image_url,
        "biography": director.biography,
        "known_for_department": director.known_for_department,
        "nationality": director.nationality,
        "supported_languages": list(director.supported_languages or []),
        "known_genres": list(director.known_genres or []),
        "style_profile": director.style_profile,
        "popularity": director.popularity,
        "movie_count": movie_count,
        "is_curated": director.is_curated,
        "tmdb_synced": director.tmdb_synced,
        "is_favorite": is_favorite,
        "last_synced_at": director.last_synced_at,
        "tmdb_configured": settings.tmdb_configured,
    }


def list_directors(
    db: Session,
    region: str | None = None,
    language: str | None = None,
    popular_only: bool = False,
    favorites_only: bool = False,
    user_id: int | None = None,
) -> list[dict[str, Any]]:
    counts = _movie_counts_map(db)
    fav_ids = _favorite_ids_for_user(db, user_id)

    stmt = select(Director)
    if region and region.lower() in {"international", "indian"}:
        stmt = stmt.where(Director.region == region.lower())
    if favorites_only:
        if not fav_ids:
            return []
        stmt = stmt.where(Director.id.in_(fav_ids))

    directors = list(db.scalars(stmt).all())

    if language and language.lower() != "any":
        lang_low = language.strip().lower()
        directors = [
            d
            for d in directors
            if any(lang_low == l.strip().lower() for l in (d.supported_languages or []))
        ]

    # Sort: movies in local catalog desc, popularity desc, curated first, name asc
    if popular_only:
        directors.sort(
            key=lambda d: (
                counts.get(d.id, 0),
                d.popularity or 0.0,
                1 if d.is_curated else 0,
                d.name.lower(),
            ),
            reverse=True,
        )
    else:
        directors.sort(
            key=lambda d: (
                -counts.get(d.id, 0),
                -(d.popularity or 0.0),
                d.name.lower(),
            )
        )

    return [
        serialize_director(d, movie_count=counts.get(d.id, 0), is_favorite=d.id in fav_ids)
        for d in directors
    ]


def search_directors(
    db: Session,
    query: str,
    user_id: int | None = None,
    include_tmdb: bool = True,
) -> dict[str, Any]:
    cleaned = " ".join(query.split()).strip()
    pattern = f"%{cleaned.replace('%', '\\%').replace('_', '\\_')}%"
    counts = _movie_counts_map(db)
    fav_ids = _favorite_ids_for_user(db, user_id)

    local_rows = list(
        db.scalars(
            select(Director)
            .where(
                or_(
                    Director.name.ilike(pattern, escape="\\"),
                    Director.region.ilike(pattern, escape="\\"),
                )
            )
            .order_by(Director.name.asc())
        ).all()
    )

    local_by_tmdb: dict[int, int] = {
        d.tmdb_person_id: d.id
        for d in db.scalars(select(Director).where(Director.tmdb_person_id.is_not(None))).all()
        if d.tmdb_person_id is not None
    }

    local_results = [
        serialize_director(d, movie_count=counts.get(d.id, 0), is_favorite=d.id in fav_ids)
        for d in local_rows
    ]

    tmdb_results: list[dict[str, Any]] = []
    tmdb_message: str | None = None

    if include_tmdb:
        if not settings.tmdb_configured:
            tmdb_message = (
                "Add TMDB_API_KEY to backend/.env to search and import additional directors directly from TMDB."
            )
        else:
            try:
                hits = tmdb_service.search_people(cleaned)
                for hit in hits[:12]:
                    pid = hit["tmdb_person_id"]
                    tmdb_results.append(
                        {
                            **hit,
                            "in_local_db": pid in local_by_tmdb,
                            "local_director_id": local_by_tmdb.get(pid),
                        }
                    )
            except (tmdb_service.TMDBConfigError, tmdb_service.TMDBServiceError) as exc:
                tmdb_message = str(exc)

    return {
        "query": cleaned,
        "tmdb_configured": settings.tmdb_configured,
        "local_results": local_results,
        "tmdb_results": tmdb_results,
        "tmdb_message": tmdb_message,
    }


def _director_names_for_movies(db: Session, movie_ids: list[int]) -> dict[int, list[str]]:
    if not movie_ids:
        return {}
    rows = db.execute(
        select(MovieDirector.movie_id, Director.name)
        .join(Director, MovieDirector.director_id == Director.id)
        .where(MovieDirector.movie_id.in_(movie_ids))
        .order_by(Director.name.asc())
    ).all()
    mapping: dict[int, list[str]] = {}
    for mid, name in rows:
        mapping.setdefault(mid, []).append(name)
    return mapping


def _matches_period(year: int | None, period: str | None) -> bool:
    if not period or period == "any":
        return True
    if year is None:
        return False
    if period == "classic":
        return year < 2000
    if period == "2000s":
        return 2000 <= year <= 2009
    if period == "2010s":
        return 2010 <= year <= 2019
    if period == "modern":
        return year >= 2020
    return True


def get_director_movies(
    db: Session,
    director: Director,
    language: str | None = None,
    genre: str | None = None,
    release_period: str | None = None,
    min_rating: float | None = None,
    sort_by: str = "release_year",
    sort_order: str = "desc",
    include_tmdb: bool = False,
) -> dict[str, Any]:
    local_rows = list(
        db.scalars(
            select(Movie)
            .join(MovieDirector, MovieDirector.movie_id == Movie.id)
            .where(MovieDirector.director_id == director.id, Movie.is_available.is_(True))
        ).all()
    )
    dir_names = _director_names_for_movies(db, [m.id for m in local_rows])
    local_tmdb_ids = {m.tmdb_id for m in local_rows if m.tmdb_id is not None}
    local_titles = {m.title.strip().lower() for m in local_rows}

    combined: list[dict[str, Any]] = [
        {
            "id": m.id,
            "tmdb_id": m.tmdb_id,
            "title": m.title,
            "genre": m.genre,
            "language": m.language,
            "original_language": m.original_language,
            "description": m.description,
            "release_year": m.release_year,
            "rating": m.rating,
            "duration_minutes": m.duration_minutes,
            "popularity": m.popularity,
            "poster_url": m.poster_url,
            "in_local_db": True,
            "directors": dir_names.get(m.id, [director.name]),
        }
        for m in local_rows
    ]

    total_tmdb = 0
    if include_tmdb and settings.tmdb_configured and director.tmdb_person_id:
        try:
            tmdb_movies = tmdb_service.fetch_director_filmography(director.tmdb_person_id)
            total_tmdb = len(tmdb_movies)
            for tm in tmdb_movies:
                if tm["tmdb_id"] in local_tmdb_ids or tm["title"].strip().lower() in local_titles:
                    continue
                combined.append(
                    {
                        "id": None,
                        **tm,
                        "in_local_db": False,
                        "directors": [director.name],
                    }
                )
        except (tmdb_service.TMDBConfigError, tmdb_service.TMDBServiceError) as exc:
            logger.warning("Skipped live TMDB filmography fetch for %s: %s", director.name, exc)

    available_languages = sorted({m["language"] for m in combined if m.get("language")})
    available_genres_set: set[str] = set()
    for m in combined:
        for g in re.split(r"[,/|]", m.get("genre") or ""):
            if g.strip():
                available_genres_set.add(g.strip())
    available_genres = sorted(available_genres_set)

    # Filter
    filtered = combined
    if language and language.lower() != "any":
        l_low = language.strip().lower()
        filtered = [m for m in filtered if (m.get("language") or "").lower() == l_low]
    if genre and genre.lower() != "any":
        g_low = genre.strip().lower()
        filtered = [m for m in filtered if g_low in (m.get("genre") or "").lower()]
    if release_period and release_period.lower() != "any":
        filtered = [m for m in filtered if _matches_period(m.get("release_year"), release_period.lower())]
    if min_rating is not None:
        filtered = [m for m in filtered if m.get("rating") is not None and m["rating"] >= min_rating]

    # Sort (always show local DB movies first unless user explicitly flips sort)
    reverse = sort_order.lower() != "asc"

    def sort_key(item: dict[str, Any]):
        if sort_by == "popularity":
            val = item.get("popularity") if item.get("popularity") is not None else -1.0
        elif sort_by == "rating":
            val = item.get("rating") if item.get("rating") is not None else -1.0
        elif sort_by == "title":
            return (0 if item["in_local_db"] else 1, item["title"].lower())
        else:
            val = item.get("release_year") if item.get("release_year") is not None else 0
        return (1 if item["in_local_db"] else 0, val)

    if sort_by == "title":
        filtered.sort(key=sort_key, reverse=reverse)
    else:
        filtered.sort(key=sort_key, reverse=reverse)

    if not combined:
        source = "empty"
        message = (
            f"No movies linked to {director.name} in the local database yet. "
            + (
                "Click 'Import from TMDB' to load their real filmography."
                if settings.tmdb_configured
                else "Add TMDB_API_KEY to backend/.env to import their real filmography from TMDB."
            )
        )
    elif total_tmdb > 0:
        source = "local_and_tmdb"
        message = f"Showing {len(filtered)} movies ({len(local_rows)} in local database, {total_tmdb} found on TMDB)."
    else:
        source = "local_db"
        message = f"Showing {len(filtered)} verified movie{'s' if len(filtered) != 1 else ''} in the local CineHub AI database."

    return {
        "director": serialize_director(director, movie_count=len(local_rows)),
        "source": source,
        "total_local": len(local_rows),
        "total_tmdb": total_tmdb,
        "tmdb_configured": settings.tmdb_configured,
        "message": message,
        "available_languages": available_languages,
        "available_genres": available_genres,
        "movies": filtered,
    }


def _runtime_bucket(minutes: int | None) -> str:
    if minutes is None:
        return ""
    if minutes < 105:
        return "runtime_short"
    if minutes <= 145:
        return "runtime_standard"
    return "runtime_epic"


def _movie_document(movie: Movie, director_names: list[str]) -> str:
    """Build a factual TF-IDF document from real MySQL movie metadata."""
    parts: list[str] = []
    if movie.genre:
        # Repeat genres slightly for stronger structural similarity signal
        genre_tokens = re.sub(r"[,/|]", " ", movie.genre)
        parts.extend([genre_tokens, genre_tokens])
    if movie.description:
        parts.append(movie.description)
    if movie.keywords:
        parts.append(" ".join(str(k) for k in movie.keywords))
    bucket = _runtime_bucket(movie.duration_minutes)
    if bucket:
        parts.append(bucket)
    if director_names:
        parts.append(" ".join(f"dir_{re.sub(r'[^a-z0-9]+', '_', n.lower())}" for n in director_names))
    return " ".join(parts).strip()


def _director_query_document(director: Director, directed_movies: list[Movie]) -> str:
    """Build the director's TF-IDF query vector from editable style metadata + real filmography."""
    parts: list[str] = []
    if director.known_genres:
        genres_text = " ".join(director.known_genres)
        parts.extend([genres_text, genres_text])
    profile = director.style_profile or {}
    if isinstance(profile, dict):
        traits = profile.get("traits") or []
        themes = profile.get("themes") or []
        if traits:
            parts.append(" ".join(str(t) for t in traits))
        if themes:
            parts.append(" ".join(str(t) for t in themes))
    for movie in directed_movies:
        if movie.genre:
            parts.append(re.sub(r"[,/|]", " ", movie.genre))
        if movie.description:
            parts.append(movie.description)
        if movie.keywords:
            parts.append(" ".join(str(k) for k in movie.keywords))
        bucket = _runtime_bucket(movie.duration_minutes)
        if bucket:
            parts.append(bucket)
    return " ".join(parts).strip()


_STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "for", "from",
    "has", "have", "in", "into", "is", "it", "its", "of", "on", "or", "that",
    "the", "their", "this", "to", "was", "were", "will", "with", "who", "when",
    "where", "while", "after", "before", "about", "against", "between", "through",
}


def _compute_tfidf_cosine(
    query_doc: str,
    candidate_docs: list[str],
) -> tuple[list[float], list[list[str]], str]:
    """
    Compute genuine TF-IDF (sublinear TF, smooth IDF, unigrams + bigrams, L2 norm)
    and cosine similarity. Uses scikit-learn when available; falls back to an exact
    pure-Python implementation if a C-extension DLL is blocked by OS policy.
    """
    docs = [query_doc] + candidate_docs
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity

        vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            sublinear_tf=True,
        )
        matrix = vectorizer.fit_transform(docs)
        query_vec = matrix[0]
        cand_matrix = matrix[1:]
        scores = [float(s) for s in cosine_similarity(query_vec, cand_matrix).flatten()]
        feature_names = vectorizer.get_feature_names_out()
        query_array = query_vec.toarray().flatten()

        top_terms_per_doc: list[list[str]] = []
        for idx in range(len(candidate_docs)):
            movie_array = cand_matrix[idx].toarray().flatten()
            contributions = query_array * movie_array
            terms: list[str] = []
            for fi in contributions.argsort()[::-1]:
                if contributions[fi] <= 0:
                    break
                term = str(feature_names[fi])
                if term.startswith("dir_") or term.startswith("runtime_"):
                    continue
                terms.append(term)
                if len(terms) >= 4:
                    break
            top_terms_per_doc.append(terms)
        return scores, top_terms_per_doc, "TF-IDF + Cosine Similarity (scikit-learn)"
    except (ImportError, OSError):
        # Exact mathematical fallback: sublinear TF * smooth IDF with L2 normalization
        def tokenize(text: str) -> list[str]:
            words = [w for w in re.findall(r"[a-z0-9_]{2,}", text.lower()) if w not in _STOP_WORDS]
            bigrams = [f"{words[i]} {words[i + 1]}" for i in range(len(words) - 1)]
            return words + bigrams

        tokenized = [tokenize(d) for d in docs]
        doc_freq: Counter[str] = Counter()
        for tokens in tokenized:
            for term in set(tokens):
                doc_freq[term] += 1

        n_docs = len(docs)
        idf = {term: math.log((1 + n_docs) / (1 + df)) + 1.0 for term, df in doc_freq.items()}

        def vectorize(tokens: list[str]) -> dict[str, float]:
            tf = Counter(tokens)
            vec = {term: (1.0 + math.log(count)) * idf[term] for term, count in tf.items()}
            norm = math.sqrt(sum(v * v for v in vec.values()))
            if norm > 0:
                vec = {k: v / norm for k, v in vec.items()}
            return vec

        vectors = [vectorize(t) for t in tokenized]
        q_vec = vectors[0]
        scores: list[float] = []
        top_terms_per_doc: list[list[str]] = []
        for c_vec in vectors[1:]:
            shared = {t: q_vec[t] * w for t, w in c_vec.items() if t in q_vec}
            scores.append(sum(shared.values()))
            sorted_terms = [
                t
                for t, _ in sorted(shared.items(), key=lambda kv: kv[1], reverse=True)
                if not t.startswith("dir_") and not t.startswith("runtime_")
            ][:4]
            top_terms_per_doc.append(sorted_terms)
        return scores, top_terms_per_doc, "TF-IDF + Cosine Similarity (exact fallback)"


def get_similar_style_movies(
    db: Session,
    director: Director,
    limit: int = 8,
    exclude_own_movies: bool = True,
) -> dict[str, Any]:
    """
    Compute genuine TF-IDF + cosine similarity recommendations ("If You Like This Director")
    against real available movies stored in MySQL.
    """
    all_movies = list(
        db.scalars(select(Movie).where(Movie.is_available.is_(True))).all()
    )
    own_movie_ids = set(
        db.scalars(
            select(MovieDirector.movie_id).where(MovieDirector.director_id == director.id)
        ).all()
    )
    own_movies = [m for m in all_movies if m.id in own_movie_ids]
    dir_names_map = _director_names_for_movies(db, [m.id for m in all_movies])

    candidate_movies = [
        m for m in all_movies if (not exclude_own_movies or m.id not in own_movie_ids)
    ]

    director_payload = serialize_director(director, movie_count=len(own_movies))
    if not candidate_movies:
        return {
            "director": director_payload,
            "method": "TF-IDF + Cosine Similarity",
            "total_compared": 0,
            "recommendations": [],
        }

    query_doc = _director_query_document(director, own_movies)
    candidate_docs = [
        _movie_document(m, dir_names_map.get(m.id, [])) for m in candidate_movies
    ]

    if not query_doc or not any(candidate_docs):
        return {
            "director": director_payload,
            "method": "TF-IDF + Cosine Similarity",
            "total_compared": len(candidate_movies),
            "recommendations": [],
        }

    scores, top_terms_per_doc, method_label = _compute_tfidf_cosine(query_doc, candidate_docs)
    director_genre_set = {g.strip().lower() for g in (director.known_genres or [])}

    ranked: list[tuple[float, Movie, list[str]]] = []
    for idx, movie in enumerate(candidate_movies):
        score = float(scores[idx])
        if score <= 0.0:
            continue
        movie_genres = [g.strip() for g in re.split(r"[,/|]", movie.genre or "") if g.strip()]
        shared_genres = [g for g in movie_genres if g.lower() in director_genre_set]
        matched_features = list(dict.fromkeys([*shared_genres, *top_terms_per_doc[idx]]))[:5]
        ranked.append((score, movie, matched_features))

    ranked.sort(key=lambda item: (item[0], item[1].rating or -1.0), reverse=True)

    recommendations: list[dict[str, Any]] = []
    for score, movie, features in ranked[:limit]:
        if features:
            explanation = (
                f"Shares similar {', '.join(features[:3])} signals with {director.name}'s "
                f"style profile and catalog metadata ({score:.2f} TF-IDF cosine similarity)."
            )
        else:
            explanation = (
                f"Ranked by TF-IDF metadata similarity to {director.name}'s profile ({score:.2f})."
            )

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
                "directors": dir_names_map.get(movie.id, []),
                "similarity_score": round(score, 4),
                "matched_features": features,
                "explanation": explanation,
            }
        )

    return {
        "director": director_payload,
        "method": method_label,
        "total_compared": len(candidate_movies),
        "recommendations": recommendations,
    }


def sync_director_from_tmdb(
    db: Session,
    director: Director | None = None,
    tmdb_person_id: int | None = None,
    region: str = "international",
    max_movies: int = 30,
) -> dict[str, Any]:
    """
    Sync real director profile details and directing filmography from TMDB into MySQL.
    Uses TMDB person ID and TMDB movie ID to prevent duplicate records.
    """
    if tmdb_person_id is None and director is not None:
        if director.tmdb_person_id:
            tmdb_person_id = director.tmdb_person_id
        else:
            hits = tmdb_service.search_people(director.name)
            if not hits:
                raise tmdb_service.TMDBServiceError(
                    f"Could not locate '{director.name}' on TMDB.",
                    status_code=404,
                    error_type="tmdb_not_found",
                )
            tmdb_person_id = hits[0]["tmdb_person_id"]

    if tmdb_person_id is None:
        raise tmdb_service.TMDBServiceError(
            "A valid TMDB person ID or director record is required.",
            status_code=400,
            error_type="missing_tmdb_id",
        )

    details = tmdb_service.fetch_person_details(tmdb_person_id)
    filmography = tmdb_service.fetch_director_filmography(tmdb_person_id)[:max_movies]

    # Match existing director by TMDB ID first, then name
    if director is None:
        director = db.scalars(
            select(Director).where(Director.tmdb_person_id == tmdb_person_id)
        ).first()
    if director is None:
        director = db.scalars(
            select(Director).where(func.lower(Director.name) == details["name"].strip().lower())
        ).first()

    if director is None:
        director = Director(
            tmdb_person_id=tmdb_person_id,
            name=details["name"],
            region=region,
            is_curated=False,
        )
        db.add(director)
        db.flush()

    director.tmdb_person_id = details["tmdb_person_id"]
    director.biography = details["biography"] or director.biography
    director.profile_image_url = details["profile_image_url"] or director.profile_image_url
    director.known_for_department = details["known_for_department"]
    director.nationality = details["nationality"] or director.nationality
    director.popularity = details["popularity"]
    director.tmdb_synced = True
    director.last_synced_at = utcnow_naive()

    discovered_langs = set(director.supported_languages or [])
    discovered_genres = set(director.known_genres or [])
    imported_movies = 0
    updated_movies = 0
    linked_credits = 0

    for item in filmography:
        movie = db.scalars(
            select(Movie).where(Movie.tmdb_id == item["tmdb_id"])
        ).first()
        if movie is None:
            movie = db.scalars(
                select(Movie).where(func.lower(Movie.title) == item["title"].strip().lower())
            ).first()

        if movie is None:
            movie = Movie(
                tmdb_id=item["tmdb_id"],
                title=item["title"],
                genre=item["genre"],
                language=item["language"],
                original_language=item["original_language"],
                description=item["description"],
                release_year=item["release_year"],
                rating=item["rating"],
                popularity=item["popularity"],
                poster_url=item["poster_url"],
                is_available=True,
            )
            db.add(movie)
            db.flush()
            imported_movies += 1
        else:
            movie.tmdb_id = movie.tmdb_id or item["tmdb_id"]
            movie.poster_url = item["poster_url"] or movie.poster_url
            movie.description = movie.description or item["description"]
            movie.genre = movie.genre or item["genre"]
            movie.original_language = item["original_language"] or movie.original_language
            movie.language = movie.language or item["language"]
            movie.release_year = movie.release_year or item["release_year"]
            movie.rating = item["rating"] if movie.rating is None else movie.rating
            movie.popularity = item["popularity"]
            updated_movies += 1

        if item.get("language"):
            discovered_langs.add(item["language"])
        for g in re.split(r"[,/|]", item.get("genre") or ""):
            if g.strip():
                discovered_genres.add(g.strip())

        link_exists = db.scalars(
            select(MovieDirector).where(
                MovieDirector.movie_id == movie.id,
                MovieDirector.director_id == director.id,
            )
        ).first()
        if link_exists is None:
            db.add(MovieDirector(movie_id=movie.id, director_id=director.id, credit_job="Director"))
            linked_credits += 1

    director.supported_languages = sorted(discovered_langs)
    director.known_genres = sorted(discovered_genres)
    db.commit()
    db.refresh(director)

    count = db.scalar(
        select(func.count(MovieDirector.movie_id)).where(MovieDirector.director_id == director.id)
    ) or 0

    return {
        "status": "ok",
        "director": serialize_director(director, movie_count=int(count)),
        "imported_movies": imported_movies,
        "updated_movies": updated_movies,
        "linked_credits": linked_credits,
        "message": (
            f"Synced {director.name} from TMDB ({imported_movies} imported, "
            f"{updated_movies} updated, {linked_credits} credits linked)."
        ),
    }


def add_favorite_director(db: Session, user_id: int, director_id: int) -> Director | None:
    director = db.get(Director, director_id)
    if director is None:
        return None
    existing = db.scalars(
        select(FavoriteDirector).where(
            FavoriteDirector.user_id == user_id,
            FavoriteDirector.director_id == director_id,
        )
    ).first()
    if existing is None:
        db.add(FavoriteDirector(user_id=user_id, director_id=director_id))
        db.commit()
    return director


def remove_favorite_director(db: Session, user_id: int, director_id: int) -> bool:
    existing = db.scalars(
        select(FavoriteDirector).where(
            FavoriteDirector.user_id == user_id,
            FavoriteDirector.director_id == director_id,
        )
    ).first()
    if existing is None:
        return False
    db.delete(existing)
    db.commit()
    return True
