"""Backend service for workspace AI privacy config and LangGraph Repository Copilot."""

from __future__ import annotations

import uuid
from typing import Any

import httpx
from ai_core.copilot_agent import (
    CopilotAgentInput,
    CopilotPolicyError,
    run_copilot_agent,
)
from ai_core.embeddings import EMBEDDING_DIM, embed_text_deterministic
from ai_core.providers import DEFAULT_MODELS, ProviderError, validate_model_name
from fastapi import status
from pgvector.sqlalchemy import Vector
from sqlalchemy import cast, func
from sqlalchemy.orm import Session

from codemind_api.config import PlatformSettings
from codemind_api.core.dependencies import get_authorized_project, get_workspace_access
from codemind_api.core.exceptions import AppError
from codemind_api.core.security import decrypt_secret, encrypt_secret, mask_secret_hint
from codemind_api.models import (
    AiConversation,
    AiMessage,
    AnalysisRun,
    AnalysisRunStatus,
    ApiEndpoint,
    CodeEmbedding,
    DatabaseEntity,
    DetectedLanguage,
    ProviderConfiguration,
    RepositoryFile,
    SecurityFinding,
    User,
    Workspace,
    WorkspaceRole,
)
from codemind_api.models.base import utc_now
from codemind_api.schemas.ai import (
    AiConfigOut,
    AiConfigUpdate,
    CitationOut,
    ConversationCreate,
    ConversationDetailOut,
    ConversationOut,
    MessageCreate,
    MessageExchangeOut,
    MessageOut,
    SupportedAIProvider,
)
from codemind_api.services.audit_service import record_audit_event

_VALID_PROVIDERS: tuple[SupportedAIProvider, ...] = ("GEMINI", "CLAUDE", "OPENAI")


def _normalize_provider(raw: str | None) -> SupportedAIProvider:
    cand = (raw or "GEMINI").strip().upper()
    if cand == "CLAUDE":
        return "CLAUDE"
    if cand == "OPENAI":
        return "OPENAI"
    return "GEMINI"


def _env_fallback_key(provider: str, settings: PlatformSettings) -> str:
    if provider == "GEMINI":
        return settings.gemini_api_key.strip()
    if provider == "CLAUDE":
        return settings.anthropic_api_key.strip()
    if provider == "OPENAI":
        return settings.openai_api_key.strip()
    return ""


def _build_ai_config_out(
    *,
    workspace: Workspace,
    cfg: ProviderConfiguration | None,
    settings: PlatformSettings,
) -> AiConfigOut:
    provider = _normalize_provider(cfg.provider if cfg else settings.default_ai_provider)
    model_name = (cfg.model_name if cfg else "") or DEFAULT_MODELS.get(
        provider, DEFAULT_MODELS["GEMINI"]
    )
    has_saved_key = bool(cfg and cfg.encrypted_api_key)
    env_key = _env_fallback_key(provider, settings)
    key_hint: str | None = (
        cfg.key_hint if cfg and has_saved_key else ("ENV_VAR" if env_key else None)
    )
    return AiConfigOut(
        workspace_id=workspace.id,
        allow_code_egress=workspace.ai_sharing_enabled,
        provider=provider,
        model_name=model_name,
        is_enabled=cfg.is_enabled if cfg else True,
        has_api_key=has_saved_key or bool(env_key),
        key_hint=key_hint,
        updated_at=cfg.updated_at if cfg else workspace.updated_at,
    )


def _load_candidate_embeddings(
    db: Session,
    *,
    workspace_id: uuid.UUID,
    analysis_run_id: uuid.UUID,
    question: str,
    top_k_sql: int = 40,
) -> list[CodeEmbedding]:
    """Push cosine distance search to pgvector on PostgreSQL; load JSON rows on SQLite."""
    base_query = db.query(CodeEmbedding).filter(
        CodeEmbedding.workspace_id == workspace_id,
        CodeEmbedding.analysis_run_id == analysis_run_id,
    )
    dialect_name = db.bind.dialect.name if db.bind is not None else "sqlite"
    if dialect_name == "postgresql":
        query_vec = embed_text_deterministic(question)
        return (
            base_query.order_by(
                cast(CodeEmbedding.embedding, Vector(EMBEDDING_DIM)).cosine_distance(query_vec)
            )
            .limit(top_k_sql)
            .all()
        )
    return base_query.all()


