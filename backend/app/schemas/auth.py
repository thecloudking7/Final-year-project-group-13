"""Authentication and authorization Pydantic schemas."""

from typing import Dict, List
from pydantic import BaseModel, EmailStr, Field

from backend.app.models.user import UserRole


class UserRegisterRequest(BaseModel):
    """Registration payload for creating a user account."""

    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=128)


class UserLoginRequest(BaseModel):
    """Credentials payload for JWT login."""

    email: EmailStr
    password: str

    model_config = {
        "json_schema_extra": {
            "example": {
                "email": "analyst@finsight.ai",
                "password": "AnalystPass123!",
            }
        }
    }


class TokenResponse(BaseModel):
    """JWT bearer token response."""

    access_token: str
    token_type: str = "bearer"
    role: UserRole
    email: EmailStr


class UserResponse(BaseModel):
    """Authenticated user profile response."""

    id: int
    email: EmailStr
    full_name: str
    role: UserRole
    is_active: bool

    model_config = {"from_attributes": True}


class AdminSystemStatusResponse(BaseModel):
    """Admin-only diagnostic status of ML artifacts and platform roles."""

    requested_by: EmailStr
    artifacts_dir: str
    available_artifacts: List[str]
    module_readiness: Dict[str, str]


class UserRoleUpdateRequest(BaseModel):
    """Admin payload to update a user's RBAC role."""

    role: UserRole

    model_config = {
        "json_schema_extra": {
            "example": {"role": "admin"},
        }
    }


class OTPRequest(BaseModel):
    """Request an email login OTP."""
    email: EmailStr


class OTPVerifyRequest(BaseModel):
    """Verify the email login OTP."""
    email: EmailStr
    otp: str = Field(pattern=r"^\d{6}$")


class OTPRequestResponse(BaseModel):
    """Response after requesting an OTP."""
    message: str
    expires_in: int = 300

class RegistrationOTPRequest(BaseModel):
    """Request an OTP to verify a new registration."""

    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=128)


class RegistrationOTPVerifyRequest(BaseModel):
    """Verify the OTP sent during registration."""

    email: EmailStr
    otp: str = Field(pattern=r"^\d{6}$")