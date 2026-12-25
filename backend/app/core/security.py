"""
Security helpers for CineHub AI authentication:
- Password hashing & verification using Argon2 (argon2-cffi).
- Cryptographically secure 6-digit OTP generation.
- Keyed HMAC-SHA256 OTP hashing & constant-time comparison (never stores plain OTPs).
- JWT access token creation & verification using PyJWT.
"""

from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets
from typing import Any

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
import jwt

from app.core.config import settings

# Argon2id hasher with secure defaults from argon2-cffi
_password_hasher = PasswordHasher()


class SecurityConfigError(RuntimeError):
    """Raised when a required security secret is missing from backend/.env."""


class TokenValidationError(ValueError):
    """Raised when a JWT access token is expired, malformed, or invalid."""


def hash_password(plain_password: str) -> str:
    """Hash a plain-text password using Argon2id."""
    return _password_hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plain-text password against an Argon2 hash."""
    try:
        return _password_hasher.verify(password_hash, plain_password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def password_needs_rehash(password_hash: str) -> bool:
    """Check whether an existing Argon2 hash should be upgraded."""
    try:
        return _password_hasher.check_needs_rehash(password_hash)
    except InvalidHashError:
        return False


def generate_otp() -> str:
    """Generate a cryptographically secure 6-digit numeric OTP string."""
    return f"{secrets.randbelow(1_000_000):06d}"


def _require_otp_secret() -> str:
    secret = settings.effective_otp_secret
    if not secret:
        raise SecurityConfigError(
            "OTP_SECRET_KEY (or JWT_SECRET_KEY) is missing in backend/.env. "
            "Set JWT_SECRET_KEY in backend/.env to hash and verify OTP codes securely."
        )
    return secret


def _require_jwt_secret() -> str:
    if not settings.jwt_secret_key:
        raise SecurityConfigError(
            "JWT_SECRET_KEY is missing in backend/.env. "
            "Generate one with: python -c \"import secrets; print(secrets.token_hex(32))\""
        )
    return settings.jwt_secret_key


def hash_otp(otp_code: str, user_id: int, purpose: str) -> str:
    """
    Create a keyed HMAC-SHA256 hex digest for an OTP code.

    Binding the hash to user_id and purpose prevents hashes from being reused
    across accounts or workflows, and the server secret blocks offline brute-forcing.
    """
    secret = _require_otp_secret().encode("utf-8")
    message = f"{user_id}:{purpose}:{otp_code}".encode("utf-8")
    return hmac.new(secret, message, hashlib.sha256).hexdigest()


def verify_otp_hash(otp_code: str, expected_hash: str, user_id: int, purpose: str) -> bool:
    """Compare a submitted OTP against its stored HMAC-SHA256 hash in constant time."""
    computed = hash_otp(otp_code, user_id=user_id, purpose=purpose)
    return hmac.compare_digest(computed, expected_hash)


def create_access_token(user_id: int, email: str) -> tuple[str, int]:
    """
    Generate a signed JWT access token.

    Returns a tuple of (token_string, expires_in_seconds).
    """
    secret = _require_jwt_secret()
    now = datetime.now(timezone.utc)
    expires_delta = timedelta(minutes=settings.jwt_access_token_expire_minutes)
    expires_at = now + expires_delta

    payload: dict[str, Any] = {
        "sub": str(user_id),
        "email": email,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }

    token = jwt.encode(payload, secret, algorithm=settings.jwt_algorithm)
    return token, int(expires_delta.total_seconds())


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT access token."""
    secret = _require_jwt_secret()
    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "exp", "iat", "type"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise TokenValidationError("Your session has expired. Please log in again.") from exc
    except jwt.InvalidTokenError as exc:
        raise TokenValidationError("Invalid authentication token.") from exc

    if payload.get("type") != "access":
        raise TokenValidationError("Invalid token type.")

    return payload
