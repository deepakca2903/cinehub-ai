"""
SQLAlchemy ORM models for Phase 3.6 user personalization:
- UserPreference: saved movie preferences (1-to-1 with users).
- WatchHistory: unique (user_id, movie_id) record of watched movies.
- UserMovieFeedback: unique (user_id, movie_id) rating, like/dislike, and favorite flag.

Does NOT modify existing users, otp_codes, or movies tables.
"""

from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base
from app.models.user import utcnow_naive


class UserPreference(Base):
    """Per-user movie discovery preferences."""

    __tablename__ = "user_preferences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    favorite_genres: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    preferred_languages: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    preferred_movie_types: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    release_period: Mapped[str | None] = mapped_column(String(32), nullable=True)
    min_rating: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_rating: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow_naive, onupdate=utcnow_naive, nullable=False
    )


class WatchHistory(Base):
    """Movies marked as watched by a specific user (deduplicated per user + movie)."""

    __tablename__ = "watch_history"
    __table_args__ = (
        UniqueConstraint("user_id", "movie_id", name="uq_watch_history_user_movie"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    movie_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("movies.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    watched_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive, nullable=False)


class UserMovieFeedback(Base):
    """User rating (1-10), reaction (like/dislike), and favorite flag per movie."""

    __tablename__ = "user_movie_feedback"
    __table_args__ = (
        UniqueConstraint("user_id", "movie_id", name="uq_feedback_user_movie"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    movie_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("movies.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    rating: Mapped[float | None] = mapped_column(Float, nullable=True)
    reaction: Mapped[str | None] = mapped_column(String(16), nullable=True)
    is_favorite: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow_naive, onupdate=utcnow_naive, nullable=False
    )
