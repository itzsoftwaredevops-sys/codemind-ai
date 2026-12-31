"""Authentication, registration, session lifecycle, verification, and password reset."""

from __future__ import annotations

import hmac
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import Response, status
from sqlalchemy.orm import Session

from codemind_api.config import PlatformSettings
from codemind_api.core.dependencies import (
    ACCESS_COOKIE_NAME,
    CSRF_COOKIE_NAME,
    REFRESH_COOKIE_NAME,
    as_utc,
)
from codemind_api.core.exceptions import AppError
from codemind_api.core.security import (
    create_access_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    verify_password,
)
from codemind_api.models import AuthToken, AuthTokenType, GlobalRole, User, UserSession
from codemind_api.schemas.auth import (
    AuthSessionData,
    LoginRequest,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    RegisterRequest,
    TokenActionMessage,
    VerifyEmailRequest,
)
from codemind_api.schemas.user import UserOut
from codemind_api.services.audit_service import record_audit_event
from codemind_api.services.email_service import EmailPayload, send_transactional_email
from codemind_api.services.email_templates import (
    render_password_changed_email,
    render_password_reset_email,
    render_verification_email,
)
from codemind_api.services.workspace_service import create_default_workspace_for_user


def _issue_session_and_cookies(
    *,
    db: Session,
    user: User,
    settings: PlatformSettings,
    response: Response,
    ip_address: str | None,
    user_agent: str | None,
) -> tuple[str, str]:
    raw_refresh = generate_opaque_token(32)
    csrf_token = generate_opaque_token(24)
    now = datetime.now(UTC)

    session = UserSession(
        user_id=user.id,
        token_hash=hash_token(raw_refresh),
        ip_address=ip_address,
        user_agent=user_agent[:512] if user_agent else None,
        expires_at=now + timedelta(days=settings.refresh_token_expire_days),
    )
    db.add(session)
    db.flush()

    access_token = create_access_token(
        user_id=user.id,
        session_id=session.id,
        global_role=user.global_role,
        settings=settings,
    )

    max_access_age = settings.access_token_expire_minutes * 60
    max_refresh_age = settings.refresh_token_expire_days * 86400
    cookie_domain = settings.normalized_cookie_domain
    cookie_samesite = settings.normalized_cookie_samesite

    response.set_cookie(
        key=ACCESS_COOKIE_NAME,
        value=access_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=cookie_samesite,
        domain=cookie_domain,
        max_age=max_access_age,
        path="/",
    )
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=raw_refresh,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=cookie_samesite,
        domain=cookie_domain,
        max_age=max_refresh_age,
        path="/api/v1/auth",
    )
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=csrf_token,
        httponly=False,
        secure=settings.cookie_secure,
        samesite=cookie_samesite,
        domain=cookie_domain,
        max_age=max_refresh_age,
        path="/",
    )
    return access_token, csrf_token


def clear_auth_cookies(response: Response, settings: PlatformSettings | None = None) -> None:
    """Clear authentication and CSRF cookies on logout."""
    cookie_domain = settings.normalized_cookie_domain if settings is not None else None
    response.delete_cookie(ACCESS_COOKIE_NAME, path="/", domain=cookie_domain)
    response.delete_cookie(REFRESH_COOKIE_NAME, path="/api/v1/auth", domain=cookie_domain)
    response.delete_cookie(CSRF_COOKIE_NAME, path="/", domain=cookie_domain)


def _verify_private_beta_access(
    *,
    settings: PlatformSettings,
    normalized_email: str,
    invite_code: str | None,
) -> None:
    """Enforce optional Private Beta invite code / email allowlist gate."""
    if not settings.invite_only_registration:
        return
    if normalized_email in settings.beta_allowed_email_set:
        return
    candidate = (invite_code or "").strip()
    valid_codes = settings.beta_invite_code_list
    if candidate and any(hmac.compare_digest(candidate, code) for code in valid_codes):
        return
    raise AppError(
        status_code=status.HTTP_403_FORBIDDEN,
        code="INVITE_REQUIRED",
        message="Private Beta registration requires a valid invite code or pre-approved email.",
    )


