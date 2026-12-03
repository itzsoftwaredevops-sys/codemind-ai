"""Authentication and session schemas."""

from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field

from codemind_api.schemas.user import UserOut


class RegisterRequest(BaseModel):
    """User registration payload."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=120)
    invite_code: str | None = Field(default=None, max_length=128)


class LoginRequest(BaseModel):
    """User login payload."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class VerifyEmailRequest(BaseModel):
    """Email verification token confirmation payload."""

    token: str = Field(min_length=16, max_length=256)


class PasswordResetRequest(BaseModel):
    """Request a password reset token."""

    email: EmailStr


class PasswordResetConfirmRequest(BaseModel):
    """Complete a password reset using a single-use token."""

    token: str = Field(min_length=16, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)


class AuthSessionData(BaseModel):
    """Authenticated session response payload."""

    access_token: str
    token_type: str = "bearer"  # noqa: S105
    expires_in: int
    user: UserOut
    dev_verification_token: str | None = None


class TokenActionMessage(BaseModel):
    """Response for token-triggered actions (verification, reset, logout)."""

    message: str
    dev_token: str | None = None
