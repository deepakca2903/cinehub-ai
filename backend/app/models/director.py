"""
SQLAlchemy ORM models for director-based movie discovery:
- Director: TMDB-backed director record with editable style profile metadata.
- MovieDirector: deduplicated many-to-many join between movies and directors.
- FavoriteDirector: user-specific followed/favourite directors.

Note: tmdb_person_id, biography, profile_image_url, and nationality remain NULL
until synced from the real TMDB API (never fabricated).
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
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base
from app.models.user import utcnow_naive


class Director(Base):
    """Film director profile supporting both international and Indian cinema."""

    __tablename__ = "directors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tmdb_person_id: Mapped[int | None] = mapped_column(
        Integer, unique=True, index=True, nullable=True
    )
    name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    region: Mapped[str] = mapped_column(
        String(32), default="international", index=True, nullable=False
    )
    profile_image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    biography: Mapped[str | None] = mapped_column(Text, nullable=True)
    known_for_department: Mapped[str | None] = mapped_column(
        String(100), default="Directing", nullable=True
    )
    nationality: Mapped[str | None] = mapped_column(String(150), nullable=True)
    supported_languages: Mapped[list[str]] = mapped_column(
        JSON, default=list, nullable=False
    )
    known_genres: Mapped[list[str]] = mapped_column(
        JSON, default=list, nullable=False
    )
    style_profile: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    popularity: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_curated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    tmdb_synced: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow_naive, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow_naive, onupdate=utcnow_naive, nullable=False
    )

    def __repr__(self) -> str:
        return f"<Director id={self.id} name={self.name!r} region={self.region!r}>"


class MovieDirector(Base):
    """Many-to-many link associating movies with their directors."""

    __tablename__ = "movie_directors"
    __table_args__ = (
        UniqueConstraint("movie_id", "director_id", name="uq_movie_director_pair"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    movie_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("movies.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    director_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("directors.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    credit_job: Mapped[str] = mapped_column(
        String(64), default="Director", nullable=False
    )


class FavoriteDirector(Base):
    """User-scoped favourite/followed director entries."""

    __tablename__ = "favorite_directors"
    __table_args__ = (
        UniqueConstraint("user_id", "director_id", name="uq_favorite_user_director"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    director_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("directors.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow_naive, nullable=False
    )
