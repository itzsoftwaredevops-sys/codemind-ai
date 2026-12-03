"""Pydantic schemas for Phase 6 workspace AI configuration and Repository Copilot."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

SupportedAIProvider = Literal["GEMINI", "CLAUDE", "OPENAI"]


class AiConfigOut(BaseModel):
    """Workspace AI provider & privacy configuration (secrets never exposed)."""

    workspace_id: uuid.UUID
    allow_code_egress: bool
    provider: SupportedAIProvider
    model_name: str
    is_enabled: bool
    has_api_key: bool
    key_hint: str | None = None
    updated_at: datetime | None = None


class AiConfigUpdate(BaseModel):
    """Payload to update workspace AI egress opt-in, provider, model, or key."""

    allow_code_egress: bool
    provider: SupportedAIProvider = "GEMINI"
    model_name: str | None = Field(default=None, max_length=120)
    is_enabled: bool = True
    api_key: str | None = Field(default=None, max_length=500)
    clear_api_key: bool = False


class CitationOut(BaseModel):
    """Verified source file and line-range evidence reference."""

    file_path: str
    start_line: int
    end_line: int
    symbol_name: str | None = None
    excerpt: str = ""


class ConversationCreate(BaseModel):
    """Request to start a new project AI Copilot conversation."""

    title: str | None = Field(default=None, max_length=200)
    analysis_run_id: uuid.UUID | None = None


class ConversationOut(BaseModel):
    """Summary of an AI Copilot conversation."""

    id: uuid.UUID
    workspace_id: uuid.UUID
    project_id: uuid.UUID
    analysis_run_id: uuid.UUID | None = None
    user_id: uuid.UUID | None = None
    title: str
    message_count: int = 0
    created_at: datetime
    updated_at: datetime


class MessageCreate(BaseModel):
    """Prompt sent by a user to the Repository Copilot."""

    content: str = Field(min_length=1, max_length=4000)
    analysis_run_id: uuid.UUID | None = None
    require_external_llm: bool = False


class MessageOut(BaseModel):
    """Persisted Copilot conversation turn with citations and token telemetry."""

    id: uuid.UUID
    conversation_id: uuid.UUID
    role: str
    content: str
    citations: list[CitationOut] = Field(default_factory=list)
    provider: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    created_at: datetime


class ConversationDetailOut(BaseModel):
    """Full conversation thread with messages and workspace AI egress posture."""

    conversation: ConversationOut
    messages: list[MessageOut]
    ai_config: AiConfigOut


class MessageExchangeOut(BaseModel):
    """Response returned when posting a message to Copilot."""

    user_message: MessageOut
    assistant_message: MessageOut
    mode: str
    egress_used: bool