def get_workspace_ai_config(
    *,
    db: Session,
    user: User,
    workspace_id: uuid.UUID,
    settings: PlatformSettings,
) -> AiConfigOut:
    """Return workspace AI provider and privacy configuration (never exposing secrets)."""
    get_workspace_access(
        db=db, user=user, workspace_id=workspace_id, min_role=WorkspaceRole.VIEWER.value
    )
    workspace = db.get(Workspace, workspace_id)
    if workspace is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="WORKSPACE_NOT_FOUND",
            message="Workspace not found.",
        )
    cfg = (
        db.query(ProviderConfiguration)
        .filter(ProviderConfiguration.workspace_id == workspace_id)
        .one_or_none()
    )
    return _build_ai_config_out(workspace=workspace, cfg=cfg, settings=settings)


def update_workspace_ai_config(
    *,
    db: Session,
    user: User,
    workspace_id: uuid.UUID,
    payload: AiConfigUpdate,
    settings: PlatformSettings,
    ip_address: str | None = None,
) -> AiConfigOut:
    """Update workspace AI egress policy & encrypted API key (WORKSPACE_OWNER+ required)."""
    get_workspace_access(
        db=db,
        user=user,
        workspace_id=workspace_id,
        min_role=WorkspaceRole.WORKSPACE_OWNER.value,
    )
    workspace = db.get(Workspace, workspace_id)
    if workspace is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="WORKSPACE_NOT_FOUND",
            message="Workspace not found.",
        )

    provider = _normalize_provider(payload.provider)
    raw_model = (payload.model_name or "").strip() or DEFAULT_MODELS.get(
        provider, DEFAULT_MODELS["GEMINI"]
    )
    try:
        model_name = validate_model_name(raw_model, provider)
    except ProviderError as exc:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code=exc.code,
            message=exc.message,
        ) from exc

    cfg = (
        db.query(ProviderConfiguration)
        .filter(ProviderConfiguration.workspace_id == workspace_id)
        .one_or_none()
    )
    if cfg is None:
        cfg = ProviderConfiguration(
            workspace_id=workspace_id,
            provider=provider,
            model_name=model_name,
            is_enabled=payload.is_enabled,
            allow_code_egress=payload.allow_code_egress,
            created_by=user.id,
        )
        db.add(cfg)
    else:
        cfg.provider = provider
        cfg.model_name = model_name
        cfg.is_enabled = payload.is_enabled
        cfg.allow_code_egress = payload.allow_code_egress

    key_updated = False
    if payload.clear_api_key:
        cfg.encrypted_api_key = None
        cfg.key_hint = None
        key_updated = True
    elif payload.api_key is not None and payload.api_key.strip():
        cleaned = payload.api_key.strip()
        cfg.encrypted_api_key = encrypt_secret(cleaned, settings)
        cfg.key_hint = mask_secret_hint(cleaned)
        key_updated = True

    workspace.ai_sharing_enabled = payload.allow_code_egress
    cfg.updated_at = utc_now()

    record_audit_event(
        db,
        action="WORKSPACE_AI_CONFIG_UPDATED",
        resource_type="workspace",
        resource_id=str(workspace_id),
        workspace_id=workspace_id,
        actor_user_id=user.id,
        ip_address=ip_address,
        details={
            "provider": provider,
            "model_name": model_name,
            "allow_code_egress": payload.allow_code_egress,
            "key_updated": key_updated,
        },
    )
    db.commit()
    db.refresh(cfg)
    db.refresh(workspace)
    return _build_ai_config_out(workspace=workspace, cfg=cfg, settings=settings)


