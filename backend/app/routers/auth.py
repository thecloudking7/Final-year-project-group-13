
"""Authentication and RBAC management endpoints (Analyst / Admin)."""

from typing import List
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.config import get_settings
from backend.app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    require_admin,
    verify_password,
)
from backend.app.models.user import User, OTPChallenge, UserRole
from backend.app.schemas.auth import (
    AdminSystemStatusResponse,
    TokenResponse,
    UserLoginRequest,
    RegistrationOTPRequest,
    RegistrationOTPVerifyRequest,
    OTPRequestResponse,
    UserResponse,
    UserRoleUpdateRequest,
)
from backend.app.services.model_loader import model_registry
from backend.app.services.otp_email import send_login_otp

router = APIRouter(prefix="/auth", tags=["Authentication & RBAC"])


def generate_otp_hash(email: str, otp: str) -> str:
    """Create a secure hash of the email and OTP."""
    settings = get_settings()
    return hmac.new(
        settings.SECRET_KEY.encode(),
        f"{email}:{otp}".encode(),
        hashlib.sha256,
    ).hexdigest()


def check_otp_cooldown(email: str, db: Session) -> None:
    """Prevent repeated OTP requests within 60 seconds."""
    previous = (
        db.query(OTPChallenge)
        .filter(OTPChallenge.email == email)
        .order_by(OTPChallenge.created_at.desc())
        .first()
    )

    if previous:
        created = previous.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)

        now = datetime.now(timezone.utc)

        if (now - created).total_seconds() < 60:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Please wait 60 seconds before requesting another OTP.",
            )


def validate_otp(challenge: OTPChallenge, email: str, otp: str, db: Session) -> None:
    """Validate OTP expiry, attempt limit, and submitted value."""
    now = datetime.now(timezone.utc)
    expires = challenge.expires_at

    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)

    if now > expires:
        challenge.consumed = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OTP has expired. Request a new one.",
        )

    if challenge.attempts >= 5:
        challenge.consumed = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many incorrect attempts. Request a new OTP.",
        )

    submitted_hash = generate_otp_hash(email, otp)

    if not hmac.compare_digest(submitted_hash, challenge.otp_hash):
        challenge.attempts += 1
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid OTP.",
        )


@router.post(
    "/register",
    status_code=status.HTTP_410_GONE,
    summary="Direct registration disabled",
)
def register_user():
    """Require email OTP verification before creating an account."""
    raise HTTPException(
        status_code=status.HTTP_410_GONE,
        detail="Direct registration is disabled. Use the registration OTP flow.",
    )


@router.post(
    "/register/request-otp",
    response_model=OTPRequestResponse,
    summary="Send registration verification OTP",
)
def request_registration_otp(
    payload: RegistrationOTPRequest,
    db: Session = Depends(get_db),
):
    """Send an OTP before creating a new account."""

    existing = db.query(User).filter(User.email == payload.email).first()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists. Please log in.",
        )

    check_otp_cooldown(payload.email, db)

    otp = f"{secrets.randbelow(1000000):06d}"
    now = datetime.now(timezone.utc)

    challenge = OTPChallenge(
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        otp_hash=generate_otp_hash(payload.email, otp),
        created_at=now,
        expires_at=now + timedelta(minutes=5),
        attempts=0,
        consumed=False,
    )

    db.add(challenge)
    db.commit()

    try:
        send_login_otp(payload.email, otp)
    except Exception:
        challenge.consumed = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to send OTP email. Please try again.",
        )

    return OTPRequestResponse(
        message="Registration OTP sent to your email.",
        expires_in=300,
    )


@router.post(
    "/register/verify-otp",
    response_model=TokenResponse,
    summary="Verify registration OTP and create account",
)
def verify_registration_otp(
    payload: RegistrationOTPVerifyRequest,
    db: Session = Depends(get_db),
):
    """Create a new Analyst account after successful email verification."""

    challenge = (
        db.query(OTPChallenge)
        .filter(
            OTPChallenge.email == payload.email,
            OTPChallenge.consumed == False,
            OTPChallenge.hashed_password.isnot(None),
        )
        .order_by(OTPChallenge.created_at.desc())
        .first()
    )

    if challenge is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active registration OTP found. Request a new OTP.",
        )

    validate_otp(challenge, payload.email, payload.otp, db)

    existing = db.query(User).filter(User.email == payload.email).first()

    if existing:
        challenge.consumed = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists. Please log in.",
        )

    user = User(
        email=challenge.email,
        full_name=challenge.full_name,
        hashed_password=challenge.hashed_password,
        role=UserRole.ANALYST,
        is_active=True,
    )

    db.add(user)
    challenge.consumed = True
    db.commit()
    db.refresh(user)

    token = create_access_token(subject=user.email, role=user.role)

    return TokenResponse(
        access_token=token,
        role=user.role,
        email=user.email,
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login using email and password",
)
def login_user(
    payload: UserLoginRequest,
    db: Session = Depends(get_db),
):
    """Authenticate an existing user using their password."""

    user = db.query(User).filter(User.email == payload.email).first()

    if (
        user is None
        or not user.is_active
        or not verify_password(payload.password, user.hashed_password)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token = create_access_token(subject=user.email, role=user.role)

    return TokenResponse(
        access_token=token,
        role=user.role,
        email=user.email,
    )


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current authenticated user profile",
)
def get_me(current_user: User = Depends(get_current_user)) -> User:
    """Return the authenticated user's profile and role."""
    return current_user


@router.get(
    "/admin/status",
    response_model=AdminSystemStatusResponse,
    summary="Admin-only ML artifact and system readiness check",
)
def admin_system_status(
    current_admin: User = Depends(require_admin),
) -> AdminSystemStatusResponse:
    """Protected endpoint accessible exclusively to Admin users."""
    return AdminSystemStatusResponse(
        requested_by=current_admin.email,
        artifacts_dir=str(model_registry.artifacts_dir),
        available_artifacts=model_registry.list_available_artifacts(),
        module_readiness=model_registry.get_module_readiness(),
    )


@router.get(
    "/admin/users",
    response_model=List[UserResponse],
    summary="List all registered users (Admin only)",
)
def admin_list_users(
    _current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> List[User]:
    """Return all registered FinSight AI accounts."""
    return db.query(User).order_by(User.id.asc()).all()


@router.patch(
    "/admin/users/{user_id}/role",
    response_model=UserResponse,
    summary="Update a user's Analyst/Admin role (Admin only)",
)
def admin_update_user_role(
    user_id: int,
    payload: UserRoleUpdateRequest,
    _current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> User:
    """Assign Analyst or Admin role to an existing user account."""

    user = db.query(User).filter(User.id == user_id).first()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    user.role = payload.role
    db.commit()
    db.refresh(user)

    return user
