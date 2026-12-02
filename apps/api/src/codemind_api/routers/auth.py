"""Authentication, session, email verification, and password reset endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request, Response, status

from codemind_api.core.dependencies import (
    CSRF_COOKIE_NAME,
    REFRESH_COOKIE_NAME,
    ActiveSettings,
    CurrentUser,
    DbSession,
    enforce_csrf_if_cookie_auth,
    extract_bearer_or_cookie_token,
)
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


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.post("/register", status_code=status.HTTP_201_CREATED)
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


@router.post("/login")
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


@router.post("/password-reset/request")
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
) -> dict[str, object]:
    """Reset password and revoke active sessions."""
    result = confirm_password_reset(
        db=db,
        payload=payload,
        ip_address=_client_ip(request),
    )
    return ok(request, result.model_dump(mode="json"))
