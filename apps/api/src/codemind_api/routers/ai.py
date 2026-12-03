"""Phase 6 REST API routes for workspace AI configuration and Repository Copilot."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Request, status

from codemind_api.core.dependencies import ActiveSettings, CurrentUser, DbSession
from codemind_api.schemas.ai import AiConfigUpdate, ConversationCreate, MessageCreate
from codemind_api.schemas.common import ok
from codemind_api.services.ai_service import (
    create_project_conversation,
    get_conversation_detail,
    get_workspace_ai_config,
    list_project_conversations,
    post_conversation_message,
    update_workspace_ai_config,
)

router = APIRouter(tags=["ai-copilot"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get("/workspaces/{workspace_id}/ai-config")
def get_ai_config_route(
    workspace_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
    settings: ActiveSettings,
) -> dict[str, object]:
    """Retrieve workspace AI privacy opt-in status and active provider metadata."""
    data = get_workspace_ai_config(
        db=db,
        user=current_user,
        workspace_id=workspace_id,
        settings=settings,
    )
    return ok(request, data.model_dump(mode="json"))


@router.put("/workspaces/{workspace_id}/ai-config")
def update_ai_config_route(
    workspace_id: uuid.UUID,
    payload: AiConfigUpdate,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
    settings: ActiveSettings,
) -> dict[str, object]:
    """Update workspace AI egress policy & encrypted provider key (WORKSPACE_OWNER+ required)."""
    data = update_workspace_ai_config(
        db=db,
        user=current_user,
        workspace_id=workspace_id,
        payload=payload,
        settings=settings,
        ip_address=_client_ip(request),
    )
    return ok(request, data.model_dump(mode="json"))


@router.get("/projects/{project_id}/conversations")
def list_conversations_route(
    project_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """List AI Copilot conversations within an authorized project."""
    items = list_project_conversations(db=db, user=current_user, project_id=project_id)
    return ok(request, [item.model_dump(mode="json") for item in items])


@router.post("/projects/{project_id}/conversations", status_code=status.HTTP_201_CREATED)
def create_conversation_route(
    project_id: uuid.UUID,
    payload: ConversationCreate,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> dict[str, object]:
    """Start a new AI Copilot conversation anchored to a project."""
    data = create_project_conversation(
        db=db,
        user=current_user,
        project_id=project_id,
        payload=payload,
    )
    return ok(request, data.model_dump(mode="json"))


@router.get("/conversations/{conversation_id}")
def get_conversation_route(
    conversation_id: uuid.UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
    settings: ActiveSettings,
) -> dict[str, object]:
    """Fetch conversation message history, citations, and workspace AI posture."""
    data = get_conversation_detail(
        db=db,
        user=current_user,
        conversation_id=conversation_id,
        settings=settings,
    )
    return ok(request, data.model_dump(mode="json"))


@router.post("/conversations/{conversation_id}/messages", status_code=status.HTTP_201_CREATED)
def post_message_route(
    conversation_id: uuid.UUID,
    payload: MessageCreate,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
    settings: ActiveSettings,
) -> dict[str, object]:
    """Send a question to the LangGraph Repository Copilot and persist verified citations."""
    injected_client = getattr(request.app.state, "ai_http_client", None)
    data = post_conversation_message(
        db=db,
        user=current_user,
        conversation_id=conversation_id,
        payload=payload,
        settings=settings,
        http_client=injected_client,
        ip_address=_client_ip(request),
    )
    return ok(request, data.model_dump(mode="json"))
