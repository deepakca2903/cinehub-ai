"""
CineHub AI - FastAPI Backend Entrypoint (Phase 1 + Authentication).

Configures:
- Environment variables via python-dotenv (app.core.config)
- Database table initialization via SQLAlchemy lifespan
- CORS middleware for the React/Vite dev server
- Global exception handlers with clear JSON error responses
- Root, /health, /health/db, /api/auth/*, /api/ai/chat, /api/ai/detect-mood, /api/ai/recommendations, and /api/ai/natural-search routes
"""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import settings
from app.core.security import SecurityConfigError
from app.db.database import Base, engine
from app import models  # noqa: F401 - register ORM models before create_all
from app.routes.ai import router as ai_router
from app.routes.bookings import router as bookings_router
from app.routes.auth import router as auth_router
from app.routes.directors import router as directors_router
from app.routes.health import router as health_router
from app.routes.movies import router as movies_router
from app.routes.personalization import router as personalization_router
from app.routes.reviews import router as reviews_router
from app.routes.admin import router as admin_router
from app.routes.recommendations import router as recommendations_router
from app.routes.search import router as search_router
from app.services.ai_service import AIServiceConfigError, AIServiceError
from app.services.director_service import seed_curated_directors_and_existing_credits
from app.services.email_service import EmailDeliveryError
from app.db.database import SessionLocal
from app.models.system_event import SystemErrorEvent

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def record_system_error(request: Request, status_code: int, error_type: str) -> None:
    """Store minimal operational metadata without request data or secrets."""
    if engine is None:
        return
    try:
        with SessionLocal() as db:
            db.add(SystemErrorEvent(
                status_code=status_code,
                error_type=error_type[:80],
                method=request.method[:10],
                path=request.url.path[:255],
            ))
            db.commit()
    except Exception:
        logger.warning("Could not persist an operational error event.", exc_info=True)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Create database tables automatically on startup when MySQL is available."""
    if engine is not None:
        try:
            Base.metadata.create_all(bind=engine)
            with SessionLocal() as db:
                seed_curated_directors_and_existing_credits(db)
            logger.info("Database tables and curated directors verified/initialized.")
        except SQLAlchemyError as exc:
            logger.warning(
                "Could not initialize database tables on startup: %s. "
                "Health endpoints remain available for diagnostics.",
                exc,
            )
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Backend API for CineHub AI. Provides server health checks, live MySQL "
        "verification, complete Argon2 + OTP + JWT authentication, Groq AI "
        "movie assistant chat (Phase 3.1), and database-grounded personalized "
        "movie recommendations (Phase 3.3)."
    ),
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    openapi_url="/openapi.json" if settings.debug else None,
    lifespan=lifespan,
)

# Configure CORS so the React + Vite frontend can call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(SecurityConfigError)
async def security_config_exception_handler(
    _request: Request, exc: SecurityConfigError
) -> JSONResponse:
    """Return a clear error if required auth secrets are missing from backend/.env."""
    logger.error("Security configuration error: %s", exc)
    record_system_error(_request, 500, "security_config_error")
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "error_type": "security_config_error",
            "message": str(exc),
        },
    )


@app.exception_handler(EmailDeliveryError)
async def email_delivery_exception_handler(
    _request: Request, exc: EmailDeliveryError
) -> JSONResponse:
    """Return a clear 503 error if Gmail SMTP fails to deliver an OTP."""
    record_system_error(_request, 503, "email_delivery_error")
    return JSONResponse(
        status_code=503,
        content={
            "status": "error",
            "error_type": "email_delivery_error",
            "message": str(exc),
        },
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(
    _request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    """Return consistent JSON for HTTP errors such as 401, 403, and 404."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "status": "error",
            "error_type": "http_error",
            "message": str(exc.detail),
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Return readable JSON when request validation fails."""
    errors = exc.errors()
    first_msg = "Invalid request parameters or body."
    if errors:
        raw_msg = errors[0].get("msg", "")
        if raw_msg.startswith("Value error, "):
            raw_msg = raw_msg.removeprefix("Value error, ")
        first_msg = raw_msg or first_msg

    # Ensure error detail entries are JSON-serializable
    safe_details = [
        {
            "loc": list(err.get("loc", ())),
            "msg": str(err.get("msg", "")).removeprefix("Value error, "),
            "type": err.get("type", "validation_error"),
        }
        for err in errors
    ]

    return JSONResponse(
        status_code=422,
        content={
            "status": "error",
            "error_type": "validation_error",
            "message": first_msg,
            "details": safe_details,
        },
    )


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(
    _request: Request, exc: SQLAlchemyError
) -> JSONResponse:
    """Catch unhandled SQLAlchemy errors without leaking sensitive details."""
    logger.error("Unhandled database error: %s", exc)
    record_system_error(_request, 503, "database_error")
    return JSONResponse(
        status_code=503,
        content={
            "status": "error",
            "error_type": "database_error",
            "message": "A database error occurred. Please check MySQL connectivity.",
        },
    )


@app.exception_handler(RuntimeError)
async def runtime_exception_handler(_request: Request, exc: RuntimeError) -> JSONResponse:
    """Handle explicit runtime configuration errors cleanly."""
    logger.error("Runtime error: %s", exc)
    record_system_error(_request, 503, "configuration_error")
    return JSONResponse(
        status_code=503,
        content={
            "status": "error",
            "error_type": "configuration_error",
            "message": str(exc),
        },
    )


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    """Catch-all handler so clients always receive structured JSON errors."""
    logger.exception("Unhandled server error: %s", exc)
    record_system_error(_request, 500, "internal_server_error")
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "error_type": "internal_server_error",
            "message": "An unexpected internal server error occurred.",
        },
    )


@app.exception_handler(AIServiceConfigError)
async def ai_config_exception_handler(
    _request: Request, exc: AIServiceConfigError
) -> JSONResponse:
    """Return a clear 503 error if GROQ_API_KEY is missing from backend/.env."""
    logger.error("AI configuration error: %s", exc)
    record_system_error(_request, 503, "ai_config_error")
    return JSONResponse(
        status_code=503,
        content={
            "status": "error",
            "error_type": "ai_config_error",
            "message": str(exc),
        },
    )


@app.exception_handler(AIServiceError)
async def ai_service_exception_handler(
    _request: Request, exc: AIServiceError
) -> JSONResponse:
    """Return structured JSON errors for Groq timeouts, rate limits, and outages."""
    if exc.status_code >= 500:
        record_system_error(_request, exc.status_code, exc.error_type)
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "status": "error",
            "error_type": exc.error_type,
            "message": exc.message,
        },
    )


app.include_router(health_router)
app.include_router(movies_router)
app.include_router(auth_router)
app.include_router(ai_router)
app.include_router(recommendations_router)
app.include_router(search_router)
app.include_router(personalization_router)
app.include_router(directors_router)
app.include_router(bookings_router)
app.include_router(reviews_router)
app.include_router(admin_router)
