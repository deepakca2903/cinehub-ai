"""
Authentication routes for CineHub AI:
- POST /api/auth/register        Register a user & send 6-digit verification OTP
- POST /api/auth/verify-email    Verify 6-digit email OTP
- POST /api/auth/resend-otp      Resend OTP with cooldown protection
- POST /api/auth/login           Authenticate verified user & issue JWT access token
- POST /api/auth/forgot-password Send 6-digit password reset OTP
- POST /api/auth/reset-password  Reset password using valid OTP
- GET  /api/auth/me              Protected endpoint returning current user profile
"""

from datetime import timedelta
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    TokenValidationError,
    create_access_token,
    decode_access_token,
    generate_otp,
    hash_otp,
    hash_password,
    password_needs_rehash,
    verify_otp_hash,
    verify_password,
)
from app.db.database import get_db
from app.models.user import OTPCode, OTPPurpose, User, utcnow_naive
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    OtpSentResponse,
    RegisterRequest,
    ResendOtpRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserResponse,
    VerifyEmailRequest,
)
from app.services.email_service import send_otp_email

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/auth", tags=["Authentication"])
bearer_scheme = HTTPBearer(auto_error=False)


def user_response(user: User) -> UserResponse:
    """Serialize a user profile with the server-side admin allowlist flag."""
    profile = UserResponse.model_validate(user)
    profile.is_admin = settings.is_admin_email(user.email)
    return profile


def _error_response(status_code: int, error_type: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "status": "error",
            "error_type": error_type,
            "message": message,
        },
    )


def _invalidate_unused_otps(db: Session, user_id: int, purpose: str) -> None:
    existing = db.scalars(
        select(OTPCode).where(
            OTPCode.user_id == user_id,
            OTPCode.purpose == purpose,
            OTPCode.is_used.is_(False),
        )
    ).all()
    for record in existing:
        record.is_used = True


def _get_latest_otp(db: Session, user_id: int, purpose: str) -> OTPCode | None:
    return db.scalars(
        select(OTPCode)
        .where(
            OTPCode.user_id == user_id,
            OTPCode.purpose == purpose,
            OTPCode.is_used.is_(False),
        )
        .order_by(OTPCode.created_at.desc(), OTPCode.id.desc())
        .limit(1)
    ).first()


def _cooldown_remaining_seconds(db: Session, user_id: int, purpose: str) -> int:
    latest = db.scalars(
        select(OTPCode)
        .where(OTPCode.user_id == user_id, OTPCode.purpose == purpose)
        .order_by(OTPCode.created_at.desc(), OTPCode.id.desc())
        .limit(1)
    ).first()
    if not latest:
        return 0
    elapsed = (utcnow_naive() - latest.created_at).total_seconds()
    remaining = int(settings.otp_resend_cooldown_seconds - elapsed)
    return max(remaining, 0)


def _create_and_store_otp(db: Session, user: User, purpose: str) -> str:
    """
    Invalidate older OTPs for the same user/purpose, generate a new 6-digit OTP,
    store ONLY its keyed HMAC-SHA256 hash in MySQL, and return the plain OTP
    solely for immediate email delivery.
    """
    _invalidate_unused_otps(db, user.id, purpose)
    plain_otp = generate_otp()
    otp_record = OTPCode(
        user_id=user.id,
        otp_hash=hash_otp(plain_otp, user_id=user.id, purpose=purpose),
        purpose=purpose,
        expires_at=utcnow_naive() + timedelta(minutes=settings.otp_expire_minutes),
        is_used=False,
        attempts=0,
    )
    db.add(otp_record)
    return plain_otp