def register_user(
    *,
    db: Session,
    payload: RegisterRequest,
    settings: PlatformSettings,
    response: Response,
    ip_address: str | None,
    user_agent: str | None,
) -> AuthSessionData:
    """Register a new user, provision a personal workspace, and issue a session."""
    normalized_email = payload.email.strip().lower()
    _verify_private_beta_access(
        settings=settings,
        normalized_email=normalized_email,
        invite_code=payload.invite_code,
    )
    existing = db.query(User).filter(User.email == normalized_email).one_or_none()
    if existing is not None:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="EMAIL_ALREADY_REGISTERED",
            message="An account with this email already exists.",
        )

    user = User(
        email=normalized_email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        is_verified=False,
        is_active=True,
        global_role=GlobalRole.USER.value,
    )
    db.add(user)
    db.flush()

    workspace = create_default_workspace_for_user(db=db, user=user)

    raw_verify_token = generate_opaque_token(32)
    verify_token = AuthToken(
        user_id=user.id,
        token_type=AuthTokenType.EMAIL_VERIFICATION.value,
        token_hash=hash_token(raw_verify_token),
        expires_at=datetime.now(UTC) + timedelta(hours=24),
    )
    db.add(verify_token)

    access_token, _ = _issue_session_and_cookies(
        db=db,
        user=user,
        settings=settings,
        response=response,
        ip_address=ip_address,
        user_agent=user_agent,
    )

    record_audit_event(
        db,
        action="USER_REGISTERED",
        resource_type="user",
        resource_id=str(user.id),
        workspace_id=workspace.id,
        actor_user_id=user.id,
        ip_address=ip_address,
        details={"email": normalized_email},
    )
    db.commit()
    db.refresh(user)

    base_url = settings.email_public_app_url.rstrip("/")
    verify_url = f"{base_url}/verify-email?token={raw_verify_token}"
    tpl = render_verification_email(
        recipient_name=user.full_name,
        verify_url=verify_url,
        expires_hours=24,
    )
    send_transactional_email(
        settings=settings,
        payload=EmailPayload(
            to_email=user.email,
            subject=tpl.subject,
            html_body=tpl.html_body,
            text_body=tpl.text_body,
            idempotency_key=f"verify:{verify_token.id}",
            category="email_verification",
        ),
    )

    return AuthSessionData(
        access_token=access_token,
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserOut.model_validate(user),
        dev_verification_token=raw_verify_token if settings.can_expose_dev_tokens else None,
    )


def login_user(
    *,
    db: Session,
    payload: LoginRequest,
    settings: PlatformSettings,
    response: Response,
    ip_address: str | None,
    user_agent: str | None,
) -> AuthSessionData:
    """Authenticate an existing user and create a persistent session."""
    normalized_email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email).one_or_none()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_CREDENTIALS",
            message="Invalid email or password.",
        )
    if not user.is_active:
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code="ACCOUNT_DISABLED",
            message="This account is disabled.",
        )

    access_token, _ = _issue_session_and_cookies(
        db=db,
        user=user,
        settings=settings,
        response=response,
        ip_address=ip_address,
        user_agent=user_agent,
    )

    record_audit_event(
        db,
        action="USER_LOGGED_IN",
        resource_type="user",
        resource_id=str(user.id),
        actor_user_id=user.id,
        ip_address=ip_address,
    )
    db.commit()

    return AuthSessionData(
        access_token=access_token,
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserOut.model_validate(user),
    )


def refresh_user_session(
    *,
    db: Session,
    raw_refresh_token: str | None,
    settings: PlatformSettings,
    response: Response,
    ip_address: str | None,
    user_agent: str | None,
) -> AuthSessionData:
    """Rotate refresh token and issue a fresh access token."""
    if not raw_refresh_token:
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="REFRESH_TOKEN_MISSING",
            message="Refresh token cookie is missing.",
        )

    token_digest = hash_token(raw_refresh_token)
    session = db.query(UserSession).filter(UserSession.token_hash == token_digest).one_or_none()
    now = datetime.now(UTC)
    if session is None or session.revoked_at is not None or as_utc(session.expires_at) <= now:
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_REFRESH_TOKEN",
            message="Refresh session is invalid or expired.",
        )

    user = db.get(User, session.user_id)
    if user is None or not user.is_active:
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="USER_INACTIVE",
            message="User account is inactive.",
        )

    session.revoked_at = now
    access_token, _ = _issue_session_and_cookies(
        db=db,
        user=user,
        settings=settings,
        response=response,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.commit()

    return AuthSessionData(
        access_token=access_token,
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserOut.model_validate(user),
    )


def logout_user(
    *,
    db: Session,
    session_id: uuid.UUID | None,
    raw_refresh_token: str | None,
    user_id: uuid.UUID | None,
    response: Response,
    ip_address: str | None,
    settings: PlatformSettings | None = None,
) -> TokenActionMessage:
    """Revoke active session and clear authentication cookies."""
    now = datetime.now(UTC)
    if session_id is not None:
        session = db.get(UserSession, session_id)
        if session is not None and session.revoked_at is None:
            session.revoked_at = now
    elif raw_refresh_token:
        session = (
            db.query(UserSession)
            .filter(UserSession.token_hash == hash_token(raw_refresh_token))
            .one_or_none()
        )
        if session is not None and session.revoked_at is None:
            session.revoked_at = now

    if user_id is not None:
        record_audit_event(
            db,
            action="USER_LOGGED_OUT",
            resource_type="user",
            resource_id=str(user_id),
            actor_user_id=user_id,
            ip_address=ip_address,
        )
    db.commit()
    clear_auth_cookies(response, settings=settings)
    return TokenActionMessage(message="Logged out successfully.")


def verify_email_token(*, db: Session, payload: VerifyEmailRequest) -> TokenActionMessage:
    """Confirm a single-use email verification token."""
    token_row = (
        db.query(AuthToken)
        .filter(
            AuthToken.token_hash == hash_token(payload.token),
            AuthToken.token_type == AuthTokenType.EMAIL_VERIFICATION.value,
        )
        .one_or_none()
    )
    now = datetime.now(UTC)
    if (
        token_row is None
        or token_row.consumed_at is not None
        or as_utc(token_row.expires_at) <= now
    ):
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_VERIFICATION_TOKEN",
            message="Email verification token is invalid or expired.",
        )

    user = db.get(User, token_row.user_id)
    if user is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="USER_NOT_FOUND",
            message="Account not found.",
        )

    token_row.consumed_at = now
    user.is_verified = True
    record_audit_event(
        db,
        action="EMAIL_VERIFIED",
        resource_type="user",
        resource_id=str(user.id),
        actor_user_id=user.id,
    )
    db.commit()
    return TokenActionMessage(message="Email verified successfully.")


