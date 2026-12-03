"""FastAPI authentication, CSRF protection, and tenant RBAC dependencies."""

from __future__ import annotations

import secrets
import uuid
from datetime import UTC, datetime
from typing import Annotated

import jwt
from fastapi import Depends, Request, status
from sqlalchemy.orm import Session

from codemind_api.config import PlatformSettings, get_settings
from codemind_api.core.exceptions import AppError
from codemind_api.core.security import decode_access_token
from codemind_api.database import get_db
from codemind_api.models import ROLE_RANK, GlobalRole, Project, User, UserSession, WorkspaceMember

ACCESS_COOKIE_NAME = "codemind_access_token"
REFRESH_COOKIE_NAME = "codemind_refresh_token"
CSRF_COOKIE_NAME = "codemind_csrf_token"
UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def as_utc(dt: datetime) -> datetime:
    """Normalize naive datetimes (e.g. SQLite) to UTC-aware datetimes."""
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt


def extract_bearer_or_cookie_token(request: Request) -> tuple[str | None, bool]:
    """Return (jwt_token, used_cookie_auth)."""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header.removeprefix("Bearer ").strip()
        if token:
            return token, False

    cookie_token = request.cookies.get(ACCESS_COOKIE_NAME)
    if cookie_token:
        return cookie_token, True
    return None, False


def enforce_csrf_if_cookie_auth(request: Request, used_cookie_auth: bool) -> None:
    """Require double-submit X-CSRF-Token header when authenticating via cookies."""
    if not used_cookie_auth or request.method.upper() not in UNSAFE_METHODS:
        return
    cookie_csrf = request.cookies.get(CSRF_COOKIE_NAME, "")
    header_csrf = request.headers.get("X-CSRF-Token", "")
    if not cookie_csrf or not header_csrf or not secrets.compare_digest(cookie_csrf, header_csrf):
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code="CSRF_VALIDATION_FAILED",
            message="Missing or invalid CSRF token.",
        )


def get_active_settings(request: Request) -> PlatformSettings:
    """Resolve active settings from app state first, falling back to cached env settings."""
    app_settings = getattr(request.app.state, "settings", None)
    if isinstance(app_settings, PlatformSettings):
        return app_settings
    return get_settings()


DbSession = Annotated[Session, Depends(get_db)]
ActiveSettings = Annotated[PlatformSettings, Depends(get_active_settings)]


def get_current_user(
    request: Request,
    db: DbSession,
    settings: ActiveSettings,
) -> User:
    """Authenticate caller via JWT Bearer header or HttpOnly session cookie."""
    token, used_cookie_auth = extract_bearer_or_cookie_token(request)
    if not token:
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="UNAUTHORIZED",
            message="Authentication credentials were not provided.",
        )

    enforce_csrf_if_cookie_auth(request, used_cookie_auth)

    try:
        payload = decode_access_token(token, settings)
        user_id = uuid.UUID(str(payload["sub"]))
        session_id = uuid.UUID(str(payload["sid"]))
    except (jwt.PyJWTError, ValueError, KeyError) as exc:
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_TOKEN",
            message="Invalid or expired authentication token.",
        ) from exc

    session = db.get(UserSession, session_id)
    now = datetime.now(UTC)
    if (
        session is None
        or session.user_id != user_id
        or session.revoked_at is not None
        or as_utc(session.expires_at) <= now
    ):
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="SESSION_EXPIRED",
            message="Session has been revoked or expired.",
        )

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="USER_INACTIVE",
            message="User account is inactive or does not exist.",
        )

    request.state.current_session_id = session.id
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_workspace_access(
    *,
    db: Session,
    user: User,
    workspace_id: uuid.UUID,
    min_role: str,
) -> str:
    """Verify user belongs to workspace with at least min_role; returns effective role."""
    if user.global_role == GlobalRole.SUPER_ADMIN.value:
        return GlobalRole.SUPER_ADMIN.value

    member = (
        db.query(WorkspaceMember)
        .filter(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user.id,
        )
        .one_or_none()
    )
    if member is None:
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code="FORBIDDEN",
            message="You do not have access to this workspace.",
        )

    if ROLE_RANK.get(member.role, 0) < ROLE_RANK.get(min_role, 99):
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code="INSUFFICIENT_ROLE",
            message=f"This action requires at least the {min_role} role.",
        )
    return member.role


def get_authorized_project(
    *,
    db: Session,
    user: User,
    project_id: uuid.UUID,
    min_role: str,
) -> tuple[Project, str]:
    """Load project and enforce workspace membership and minimum role."""
    project = db.get(Project, project_id)
    if project is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="PROJECT_NOT_FOUND",
            message="Project not found.",
        )
    role = get_workspace_access(
        db=db,
        user=user,
        workspace_id=project.workspace_id,
        min_role=min_role,
    )
    return project, role
