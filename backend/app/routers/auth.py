"""Authentication and RBAC management endpoints (Analyst / Admin)."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    require_admin,
    verify_password,
)
from backend.app.models.user import User
from backend.app.schemas.auth import (
    AdminSystemStatusResponse,
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
    UserRoleUpdateRequest,
)
from backend.app.services.model_loader import model_registry

router = APIRouter(prefix="/auth", tags=["Authentication & RBAC"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new Analyst or Admin user",
)
def register_user(payload: UserRegisterRequest, db: Session = Depends(get_db)) -> User:
    """Create a new user account with a hashed password and role assignment."""
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists.",
        )

    user = User(
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role=payload.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate and obtain a JWT access token",
)
def login_user(payload: UserLoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Verify credentials and return a signed JWT containing user role."""
    user = db.query(User).filter(User.email == payload.email).first()
    if user is None or not verify_password(payload.password, user.hashed_password):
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
    """Return all registered FinSight AI accounts for Admin role management."""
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
