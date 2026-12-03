"""Phase 7 ORM models: refactoring_recommendations and test_recommendations."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import JSON, Boolean, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from codemind_api.models.base import Base, UUIDPrimaryKeyMixin


class RefactoringRecommendation(UUIDPrimaryKeyMixin, Base):
    """Evidence-backed refactoring recommendation tied to exact file and line spans."""

    __tablename__ = "refactoring_recommendations"

    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    category: Mapped[str] = mapped_column(String(48), index=True, nullable=False)
    file_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    start_line: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    end_line: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    problem_statement: Mapped[str] = mapped_column(Text, nullable=False)
    evidence: Mapped[str] = mapped_column(Text, nullable=False)
    proposed_change: Mapped[str] = mapped_column(Text, nullable=False)
    expected_benefit: Mapped[str] = mapped_column(Text, nullable=False)
    risks: Mapped[str] = mapped_column(Text, default="", nullable=False)
    priority_score: Mapped[int] = mapped_column(Integer, default=50, index=True, nullable=False)
    is_ai_generated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class TestRecommendation(UUIDPrimaryKeyMixin, Base):
    """Testing gap finding with suggested cases and starter test scaffold code."""

    __tablename__ = "test_recommendations"

    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    target_file: Mapped[str] = mapped_column(String(1024), nullable=False)
    target_symbol: Mapped[str | None] = mapped_column(String(256), nullable=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    suggested_cases: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    scaffold_code: Mapped[str] = mapped_column(Text, default="", nullable=False)
    priority_score: Mapped[int] = mapped_column(Integer, default=50, index=True, nullable=False)
    is_ai_generated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