def _conversation_to_out(conv: AiConversation, message_count: int) -> ConversationOut:
    return ConversationOut(
        id=conv.id,
        workspace_id=conv.workspace_id,
        project_id=conv.project_id,
        analysis_run_id=conv.analysis_run_id,
        user_id=conv.user_id,
        title=conv.title,
        message_count=message_count,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
    )


def _message_to_out(msg: AiMessage) -> MessageOut:
    cites = [
        CitationOut(
            file_path=str(c.get("file_path", "")),
            start_line=int(c.get("start_line", 1)),
            end_line=int(c.get("end_line", 1)),
            symbol_name=str(c["symbol_name"]) if c.get("symbol_name") else None,
            excerpt=str(c.get("excerpt", "")),
        )
        for c in (msg.citations or [])
        if isinstance(c, dict)
    ]
    return MessageOut(
        id=msg.id,
        conversation_id=msg.conversation_id,
        role=msg.role,
        content=msg.content,
        citations=cites,
        provider=msg.provider,
        model=msg.model,
        prompt_tokens=msg.prompt_tokens,
        completion_tokens=msg.completion_tokens,
        created_at=msg.created_at,
    )


def list_project_conversations(
    *,
    db: Session,
    user: User,
    project_id: uuid.UUID,
) -> list[ConversationOut]:
    """List AI Copilot conversations for an authorized project."""
    get_authorized_project(
        db=db, user=user, project_id=project_id, min_role=WorkspaceRole.VIEWER.value
    )
    rows = (
        db.query(AiConversation)
        .filter(AiConversation.project_id == project_id)
        .order_by(AiConversation.updated_at.desc())
        .all()
    )
    counts = dict(
        db.query(AiMessage.conversation_id, func.count(AiMessage.id))
        .join(AiConversation, AiMessage.conversation_id == AiConversation.id)
        .filter(AiConversation.project_id == project_id)
        .group_by(AiMessage.conversation_id)
        .all()
    )
    return [_conversation_to_out(c, int(counts.get(c.id, 0))) for c in rows]


def _resolve_target_run(
    *,
    db: Session,
    project_id: uuid.UUID,
    requested_run_id: uuid.UUID | None,
) -> AnalysisRun | None:
    if requested_run_id is not None:
        run = db.get(AnalysisRun, requested_run_id)
        if run is None or run.project_id != project_id:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="ANALYSIS_RUN_NOT_FOUND",
                message="Requested analysis run does not belong to this project.",
            )
        return run
    return (
        db.query(AnalysisRun)
        .filter(
            AnalysisRun.project_id == project_id,
            AnalysisRun.status == AnalysisRunStatus.COMPLETED.value,
        )
        .order_by(AnalysisRun.created_at.desc())
        .first()
    )


def create_project_conversation(
    *,
    db: Session,
    user: User,
    project_id: uuid.UUID,
    payload: ConversationCreate,
) -> ConversationOut:
    """Create a new AI Copilot conversation anchored to a project (and latest/selected run)."""
    project, _ = get_authorized_project(
        db=db, user=user, project_id=project_id, min_role=WorkspaceRole.VIEWER.value
    )
    target_run = _resolve_target_run(
        db=db, project_id=project.id, requested_run_id=payload.analysis_run_id
    )
    title = (payload.title or "").strip() or f"{project.name} Copilot Session"
    conv = AiConversation(
        workspace_id=project.workspace_id,
        project_id=project.id,
        analysis_run_id=target_run.id if target_run else None,
        user_id=user.id,
        title=title[:200],
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return _conversation_to_out(conv, 0)


def get_conversation_detail(
    *,
    db: Session,
    user: User,
    conversation_id: uuid.UUID,
    settings: PlatformSettings,
) -> ConversationDetailOut:
    """Fetch conversation thread, persisted messages, citations, and AI privacy config."""
    conv = db.get(AiConversation, conversation_id)
    if conv is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="CONVERSATION_NOT_FOUND",
            message="Conversation not found.",
        )
    get_workspace_access(
        db=db,
        user=user,
        workspace_id=conv.workspace_id,
        min_role=WorkspaceRole.VIEWER.value,
    )
    messages = (
        db.query(AiMessage)
        .filter(AiMessage.conversation_id == conv.id)
        .order_by(AiMessage.created_at.asc())
        .all()
    )
    workspace = db.get(Workspace, conv.workspace_id)
    if workspace is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="WORKSPACE_NOT_FOUND",
            message="Workspace not found.",
        )
    cfg = (
        db.query(ProviderConfiguration)
        .filter(ProviderConfiguration.workspace_id == conv.workspace_id)
        .one_or_none()
    )
    return ConversationDetailOut(
        conversation=_conversation_to_out(conv, len(messages)),
        messages=[_message_to_out(m) for m in messages],
        ai_config=_build_ai_config_out(workspace=workspace, cfg=cfg, settings=settings),
    )


