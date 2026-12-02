"""Pydantic schemas for Phase 3 dependencies, quality metrics, and architecture evidence."""

from __future__ import annotations

import uuid
from typing import Any

from pydantic import BaseModel, ConfigDict


class DependencyOut(BaseModel):
    """Declared package dependency from manifest."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    ecosystem: str
    name: str
    version_spec: str
    resolved_version: str | None
    dependency_type: str
    manifest_path: str
    is_outdated: bool
    is_unused_candidate: bool


class ArchitectureNodeOut(BaseModel):
    """Architectural module node backed by AST evidence."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    file_id: uuid.UUID | None
    node_type: str
    name: str
    qualified_name: str
    layer: str
    evidence_source: str
    node_metadata: dict[str, Any]


class ArchitectureEdgeOut(BaseModel):
    """Directed module import edge with source file and line reference."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_node_id: uuid.UUID
    target_node_id: uuid.UUID
    edge_type: str
    evidence_file: str
    evidence_line: int
    is_inferred: bool
    confidence: float


class CouplingHotspotOut(BaseModel):
    """Module fan-in / fan-out coupling metric."""

    file_path: str
    fan_in: int
    fan_out: int
    instability: float


class DependenciesPayloadOut(BaseModel):
    """Complete dependency intelligence response for an analysis run."""

    analysis_run_id: uuid.UUID
    declared_dependencies: list[DependencyOut]
    nodes: list[ArchitectureNodeOut]
    edges: list[ArchitectureEdgeOut]
    circular_dependencies: list[list[str]]
    max_dependency_depth: int
    coupling_hotspots: list[CouplingHotspotOut]


class QualityMetricOut(BaseModel):
    """Measured or heuristic quality metric record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    file_id: uuid.UUID | None
    scope: str
    symbol_name: str | None
    loc: int
    cyclomatic_complexity: int
    max_nesting: int
    duplication_pct: float
    maintainability_score: float
    metric_kind: str
    details: dict[str, Any]


class QualityPayloadOut(BaseModel):
    """Complete code quality intelligence response for an analysis run."""

    analysis_run_id: uuid.UUID
    summary: dict[str, Any]
    repo_metric: QualityMetricOut | None
    file_metrics: list[QualityMetricOut]
    function_hotspots: list[QualityMetricOut]
    duplication_blocks: list[dict[str, Any]]
