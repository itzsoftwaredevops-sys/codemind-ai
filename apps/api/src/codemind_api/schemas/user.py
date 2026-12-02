"""User profile schemas."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserOut(BaseModel):
    """Public user representation (never exposes password hashes)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str
    is_verified: bool
    is_active: bool
    global_role: str
    created_at: datetime


class UserUpdateRequest(BaseModel):
    """Editable fields for the current user's profile."""

    full_name: str = Field(min_length=2, max_length=120)
