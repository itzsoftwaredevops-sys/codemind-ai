"""Authentication, session, email verification, and password reset endpoints."""

from __future__ import annotations

from typing import cast

from fastapi import APIRouter, Depends, Request, Response, status

from codemind_api.config import PlatformSettings
from codemind_api.core.dependencies import (
    CSRF_COOKIE_NAME,
    REFRESH_COOKIE_NAME,
    ActiveSettings,
    CurrentUser,
    DbSession,
    enforce_csrf_if_cookie_auth,
    extract_bearer_or_cookie_token,
)
from codemind_api.core.rate_limit import rate_limit_dependency
from codemind_api.schemas.auth import (
    LoginRequest,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    RegisterRequest,
    VerifyEmailRequest,
)
from codemind_api.schemas.common import ok
from codemind_api.services.auth_service import (
    confirm_password_reset,
    login_user,
    logout_user,
    refresh_user_session,
    register_user,
    request_password_reset,
    verify_email_token,
)

router = APIRouter(prefix="/auth", tags=["auth"])

_register_rate_limit = Depends(
    rate_limit_dependency(
        bucket="auth_register",
        limit_getter=lambda s: (
            cast(PlatformSettings, s).auth_rate_limit_enabled,
            cast(PlatformSettings, s).auth_register_max_attempts,
            cast(PlatformSettings, s).auth_rate_limit_window_seconds,
        ),
    )
)
_login_rate_limit = Depends(
    rate_limit_dependency(
        bucket="auth_login",
        limit_getter=lambda s: (
            cast(PlatformSettings, s).auth_rate_limit_enabled,
            cast(PlatformSettings, s).auth_login_max_attempts,
            cast(PlatformSettings, s).auth_rate_limit_window_seconds,
        ),
    )
)
_reset_rate_limit = Depends(
    rate_limit_dependency(
        bucket="auth_password_reset",
        limit_getter=lambda s: (
            cast(PlatformSettings, s).auth_rate_limit_enabled,
            cast(PlatformSettings, s).auth_reset_max_attempts,
            cast(PlatformSettings, s).auth_rate_limit_window_seconds,
        ),
    )
)


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    dependencies=[_register_rate_limit],
)
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: DbSession,
    settings: ActiveSettings,
) -> dict[str, object]:
    """Register a new user account and provision a personal workspace."""
    session_data = register_user(
        db=db,
        payload=payload,
        settings=settings,
        response=response,
        ip_address=_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )
    return ok(request, session_data.model_dump(mode="json"))


@router.post("/login", dependencies=[_login_rate_limit])
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: DbSession,
    settings: ActiveSettings,
) -> dict[str, object]:
    """Authenticate credentials and issue access/refresh session."""
    session_data = login_user(
        db=db,
        payload=payload,
        settings=settings,
        response=response,
        ip_address=_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )
    return ok(request, session_data.model_dump(mode="json"))


@router.post("/refresh")
def refresh(
    request: Request,
    response: Response,
    db: DbSession,
    settings: ActiveSettings,
) -> dict[str, object]:
    """Rotate refresh cookie and issue a fresh JWT access token."""
    raw_refresh = request.cookies.get(REFRESH_COOKIE_NAME)
    if raw_refresh and request.cookies.get(CSRF_COOKIE_NAME):
        enforce_csrf_if_cookie_auth(request, True)
    session_data = refresh_user_session(
        db=db,
        raw_refresh_token=raw_refresh,
        settings=settings,
        response=response,
        ip_address=_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )
    return ok(request, session_data.model_dump(mode="json"))


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    db: DbSession,
    current_user: CurrentUser,
    settings: ActiveSettings,
) -> dict[str, object]:
    """Revoke current session and clear cookies."""
    session_id = getattr(request.state, "current_session_id", None)
    _, used_cookie = extract_bearer_or_cookie_token(request)
    if used_cookie:
        enforce_csrf_if_cookie_auth(request, True)
    result = logout_user(
        db=db,
        session_id=session_id,
        raw_refresh_token=request.cookies.get(REFRESH_COOKIE_NAME),
        user_id=current_user.id,
        response=response,
        ip_address=_client_ip(request),
        settings=settings,
    )
    return ok(request, result.model_dump(mode="json"))


@router.post("/verify-email")
def verify_email(
    payload: VerifyEmailRequest,
    request: Request,
    db: DbSession,
) -> dict[str, object]:
    """Confirm user email ownership with a verification token."""
    result = verify_email_token(db=db, payload=payload)
    return ok(request, result.model_dump(mode="json"))


@router.post("/password-reset/request", dependencies=[_reset_rate_limit])
def password_reset_request(
    payload: PasswordResetRequest,
    request: Request,
    db: DbSession,
    settings: ActiveSettings,
) -> dict[str, object]:
    """Initiate a password reset token without leaking email existence."""
    result = request_password_reset(
        db=db,
        payload=payload,
        settings=settings,
        ip_address=_client_ip(request),
    )
    return ok(request, result.model_dump(mode="json"))


@router.post("/password-reset/confirm")
def password_reset_confirm(
    payload: PasswordResetConfirmRequest,
    request: Request,
    db: DbSession,
    settings: ActiveSettings,
) -> dict[str, object]:
    """Reset password and revoke active sessions."""
    result = confirm_password_reset(
        db=db,
        payload=payload,
        ip_address=_client_ip(request),
        settings=settings,
    )
    return ok(request, result.model_dump(mode="json"))