def request_password_reset(
    *,
    db: Session,
    payload: PasswordResetRequest,
    settings: PlatformSettings,
    ip_address: str | None,
) -> TokenActionMessage:
    """Generate a single-use password reset token without leaking account existence."""
    normalized_email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email).one_or_none()
    dev_token: str | None = None

    if user is not None and user.is_active:
        raw_token = generate_opaque_token(32)
        reset_row = AuthToken(
            user_id=user.id,
            token_type=AuthTokenType.PASSWORD_RESET.value,
            token_hash=hash_token(raw_token),
            expires_at=datetime.now(UTC) + timedelta(hours=1),
        )
        db.add(reset_row)
        record_audit_event(
            db,
            action="PASSWORD_RESET_REQUESTED",
            resource_type="user",
            resource_id=str(user.id),
            actor_user_id=user.id,
            ip_address=ip_address,
        )
        db.commit()
        base_url = settings.email_public_app_url.rstrip("/")
        reset_url = f"{base_url}/forgot-password?token={raw_token}"
        tpl = render_password_reset_email(
            recipient_name=user.full_name,
            reset_url=reset_url,
            expires_hours=1,
        )
        send_transactional_email(
            settings=settings,
            payload=EmailPayload(
                to_email=user.email,
                subject=tpl.subject,
                html_body=tpl.html_body,
                text_body=tpl.text_body,
                idempotency_key=f"reset:{reset_row.id}",
                category="password_reset",
            ),
        )
        if settings.can_expose_dev_tokens:
            dev_token = raw_token

    return TokenActionMessage(
        message="If an account matches that email, a password reset instruction has been issued.",
        dev_token=dev_token,
    )


def confirm_password_reset(
    *,
    db: Session,
    payload: PasswordResetConfirmRequest,
    ip_address: str | None,
    settings: PlatformSettings | None = None,
) -> TokenActionMessage:
    """Reset user password using a valid token and revoke existing sessions."""
    token_row = (
        db.query(AuthToken)
        .filter(
            AuthToken.token_hash == hash_token(payload.token),
            AuthToken.token_type == AuthTokenType.PASSWORD_RESET.value,
        )
        .one_or_none()
    )
    now = datetime.now(UTC)
    if (
        token_row is None
        or token_row.consumed_at is not None
        or as_utc(token_row.expires_at) <= now
    ):
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_RESET_TOKEN",
            message="Password reset token is invalid or expired.",
        )

    user = db.get(User, token_row.user_id)
    if user is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="USER_NOT_FOUND",
            message="Account not found.",
        )

    token_row.consumed_at = now
    user.password_hash = hash_password(payload.new_password)

    # Revoke all active sessions after password reset
    active_sessions = (
        db.query(UserSession)
        .filter(UserSession.user_id == user.id, UserSession.revoked_at.is_(None))
        .all()
    )
    for sess in active_sessions:
        sess.revoked_at = now

    record_audit_event(
        db,
        action="PASSWORD_RESET_CONFIRMED",
        resource_type="user",
        resource_id=str(user.id),
        actor_user_id=user.id,
        ip_address=ip_address,
    )
    db.commit()
    if settings is not None:
        base_url = settings.email_public_app_url.rstrip("/")
        tpl = render_password_changed_email(
            recipient_name=user.full_name,
            login_url=f"{base_url}/login",
        )
        send_transactional_email(
            settings=settings,
            payload=EmailPayload(
                to_email=user.email,
                subject=tpl.subject,
                html_body=tpl.html_body,
                text_body=tpl.text_body,
                idempotency_key=f"pwchanged:{token_row.id}",
                category="security_notification",
            ),
        )
    return TokenActionMessage(message="Password has been reset successfully.")