def _validate_submitted_otp(
    db: Session, user: User, otp_code: str, purpose: str
) -> tuple[bool, OTPCode | None, str]:
    otp_record = _get_latest_otp(db, user.id, purpose)
    if otp_record is None:
        return False, None, "No active OTP found. Please request a new code."

    if otp_record.expires_at <= utcnow_naive():
        otp_record.is_used = True
        db.commit()
        return False, None, "This OTP has expired. Please request a new code."

    if otp_record.attempts >= settings.otp_max_attempts:
        otp_record.is_used = True
        db.commit()
        return (
            False,
            None,
            "Too many incorrect attempts. Please request a new OTP code.",
        )

    is_match = verify_otp_hash(
        otp_code=otp_code,
        expected_hash=otp_record.otp_hash,
        user_id=user.id,
        purpose=purpose,
    )
    if not is_match:
        otp_record.attempts += 1
        remaining = max(settings.otp_max_attempts - otp_record.attempts, 0)
        if remaining == 0:
            otp_record.is_used = True
            message = "Incorrect OTP. Maximum attempts reached; please request a new code."
        else:
            message = f"Incorrect OTP code. {remaining} attempt{'s' if remaining != 1 else ''} remaining."
        db.commit()
        return False, None, message

    return True, otp_record, "OK"


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """FastAPI dependency that validates the Bearer JWT and loads the current user."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please log in.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = decode_access_token(credentials.credentials)
    except TokenValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    subject = payload.get("sub")
    try:
        user_id = int(subject)
    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated.",
        )
    if not user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please verify your email address before accessing this resource.",
        )

    return user


@router.post(
    "/register",
    response_model=OtpSentResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(payload: RegisterRequest, db: Session = Depends(get_db)):
    """Register a new user with an Argon2 password hash and send a 6-digit OTP email."""
    existing_user = db.scalars(
        select(User).where(User.email == payload.email)
    ).first()
    if existing_user is not None:
        if existing_user.is_verified:
            return _error_response(
                status.HTTP_409_CONFLICT,
                "email_exists",
                "An account with this email already exists. Please log in instead.",
            )
        return _error_response(
            status.HTTP_409_CONFLICT,
            "email_pending_verification",
            "An account with this email is already registered but not verified yet. Please verify your email or resend the OTP.",
        )

    new_user = User(
        name=payload.name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        is_verified=False,
        is_active=True,
    )

    try:
        db.add(new_user)
        db.flush()  # Populate new_user.id before hashing the OTP
        plain_otp = _create_and_store_otp(
            db, new_user, OTPPurpose.EMAIL_VERIFICATION.value
        )
        send_otp_email(
            recipient_email=new_user.email,
            recipient_name=new_user.name,
            otp_code=plain_otp,
            purpose=OTPPurpose.EMAIL_VERIFICATION.value,
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        return _error_response(
            status.HTTP_409_CONFLICT,
            "email_exists",
            "An account with this email already exists.",
        )
    except Exception:
        db.rollback()
        raise

    return OtpSentResponse(
        message="Account created! A 6-digit verification OTP has been sent to your email.",
        email=new_user.email,
        expires_in_minutes=settings.otp_expire_minutes,
        resend_cooldown_seconds=settings.otp_resend_cooldown_seconds,
    )


@router.post("/verify-email", response_model=MessageResponse)
def verify_email(payload: VerifyEmailRequest, db: Session = Depends(get_db)):
    """Verify a user's email address using the 6-digit OTP sent on registration."""
    user = db.scalars(select(User).where(User.email == payload.email)).first()
    if user is None:
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            "user_not_found",
            "No account found for this email address.",
        )

    if user.is_verified:
        return MessageResponse(
            message="Your email is already verified. You can log in now."
        )

    valid, otp_record, error_msg = _validate_submitted_otp(
        db=db,
        user=user,
        otp_code=payload.otp,
        purpose=OTPPurpose.EMAIL_VERIFICATION.value,
    )
    if not valid or otp_record is None:
        return _error_response(status.HTTP_400_BAD_REQUEST, "invalid_otp", error_msg)

    otp_record.is_used = True
    user.is_verified = True
    db.commit()

    return MessageResponse(
        message="Email verified successfully! You can now log in to CineHub AI."
    )


