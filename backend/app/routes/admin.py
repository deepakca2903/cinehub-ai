"""Admin-only operational overview and movie catalog controls."""

from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.database import get_db
from app.models.booking import Booking, Showtime
from app.models.movie import Movie
from app.models.review import MovieReview
from app.models.system_event import SystemErrorEvent
from app.models.user import User, utcnow_naive
from app.routes.auth import get_current_user

router = APIRouter(prefix="/api/admin", tags=["Admin"])


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Protect admin operations with the server-configured email allowlist."""
    if not settings.is_admin_email(current_user.email):
        raise HTTPException(status_code=403, detail="Administrator access is required.")
    return current_user


def count_rows(db: Session, model: type, *conditions) -> int:
    query = select(func.count()).select_from(model)
    if conditions:
        query = query.where(*conditions)
    return int(db.scalar(query) or 0)


@router.get("/overview")
def get_admin_overview(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    now = utcnow_naive()
    week_ago = now - timedelta(days=7)

    total_users = count_rows(db, User)
    new_users_7d = count_rows(db, User, User.created_at >= week_ago)
    verified_users = count_rows(db, User, User.is_verified.is_(True))
    active_users = count_rows(db, User, User.is_active.is_(True))
    total_movies = count_rows(db, Movie)
    available_movies = count_rows(db, Movie, Movie.is_available.is_(True))
    total_bookings = count_rows(db, Booking)
    total_reviews = count_rows(db, MovieReview)
    total_errors_24h = count_rows(db, SystemErrorEvent, SystemErrorEvent.created_at >= now - timedelta(hours=24))

    signups = db.execute(
        select(func.date(User.created_at), func.count())
        .where(User.created_at >= week_ago)
        .group_by(func.date(User.created_at))
        .order_by(func.date(User.created_at))
    ).all()
    daily_signups = {str(day): int(total) for day, total in signups}
    signup_trend = [
        {
            "date": (now.date() - timedelta(days=offset)).isoformat(),
            "count": daily_signups.get(
                (now.date() - timedelta(days=offset)).isoformat(), 0
            ),
        }
        for offset in range(6, -1, -1)
    ]

    recent_users = db.scalars(
        select(User).order_by(User.created_at.desc()).limit(12)
    ).all()
    recent_activity = []
    for user in db.scalars(
        select(User).order_by(User.created_at.desc()).limit(12)
    ).all():
        recent_activity.append(
            {
                "id": f"signup-{user.id}",
                "type": "signup",
                "description": "Created an account",
                "user_name": user.name,
                "user_email": user.email,
                "created_at": user.created_at,
            }
        )

    booking_rows = db.execute(
        select(Booking, User.name, User.email, Movie.title)
        .join(User, User.id == Booking.user_id)
        .join(Showtime, Booking.showtime_id == Showtime.id)
        .join(Movie, Movie.id == Showtime.movie_id)
        .order_by(Booking.created_at.desc())
        .limit(12)
    ).all()
    for booking, user_name, user_email, movie_title in booking_rows:
        recent_activity.append(
            {
                "id": f"booking-{booking.id}",
                "type": "booking",
                "description": f"Booked {movie_title}",
                "user_name": user_name,
                "user_email": user_email,
                "created_at": booking.created_at,
            }
        )

    review_rows = db.execute(
        select(MovieReview, User.name, User.email, Movie.title)
        .join(User, User.id == MovieReview.user_id)
        .join(Movie, Movie.id == MovieReview.movie_id)
        .order_by(MovieReview.created_at.desc())
        .limit(12)
    ).all()
    for review, user_name, user_email, movie_title in review_rows:
        recent_activity.append(
            {
                "id": f"review-{review.id}",
                "type": "review",
                "description": f"Reviewed {movie_title}",
                "user_name": user_name,
                "user_email": user_email,
                "created_at": review.created_at,
            }
        )

    recent_activity.sort(key=lambda event: event["created_at"], reverse=True)

    languages = db.execute(
        select(Movie.language, func.count())
        .where(Movie.language.is_not(None))
        .group_by(Movie.language)
        .order_by(func.count().desc())
        .limit(8)
    ).all()
    recent_errors = db.scalars(
        select(SystemErrorEvent).order_by(SystemErrorEvent.created_at.desc()).limit(20)
    ).all()

    return {
        "generated_at": now,
        "metrics": {
            "total_users": total_users,
            "verified_users": verified_users,
            "active_users": active_users,
            "new_users_7d": new_users_7d,
            "total_movies": total_movies,
            "available_movies": available_movies,
            "total_bookings": total_bookings,
            "total_reviews": total_reviews,
            "total_errors_24h": total_errors_24h,
        },
        "email_delivery": {
            "configured": settings.email_delivery_ready,
            "provider": settings.email_provider_status,
        },
        "signup_trend": signup_trend,
        "languages": [{"language": language, "count": int(count)} for language, count in languages],
        "recent_users": [
            {
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "is_verified": user.is_verified,
                "is_active": user.is_active,
                "created_at": user.created_at,
            }
            for user in recent_users
        ],
        "recent_activity": recent_activity[:20],
        "recent_errors": [
            {
                "id": event.id,
                "status_code": event.status_code,
                "error_type": event.error_type,
                "method": event.method,
                "path": event.path,
                "created_at": event.created_at,
            }
            for event in recent_errors
        ],
    }


@router.get("/catalog")
def get_admin_catalog(
    q: str = Query(default="", max_length=120),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    query = select(Movie)
    if q.strip():
        term = f"%{q.strip()}%"
        query = query.where(
            or_(Movie.title.ilike(term), Movie.language.ilike(term), Movie.genre.ilike(term))
        )
    total = int(db.scalar(select(func.count()).select_from(query.subquery())) or 0)
    movies = db.scalars(query.order_by(Movie.updated_at.desc(), Movie.title).offset(offset).limit(limit)).all()
    return {
        "total": total,
        "items": [
            {
                "id": movie.id,
                "title": movie.title,
                "language": movie.language,
                "genre": movie.genre,
                "release_year": movie.release_year,
                "rating": movie.rating,
                "is_available": movie.is_available,
                "updated_at": movie.updated_at,
            }
            for movie in movies
        ],
    }


class MovieAvailabilityUpdate(BaseModel):
    is_available: bool


@router.patch("/catalog/{movie_id}/availability")
def update_movie_availability(
    movie_id: int,
    payload: MovieAvailabilityUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    movie = db.get(Movie, movie_id)
    if movie is None:
        raise HTTPException(status_code=404, detail="Movie not found.")
    movie.is_available = payload.is_available
    db.commit()
    db.refresh(movie)
    return {
        "id": movie.id,
        "title": movie.title,
        "is_available": movie.is_available,
        "updated_at": movie.updated_at,
    }
