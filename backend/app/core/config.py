"""
Application configuration loader for CineHub AI.

Reads environment variables from backend/.env using python-dotenv.
No database passwords, JWT secrets, or SMTP credentials are hardcoded here.
"""

from pathlib import Path
import os
from urllib.parse import urlparse
from dotenv import load_dotenv

# Resolve backend/.env reliably regardless of where uvicorn is launched from
BASE_DIR = Path(__file__).resolve().parents[2]
ENV_PATH = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH)


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_int(value: str | None, default: int) -> int:
    if value is None or not value.strip():
        return default
    try:
        return int(value.strip())
    except ValueError:
        return default


def _parse_float(value: str | None, default: float) -> float:
    if value is None or not value.strip():
        return default
    try:
        return float(value.strip())
    except ValueError:
        return default


def _parse_origins(raw_origins: str | None) -> list[str]:
    if not raw_origins:
        return [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]
    return [origin.strip() for origin in raw_origins.split(",") if origin.strip()]


class Settings:
    """Centralized settings read from environment variables."""

    def __init__(self) -> None:
        # Application
        self.app_name: str = os.getenv("APP_NAME", "CineHub AI API")
        self.app_version: str = os.getenv("APP_VERSION", "0.3.1")
        self.debug: bool = _parse_bool(os.getenv("DEBUG"), default=False)
        self.admin_emails: set[str] = {
            email.strip().casefold()
            for email in os.getenv("ADMIN_EMAILS", "").split(",")
            if email.strip()
        }

        # Database
        self.database_url: str | None = os.getenv("DATABASE_URL") or None
        if not self.database_url:
            mysql_url = os.getenv("MYSQL_URL", "")
            if mysql_url.startswith("mysql://"):
                self.database_url = "mysql+pymysql://" + mysql_url.removeprefix("mysql://")
            elif mysql_url.startswith("mysql+pymysql://"):
                self.database_url = mysql_url

        # CORS
        self.cors_origins: list[str] = _parse_origins(os.getenv("CORS_ORIGINS"))

        # JWT authentication (must be set in backend/.env)
        self.jwt_secret_key: str | None = os.getenv("JWT_SECRET_KEY") or None
        self.jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
        self.jwt_access_token_expire_minutes: int = _parse_int(
            os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES"), 60
        )

        # OTP configuration
        self.otp_secret_key: str | None = os.getenv("OTP_SECRET_KEY") or None
        self.otp_expire_minutes: int = _parse_int(os.getenv("OTP_EXPIRE_MINUTES"), 5)
        self.otp_max_attempts: int = _parse_int(os.getenv("OTP_MAX_ATTEMPTS"), 5)
        self.otp_resend_cooldown_seconds: int = _parse_int(
            os.getenv("OTP_RESEND_COOLDOWN_SECONDS"), 60
        )

        # Gmail SMTP configuration (must be set in backend/.env)
        self.smtp_host: str = os.getenv("SMTP_HOST", "smtp.gmail.com")
        self.smtp_port: int = _parse_int(os.getenv("SMTP_PORT"), 587)
        raw_smtp_email = os.getenv("SMTP_EMAIL", "").strip()
        raw_smtp_app_password = os.getenv("SMTP_APP_PASSWORD", "")
        self.smtp_email: str | None = raw_smtp_email or None
        # Google displays app passwords in four-character groups. Accept pasted
        # spaces and send the compact 16-character value to SMTP.
        self.smtp_app_password: str | None = "".join(raw_smtp_app_password.split()) or None
        self.smtp_from_name: str = os.getenv("SMTP_FROM_NAME", "CineHub AI")
        raw_resend_api_key = os.getenv("RESEND_API_KEY", "").strip()
        raw_email_from = os.getenv("EMAIL_FROM", "").strip()
        self.resend_api_key: str | None = raw_resend_api_key or None
        self.email_from: str | None = raw_email_from or None

        # Groq AI configuration (must be set in backend/.env — never sent to frontend)
        raw_groq_key = os.getenv("GROQ_API_KEY", "").strip()
        self.groq_api_key: str | None = raw_groq_key or None
        self.groq_model: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip() or "llama-3.3-70b-versatile"
        self.groq_timeout_seconds: float = _parse_float(os.getenv("GROQ_TIMEOUT_SECONDS"), 30.0)
        self.groq_max_tokens: int = _parse_int(os.getenv("GROQ_MAX_TOKENS"), 512)
        self.groq_temperature: float = _parse_float(os.getenv("GROQ_TEMPERATURE"), 0.7)

        # TMDB API configuration (must be set in backend/.env — never sent to frontend)
        raw_tmdb_key = os.getenv("TMDB_API_KEY", "").strip()
        self.tmdb_api_key: str | None = raw_tmdb_key or None
        self.tmdb_base_url: str = os.getenv("TMDB_BASE_URL", "https://api.themoviedb.org/3").rstrip("/")
        self.tmdb_image_base_url: str = os.getenv("TMDB_IMAGE_BASE_URL", "https://image.tmdb.org/t/p").rstrip("/")
        self.tmdb_timeout_seconds: float = _parse_float(os.getenv("TMDB_TIMEOUT_SECONDS"), 15.0)

    @property
    def database_name(self) -> str:
        """Extract database name safely without exposing credentials."""
        if not self.database_url:
            return "not configured"
        parsed = urlparse(self.database_url)
        return parsed.path.lstrip("/") or "unknown"

    @property
    def database_host(self) -> str:
        """Extract database host safely without exposing credentials."""
        if not self.database_url:
            return "not configured"
        parsed = urlparse(self.database_url)
        if parsed.hostname and parsed.port:
            return f"{parsed.hostname}:{parsed.port}"
        return parsed.hostname or "unknown"

    @property
    def effective_otp_secret(self) -> str | None:
        """Use dedicated OTP_SECRET_KEY if provided, otherwise fall back to JWT_SECRET_KEY."""
        return self.otp_secret_key or self.jwt_secret_key

    @property
    def smtp_configured(self) -> bool:
        """Return True when required Gmail SMTP credentials are present."""
        return bool(self.smtp_email and self.smtp_app_password)

    @property
    def email_delivery_ready(self) -> bool:
        """Return whether a complete transactional email provider is configured."""
        return bool((self.resend_api_key and self.email_from) or self.smtp_configured)

    @property
    def email_provider_status(self) -> str:
        """Describe delivery configuration without exposing sender or credentials."""
        if self.resend_api_key:
            return "Resend" if self.email_from else "Resend (sender missing)"
        if self.smtp_configured:
            return "Gmail SMTP"
        return "Not configured"

    @property
    def groq_configured(self) -> bool:
        """Return True when GROQ_API_KEY is present in backend/.env."""
        return bool(self.groq_api_key)

    @property
    def tmdb_configured(self) -> bool:
        """Return True when TMDB_API_KEY is present in backend/.env."""
        return bool(self.tmdb_api_key)

    def is_admin_email(self, email: str) -> bool:
        """Check whether an account email is explicitly allowlisted as an admin."""
        return email.strip().casefold() in self.admin_emails


settings = Settings()