def _load_structural_context(db: Session, run_id: uuid.UUID) -> dict[str, Any]:
    langs = (
        db.query(DetectedLanguage.language).filter(DetectedLanguage.analysis_run_id == run_id).all()
    )
    endpoints = db.query(ApiEndpoint).filter(ApiEndpoint.analysis_run_id == run_id).limit(15).all()
    entities = (
        db.query(DatabaseEntity).filter(DatabaseEntity.analysis_run_id == run_id).limit(15).all()
    )
    findings = (
        db.query(SecurityFinding).filter(SecurityFinding.analysis_run_id == run_id).limit(10).all()
    )
    return {
        "languages": [row[0] for row in langs],
        "api_endpoints": [
            {
                "http_method": ep.http_method,
                "route_path": ep.route_path,
                "handler_name": ep.handler_name,
                "file_path": ep.file_path,
                "line_number": ep.line_number,
            }
            for ep in endpoints
        ],
        "database_entities": [
            {"table_name": ent.table_name, "orm_source": ent.orm_source, "file_path": ent.file_path}
            for ent in entities
        ],
        "security_findings": [
            {
                "title": f.title,
                "severity": f.severity,
                "file_path": f.file_path,
                "start_line": f.start_line,
            }
            for f in findings
        ],
    }


def post_conversation_message(
    *,
    db: Session,
    user: User,
    conversation_id: uuid.UUID,
    payload: MessageCreate,
    settings: PlatformSettings,
    http_client: httpx.Client | None = None,
    ip_address: str | None = None,
) -> MessageExchangeOut:
    """Process a user prompt through LangGraph RAG Copilot and persist grounded messages."""
    conv = db.get(AiConversation, conversation_id)
    if conv is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="CONVERSATION_NOT_FOUND",
            message="Conversation not found.",
        )
    get_workspace_access(
        db=db,
        user=user,
        workspace_id=conv.workspace_id,
        min_role=WorkspaceRole.VIEWER.value,
    )
    project, _ = get_authorized_project(
        db=db, user=user, project_id=conv.project_id, min_role=WorkspaceRole.VIEWER.value
    )
    workspace = db.get(Workspace, conv.workspace_id)
    if workspace is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="WORKSPACE_NOT_FOUND",
            message="Workspace not found.",
        )

    target_run = _resolve_target_run(
        db=db,
        project_id=conv.project_id,
        requested_run_id=payload.analysis_run_id or conv.analysis_run_id,
    )

    chunks_data: list[dict[str, Any]] = []
    file_line_bounds: dict[str, int] = {}
    structural_context: dict[str, Any] = {}

    if target_run is not None:
        files = (
            db.query(RepositoryFile).filter(RepositoryFile.analysis_run_id == target_run.id).all()
        )
        file_line_bounds = {f.path: max(1, f.line_count) for f in files if not f.is_binary}

        emb_rows = _load_candidate_embeddings(
            db,
            workspace_id=workspace.id,
            analysis_run_id=target_run.id,
            question=payload.content.strip(),
        )
        chunks_data = [
            {
                "file_path": row.file_path,
                "start_line": row.start_line,
                "end_line": row.end_line,
                "symbol_name": row.symbol_name,
                "snippet": str((row.chunk_metadata or {}).get("snippet", "")),
                "embedding": row.embedding,
            }
            for row in emb_rows
        ]
        structural_context = _load_structural_context(db, target_run.id)

    cfg = (
        db.query(ProviderConfiguration)
        .filter(ProviderConfiguration.workspace_id == workspace.id)
        .one_or_none()
    )
    provider = _normalize_provider(cfg.provider if cfg else settings.default_ai_provider)
    model_name = (cfg.model_name if cfg else "") or DEFAULT_MODELS.get(provider)
    raw_api_key: str | None = None
    if cfg and cfg.encrypted_api_key:
        raw_api_key = decrypt_secret(cfg.encrypted_api_key, settings)
    if not raw_api_key:
        env_key = _env_fallback_key(provider, settings)
        raw_api_key = env_key or None

    allow_egress = bool(workspace.ai_sharing_enabled and (cfg.is_enabled if cfg else True))

    try:
        agent_out = run_copilot_agent(
            CopilotAgentInput(
                question=payload.content.strip(),
                project_name=project.name,
                chunks=chunks_data,
                file_line_bounds=file_line_bounds,
                structural_context=structural_context,
                allow_code_egress=allow_egress,
                require_external_llm=payload.require_external_llm,
                provider_name=provider,
                model_name=model_name,
                api_key=raw_api_key,
                http_client=http_client,
                cache_scope=(
                    f"{workspace.id}:{project.id}:{target_run.id}"
                    if target_run is not None
                    else None
                ),
            )
        )
    except CopilotPolicyError as exc:
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code=exc.code,
            message=exc.message,
        ) from exc
    except ProviderError as exc:
        raise AppError(
            status_code=status.HTTP_502_BAD_GATEWAY,
            code=exc.code,
            message=exc.message,
        ) from exc

    user_msg = AiMessage(
        conversation_id=conv.id,
        role="USER",
        content=payload.content.strip(),
        citations=[],
        provider="USER",
        model="human",
        prompt_tokens=0,
        completion_tokens=0,
    )
    serialized_cites = [
        {
            "file_path": c.file_path,
            "start_line": c.start_line,
            "end_line": c.end_line,
            "symbol_name": c.symbol_name,
            "excerpt": c.excerpt,
        }
        for c in agent_out.citations
    ]
    assistant_msg = AiMessage(
        conversation_id=conv.id,
        role="ASSISTANT",
        content=agent_out.content,
        citations=serialized_cites,
        provider=agent_out.provider,
        model=agent_out.model,
        prompt_tokens=agent_out.prompt_tokens,
        completion_tokens=agent_out.completion_tokens,
    )
    conv.updated_at = utc_now()
    db.add_all([user_msg, assistant_msg])

    record_audit_event(
        db,
        action="AI_COPILOT_QUERY",
        resource_type="ai_conversation",
        resource_id=str(conv.id),
        workspace_id=workspace.id,
        actor_user_id=user.id,
        ip_address=ip_address,
        details={
            "project_id": str(project.id),
            "analysis_run_id": str(target_run.id) if target_run else None,
            "provider": agent_out.provider,
            "model": agent_out.model,
            "egress_used": agent_out.egress_used,
            "prompt_tokens": agent_out.prompt_tokens,
            "completion_tokens": agent_out.completion_tokens,
            "citations_count": len(serialized_cites),
        },
    )
    db.commit()
    db.refresh(user_msg)
    db.refresh(assistant_msg)

    return MessageExchangeOut(
        user_message=_message_to_out(user_msg),
        assistant_message=_message_to_out(assistant_msg),
        mode=agent_out.mode,
        egress_used=agent_out.egress_used,
    )
