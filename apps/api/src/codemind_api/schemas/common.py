"""Standard API response envelope schemas and builders."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from fastapi import Request
from pydantic import BaseModel


class MetaSchema(BaseModel):
    """Standard metadata block attached to every API response."""

    request_id: str
    timestamp: datetime


class SuccessResponse[T](BaseModel):
    """Typed generic success response envelope."""

    success: Literal[True] = True
    data: T
    meta: MetaSchema


def build_meta(request: Request) -> MetaSchema:
    """Create MetaSchema from the current FastAPI request state."""
    request_id = getattr(request.state, "request_id", "unknown")
    return MetaSchema(request_id=request_id, timestamp=datetime.now(UTC))


def ok(request: Request, data: Any) -> dict[str, Any]:
    """Wrap any Pydantic model or JSON-serializable payload in the standard success envelope."""
    return {
        "success": True,
        "data": data,
        "meta": build_meta(request).model_dump(mode="json"),
    }
