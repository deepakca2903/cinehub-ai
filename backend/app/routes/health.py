"""Root, API health, and MySQL database health-check routes."""

from datetime import datetime, timezone

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.db.database import check_database_connection
from app.schemas.health import (
    DatabaseHealthResponse,
    HealthResponse,
    RootResponse,
)

router = APIRouter()


@router.get("/", response_model=RootResponse, tags=["General"])
def read_root() -> RootResponse:
    """Welcome endpoint confirming the CineHub AI backend is running."""
    return RootResponse(
        app=settings.app_name,
        version=settings.app_version,
        phase="Phase 8 - Production Hardening",
        status="running",
        message=(
            "Welcome to CineHub AI API. Visit /docs for interactive API documentation."
            if settings.debug
            else "Welcome to CineHub AI API."
        ),
        docs_url="/docs" if settings.debug else None,
    )


@router.get("/health", response_model=HealthResponse, tags=["Health"])
def health_check() -> HealthResponse:
    """Lightweight backend server liveness check."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        timestamp=datetime.now(timezone.utc).isoformat(),
        message="Backend API is running normally.",
    )


@router.get(
    "/health/db",
    response_model=DatabaseHealthResponse,
    tags=["Health"],
    responses={
        503: {
            "model": DatabaseHealthResponse,
            "description": "MySQL database is unreachable or misconfigured.",
        }
    },
)
def database_health_check() -> JSONResponse:
    """
    Verify the real MySQL connection by running SELECT 1.
    Returns HTTP 200 when connected and HTTP 503 with a clear error message otherwise.
    """
    connected, payload = check_database_connection()
    status_code = 200 if connected else 503
    return JSONResponse(status_code=status_code, content=payload)


@router.get("/health/ready", tags=["Health"])
def readiness_check() -> JSONResponse:
    """Report safe readiness signals for deploy platforms and operators."""
    connected, _payload = check_database_connection()
    return JSONResponse(
        status_code=200 if connected else 503,
        content={
            "status": "ready" if connected else "not_ready",
            "checks": {
                "database": "ok" if connected else "unavailable",
                "otp_email": "configured" if settings.email_delivery_ready else "needs_configuration",
            },
        },
    )
