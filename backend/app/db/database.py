"""
SQLAlchemy database configuration for MySQL (PyMySQL driver).

Uses DATABASE_URL loaded from backend/.env via app.core.config.
Handles missing configuration and connection failures gracefully so the
FastAPI server can still start and report clear diagnostics via /health/db.
"""

from collections.abc import Generator
import logging
import time
from typing import Any

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import OperationalError, ProgrammingError, SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Base class for future SQLAlchemy ORM models."""


def _build_engine(database_url: str | None) -> Engine | None:
    if not database_url:
        logger.warning("DATABASE_URL is not set in backend/.env.")
        return None

    return create_engine(
        database_url,
        pool_pre_ping=True,
        pool_recycle=1800,
        connect_args={"connect_timeout": 5},
    )


engine: Engine | None = _build_engine(settings.database_url)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a SQLAlchemy session per request."""
    if engine is None:
        raise RuntimeError(
            "Database engine is not initialized. Please set DATABASE_URL in backend/.env."
        )

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _friendly_db_error(exc: Exception) -> str:
    """Convert raw PyMySQL / SQLAlchemy errors into clear, beginner-friendly messages."""
    raw = str(exc).lower()
    if "unknown database" in raw or "(1049" in raw:
        return (
            f"MySQL server is reachable, but database '{settings.database_name}' does not exist. "
            f"Create it with: CREATE DATABASE {settings.database_name};"
        )
    if "access denied" in raw or "(1045" in raw:
        return (
            "MySQL rejected the credentials in DATABASE_URL. "
            "Check your MySQL username and password in backend/.env."
        )
    if "can't connect" in raw or "connection refused" in raw or "(2003" in raw:
        return (
            f"Cannot reach MySQL server at {settings.database_host}. "
            "Make sure the MySQL service is running."
        )
    if "timed out" in raw:
        return (
            f"Connection to MySQL server at {settings.database_host} timed out. "
            "Check the host, port, and firewall settings."
        )
    return "Failed to connect to MySQL database. Verify DATABASE_URL and server status."


def check_database_connection() -> tuple[bool, dict[str, Any]]:
    """
    Execute a live SELECT 1 query against MySQL and return connection status metadata.
    Never exposes credentials or raw connection strings.
    """
    if engine is None:
        return False, {
            "status": "error",
            "database": settings.database_name,
            "host": settings.database_host,
            "connected": False,
            "latency_ms": None,
            "message": "DATABASE_URL is missing in backend/.env. Copy backend/.env.example to backend/.env and configure it.",
        }

    start = time.perf_counter()
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1, DATABASE(), VERSION()")).fetchone()
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        active_db = result[1] if result and len(result) > 1 else settings.database_name
        mysql_version = result[2] if result and len(result) > 2 else None

        return True, {
            "status": "ok",
            "database": active_db,
            "host": settings.database_host,
            "connected": True,
            "latency_ms": latency_ms,
            "mysql_version": mysql_version,
            "message": f"Successfully connected to MySQL database '{active_db}'.",
        }
    except (OperationalError, ProgrammingError, SQLAlchemyError) as exc:
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        logger.error("Database health check failed: %s", exc)
        return False, {
            "status": "error",
            "database": settings.database_name,
            "host": settings.database_host,
            "connected": False,
            "latency_ms": latency_ms,
            "mysql_version": None,
            "message": _friendly_db_error(exc),
        }
    except Exception as exc:  # pragma: no cover - defensive fallback
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        logger.exception("Unexpected database error during health check: %s", exc)
        return False, {
            "status": "error",
            "database": settings.database_name,
            "host": settings.database_host,
            "connected": False,
            "latency_ms": latency_ms,
            "mysql_version": None,
            "message": "An unexpected error occurred while checking the database connection.",
        }
