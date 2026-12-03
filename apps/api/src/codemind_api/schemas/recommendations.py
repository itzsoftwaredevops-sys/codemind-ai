"""Pydantic schemas for Phase 7 recommendations, change-impact analysis, and roadmaps."""

from __future__ import annotations

import uuid
from typing import Any

from pydantic import BaseModel, Field


class RefactoringRecommendationOut(BaseModel):
    """Persisted evidence-backed refactoring suggestion."""

    id: uuid.UUID
    title: str
    category: str
    file_path: str
    start_line: int
    end_line: int
    problem_statement: str
    evidence: str
    proposed_change: str
    expected_benefit: str
    risks: str
    priority_score: int
    is_ai_generated: bool


class RefactoringRecommendationsPayloadOut(BaseModel):
    """Refactoring recommendation list with category breakdown."""

    analysis_run_id: uuid.UUID
    items: list[RefactoringRecommendationOut]
    category_counts: dict[str, int]
    total: int


class TestRecommendationOut(BaseModel):
    """Testing gap finding with test scenarios and starter scaffold."""

    id: uuid.UUID
    target_file: str
    target_symbol: str | None = None
    reason: str
    suggested_cases: list[str]
    scaffold_code: str
    priority_score: int
    is_ai_generated: bool


class TestRecommendationsPayloadOut(BaseModel):
    """Testing gap list for an analysis run."""

    analysis_run_id: uuid.UUID
    items: list[TestRecommendationOut]
    total: int


class ChangeImpactRequest(BaseModel):
    """Target module or symbol for static/heuristic blast-radius evaluation."""

    target_file: str = Field(min_length=1, max_length=1024)
    target_symbol: str | None = Field(default=None, max_length=256)


class ImpactEdgeRefOut(BaseModel):
    """Directed dependency edge explaining change propagation."""

    source_file: str
    target_file: str
    edge_type: str
    evidence_line: int
    is_inferred: bool


class ChangeImpactOut(BaseModel):
    """Complete blast radius, affected routes, security context, and test targets."""

    analysis_run_id: uuid.UUID
    target_file: str
    target_symbol: str | None = None
    direct_dependents: list[str]
    transitive_dependents: list[str]
    direct_dependencies: list[str]
    impact_edges: list[ImpactEdgeRefOut]
    impacted_endpoints: list[dict[str, Any]]
    related_security_findings: list[dict[str, Any]]
    recommended_test_targets: list[str]
    impact_score: int
    risk_level: str
    analysis_basis: str
    summary: str


class RoadmapStepItemOut(BaseModel):
    """Individual action item inside a modernization wave."""

    item_type: str
    title: str
    file_path: str | None = None
    priority_score: int
    rationale: str
    estimated_min_hrs: float
    estimated_max_hrs: float
    is_estimate: bool = True


class ModernizationWaveOut(BaseModel):
    """Prioritized modernization wave grouping related work items."""

    wave_number: int
    name: str
    objective: str
    priority: str
    estimated_min_hrs: float
    estimated_max_hrs: float
    items: list[RoadmapStepItemOut]


class ModernizationRoadmapOut(BaseModel):
    """Sequenced multi-wave modernization roadmap with effort estimate bounds."""

    analysis_run_id: uuid.UUID
    project_name: str
    summary: str
    total_estimated_min_hrs: float
    total_estimated_max_hrs: float
    is_estimate: bool
    waves: list[ModernizationWaveOut]
    markdown: str