@router.post("/resend-otp", response_model=OtpSentResponse)
def resend_otp(payload: ResendOtpRequest, db: Session = Depends(get_db)):
    """Generate and email a fresh 6-digit OTP with resend cooldown enforcement."""
    user = db.scalars(select(User).where(User.email == payload.email)).first()

    if payload.purpose == OTPPurpose.EMAIL_VERIFICATION.value:
        if user is None:
            return _error_response(
                status.HTTP_404_NOT_FOUND,
                "user_not_found",
                "No account found for this email address.",
            )
        if user.is_verified:
            return _error_response(
                status.HTTP_400_BAD_REQUEST,
                "already_verified",
                "This email is already verified. You can log in now.",
            )
    else:
        # Password reset avoids disclosing whether an email exists
        if user is None or not user.is_active:
            return OtpSentResponse(
                message="If an account with that email exists, a new 6-digit OTP has been sent.",
                email=payload.email,
                expires_in_minutes=settings.otp_expire_minutes,
                resend_cooldown_seconds=settings.otp_resend_cooldown_seconds,
            )

    wait_seconds = _cooldown_remaining_seconds(db, user.id, payload.purpose)
    if wait_seconds > 0:
        return _error_response(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "resend_cooldown",
            f"Please wait {wait_seconds} seconds before requesting another OTP.",
        )

    try:
        plain_otp = _create_and_store_otp(db, user, payload.purpose)
        send_otp_email(
            recipient_email=user.email,
            recipient_name=user.name,
            otp_code=plain_otp,
            purpose=payload.purpose,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    return OtpSentResponse(
        message="A new 6-digit OTP has been sent to your email.",
        email=user.email,
        expires_in_minutes=settings.otp_expire_minutes,
        resend_cooldown_seconds=settings.otp_resend_cooldown_seconds,
    )


@router.post("/login", response_model=TokenResponse)
def login_user(payload: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate a verified user and return a signed JWT access token."""
    user = db.scalars(select(User).where(User.email == payload.email)).first()
    if user is None or not verify_password(payload.password, user.password_hash):
        return _error_response(
            status.HTTP_401_UNAUTHORIZED,
            "invalid_credentials",
            "Invalid email or password.",
        )

    if not user.is_active:
        return _error_response(
            status.HTTP_403_FORBIDDEN,
            "account_disabled",
            "This account has been deactivated.",
        )

    if not user.is_verified:
        return _error_response(
            status.HTTP_403_FORBIDDEN,
            "email_not_verified",
            "Please verify your email address with the 6-digit OTP before logging in.",
        )

    if password_needs_rehash(user.password_hash):
        try:
            user.password_hash = hash_password(payload.password)
            db.commit()
        except SQLAlchemyError:
            db.rollback()
            logger.warning("Skipped opportunistic password rehash due to DB error.")

    access_token, expires_in_seconds = create_access_token(
        user_id=user.id, email=user.email
    )

    return TokenResponse(
        access_token=access_token,
        expires_in_seconds=expires_in_seconds,
        user=user_response(user),
    )


@router.post("/forgot-password", response_model=OtpSentResponse)
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """Send a 6-digit password reset OTP if an active account matches the email."""
    generic_message = (
        "If an account with that email exists, a 6-digit password reset OTP has been sent."
    )
    user = db.scalars(select(User).where(User.email == payload.email)).first()

    if user is None or not user.is_active:
        return OtpSentResponse(
            message=generic_message,
            email=payload.email,
            expires_in_minutes=settings.otp_expire_minutes,
            resend_cooldown_seconds=settings.otp_resend_cooldown_seconds,
        )

    wait_seconds = _cooldown_remaining_seconds(
        db, user.id, OTPPurpose.PASSWORD_RESET.value
    )
    if wait_seconds > 0:
        return OtpSentResponse(
            message=generic_message,
            email=payload.email,
            expires_in_minutes=settings.otp_expire_minutes,
            resend_cooldown_seconds=wait_seconds,
        )

    try:
        plain_otp = _create_and_store_otp(
            db, user, OTPPurpose.PASSWORD_RESET.value
        )
        send_otp_email(
            recipient_email=user.email,
            recipient_name=user.name,
            otp_code=plain_otp,
            purpose=OTPPurpose.PASSWORD_RESET.value,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    return OtpSentResponse(
        message=generic_message,
        email=payload.email,
        expires_in_minutes=settings.otp_expire_minutes,
        resend_cooldown_seconds=settings.otp_resend_cooldown_seconds,
    )


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    """Reset a user's password after verifying their 6-digit reset OTP."""
    user = db.scalars(select(User).where(User.email == payload.email)).first()
    if user is None or not user.is_active:
        return _error_response(
            status.HTTP_400_BAD_REQUEST,
            "invalid_otp",
            "Invalid email or OTP code.",
        )

    valid, otp_record, error_msg = _validate_submitted_otp(
        db=db,
        user=user,
        otp_code=payload.otp,
        purpose=OTPPurpose.PASSWORD_RESET.value,
    )
    if not valid or otp_record is None:
        return _error_response(status.HTTP_400_BAD_REQUEST, "invalid_otp", error_msg)

    user.password_hash = hash_password(payload.new_password)
    otp_record.is_used = True
    _invalidate_unused_otps(db, user.id, OTPPurpose.PASSWORD_RESET.value)
    db.commit()

    return MessageResponse(
        message="Password reset successfully! You can now log in with your new password."
    )


@router.get("/me", response_model=UserResponse)
def get_my_profile(current_user: User = Depends(get_current_user)):
    """Protected endpoint returning the authenticated user's profile."""
    return user_response(current_user)
