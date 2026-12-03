"""Dataclasses for Phase 7 engineering recommendations, testing gaps, impact, and roadmaps."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class RefactoringRecommendationRecord:
    """Evidence-backed refactoring recommendation derived from static/security facts."""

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
    priority_score: int = 50
    is_ai_generated: bool = False


@dataclass(frozen=True)
class TestRecommendationRecord:
    """Testing gap recommendation with concrete test cases and starter scaffold code."""

    target_file: str
    target_symbol: str | None
    reason: str
    suggested_cases: list[str]
    scaffold_code: str
    priority_score: int = 50
    is_ai_generated: bool = False


@dataclass(frozen=True)
class ImpactEdgeRef:
    """Graph edge illustrating why a downstream module is impacted."""

    source_file: str
    target_file: str
    edge_type: str
    evidence_line: int
    is_inferred: bool


@dataclass(frozen=True)
class ChangeImpactResult:
    """Static/heuristic change-impact blast radius analysis for a target file or symbol."""

    target_file: str
    target_symbol: str | None
    direct_dependents: list[str]
    transitive_dependents: list[str]
    direct_dependencies: list[str]
    impact_edges: list[ImpactEdgeRef]
    impacted_endpoints: list[dict[str, Any]]
    related_security_findings: list[dict[str, Any]]
    recommended_test_targets: list[str]
    impact_score: int
    risk_level: str
    analysis_basis: str
    summary: str


@dataclass(frozen=True)
class RoadmapStepItem:
    """Single action item grouped inside a modernization wave."""

    item_type: str
    title: str
    file_path: str | None
    priority_score: int
    rationale: str
    estimated_min_hrs: float
    estimated_max_hrs: float
    is_estimate: bool = True


@dataclass(frozen=True)
class ModernizationWave:
    """Ordered wave of a multi-stage modernization roadmap."""

    wave_number: int
    name: str
    objective: str
    priority: str
    estimated_min_hrs: float
    estimated_max_hrs: float
    items: list[RoadmapStepItem] = field(default_factory=list)


@dataclass(frozen=True)
class ModernizationRoadmap:
    """Complete prioritized modernization roadmap anchored to repository evidence."""

    project_name: str
    summary: str
    total_estimated_min_hrs: float
    total_estimated_max_hrs: float
    is_estimate: bool
    waves: list[ModernizationWave]
    markdown: str
